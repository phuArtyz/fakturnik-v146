#!/usr/bin/env python3
# 💰 Billing Service V2 - Business Unit Level Billing System
# Fakturnik v1.45 - Per Business Unit Calculations with Billing Modes

import sqlite3
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal, ROUND_HALF_UP

from services.system_memory import get_system_memory

logger = logging.getLogger(__name__)

class BillingServiceV2:
    """
    Complete billing system based on business units with billing modes
    
    Key Features:
    - Per business unit calculations (not just per agent)
    - Billing modes: separate vs combined
    - Proportional cost distribution per room_count
    - Period management: 15.MM.YY-14.MM+1.YY
    - Revenue from existing revenue_entries table
    - Costs from faktury table (type "ajent" only)
    - Detailed breakdowns for UI
    """
    
    def __init__(self, db_path: str = 'data/fakturnik.db'):
        self.db_path = db_path
        self.system_memory = get_system_memory()
    
    # ================================================================
    # PERIOD MANAGEMENT (15.MM-14.MM+1 format)
    # ================================================================
    
    def get_current_billing_period(self) -> str:
        """
        Get current billing period in 15.MM.YY-14.MM+1.YY format
        
        Logic:
        - If today is 15th or later: current month period
        - If today is before 15th: previous month period
        
        Returns:
            Period string like "15.07.25-14.08.25"
        """
        today = datetime.now()
        
        if today.day >= 15:
            # We're in current month billing period
            start_year = today.year
            start_month = today.month
        else:
            # We're still in previous month billing period
            if today.month == 1:
                start_year = today.year - 1
                start_month = 12
            else:
                start_year = today.year
                start_month = today.month - 1
        
        # Calculate end month/year
        if start_month == 12:
            end_year = start_year + 1
            end_month = 1
        else:
            end_year = start_year
            end_month = start_month + 1
        
        # Format as 15.MM.YY-14.MM+1.YY
        return f"15.{start_month:02d}.{str(start_year)[2:]}-14.{end_month:02d}.{str(end_year)[2:]}"
    
    def get_available_periods(self) -> List[str]:
        """
        Get all available billing periods from revenue_entries
        
        Returns:
            List of period strings sorted desc
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT DISTINCT period 
                FROM revenue_entries 
                WHERE period IS NOT NULL AND period != ''
                ORDER BY period DESC
            """)
            
            periods = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            return periods
            
        except Exception as e:
            logger.error(f"❌ Error getting periods: {e}")
            return []
    
    def validate_period_format(self, period: str) -> bool:
        """
        Validate period format: 15.MM.YY-14.MM+1.YY
        
        Args:
            period: Period string to validate
            
        Returns:
            bool: True if valid format
        """
        import re
        pattern = r'^15\.\d{2}\.\d{2}-14\.\d{2}\.\d{2}$'
        return bool(re.match(pattern, period))
    
    # ================================================================
    # BUSINESS UNIT DATA ACCESS
    # ================================================================
    
    def get_business_units_for_agent(self, agent_id: int) -> List[Dict[str, Any]]:
        """
        Get all business units for specific agent
        
        Args:
            agent_id: Agent ID
            
        Returns:
            List of business unit dicts with id, name, csv_id, room_count
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, name, csv_id, room_count, location_name, location_id
                FROM business_units 
                WHERE agent_id = ? AND deleted_at IS NULL
                ORDER BY name
            """, (agent_id,))
            
            business_units = []
            for row in cursor.fetchall():
                business_units.append({
                    'id': row[0],
                    'name': row[1],
                    'csv_id': row[2], 
                    'room_count': float(row[3]) if row[3] else 0.0,
                    'location_name': row[4] or '',
                    'location_id': row[5] if row[5] else None
                })
            
            conn.close()
            return business_units
            
        except Exception as e:
            logger.error(f"❌ Error getting business units for agent {agent_id}: {e}")
            return []
    
    def get_all_agents_with_business_units(self) -> Dict[int, Dict[str, Any]]:
        """
        Get all agents with their business units
        
        Returns:
            Dict: {agent_id: {agent_info, business_units[]}}
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get agents
            cursor.execute("""
                SELECT id, first_name, last_name, email, active
                FROM agents 
                WHERE deleted_at IS NULL
                ORDER BY last_name, first_name
            """)
            
            agents = {}
            for row in cursor.fetchall():
                agent_id = row[0]
                agents[agent_id] = {
                    'id': agent_id,
                    'first_name': row[1],
                    'last_name': row[2], 
                    'email': row[3],
                    'active': bool(row[4]),
                    'full_name': f"{row[1]} {row[2]}".strip(),
                    'business_units': [],
                    'billing_mode': 'separate'  # Default, TODO: get from agent profile
                }
            
            # Get business units for each agent
            for agent_id in agents.keys():
                agents[agent_id]['business_units'] = self.get_business_units_for_agent(agent_id)
            
            conn.close()
            return agents
            
        except Exception as e:
            logger.error(f"❌ Error getting agents with business units: {e}")
            return {}
    
    # ================================================================
    # REVENUE CALCULATIONS (per business unit)
    # ================================================================
    
    def get_business_unit_revenue(self, business_unit_id: str, period: str) -> Dict[str, Any]:
        """
        Get revenue for specific business unit in period
        
        Args:
            business_unit_id: Business unit UUID
            period: Period like "15.07.25-14.08.25"
            
        Returns:
            Dict with revenue data: {total_amount, invoice_count, agent_share}
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    SUM(total_amount) as total_revenue,
                    SUM(invoice_count) as total_invoices
                FROM revenue_entries
                WHERE business_unit_id = ? AND period = ?
            """, (business_unit_id, period))
            
            row = cursor.fetchone()
            conn.close()
            
            if row and row[0]:
                total_revenue = float(row[0])
                invoice_count = int(row[1]) if row[1] else 0
                
                # Agent gets 52% of revenue (already calculated in revenue_entries)
                return {
                    'total_amount': total_revenue,
                    'agent_share': total_revenue * 0.52,  # 52% for agent
                    'marketing_share': total_revenue * 0.10,  # 10% marketing
                    'company_margin': total_revenue * 0.38,  # 38% company
                    'invoice_count': invoice_count
                }
            else:
                return {
                    'total_amount': 0.0,
                    'agent_share': 0.0,
                    'marketing_share': 0.0,
                    'company_margin': 0.0,
                    'invoice_count': 0
                }
                
        except Exception as e:
            logger.error(f"❌ Error getting revenue for business unit {business_unit_id}: {e}")
            return {
                'total_amount': 0.0,
                'agent_share': 0.0,
                'marketing_share': 0.0,
                'company_margin': 0.0,
                'invoice_count': 0
            }
    
    # ================================================================
    # COST CALCULATIONS (proportional per business unit)
    # ================================================================
    
    def get_agent_costs_by_business_unit(self, agent_id: int, period: str) -> Dict[str, Dict[str, Any]]:
        """
        Get costs for agent distributed proportionally across business units
        
        FIXED Logic:
        1. Get all business units for agent
        2. For each business unit, calculate its proportion within its location
        3. Get location costs and distribute proportionally by room_count/location_total_rooms
        4. Apply category multipliers (czynsz franczyza 115%, others 100%)
        
        Args:
            agent_id: Agent ID
            period: Period like "15.07.25-14.08.25"
            
        Returns:
            Dict: {business_unit_id: {total_cost, breakdown_by_category}}
        """
        try:
            # Get business units for this agent
            business_units = self.get_business_units_for_agent(agent_id)
            if not business_units:
                return {}
            
            result = {}
            
            # Process each business unit separately based on its location
            for bu in business_units:
                bu_id = bu['id']
                bu_room_count = bu['room_count']
                
                if bu_room_count <= 0:
                    logger.warning(f"Business unit {bu_id} has no rooms - skipping cost calculation")
                    result[bu_id] = {
                        'total_cost': 0.0,
                        'room_count': bu_room_count,
                        'proportion': 0.0,
                        'location_total_rooms': 0,
                        'breakdown_by_category': {}
                    }
                    continue
                
                # Get location costs for this business unit's location
                location_costs, location_total_rooms = self._get_location_period_costs(bu, period)
                
                # Calculate proportion: this BU rooms / total location rooms
                if location_total_rooms > 0:
                    bu_proportion = bu_room_count / location_total_rooms
                else:
                    logger.warning(f"Location for BU {bu_id} has no total rooms - using 100% proportion")
                    bu_proportion = 1.0
                
                # Distribute location costs proportionally to this business unit
                bu_costs = {}
                total_bu_cost = 0.0
                
                for cost_key, cost_data in location_costs.items():
                    proportional_cost = cost_data['amount'] * bu_proportion
                    final_amount = proportional_cost * cost_data['multiplier']
                    
                    bu_costs[cost_key] = {
                        'amount': proportional_cost,
                        'multiplier': cost_data['multiplier'],
                        'final_amount': final_amount,
                        'category': cost_data.get('category', cost_key),
                        'przedmiot': cost_data.get('przedmiot', '')
                    }
                    total_bu_cost += final_amount
                
                result[bu_id] = {
                    'total_cost': total_bu_cost,
                    'room_count': bu_room_count,
                    'proportion': bu_proportion,
                    'location_total_rooms': location_total_rooms,
                    'breakdown_by_category': bu_costs
                }
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error calculating costs for agent {agent_id}: {e}")
            return {}
    
    def _get_location_period_costs(self, business_unit: Dict[str, Any], period: str) -> Tuple[Dict[str, Dict[str, Any]], int]:
        """
        Get costs for specific location where business unit is located
        
        Args:
            business_unit: Business unit dict with location info
            period: Period string
            
        Returns:
            Tuple: (costs_dict, location_total_rooms)
        """
        try:
            # Parse period to get date range
            start_date, end_date = self._parse_period_to_dates(period)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # First try to get location_id from business unit
            location_id = business_unit.get('location_id')
            location_name = business_unit.get('location_name', '')
            
            # Get location total rooms and costs
            if location_id:
                # Precise location_id matching
                cursor.execute("""
                    SELECT (sale_male + sale_duze) as sale_razem FROM locations 
                    WHERE id = ? AND deleted_at IS NULL
                """, (location_id,))
                
                location_row = cursor.fetchone()
                location_total_rooms = location_row[0] if location_row else 0
                
                # Get costs for this location
                cursor.execute("""
                    SELECT kategoria, przedmiot, SUM(kwota_netto) as total_amount
                    FROM faktury 
                    WHERE data_wystawienia BETWEEN ? AND ?
                    AND location_id = ?
                    AND kategoria IS NOT NULL
                    AND deleted_at IS NULL
                    GROUP BY kategoria, przedmiot
                """, (start_date, end_date, location_id))
                
            else:
                # Fallback to fuzzy matching by location_name
                logger.warning(f"No location_id for business unit {business_unit.get('id')}, using fuzzy match")
                
                # Try to find location by name
                cursor.execute("""
                    SELECT id, (sale_male + sale_duze) as sale_razem FROM locations 
                    WHERE nazwa = ? AND deleted_at IS NULL
                """, (location_name,))
                
                location_row = cursor.fetchone()
                if location_row:
                    location_id = location_row[0]
                    location_total_rooms = location_row[1]
                    
                    cursor.execute("""
                        SELECT kategoria, przedmiot, SUM(kwota_netto) as total_amount
                        FROM faktury 
                        WHERE data_wystawienia BETWEEN ? AND ?
                        AND location_id = ?
                        AND kategoria IS NOT NULL
                        AND deleted_at IS NULL
                        GROUP BY kategoria, przedmiot
                    """, (start_date, end_date, location_id))
                else:
                    # Last resort: fuzzy match on lokal field
                    location_total_rooms = 1  # Assume 1 room if unknown
                    
                    location_conditions = []
                    query_params = [start_date, end_date]
                    
                    if location_name and location_name.strip():
                        location_conditions.append("lokal = ?")
                        query_params.append(location_name)
                        
                        location_parts = location_name.replace(',', '').split()
                        for part in location_parts:
                            if len(part) > 3:
                                location_conditions.append("lokal LIKE ?")
                                query_params.append(f"%{part}%")
                    
                    if location_conditions:
                        location_where_clause = " OR ".join(location_conditions)
                        cursor.execute(f"""
                            SELECT kategoria, przedmiot, SUM(kwota_netto) as total_amount
                            FROM faktury 
                            WHERE data_wystawienia BETWEEN ? AND ?
                            AND ({location_where_clause})
                            AND kategoria IS NOT NULL
                            AND deleted_at IS NULL
                            GROUP BY kategoria, przedmiot
                        """, query_params)
                    else:
                        conn.close()
                        return {}, 0
            
            # Process costs with multipliers
            costs = {}
            categories = self.system_memory.get_kategorie()
            
            for row in cursor.fetchall():
                category_name = row[0]
                przedmiot = row[1] if row[1] else ''
                amount = float(row[2]) if row[2] else 0.0
                
                # Get multiplier from system_memory - only for "Ajent" billingType
                multiplier = 1.0  # Default
                for cat in categories:
                    if cat.get('name') == category_name and cat.get('billingType') == 'Ajent':
                        multiplier = float(cat.get('multiplier', 1.0))
                        break
                
                # Only include costs that have Ajent billingType or are significant categories
                if multiplier > 1.0 or category_name in ['Czynsz za lokal', 'Media']:
                    # Create unique key for category + przedmiot combination
                    cost_key = f"{category_name}|||{przedmiot}" if przedmiot else category_name
                    
                    if cost_key in costs:
                        costs[cost_key]['amount'] += amount
                    else:
                        costs[cost_key] = {
                            'amount': amount,
                            'multiplier': multiplier,
                            'category': category_name,
                            'przedmiot': przedmiot
                        }
            
            conn.close()
            logger.info(f"💰 Found {len(costs)} cost categories for location {location_id or location_name}, total rooms: {location_total_rooms}")
            return costs, location_total_rooms
            
        except Exception as e:
            logger.error(f"❌ Error getting location costs for business unit {business_unit.get('id')}: {e}")
            return {}, 0
    
    def _get_agent_period_costs(self, agent_id: int, period: str) -> Dict[str, Dict[str, Any]]:
        """
        Get agent costs from faktury table filtered by period, using location mapping
        
        Args:
            agent_id: Agent ID  
            period: Period string
            
        Returns:
            Dict: {category_name: {amount, multiplier}}
        """
        try:
            # Parse period to get date range
            start_date, end_date = self._parse_period_to_dates(period)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get business unit location_ids for this agent (v1.46 - precise matching)
            cursor.execute("""
                SELECT DISTINCT location_id 
                FROM business_units 
                WHERE agent_id = ? AND deleted_at IS NULL AND location_id IS NOT NULL
            """, (agent_id,))
            
            agent_location_ids = [row[0] for row in cursor.fetchall()]
            
            if not agent_location_ids:
                logger.warning(f"No business units with location_id found for agent {agent_id}")
                # Fallback to fuzzy matching for unmigrated data
                cursor.execute("""
                    SELECT DISTINCT location_name 
                    FROM business_units 
                    WHERE agent_id = ? AND deleted_at IS NULL
                """, (agent_id,))
                
                agent_locations = [row[0] for row in cursor.fetchall()]
                
                if not agent_locations:
                    conn.close()
                    return {}
                
                # Old fuzzy matching fallback
                location_conditions = []
                query_params = [start_date, end_date]
                
                for location in agent_locations:
                    if location and location.strip():
                        location_conditions.append("lokal = ?")
                        query_params.append(location)
                        
                        location_parts = location.replace(',', '').split()
                        for part in location_parts:
                            if len(part) > 3:
                                location_conditions.append("lokal LIKE ?")
                                query_params.append(f"%{part}%")
                
                if not location_conditions:
                    logger.warning(f"No location patterns generated for agent {agent_id}")
                    conn.close()
                    return {}
                
                location_where_clause = " OR ".join(location_conditions)
                
                cursor.execute(f"""
                    SELECT kategoria, przedmiot, SUM(kwota_netto) as total_amount
                    FROM faktury 
                    WHERE data_wystawienia BETWEEN ? AND ?
                    AND ({location_where_clause})
                    AND kategoria IS NOT NULL
                    GROUP BY kategoria, przedmiot
                """, query_params)
            else:
                # New precise location_id matching (v1.46)
                location_placeholders = ",".join(["?" for _ in agent_location_ids])
                query_params = [start_date, end_date] + agent_location_ids
                
                cursor.execute(f"""
                    SELECT kategoria, przedmiot, SUM(kwota_netto) as total_amount
                    FROM faktury 
                    WHERE data_wystawienia BETWEEN ? AND ?
                    AND location_id IN ({location_placeholders})
                    AND kategoria IS NOT NULL
                    GROUP BY kategoria, przedmiot
                """, query_params)
            
            costs = {}
            categories = self.system_memory.get_kategorie()
            
            for row in cursor.fetchall():
                category_name = row[0]
                przedmiot = row[1] if row[1] else ''
                amount = float(row[2]) if row[2] else 0.0
                
                # Get multiplier from system_memory - only for "Ajent" billingType
                multiplier = 1.0  # Default
                for cat in categories:
                    if cat.get('name') == category_name and cat.get('billingType') == 'Ajent':
                        multiplier = float(cat.get('multiplier', 1.0))
                        break
                
                # Only include costs that have Ajent billingType or are significant categories
                if multiplier > 1.0 or category_name in ['Czynsz za lokal', 'Media']:
                    # Create unique key for category + przedmiot combination
                    cost_key = f"{category_name}|||{przedmiot}" if przedmiot else category_name
                    
                    if cost_key in costs:
                        costs[cost_key]['amount'] += amount
                    else:
                        costs[cost_key] = {
                            'amount': amount,
                            'multiplier': multiplier,
                            'category': category_name,
                            'przedmiot': przedmiot
                        }
            
            conn.close()
            logger.info(f"💰 Found {len(costs)} cost categories for agent {agent_id} in period {period}")
            return costs
            
        except Exception as e:
            logger.error(f"❌ Error getting period costs for agent {agent_id}: {e}")
            return {}
    
    def _parse_period_to_dates(self, period: str) -> Tuple[str, str]:
        """
        Parse period string to start/end dates
        
        Args:
            period: "15.07.25-14.08.25"
            
        Returns:
            Tuple: (start_date, end_date) in YYYY-MM-DD format
        """
        try:
            start_part, end_part = period.split('-')
            
            # Parse start: "15.07.25" -> "2025-07-15"  
            start_day, start_month, start_year = start_part.split('.')
            start_date = f"20{start_year}-{start_month}-{start_day}"
            
            # Parse end: "14.08.25" -> "2025-08-14"
            end_day, end_month, end_year = end_part.split('.')
            end_date = f"20{end_year}-{end_month}-{end_day}"
            
            return start_date, end_date
            
        except Exception as e:
            logger.error(f"❌ Error parsing period {period}: {e}")
            # Fallback to current month
            today = datetime.now()
            start_date = today.strftime('%Y-%m-01')
            end_date = today.strftime('%Y-%m-31')
            return start_date, end_date
    
    # ================================================================
    # BILLING MODES & BALANCE CALCULATIONS
    # ================================================================
    
    def calculate_agent_balance(self, agent_id: int, period: str, force_recalculate: bool = False) -> Dict[str, Any]:
        """
        Calculate complete balance for agent in given period
        
        Args:
            agent_id: Agent ID
            period: Period like "15.07.25-14.08.25"
            force_recalculate: If True, skip cache and recalculate
            
        Returns:
            Dict with complete balance data including billing mode handling
        """
        try:
            # Get agent info with business units
            agents_data = self.get_all_agents_with_business_units()
            if agent_id not in agents_data:
                return {'error': f'Agent {agent_id} not found'}
            
            agent = agents_data[agent_id]
            business_units = agent['business_units']
            billing_mode = agent.get('billing_mode', 'separate')
            
            if not business_units:
                return {
                    'agent_id': agent_id,
                    'agent_name': agent['full_name'],
                    'period': period,
                    'billing_mode': billing_mode,
                    'business_units': [],
                    'total_revenue': 0.0,
                    'total_costs': 0.0,
                    'total_balance': 0.0,
                    'status': 'no_business_units'
                }
            
            # Calculate balances per business unit
            business_unit_balances = []
            total_revenue = 0.0
            total_costs = 0.0
            
            # Get cost distribution for all business units
            costs_by_bu = self.get_agent_costs_by_business_unit(agent_id, period)
            
            for bu in business_units:
                bu_id = bu['id']
                
                # Get revenue for this business unit
                revenue_data = self.get_business_unit_revenue(bu_id, period)
                
                # Get costs for this business unit  
                cost_data = costs_by_bu.get(bu_id, {
                    'total_cost': 0.0,
                    'room_count': bu['room_count'],
                    'proportion': 0.0,
                    'breakdown_by_category': {}
                })
                
                # Calculate balance for this business unit
                bu_revenue = revenue_data['agent_share']  # 52% for agent
                bu_cost = cost_data['total_cost']
                bu_balance = bu_revenue - bu_cost
                
                business_unit_balance = {
                    'business_unit_id': bu_id,
                    'business_unit_name': bu['name'],
                    'csv_id': bu['csv_id'],
                    'location_name': bu['location_name'],
                    'room_count': bu['room_count'],
                    'revenue': revenue_data,
                    'costs': cost_data,
                    'balance': bu_balance,
                    'status': 'positive' if bu_balance > 0 else 'negative' if bu_balance < 0 else 'zero'
                }
                
                business_unit_balances.append(business_unit_balance)
                total_revenue += bu_revenue
                total_costs += bu_cost
            
            total_balance = total_revenue - total_costs
            
            return {
                'agent_id': agent_id,
                'agent_name': agent['full_name'],
                'period': period,
                'billing_mode': billing_mode,
                'business_units': business_unit_balances,
                'total_revenue': total_revenue,
                'total_costs': total_costs,
                'total_balance': total_balance,
                'status': 'positive' if total_balance > 0 else 'negative' if total_balance < 0 else 'zero',
                'requires_invoice': total_balance > 0,
                'calculation_date': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error calculating balance for agent {agent_id}: {e}")
            return {'error': str(e)}
    
    def calculate_period_balances(self, period: str, agent_ids: List[int] = None, force_recalculate: bool = False) -> Dict[str, Any]:
        """
        Calculate balances for all agents (or specified agents) in period
        
        Args:
            period: Period like "15.07.25-14.08.25"
            agent_ids: Optional list of specific agent IDs
            force_recalculate: If True, skip cache and recalculate
            
        Returns:
            Dict with all agent balances formatted for UI display
        """
        try:
            # Check if we have cached results for this period
            if not force_recalculate:
                cached_result = self._get_cached_period_balances(period, agent_ids)
                if cached_result:
                    logger.info(f"📊 Using cached balances for period {period}")
                    return cached_result
            
            logger.info(f"💰 Calculating fresh balances for period {period}")
            
            # Get agents to process
            all_agents = self.get_all_agents_with_business_units()
            
            if agent_ids:
                agents_to_process = {aid: all_agents[aid] for aid in agent_ids if aid in all_agents}
            else:
                # Only active agents with business units
                agents_to_process = {
                    aid: agent for aid, agent in all_agents.items() 
                    if agent['active'] and agent['business_units']
                }
            
            results = []
            total_all_revenue = 0.0
            total_all_costs = 0.0
            total_all_balance = 0.0
            agents_with_positive_balance = 0
            agents_with_negative_balance = 0
            
            for agent_id, agent in agents_to_process.items():
                balance_result = self.calculate_agent_balance(agent_id, period, force_recalculate)
                
                if 'error' not in balance_result:
                    # Format for UI display based on billing mode
                    ui_result = self._format_balance_for_ui(balance_result)
                    results.append(ui_result)
                    
                    # Summary statistics
                    total_all_revenue += balance_result['total_revenue']
                    total_all_costs += balance_result['total_costs']
                    total_all_balance += balance_result['total_balance']
                    
                    if balance_result['total_balance'] > 0:
                        agents_with_positive_balance += 1
                    elif balance_result['total_balance'] < 0:
                        agents_with_negative_balance += 1
            
            # Sort by total balance descending
            results.sort(key=lambda x: x['total_balance'], reverse=True)
            
            final_result = {
                'success': True,
                'period': period,
                'agents': results,
                'summary': {
                    'total_agents': len(results),
                    'agents_with_positive_balance': agents_with_positive_balance,
                    'agents_with_negative_balance': agents_with_negative_balance,
                    'total_revenue': total_all_revenue,
                    'total_costs': total_all_costs,
                    'total_balance': total_all_balance
                },
                'calculation_date': datetime.now().isoformat()
            }
            
            # Save to cache if calculated fresh
            if not agent_ids:  # Only cache full period calculations
                self._save_period_balances_cache(period, final_result)
            
            return final_result
            
        except Exception as e:
            logger.error(f"❌ Error calculating period balances: {e}")
            return {'success': False, 'error': str(e)}
    
    def _format_balance_for_ui(self, balance_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format balance data for UI display with billing mode considerations
        
        Args:
            balance_data: Raw balance calculation result
            
        Returns:
            Dict formatted for UI table display
        """
        billing_mode = balance_data.get('billing_mode', 'separate')
        business_units = balance_data.get('business_units', [])
        
        if billing_mode == 'combined' or len(business_units) <= 1:
            # Combined mode: show single row for agent with aggregated data
            return {
                'agent_id': balance_data['agent_id'],
                'agent_name': balance_data['agent_name'],
                'billing_mode': billing_mode,
                'business_unit_count': len(business_units),
                'display_name': balance_data['agent_name'],
                'total_revenue': balance_data['total_revenue'],
                'total_costs': balance_data['total_costs'],
                'total_balance': balance_data['total_balance'],
                'status': balance_data['status'],
                'requires_invoice': balance_data['requires_invoice'],
                'is_expandable': False,
                'business_units': business_units  # Full data for detail view
            }
        else:
            # Separate mode: expandable with business unit details
            return {
                'agent_id': balance_data['agent_id'],
                'agent_name': balance_data['agent_name'],
                'billing_mode': billing_mode,
                'business_unit_count': len(business_units),
                'display_name': f"{len(business_units)} firma/y",
                'total_revenue': balance_data['total_revenue'],
                'total_costs': balance_data['total_costs'],
                'total_balance': balance_data['total_balance'],
                'status': balance_data['status'],
                'requires_invoice': balance_data['requires_invoice'],
                'is_expandable': True,
                'business_units': business_units  # For expandable rows
            }
    
    # ================================================================
    # AGENT BILLING MODE MANAGEMENT  
    # ================================================================
    
    def get_agent_billing_mode(self, agent_id: int) -> str:
        """
        Get billing mode for agent (separate/combined)
        
        Args:
            agent_id: Agent ID
            
        Returns:
            str: 'separate' or 'combined' (default: 'separate')
        """
        try:
            # TODO: Add billing_mode column to agents table
            # For now, return default
            return 'separate'
            
        except Exception as e:
            logger.error(f"❌ Error getting billing mode for agent {agent_id}: {e}")
            return 'separate'
    
    def set_agent_billing_mode(self, agent_id: int, billing_mode: str) -> bool:
        """
        Set billing mode for agent
        
        Args:
            agent_id: Agent ID
            billing_mode: 'separate' or 'combined'
            
        Returns:
            bool: Success status
        """
        try:
            if billing_mode not in ['separate', 'combined']:
                logger.error(f"Invalid billing mode: {billing_mode}")
                return False
            
            # TODO: Update agents table with billing_mode
            # For now, just log
            logger.info(f"📊 Agent {agent_id} billing mode set to: {billing_mode}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error setting billing mode for agent {agent_id}: {e}")
            return False
    
    # ================================================================
    # CACHE MANAGEMENT
    # ================================================================
    
    def _get_cached_period_balances(self, period: str, agent_ids: List[int] = None) -> Optional[Dict[str, Any]]:
        """
        Get cached period balances if available and fresh
        
        Args:
            period: Period string
            agent_ids: Optional specific agent IDs (if specified, don't use cache)
            
        Returns:
            Cached result or None
        """
        try:
            # Don't use cache for partial agent lists
            if agent_ids:
                return None
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if we have recent cached data for this period
            cursor.execute("""
                SELECT calculation_data, calculation_date 
                FROM period_balance_cache 
                WHERE period_code = ? 
                AND calculation_date > datetime('now', '-1 hour')
                ORDER BY calculation_date DESC 
                LIMIT 1
            """, (period,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                cached_data = json.loads(result[0])
                cached_data['cached'] = True
                cached_data['cache_date'] = result[1]
                return cached_data
            
            return None
            
        except Exception as e:
            logger.warning(f"⚠️ Error getting cached balances: {e}")
            return None
    
    def _save_period_balances_cache(self, period: str, result_data: Dict[str, Any]) -> bool:
        """
        Save period balances to cache
        
        Args:
            period: Period string
            result_data: Calculation result to cache
            
        Returns:
            bool: Success status
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create table if not exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS period_balance_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    period_code TEXT NOT NULL,
                    calculation_data TEXT NOT NULL,
                    calculation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(period_code) ON CONFLICT REPLACE
                )
            """)
            
            # Save cache data
            cursor.execute("""
                INSERT OR REPLACE INTO period_balance_cache 
                (period_code, calculation_data, calculation_date)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (period, json.dumps(result_data)))
            
            conn.commit()
            conn.close()
            
            logger.info(f"💾 Cached balances for period {period}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving balance cache: {e}")
            return False
    
    def clear_cache(self, period: str = None) -> bool:
        """
        Clear balance cache for specific period or all periods
        
        Args:
            period: Specific period to clear (None for all)
            
        Returns:
            bool: Success status
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if period:
                cursor.execute("DELETE FROM period_balance_cache WHERE period_code = ?", (period,))
                logger.info(f"🗑️ Cleared cache for period {period}")
            else:
                cursor.execute("DELETE FROM period_balance_cache")
                logger.info("🗑️ Cleared all balance cache")
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ Error clearing cache: {e}")
            return False


# Singleton instance
_billing_service_v2 = None

def get_billing_service_v2() -> BillingServiceV2:
    """Get singleton instance of BillingServiceV2"""
    global _billing_service_v2
    if _billing_service_v2 is None:
        _billing_service_v2 = BillingServiceV2()
    return _billing_service_v2