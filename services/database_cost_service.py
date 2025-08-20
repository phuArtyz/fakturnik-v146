#!/usr/bin/env python3
# 💰 Database Cost Service - Room-based proportional cost allocation
# Replaces Google Sheets-based cost calculation with direct database queries
# Uses Serena patterns for clean architecture and error handling

import sqlite3
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from services.system_memory import get_system_memory

logger = logging.getLogger(__name__)

class DatabaseCostService:
    """
    Database-driven cost service with room-based proportional allocation
    
    Formula: Final Cost = Base Cost (netto) × Category Multiplier × (Agent Rooms / Total Rooms in Location)
    Example: 1000 zł × 1.15 (czynsz multiplier) × (2 rooms / 4 total rooms) = 575 zł
    """
    
    def __init__(self, db_path: str = './data/fakturnik.db'):
        self.db_path = db_path
        self.memory = get_system_memory()
        
        # Ref pattern - cache database connection
        self._db_connection = None
        
        # Serena pattern - cache category data
        self._agent_categories_cache = None
        self._categories_last_updated = None
        
    def _get_connection(self) -> sqlite3.Connection:
        """Serena pattern - cached database connection with proper error handling"""
        if not self._db_connection:
            try:
                self._db_connection = sqlite3.connect(self.db_path)
                self._db_connection.row_factory = sqlite3.Row  # Enable column access by name
                logger.info(f"✅ Connected to database: {self.db_path}")
            except Exception as e:
                logger.error(f"❌ Database connection failed: {e}")
                raise
        return self._db_connection
    
    def _get_agent_categories(self) -> Dict[str, Dict]:
        """
        Serena pattern - cached agent billing categories with multipliers
        
        Returns:
            Dict[category_name, {multiplier, billingType}]
        """
        current_time = datetime.now()
        
        # Cache for 5 minutes
        if (self._agent_categories_cache and self._categories_last_updated and 
            (current_time - self._categories_last_updated).seconds < 300):
            return self._agent_categories_cache
        
        categories = self.memory.get_kategorie()
        agent_categories = {}
        
        for cat in categories:
            if isinstance(cat, dict) and cat.get('billingType') == 'Ajent':
                agent_categories[cat['name']] = {
                    'multiplier': cat.get('multiplier', 1.0),
                    'billingType': cat['billingType']
                }
        
        self._agent_categories_cache = agent_categories
        self._categories_last_updated = current_time
        
        logger.info(f"🏷️ Cached {len(agent_categories)} agent categories: {list(agent_categories.keys())}")
        return agent_categories
    
    def get_agent_costs_for_period(self, agent_id: int, period: str) -> Dict[str, Any]:
        """
        Main cost calculation method with room-based proportional allocation
        
        Args:
            agent_id: Agent ID
            period: Period in format "15.06.25-14.07.25"
            
        Returns:
            Dict with calculated costs per business unit
        """
        try:
            # Get agent and business units
            agent = self.memory.get_ajent(agent_id)
            if not agent:
                return {"error": f"Agent {agent_id} not found"}
            
            agent_name = f"{agent['firstName']} {agent['lastName']}"
            business_units = agent.get('businessUnits', [])
            
            if not business_units:
                logger.warning(f"⚠️ Agent {agent_name} has no business units")
                return self._create_empty_cost_result(agent_id, agent_name, period)
            
            logger.info(f"🧮 Calculating costs for {agent_name} (ID: {agent_id}) for period {period}")
            
            # Parse period to date range
            start_date, end_date = self._parse_period(period)
            if not start_date or not end_date:
                return {"error": f"Invalid period format: {period}"}
            
            # Get agent billing categories
            agent_categories = self._get_agent_categories()
            if not agent_categories:
                logger.warning(f"⚠️ No agent billing categories found")
                return self._create_empty_cost_result(agent_id, agent_name, period)
            
            # Calculate costs for each business unit
            business_unit_costs = []
            total_agent_costs = 0.0
            
            for business_unit in business_units:
                bu_costs = self._calculate_business_unit_costs(
                    business_unit=business_unit,
                    agent_categories=agent_categories,
                    start_date=start_date,
                    end_date=end_date,
                    period=period
                )
                business_unit_costs.append(bu_costs)
                total_agent_costs += bu_costs.get('total_costs', 0.0)
            
            result = {
                "agent_id": agent_id,
                "agent_name": agent_name,
                "period": period,
                "business_units": business_unit_costs,
                "total_costs": round(total_agent_costs, 2),
                "calculation_date": datetime.now().isoformat(),
                "database_source": True
            }
            
            logger.info(f"✅ Calculated costs for {agent_name}: {total_agent_costs:.2f} zł")
            return result
            
        except Exception as e:
            error_msg = f"Error calculating costs for agent {agent_id}: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return {"error": error_msg}
    
    def _calculate_business_unit_costs(self, business_unit: Dict, agent_categories: Dict,
                                     start_date: str, end_date: str, period: str) -> Dict[str, Any]:
        """
        Calculate costs for single business unit using room-based proportional allocation
        
        Args:
            business_unit: Business unit data with roomCount and lokal
            agent_categories: Categories with multipliers (billingType='Ajent')
            start_date/end_date: Date range for filtering invoices
            period: Original period string
            
        Returns:
            Dict with business unit cost breakdown
        """
        try:
            bu_name = business_unit.get('name', 'Unknown')
            bu_lokal = business_unit.get('lokal', '')
            bu_room_count = float(business_unit.get('roomCount', 1.0))
            bu_id = business_unit.get('id')
            
            logger.info(f"📊 Calculating costs for {bu_name} (location: {bu_lokal}, rooms: {bu_room_count})")
            
            # Get location invoices for agent categories
            location_invoices = self._get_location_invoices_for_categories(
                lokal=bu_lokal,
                categories=list(agent_categories.keys()),
                start_date=start_date,
                end_date=end_date
            )
            
            if not location_invoices:
                logger.info(f"📋 No invoices found for {bu_name} in period {period}")
                return self._create_empty_business_unit_result(business_unit, period)
            
            # Calculate total rooms in this location
            total_rooms_in_location = self._get_total_rooms_for_location(bu_lokal)
            
            if total_rooms_in_location <= 0:
                logger.warning(f"⚠️ No room count data for location {bu_lokal} - using business unit rooms as total")
                total_rooms_in_location = bu_room_count
            
            # Calculate proportional costs per category
            category_costs = {}
            total_costs = 0.0
            
            for invoice in location_invoices:
                category = invoice['kategoria']
                net_amount = float(invoice['kwota_netto'] or 0)
                
                if category not in agent_categories:
                    continue
                
                # Apply room-based proportional allocation formula
                multiplier = agent_categories[category]['multiplier']
                room_proportion = bu_room_count / total_rooms_in_location
                proportional_cost = net_amount * multiplier * room_proportion
                
                # Accumulate per category
                if category not in category_costs:
                    category_costs[category] = {
                        'base_amount': 0.0,
                        'multiplier': multiplier,
                        'room_proportion': room_proportion,
                        'proportional_cost': 0.0,
                        'invoice_count': 0
                    }
                
                category_costs[category]['base_amount'] += net_amount
                category_costs[category]['proportional_cost'] += proportional_cost
                category_costs[category]['invoice_count'] += 1
                total_costs += proportional_cost
                
                logger.debug(f"💰 {category}: {net_amount:.2f} × {multiplier} × {room_proportion:.3f} = {proportional_cost:.2f} zł")
            
            result = {
                "business_unit_id": bu_id,
                "name": bu_name,
                "lokal": bu_lokal,
                "room_count": bu_room_count,
                "total_rooms_in_location": total_rooms_in_location,
                "room_proportion": round(bu_room_count / total_rooms_in_location, 3),
                "category_costs": category_costs,
                "total_costs": round(total_costs, 2),
                "relevant_invoices": len(location_invoices),
                "period": period
            }
            
            logger.info(f"💰 {bu_name}: {total_costs:.2f} zł from {len(location_invoices)} invoices "
                       f"(rooms: {bu_room_count}/{total_rooms_in_location})")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error calculating costs for business unit {business_unit.get('name')}: {e}")
            return {
                "business_unit_id": business_unit.get('id'),
                "name": business_unit.get('name', 'Unknown'),
                "error": str(e),
                "total_costs": 0.0
            }
    
    def _get_location_invoices_for_categories(self, lokal: str, categories: List[str], 
                                            start_date: str, end_date: str) -> List[sqlite3.Row]:
        """
        Get invoices for specific location and categories within date range
        
        Args:
            lokal: Location name to match
            categories: List of category names (agent billing types)
            start_date/end_date: Date range in YYYY-MM-DD format
            
        Returns:
            List of invoice rows from database
        """
        try:
            conn = self._get_connection()
            
            # First get all invoices in period and categories - no location filtering in SQL
            # We'll do location matching in Python for better flexibility
            placeholders = ','.join(['?' for _ in categories])
            query = f"""
                SELECT id, kategoria, lokal, kwota_netto, kontrahent, data_wystawienia
                FROM faktury
                WHERE deleted_at IS NULL
                AND data_wystawienia >= ?
                AND data_wystawienia <= ?
                AND kategoria IN ({placeholders})
                ORDER BY data_wystawienia, kategoria
            """
            
            params = [start_date, end_date] + categories
            
            cursor = conn.execute(query, params)
            all_invoices = cursor.fetchall()
            
            logger.info(f"🔍 Retrieved {len(all_invoices)} total invoices for categories {categories} in period")
            
            # Filter by location using our enhanced location matching
            matching_invoices = []
            for invoice in all_invoices:
                invoice_location = invoice['lokal'] or ''
                
                if self._locations_match(lokal, invoice_location):
                    matching_invoices.append(invoice)
                    logger.debug(f"  ✅ MATCHED: {invoice['kategoria']} - {invoice['kontrahent']} - {invoice['kwota_netto']} zł")
                    logger.debug(f"      Agent location: '{lokal}'")
                    logger.debug(f"      Invoice location: '{invoice_location}'")
                else:
                    logger.debug(f"  ❌ NO MATCH: {invoice['kategoria']} - {invoice['lokal']}")
            
            logger.info(f"🎯 Found {len(matching_invoices)} location-matched invoices for '{lokal}'")
            
            return matching_invoices
            
        except Exception as e:
            logger.error(f"❌ Error getting location invoices for {lokal}: {e}")
            return []
    
    def _get_total_rooms_for_location(self, lokal: str) -> float:
        """
        Calculate total rooms in location by summing all business units in that location
        
        Args:
            lokal: Location name
            
        Returns:
            Total room count for the location
        """
        try:
            total_rooms = 0.0
            all_agents = self.memory.get_ajenci()
            
            normalized_target = self._normalize_location(lokal)
            
            for agent in all_agents:
                for bu in agent.get('businessUnits', []):
                    bu_lokal = bu.get('lokal', '')
                    normalized_bu = self._normalize_location(bu_lokal)
                    
                    # Location matching with normalization
                    if self._locations_match(normalized_target, normalized_bu):
                        room_count = float(bu.get('roomCount', 0))
                        total_rooms += room_count
                        logger.debug(f"🏢 Found {room_count} rooms for {agent['firstName']} {agent['lastName']} in {bu_lokal}")
            
            logger.info(f"🏢 Location '{lokal}': total {total_rooms} rooms")
            return total_rooms
            
        except Exception as e:
            logger.error(f"❌ Error calculating total rooms for location {lokal}: {e}")
            return 0.0
    
    def _normalize_location(self, location: str) -> str:
        """Normalize location string for better matching"""
        if not location:
            return ""
        
        # Remove common prefixes/suffixes, standardize separators
        normalized = location.lower().strip()
        normalized = normalized.replace(',', ' ').replace(';', ' ')
        normalized = ' '.join(normalized.split())  # Remove multiple spaces
        
        return normalized
    
    def _extract_location_keywords(self, location: str) -> set:
        """Extract key location identifiers for flexible matching"""
        if not location:
            return set()
        
        normalized = self._normalize_location(location)
        
        # Remove common words that aren't location identifiers
        stop_words = {'ul', 'ulica', 'al', 'aleja', 'os', 'osiedle', 'pl', 'plac'}
        
        # Extract words and numbers
        import re
        words = re.findall(r'\b\w+\b', normalized)
        
        # Filter out stop words and keep meaningful identifiers
        keywords = set()
        for word in words:
            if len(word) >= 2 and word not in stop_words:
                keywords.add(word)
        
        return keywords
    
    def _locations_match(self, loc1: str, loc2: str, threshold: float = 0.5) -> bool:
        """
        Enhanced location matching with keyword-based similarity
        
        Args:
            loc1, loc2: Location strings to compare
            threshold: Similarity threshold (0.0 to 1.0)
            
        Returns:
            True if locations match above threshold
        """
        if not loc1 or not loc2:
            return False
        
        # Normalize both locations
        norm1 = self._normalize_location(loc1)
        norm2 = self._normalize_location(loc2)
        
        # Exact match after normalization
        if norm1 == norm2:
            logger.debug(f"🎯 Exact match: '{loc1}' vs '{loc2}'")
            return True
        
        # Substring matching (either direction)
        if norm1 in norm2 or norm2 in norm1:
            logger.debug(f"🎯 Substring match: '{loc1}' vs '{loc2}'")
            return True
        
        # Keyword-based similarity for complex cases
        keywords1 = self._extract_location_keywords(loc1)
        keywords2 = self._extract_location_keywords(loc2)
        
        if not keywords1 or not keywords2:
            return False
        
        # Calculate Jaccard similarity (intersection over union)
        intersection = len(keywords1 & keywords2)
        union = len(keywords1 | keywords2)
        
        similarity = intersection / union if union > 0 else 0
        
        # Special case: if we have 2+ matching keywords, it's likely the same location
        # Example: "Huzarska 6a" and "Bydgoszcz Huzarska" have 1 common keyword but should match
        if intersection >= 2 or (intersection >= 1 and min(len(keywords1), len(keywords2)) <= 2):
            logger.debug(f"🎯 Keyword match: '{loc1}' vs '{loc2}' = {similarity:.3f} (keywords: {keywords1 & keywords2})")
            return True
        
        match_result = similarity >= threshold
        logger.debug(f"🎯 Location similarity: '{loc1}' vs '{loc2}' = {similarity:.3f} ({'MATCH' if match_result else 'NO MATCH'})")
        logger.debug(f"    Keywords1: {keywords1}")
        logger.debug(f"    Keywords2: {keywords2}")
        logger.debug(f"    Intersection: {keywords1 & keywords2}")
        
        return match_result
    
    def _parse_period(self, period: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Parse period like "15.06.25-14.07.25" to date range
        
        Returns:
            (start_date, end_date) in YYYY-MM-DD format or (None, None)
        """
        try:
            start_str, end_str = period.split('-')
            
            # Parse DD.MM.YY format
            start_parts = start_str.strip().split('.')
            end_parts = end_str.strip().split('.')
            
            if len(start_parts) != 3 or len(end_parts) != 3:
                raise ValueError("Invalid date format")
            
            # Convert to YYYY-MM-DD
            start_date = f"20{start_parts[2]}-{start_parts[1].zfill(2)}-{start_parts[0].zfill(2)}"
            end_date = f"20{end_parts[2]}-{end_parts[1].zfill(2)}-{end_parts[0].zfill(2)}"
            
            # Validate dates
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
            
            return start_date, end_date
            
        except Exception as e:
            logger.error(f"❌ Error parsing period {period}: {e}")
            return None, None
    
    def _create_empty_cost_result(self, agent_id: int, agent_name: str, period: str) -> Dict[str, Any]:
        """Create empty cost result structure"""
        return {
            "agent_id": agent_id,
            "agent_name": agent_name,
            "period": period,
            "business_units": [],
            "total_costs": 0.0,
            "calculation_date": datetime.now().isoformat(),
            "database_source": True,
            "empty_result": True
        }
    
    def _create_empty_business_unit_result(self, business_unit: Dict, period: str) -> Dict[str, Any]:
        """Create empty business unit cost result"""
        return {
            "business_unit_id": business_unit.get('id'),
            "name": business_unit.get('name', 'Unknown'),
            "lokal": business_unit.get('lokal', ''),
            "room_count": business_unit.get('roomCount', 0.0),
            "category_costs": {},
            "total_costs": 0.0,
            "relevant_invoices": 0,
            "period": period,
            "empty_result": True
        }
    
    def close(self):
        """Clean up database connection"""
        if self._db_connection:
            self._db_connection.close()
            self._db_connection = None
            logger.info("🔌 Database connection closed")

# Global instance using Serena singleton pattern
database_cost_service = DatabaseCostService()