#\!/usr/bin/env python3
"""
System Memory - wersja bazodanowa
Zastępuje JSON queries SQL
"""
import sqlite3
from typing import Dict, List, Optional, Any
import logging
import json
from pathlib import Path

logger = logging.getLogger(__name__)

class SystemMemoryDB:
    """
    System Memory używający SQLite zamiast JSON
    """
    
    def __init__(self, db_path: str = 'data/fakturnik_v2.db'):
        self.db_path = db_path
        self._ensure_connection()
        logger.info(f"✅ SystemMemoryDB initialized with {db_path}")
    
    def _ensure_connection(self):
        """Test database connection"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM agents")
            count = cursor.fetchone()[0]
            conn.close()
            logger.info(f"📊 Database OK: {count} agents found")
        except Exception as e:
            logger.error(f"❌ Database connection error: {e}")
            raise
    
    def _get_connection(self):
        """Get database connection with Row factory"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_kategorie(self) -> List[dict]:
        """Pobierz kategorie z bazy"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, cost_type, multiplier, active 
            FROM categories 
            WHERE active = 1 
            ORDER BY name
        ''')
        
        kategorie = []
        for row in cursor.fetchall():
            kategorie.append({
                'id': row['id'],
                'name': row['name'],
                'costType': row['cost_type'],
                'multiplier': row['multiplier'],
                'active': bool(row['active'])
            })
        
        conn.close()
        return kategorie
    
    def get_ajenci(self) -> List[dict]:
        """Pobierz ajentów z bazy"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Pobierz ajentów
        cursor.execute('''
            SELECT id, first_name, last_name, email, city, active, billing_mode
            FROM agents 
            WHERE active = 1 
            ORDER BY last_name, first_name
        ''')
        
        ajenci = []
        for row in cursor.fetchall():
            agent_id = row['id']
            
            # Pobierz lokale dla agenta
            cursor.execute('''
                SELECT l.name 
                FROM locations l
                JOIN agent_locations al ON l.id = al.location_id
                WHERE al.agent_id = ?
            ''', (agent_id,))
            lokale = [r[0] for r in cursor.fetchall()]
            
            # Pobierz business units
            cursor.execute('''
                SELECT bu.name, l.name as location_name
                FROM business_units bu
                LEFT JOIN locations l ON bu.location_id = l.id
                WHERE bu.agent_id = ? AND bu.active = 1
            ''', (agent_id,))
            
            business_units = []
            for bu_row in cursor.fetchall():
                business_units.append({
                    'name': bu_row[0],
                    'location': bu_row[1] or ''
                })
            
            ajenci.append({
                'id': agent_id,
                'firstName': row['first_name'],
                'lastName': row['last_name'],
                'email': row['email'],
                'city': row['city'],
                'active': bool(row['active']),
                'lokale': lokale,
                'businessUnits': business_units,
                'billingMode': row['billing_mode']
            })
        
        conn.close()
        return ajenci
    
    def get_lokale(self) -> List[dict]:
        """Pobierz lokale z bazy"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name, rooms_count, active 
            FROM locations 
            WHERE active = 1 
            ORDER BY CASE WHEN name = 'CENTRALA' THEN 0 ELSE 1 END, name
        ''')
        
        lokale = []
        for row in cursor.fetchall():
            lokale.append({
                'id': row['id'],
                'name': row['name'],
                'nazwa': row['name'],  # Add for template compatibility
                'sale': row['rooms_count'],
                'active': bool(row['active'])
            })
        
        conn.close()
        return lokale
    
    def get_business_data(self) -> Dict:
        """Pobierz business data (kategorie + lokale)"""
        return {
            'kategorie': self.get_kategorie(),
            'lokale': self.get_lokale()
        }
    
    def get_memory(self) -> Dict:
        """Pobierz całą 'pamięć' systemu"""
        return {
            'business_data': self.get_business_data(),
            'ajenci': self.get_ajenci()
        }
    
    # Metody zapisu (dla kompatybilności, ale używają bazy)
    def save_memory(self):
        """Placeholder - dane są w bazie, nie trzeba zapisywać"""
        logger.info("💾 save_memory called - data already in database")
        return True
    
    def add_agent(self, agent_data: dict) -> bool:
        """Dodaj nowego agenta"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO agents (first_name, last_name, email, city, active, billing_mode)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                agent_data.get('firstName', ''),
                agent_data.get('lastName', ''),
                agent_data.get('email', ''),
                agent_data.get('city', ''),
                agent_data.get('active', True),
                agent_data.get('billingMode', 'separate')
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ Error adding agent: {e}")
            conn.rollback()
            conn.close()
            return False

# Singleton instance
system_memory_db = SystemMemoryDB()
