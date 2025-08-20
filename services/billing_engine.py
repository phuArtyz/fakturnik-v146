#!/usr/bin/env python3
# 🏢 Billing Engine - Complete rewrite from scratch  
# Fakturnik v2.0 - SQLite-only billing calculations with FIXED cumulative logic

import sqlite3
import json
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from decimal import Decimal, ROUND_HALF_UP

from services.system_memory import get_system_memory

logger = logging.getLogger(__name__)


class BillingEngine:
    """
    Complete rewrite - Core billing calculations with FIXED cumulative logic
    
    Key Features:
    - Fixed cumulative balance tracking (was always 0.0 in old system)
    - SQLite-only operations (no JSON files)
    - Proper period calculations
    - Revenue breakdown: 52% agent, 10% marketing, 38% company
    - Cost allocation with multipliers (rent 115%, others 100%)
    - Invoice generation triggers
    - Complete audit trail
    """
    
    def __init__(self, db_path: str = 'data/fakturnik.db'):
        self.db_path = db_path
        self.system_memory = get_system_memory()
    
    def calculate_agent_balance(self, agent_id: int, period_code: str, 
                              force_recalculate: bool = False) -> Dict[str, Any]:
        """
        MAIN BILLING CALCULATION - Complete rewrite with FIXED cumulative logic
        
        Process:
        1. Get agent revenue data (52% share only)
        2. Get agent cost data (from existing faktury table)  
        3. Calculate monthly balance: revenue - costs
        4. Get ACTUAL previous cumulative balance (FIXED)
        5. Calculate new cumulative: previous + monthly
        6. Determine if invoice required: cumulative > 0
        7. Save to agent_balances table
        8. Generate calculation log for debugging
        
        Args:
            agent_id: Agent ID from system
            period_code: Period like "15.07.25-14.08.25"
            force_recalculate: If True, recalculate even if exists
            
        Returns:
            Dict with complete balance information
        """
        try:
            calculation_run_id = str(uuid.uuid4())
            logger.info(f"💰 Starting balance calculation for agent {agent_id}, period {period_code}")
            
            # Check if already calculated
            if not force_recalculate and self._balance_exists(agent_id, period_code):
                logger.info(f"⚡ Using cached balance for agent {agent_id}, period {period_code}")
                return self._get_existing_balance(agent_id, period_code)
            
            self._log_calculation_step(agent_id, period_code, calculation_run_id, 
                                     'start_calculation', 1, 'success', 
                                     {'force_recalculate': force_recalculate})
            
            # 1. REVENUE CALCULATION (52% share only)
            start_time = datetime.now()
            revenue_data = self._get_agent_revenues(agent_id, period_code)
            revenue_time = (datetime.now() - start_time).total_seconds() * 1000
            
            agent_share = revenue_data.get('agent_share', 0.0)  # 52% only
            total_revenue = revenue_data.get('total_amount', 0.0)
            marketing_share = revenue_data.get('marketing_share', 0.0)  # 10%
            company_margin = revenue_data.get('company_margin', 0.0)   # 38%
            revenue_entries = revenue_data.get('entries_count', 0)
            
            self._log_calculation_step(agent_id, period_code, calculation_run_id, 
                                     'revenue_calculation', 2, 'success',
                                     revenue_data, duration_ms=int(revenue_time))
            
            # 2. COST CALCULATION (from existing faktury table)
            start_time = datetime.now()
            cost_data = self._get_agent_costs(agent_id, period_code)
            cost_time = (datetime.now() - start_time).total_seconds() * 1000
            
            total_costs = cost_data.get('total', 0.0)
            cost_breakdown = cost_data.get('breakdown', {})
            cost_entries = cost_data.get('entries_count', 0)
            
            self._log_calculation_step(agent_id, period_code, calculation_run_id,
                                     'cost_calculation', 3, 'success',
                                     cost_data, duration_ms=int(cost_time))
            
            # 3. MONTHLY BALANCE CALCULATION
            monthly_balance = float(Decimal(str(agent_share)) - Decimal(str(total_costs)))
            
            # 4. PREVIOUS CUMULATIVE BALANCE (FIXED LOGIC - was broken in old system)
            start_time = datetime.now()
            previous_cumulative = self._get_previous_cumulative_balance(agent_id, period_code)
            cumulative_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self._log_calculation_step(agent_id, period_code, calculation_run_id,
                                     'previous_cumulative', 4, 'success',
                                     {'previous_cumulative': previous_cumulative}, 
                                     duration_ms=int(cumulative_time))
            
            # 5. NEW CUMULATIVE BALANCE
            current_cumulative = float(Decimal(str(previous_cumulative)) + Decimal(str(monthly_balance)))
            
            # 6. INVOICE REQUIREMENT
            invoice_required = current_cumulative > 0
            
            # 7. KPI CALCULATIONS
            agent_info = self._get_agent_info(agent_id)
            total_rooms = agent_info.get('total_rooms', 1)  # Prevent division by zero
            
            revenue_per_room = agent_share / total_rooms if total_rooms > 0 else 0.0
            cost_per_room = total_costs / total_rooms if total_rooms > 0 else 0.0
            profit_margin = ((agent_share - total_costs) / agent_share * 100) if agent_share > 0 else 0.0
            
            # 8. PREPARE BALANCE RECORD
            balance_record = {
                'agent_id': agent_id,
                'period_code': period_code,
                'total_revenue': round(total_revenue, 2),
                'agent_share': round(agent_share, 2),
                'marketing_share': round(marketing_share, 2),
                'company_margin': round(company_margin, 2),
                'revenue_entry_count': revenue_entries,
                'total_costs': round(total_costs, 2),
                'cost_breakdown': json.dumps(cost_breakdown),
                'cost_entry_count': cost_entries,
                'monthly_balance': round(monthly_balance, 2),
                'previous_cumulative': round(previous_cumulative, 2),
                'current_cumulative': round(current_cumulative, 2),
                'invoice_required': invoice_required,
                'revenue_per_room': round(revenue_per_room, 2),
                'cost_per_room': round(cost_per_room, 2),
                'profit_margin_percent': round(profit_margin, 2),
                'calculated_by': 'billing_engine_v2',
                'calculation_notes': f'Calculation run: {calculation_run_id}'
            }
            
            # 9. SAVE TO DATABASE
            start_time = datetime.now()
            save_result = self._save_agent_balance(balance_record)
            save_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self._log_calculation_step(agent_id, period_code, calculation_run_id,
                                     'save_balance', 5, 'success',
                                     {'balance_id': save_result.get('balance_id')}, 
                                     duration_ms=int(save_time))
            
            # 10. RETURN COMPLETE RESULT
            result = {
                'success': True,
                'agent_id': agent_id,
                'period_code': period_code,
                'calculation_run_id': calculation_run_id,
                **balance_record,
                'agent_info': agent_info,
                'calculation_time_ms': int(revenue_time + cost_time + cumulative_time + save_time)
            }
            
            logger.info(f"✅ Balance calculation completed for agent {agent_id}: "
                       f"Revenue={agent_share:.2f}, Costs={total_costs:.2f}, "
                       f"Monthly={monthly_balance:.2f}, Cumulative={current_cumulative:.2f}, "
                       f"Invoice={invoice_required}")
            
            return result
            
        except Exception as e:
            error_msg = f"Balance calculation error for agent {agent_id}: {str(e)}"
            logger.error(f"❌ {error_msg}")
            
            self._log_calculation_step(agent_id, period_code, calculation_run_id,
                                     'error', 99, 'error', 
                                     {'error': error_msg})
            
            return {
                'success': False,
                'error': error_msg,
                'agent_id': agent_id,
                'period_code': period_code
            }
    
    def _get_agent_revenues(self, agent_id: int, period_code: str) -> Dict[str, Any]:
        """
        Get agent revenue data for period (52% share only)
        
        Returns:
            Dict with agent_share, marketing_share, company_margin, total_amount
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get revenue entries for this agent and period
            cursor.execute("""
                SELECT SUM(re.total_amount) as total_revenue, COUNT(*) as entries_count
                FROM revenue_entries re
                WHERE re.agent_id = ? AND re.period = ?
            """, (agent_id, period_code))
            
            result = cursor.fetchone()
            total_revenue = result[0] if result and result[0] else 0.0
            entries_count = result[1] if result else 0
            
            # Calculate breakdown (52/10/38% split)
            agent_share = total_revenue * 0.52
            marketing_share = total_revenue * 0.10  
            company_margin = total_revenue * 0.38
            
            conn.close()
            
            return {
                'total_amount': round(total_revenue, 2),
                'agent_share': round(agent_share, 2),
                'marketing_share': round(marketing_share, 2),
                'company_margin': round(company_margin, 2),
                'entries_count': entries_count,
                'breakdown_percentages': {'agent': 52, 'marketing': 10, 'company': 38}
            }
            
        except Exception as e:
            logger.error(f"Error getting agent revenues: {e}")
            return {
                'total_amount': 0.0, 'agent_share': 0.0, 
                'marketing_share': 0.0, 'company_margin': 0.0, 'entries_count': 0
            }
    
    def _get_agent_costs(self, agent_id: int, period_code: str) -> Dict[str, Any]:
        """
        Get agent cost data from existing faktury table with multipliers
        
        Args:
            agent_id: Agent ID
            period_code: Period like "15.07.25-14.08.25"
            
        Returns:
            Dict with total costs and category breakdown
        """
        try:
            # Parse period dates
            start_str, end_str = period_code.split('-')
            start_date = datetime.strptime(start_str, '%d.%m.%y').strftime('%Y-%m-%d')
            end_date = datetime.strptime(end_str, '%d.%m.%y').strftime('%Y-%m-%d')
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get costs from faktury table for this agent and period
            cursor.execute("""
                SELECT kategoria, SUM(kwota_brutto) as total_amount, COUNT(*) as count
                FROM faktury
                WHERE ajent_id = ? 
                  AND data_wystawienia >= ? 
                  AND data_wystawienia <= ?
                GROUP BY kategoria
                ORDER BY total_amount DESC
            """, (agent_id, start_date, end_date))
            
            cost_breakdown = {}
            total_costs = 0.0
            total_entries = 0
            
            # Apply category multipliers
            category_multipliers = {
                'Czynsz franczyza': 1.15,  # 115% - franchise markup
                'Media': 1.0,
                'Wyposażenie': 1.0,
                'Koszty centrala': 1.0,
                'Instrumenty': 1.0,
                'Instrumenty rytmika': 1.0,
                'Akcesoria muzyczne': 1.0,
                'Wynagrodzenia': 1.0,
                'ZUS, PIT': 1.0,
                'Remont': 1.0
            }
            
            for row in cursor.fetchall():
                category = row[0] or 'Inne'
                base_amount = row[1] or 0.0
                count = row[2] or 0
                
                # Apply multiplier
                multiplier = category_multipliers.get(category, 1.0)
                final_amount = base_amount * multiplier
                
                cost_breakdown[category] = {
                    'base_amount': round(base_amount, 2),
                    'multiplier': multiplier,
                    'final_amount': round(final_amount, 2),
                    'entries_count': count
                }
                
                total_costs += final_amount
                total_entries += count
            
            conn.close()
            
            return {
                'total': round(total_costs, 2),
                'breakdown': cost_breakdown,
                'entries_count': total_entries,
                'period_dates': {'start': start_date, 'end': end_date}
            }
            
        except Exception as e:
            logger.error(f"Error getting agent costs: {e}")
            return {'total': 0.0, 'breakdown': {}, 'entries_count': 0}
    
    def _get_previous_cumulative_balance(self, agent_id: int, current_period: str) -> float:
        """
        FIXED: Get actual previous cumulative balance (was always 0.0 in old system)
        
        Args:
            agent_id: Agent ID
            current_period: Current period like "15.07.25-14.08.25"
            
        Returns:
            Previous period's cumulative balance
        """
        try:
            # Calculate previous period
            previous_period = self._get_previous_period(current_period)
            if not previous_period:
                logger.info(f"No previous period for {current_period}, starting with 0.0")
                return 0.0
            
            # Query database for previous balance
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT current_cumulative 
                FROM agent_balances 
                WHERE agent_id = ? AND period_code = ?
            """, (agent_id, previous_period))
            
            result = cursor.fetchone()
            conn.close()
            
            if result and result[0] is not None:
                previous_cumulative = float(result[0])
                logger.info(f"📊 Previous cumulative for agent {agent_id} ({previous_period}): {previous_cumulative:.2f}")
                return previous_cumulative
            else:
                logger.info(f"📊 No previous balance found for agent {agent_id} ({previous_period}), starting with 0.0")
                return 0.0
                
        except Exception as e:
            logger.error(f"Error getting previous cumulative balance: {e}")
            return 0.0
    
    def _get_previous_period(self, current_period: str) -> Optional[str]:
        """
        Calculate previous period from current period
        
        Args:
            current_period: Period like "15.07.25-14.08.25"
            
        Returns:
            Previous period like "15.06.25-14.07.25" or None
        """
        try:
            # Parse current period
            start_str, end_str = current_period.split('-')
            start_date = datetime.strptime(start_str, '%d.%m.%y')
            
            # Go back one month
            if start_date.month == 1:
                prev_start = start_date.replace(year=start_date.year - 1, month=12)
            else:
                prev_start = start_date.replace(month=start_date.month - 1)
                
            # Previous period end is one day before current start
            prev_end = start_date - timedelta(days=1)
            
            previous_period = f"{prev_start.strftime('%d.%m.%y')}-{prev_end.strftime('%d.%m.%y')}"
            logger.debug(f"Previous period calculation: {current_period} → {previous_period}")
            
            return previous_period
            
        except Exception as e:
            logger.error(f"Error calculating previous period: {e}")
            return None
    
    def _get_agent_info(self, agent_id: int) -> Dict[str, Any]:
        """Get agent information including room count"""
        try:
            agents = self.system_memory.get_ajenci()
            
            for agent in agents:
                if agent.get('id') == agent_id:
                    # Calculate total rooms from business units
                    total_rooms = 0
                    for bu in agent.get('businessUnits', []):
                        total_rooms += bu.get('roomCount', 0)
                    
                    full_name = f"{agent.get('firstName', '')} {agent.get('lastName', '')}".strip()
                    logger.info(f"✅ Found agent {agent_id}: {full_name}")
                    
                    return {
                        'first_name': agent.get('firstName', ''),
                        'last_name': agent.get('lastName', ''),
                        'city': agent.get('city', ''),
                        'total_rooms': total_rooms,
                        'business_units': len(agent.get('businessUnits', [])),
                        'agent_full_name': full_name
                    }
            
            logger.warning(f"❌ Agent {agent_id} not found in system memory")
            return {'total_rooms': 1, 'agent_full_name': f'Agent {agent_id}'}
            
        except Exception as e:
            logger.error(f"Error getting agent info: {e}")
            return {'total_rooms': 1, 'agent_full_name': f'Agent {agent_id}'}
    
    def _balance_exists(self, agent_id: int, period_code: str) -> bool:
        """Check if balance already calculated"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT COUNT(*) FROM agent_balances 
                WHERE agent_id = ? AND period_code = ?
            """, (agent_id, period_code))
            
            exists = cursor.fetchone()[0] > 0
            conn.close()
            return exists
            
        except Exception as e:
            logger.error(f"Error checking balance existence: {e}")
            return False
    
    def _get_existing_balance(self, agent_id: int, period_code: str) -> Dict[str, Any]:
        """Get existing balance from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT * FROM agent_balances 
                WHERE agent_id = ? AND period_code = ?
            """, (agent_id, period_code))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                # Convert to dict and ADD AGENT_INFO for dashboard
                agent_info = self._get_agent_info(result[1])  # Get agent info by agent_id
                
                return {
                    'success': True,
                    'agent_id': result[1],
                    'period_code': result[2],
                    'total_revenue': result[3] or 0.0,
                    'agent_share': result[4] or 0.0,
                    'marketing_share': result[5] or 0.0,
                    'company_margin': result[6] or 0.0,
                    'total_costs': result[7] or 0.0,
                    'monthly_balance': result[8] or 0.0,
                    'previous_cumulative': result[9] or 0.0,
                    'current_cumulative': result[10] or 0.0,
                    'invoice_required': bool(result[11]),
                    'revenue_per_room': result[17] or 0.0,
                    'cost_per_room': result[18] or 0.0,
                    'profit_margin_percent': result[19] or 0.0,
                    'agent_info': agent_info,  # ADD THIS - crucial for showing names!
                    'cached': True
                }
            else:
                return {'success': False, 'error': 'Balance not found'}
                
        except Exception as e:
            logger.error(f"Error getting existing balance: {e}")
            return {'success': False, 'error': str(e)}
    
    def _save_agent_balance(self, balance_record: Dict[str, Any]) -> Dict[str, Any]:
        """Save calculated balance to agent_balances table"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insert or replace balance record
            cursor.execute("""
                INSERT OR REPLACE INTO agent_balances (
                    agent_id, period_code, total_revenue, agent_share, marketing_share, 
                    company_margin, revenue_entry_count, total_costs, cost_breakdown, 
                    cost_entry_count, monthly_balance, previous_cumulative, current_cumulative,
                    invoice_required, revenue_per_room, cost_per_room, profit_margin_percent,
                    calculated_by, calculation_notes, last_modified
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                balance_record['agent_id'], balance_record['period_code'],
                balance_record['total_revenue'], balance_record['agent_share'],
                balance_record['marketing_share'], balance_record['company_margin'],
                balance_record['revenue_entry_count'], balance_record['total_costs'],
                balance_record['cost_breakdown'], balance_record['cost_entry_count'],
                balance_record['monthly_balance'], balance_record['previous_cumulative'],
                balance_record['current_cumulative'], balance_record['invoice_required'],
                balance_record['revenue_per_room'], balance_record['cost_per_room'],
                balance_record['profit_margin_percent'], balance_record['calculated_by'],
                balance_record['calculation_notes'], datetime.now().isoformat()
            ))
            
            balance_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"💾 Saved balance record ID {balance_id} for agent {balance_record['agent_id']}")
            
            return {
                'success': True,
                'balance_id': balance_id,
                'agent_id': balance_record['agent_id'],
                'period_code': balance_record['period_code']
            }
            
        except Exception as e:
            logger.error(f"Error saving agent balance: {e}")
            return {'success': False, 'error': str(e)}
    
    def _log_calculation_step(self, agent_id: int, period_code: str, run_id: str,
                            step_name: str, step_order: int, status: str,
                            data: Dict[str, Any] = None, error_msg: str = None,
                            duration_ms: int = 0):
        """Log calculation step for debugging"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO billing_calculation_log (
                    agent_id, period_code, calculation_run_id, step_name, step_order,
                    step_status, step_duration_ms, input_data, output_data, error_message,
                    calculated_by, system_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                agent_id, period_code, run_id, step_name, step_order,
                status, duration_ms, 
                json.dumps(data) if data else None,
                json.dumps(data) if status == 'success' and data else None,
                error_msg, 'billing_engine_v2', 'v2.0'
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error logging calculation step: {e}")
    
    def calculate_period_balances(self, period_code: str, agent_ids: List[int] = None) -> Dict[str, Any]:
        """
        Calculate balances for all agents in a period (batch operation)
        
        Args:
            period_code: Period to calculate
            agent_ids: Specific agents to calculate (None for all)
            
        Returns:
            Dict with batch calculation results
        """
        try:
            logger.info(f"🏢 Starting batch balance calculation for period {period_code}")
            
            # Get all agents if not specified
            if agent_ids is None:
                agents = self.system_memory.get_ajenci()
                agent_ids = [agent.get('id') for agent in agents if agent.get('id')]
            
            results = {
                'period_code': period_code,
                'total_agents': len(agent_ids),
                'successful': 0,
                'failed': 0,
                'results': [],
                'errors': []
            }
            
            for agent_id in agent_ids:
                try:
                    result = self.calculate_agent_balance(agent_id, period_code)
                    if result.get('success'):
                        results['successful'] += 1
                        results['results'].append({
                            'agent_id': agent_id,
                            'success': True,
                            'monthly_balance': result.get('monthly_balance', 0.0),
                            'current_cumulative': result.get('current_cumulative', 0.0),
                            'invoice_required': result.get('invoice_required', False)
                        })
                    else:
                        results['failed'] += 1
                        results['errors'].append({
                            'agent_id': agent_id,
                            'error': result.get('error', 'Unknown error')
                        })
                        
                except Exception as e:
                    results['failed'] += 1
                    results['errors'].append({
                        'agent_id': agent_id,
                        'error': str(e)
                    })
            
            logger.info(f"✅ Batch calculation completed: {results['successful']} success, {results['failed']} failed")
            
            return {
                'success': True,
                **results
            }
            
        except Exception as e:
            logger.error(f"Error in batch balance calculation: {e}")
            return {
                'success': False,
                'error': str(e),
                'period_code': period_code
            }


# Singleton instance
_billing_engine = None

def get_billing_engine() -> BillingEngine:
    """Get singleton instance of BillingEngine"""
    global _billing_engine
    if _billing_engine is None:
        _billing_engine = BillingEngine()
    return _billing_engine