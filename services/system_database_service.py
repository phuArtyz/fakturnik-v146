#!/usr/bin/env python3
"""
SYSTEM DATABASE SERVICE - Unified SQLite Access
Wzorzec REF + CONTEXT7: Centralized database operations

REF PATTERN: Cached connections and prepared statements
CONTEXT7: Deep awareness of all table relationships
"""

import sqlite3
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple

logger = logging.getLogger(__name__)

class SystemDatabaseService:
    """
    REF PATTERN: Cached database operations and connections
    CONTEXT7: Complete awareness of data relationships
    """
    
    def __init__(self, db_path: str = 'data/fakturnik.db'):
        self.db_path = db_path
        
        # REF: Cached references to common operations
        self.refs = {
            'conn': None,
            'cached_agents': None,
            'cached_locations': None,
            'cached_categories': None,
            'last_cache_time': None
        }
        
        print("🗃️ SystemDatabaseService initialized")
        
    def get_connection(self) -> sqlite3.Connection:
        """Create new connection for each thread (SQLite thread safety fix)"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
        
    def get_ajenci(self, force_reload: bool = False) -> List[Dict]:
        """Get agents with business units - CONTEXT7 aware of relationships"""
        # REF: Use cache if recent
        if not force_reload and self.refs['cached_agents'] is not None:
            cache_age = datetime.now() - (self.refs['last_cache_time'] or datetime.min)
            if cache_age.seconds < 60:  # Cache for 1 minute
                return self.refs['cached_agents']
                
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            try:
                # Get agents with business units (CONTEXT7: aware of relationship)
                # Handle both schema formats: local uses first_name, production uses firstName
                try:
                    cursor.execute("""
                        SELECT 
                            a.id, a.first_name, a.last_name, a.email, a.city, 
                            a.active, a.billing_mode,
                            bu.id as bu_id, bu.name as bu_name, bu.nip,
                            bu.csv_id, bu.location_name, bu.room_count
                        FROM agents a
                        LEFT JOIN business_units bu ON a.id = bu.agent_id
                        WHERE a.active = 1
                        ORDER BY a.first_name, a.last_name, bu.name
                    """)
                except Exception as e:
                    # Fallback for production schema (brak deleted_at lub firstName)
                    if "no such column" in str(e):
                        # Sprawdź czy to problem z deleted_at czy firstName
                        if "deleted_at" in str(e):
                            # Brak deleted_at - zapytanie bez tej kolumny
                            cursor.execute("""
                                SELECT 
                                    a.id, a.first_name, a.last_name, a.email, a.city, 
                                    a.active, a.billing_mode,
                                    bu.id as bu_id, bu.name as bu_name, bu.nip,
                                    bu.csv_id, bu.location_name, bu.room_count
                                FROM agents a
                                LEFT JOIN business_units bu ON a.id = bu.agent_id
                                WHERE a.active = 1
                                ORDER BY a.first_name, a.last_name, bu.name
                            """)
                        else:
                            # Brak firstName - fallback do first_name (także bez deleted_at)
                            cursor.execute("""
                                SELECT 
                                    a.id, a.first_name, a.last_name, a.email, a.city, 
                                    a.active, a.billing_mode,
                                    bu.id as bu_id, bu.name as bu_name, bu.nip,
                                    bu.csv_id, bu.location_name, bu.room_count
                                FROM agents a
                                LEFT JOIN business_units bu ON a.id = bu.agent_id
                                WHERE a.active = 1
                                ORDER BY a.first_name, a.last_name, bu.name
                            """)
                    else:
                        raise
                
                agents_dict = {}
                for row in cursor.fetchall():
                    agent_id = row['id']
                    if agent_id not in agents_dict:
                        # Handle both schema formats
                        row_dict = dict(row)
                        agents_dict[agent_id] = {
                            'id': row['id'],
                            'firstName': row_dict.get('first_name') or row_dict.get('firstName'),
                            'lastName': row_dict.get('last_name') or row_dict.get('lastName'),
                            'region': row_dict.get('region') or row_dict.get('city') or '',
                            'active': bool(row['active']),
                            'notes': row_dict.get('notes') or '',
                            'email': row_dict.get('email') or '',
                            'billingMode': row_dict.get('billing_mode') or 'separate',
                            'businessUnits': []
                        }
                    
                    # Add business unit if exists
                    if row['bu_id']:
                        row_dict = dict(row)
                        bu_data = {
                            'id': row['bu_id'],
                            'name': row['bu_name'],
                        }
                        
                        # Handle both schema formats for business units
                        if 'location' in row_dict:
                            # Production schema
                            bu_data.update({
                                'location': row['location'],
                                'activeRooms': int(row['active_rooms'] or 0),
                                'smallRooms': int(row['small_rooms'] or 0),
                                'largeRooms': int(row['large_rooms'] or 0)
                            })
                        else:
                            # Local schema
                            bu_data.update({
                                'nip': row_dict.get('nip') or '',
                                'csvId': row_dict.get('csv_id'),
                                'lokal': row_dict.get('location_name'),
                                'roomCount': float(row_dict.get('room_count') or 0)
                            })
                        
                        agents_dict[agent_id]['businessUnits'].append(bu_data)
                        
                result = list(agents_dict.values())
                
                # REF: Cache the result
                self.refs['cached_agents'] = result
                self.refs['last_cache_time'] = datetime.now()
                
                return result
                
            finally:
                conn.close()
            
        except Exception as e:
            logger.error(f"Error getting agents: {e}")
            return []
            
    def get_lokale(self) -> List[Dict]:
        """Get locations - compatible with system_memory format"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT nazwa, miasto, (sale_male + sale_duze) as sale, sale_male, sale_duze, notatki
                FROM locations
                WHERE deleted_at IS NULL
                ORDER BY miasto, nazwa
            """)
            
            locations = []
            for row in cursor.fetchall():
                locations.append({
                    'nazwa': row['nazwa'],
                    'sale': row['sale'] or 0,
                    'sale_male_aktywne': row['sale_male'] or 0,
                    'sale_duze_aktywne': row['sale_duze'] or 0,
                    'notatki': row['notatki'] or ''
                })
                
            return locations
            
        except Exception as e:
            logger.error(f"Error getting locations: {e}")
            return []
            
    def get_kategorie(self) -> List[Dict]:
        """Get categories - compatible with system_memory format"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT name, billing_type, multiplier
                FROM categories
                ORDER BY name
            """)
            
            categories = []
            for row in cursor.fetchall():
                categories.append({
                    'name': row['name'],
                    'billingType': row['billing_type'],  # Match SystemMemory format
                    'multiplier': float(row['multiplier'])
                })
                
            return categories
            
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return []
    
    def update_agent(self, agent_id: int, agent_data: Dict) -> bool:
        """Update agent in database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE agents 
                SET first_name = ?, last_name = ?, email = ?, city = ?, 
                    active = ?, billing_mode = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                agent_data.get('firstName', ''),
                agent_data.get('lastName', ''),
                agent_data.get('email', ''),
                agent_data.get('city', ''),
                agent_data.get('active', True),
                agent_data.get('billingMode', 'separate'),
                agent_id
            ))
            
            if cursor.rowcount == 0:
                return False
                
            # Update business units if provided
            if 'businessUnits' in agent_data:
                business_units = agent_data['businessUnits']
                
                if len(business_units) > 0:
                    # Validate business units first
                    for bu in business_units:
                        if not bu.get('name') or not bu.get('csvId'):
                            raise ValueError(f"Missing required fields in business unit: {bu}")
                    
                    # Only DELETE if we have valid replacements
                    cursor.execute("DELETE FROM business_units WHERE agent_id = ?", (agent_id,))
                    
                    # Add new business units
                    for bu in business_units:
                        # CRITICAL FIX: Generate UUID if business unit doesn't have one
                        import uuid
                        bu_id = bu.get('id')
                        if not bu_id:
                            bu_id = str(uuid.uuid4())
                            
                        cursor.execute("""
                        INSERT INTO business_units 
                        (id, agent_id, name, nip, csv_id, location_name, room_count)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        bu_id,  # Fixed: Use generated UUID instead of empty string
                        agent_id,
                        bu.get('name', ''),
                        bu.get('nip', ''),
                        bu.get('csvId', ''),
                        bu.get('lokal', ''),
                        bu.get('roomCount', 0)
                    ))
            
            conn.commit()
            
            # Clear cache
            self.refs['cached_agents'] = None
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating agent: {e}")
            return False
    
    def update_business_unit(self, business_unit_id: str, unit_data: Dict) -> bool:
        """Update business unit in SQLite database with all fields"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE business_units SET 
                    name = ?, 
                    nip = ?, 
                    csv_id = ?, 
                    location_name = ?, 
                    room_count = ?,
                    ulica = ?,
                    kod_pocztowy = ?,
                    miasto = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                unit_data.get('name', ''),
                unit_data.get('nip', ''),
                unit_data.get('csv_id', ''),
                unit_data.get('location_name', ''),
                unit_data.get('room_count', 0),
                unit_data.get('ulica', ''),
                unit_data.get('kod_pocztowy', ''),
                unit_data.get('miasto', ''),
                business_unit_id
            ))
            
            conn.commit()
            return cursor.rowcount > 0  # True if row was updated
            
        except Exception as e:
            logger.error(f"Error updating business unit {business_unit_id}: {e}")
            return False
    
    def create_business_unit(self, agent_id: int, unit_data: Dict) -> Tuple[bool, str]:
        """Create new business unit directly in SQLite database"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # v1.46.12: Check if CSV ID already exists for this agent
            cursor.execute("""
                SELECT id FROM business_units 
                WHERE agent_id = ? AND csv_id = ?
            """, (agent_id, unit_data.get('csvId', '')))
            
            if cursor.fetchone():
                return False, 'Firma z tym CSV ID jest już przypisana do tego ajenta'
            
            # v1.46.12: CRITICAL FIX - Check if CSV ID exists globally for ACTIVE agents only
            # This prevents orphaned records from deleted agents causing conflicts
            # v1.46.14: Removed deleted_at check as column doesn't exist in this schema
            cursor.execute("""
                SELECT bu.id, bu.agent_id, a.first_name, a.last_name 
                FROM business_units bu
                JOIN agents a ON bu.agent_id = a.id 
                WHERE bu.csv_id = ? AND a.active = 1
            """, (unit_data.get('csvId', ''),))
            
            existing_unit = cursor.fetchone()
            if existing_unit:
                agent_name = f"{existing_unit['first_name']} {existing_unit['last_name']}"
                return False, f'CSV ID {unit_data.get("csvId")} jest już używane przez aktywnego ajenta: {agent_name}'
            
            # Insert new business unit
            cursor.execute("""
                INSERT INTO business_units 
                (id, agent_id, name, nip, csv_id, location_name, room_count, 
                 ulica, kod_pocztowy, miasto, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (
                unit_data.get('id'),  # UUID from the calling code
                agent_id,
                unit_data.get('name', ''),
                unit_data.get('nip', ''),
                unit_data.get('csvId', ''),
                unit_data.get('lokal', ''),
                unit_data.get('roomCount', 0),
                unit_data.get('ulica', ''),
                unit_data.get('kod_pocztowy', ''),
                unit_data.get('miasto', '')
            ))
            
            conn.commit()
            
            # Clear cache
            self.refs['cached_agents'] = None
            
            logger.info(f"✅ Created business unit {unit_data.get('name')} for agent {agent_id}")
            return True, f'Dodano firmę: {unit_data.get("name")}'
            
        except Exception as e:
            logger.error(f"Error creating business unit for agent {agent_id}: {e}")
            return False, f'Błąd podczas dodawania firmy: {str(e)}'
            
    def close(self):
        """Clean up connections"""
        if self.refs['conn']:
            self.refs['conn'].close()
            self.refs['conn'] = None

# Singleton pattern
_db_service = None

def get_database_service() -> SystemDatabaseService:
    """Get singleton database service"""
    global _db_service
    if _db_service is None:
        _db_service = SystemDatabaseService()
    return _db_service
