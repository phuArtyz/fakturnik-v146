#!/usr/bin/env python3
"""
Business Entities Service - Zarządzanie podmiotami (firmami) ajentów
Artyz Billing System v2.0
Created: 2025-08-15
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

@dataclass
class BusinessEntity:
    """Business Entity (firma ajenta) data class"""
    id: Optional[int] = None
    external_id: str = ""
    name: str = ""
    nip: str = ""
    agent_id: int = 0
    billing_preference: str = "separate"  # 'separate' or 'combined'
    active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)

@dataclass
class FirmLocationAssignment:
    """Firm-Location assignment data class"""
    id: Optional[int] = None
    business_entity_id: int = 0
    location_id: int = 0
    rooms_used: float = 1.0
    assignment_percentage: float = 0.0
    start_date: str = ""
    end_date: Optional[str] = None
    monthly_fixed_cost: float = 0.0
    cost_sharing_notes: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class BusinessEntitiesService:
    """Service for managing business entities and their location assignments"""
    
    def __init__(self, db_path: str = "data/fakturnik.db"):
        self.db_path = db_path
        logger.info("🏢 Business Entities Service initialized")
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection with foreign keys enabled"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn
    
    # ============================================================================
    # BUSINESS ENTITIES MANAGEMENT
    # ============================================================================
    
    def create_business_entity(self, entity: BusinessEntity) -> Tuple[bool, str, Optional[int]]:
        """
        Create new business entity
        
        Returns:
            (success, message, entity_id)
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Validate required fields
            if not entity.external_id or not entity.name or not entity.agent_id:
                return False, "External ID, nazwa i Agent ID są wymagane", None
            
            # Check if external_id already exists
            cursor.execute(
                "SELECT id FROM business_entities WHERE external_id = ?",
                (entity.external_id,)
            )
            if cursor.fetchone():
                return False, f"Podmiot z External ID '{entity.external_id}' już istnieje", None
            
            # Validate agent exists
            cursor.execute("SELECT id FROM agents WHERE id = ?", (entity.agent_id,))
            if not cursor.fetchone():
                return False, f"Ajent o ID {entity.agent_id} nie istnieje", None
            
            # Insert new entity
            cursor.execute("""
                INSERT INTO business_entities 
                (external_id, name, nip, agent_id, billing_preference, active, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                entity.external_id,
                entity.name,
                entity.nip or "",
                entity.agent_id,
                entity.billing_preference,
                1 if entity.active else 0,
                entity.notes or ""
            ))
            
            entity_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Created business entity: {entity.name} (ID: {entity_id}, External: {entity.external_id})")
            return True, f"Podmiot '{entity.name}' został utworzony", entity_id
            
        except Exception as e:
            logger.error(f"❌ Error creating business entity: {e}")
            return False, f"Błąd tworzenia podmiotu: {str(e)}", None
    
    def get_business_entity(self, entity_id: int) -> Optional[BusinessEntity]:
        """Get business entity by ID"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM business_entities WHERE id = ?", (entity_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return BusinessEntity(
                    id=row['id'],
                    external_id=row['external_id'],
                    name=row['name'],
                    nip=row['nip'] or "",
                    agent_id=row['agent_id'],
                    billing_preference=row['billing_preference'],
                    active=bool(row['active']),
                    created_at=row['created_at'],
                    updated_at=row['updated_at'],
                    notes=row['notes'] or ""
                )
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting business entity {entity_id}: {e}")
            return None
    
    def get_entities_by_agent(self, agent_id: int, active_only: bool = True) -> List[BusinessEntity]:
        """Get all business entities for an agent"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = "SELECT * FROM business_entities WHERE agent_id = ?"
            params = [agent_id]
            
            if active_only:
                query += " AND active = 1"
            
            query += " ORDER BY name"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            entities = []
            for row in rows:
                entities.append(BusinessEntity(
                    id=row['id'],
                    external_id=row['external_id'],
                    name=row['name'],
                    nip=row['nip'] or "",
                    agent_id=row['agent_id'],
                    billing_preference=row['billing_preference'],
                    active=bool(row['active']),
                    created_at=row['created_at'],
                    updated_at=row['updated_at'],
                    notes=row['notes'] or ""
                ))
            
            return entities
            
        except Exception as e:
            logger.error(f"❌ Error getting entities for agent {agent_id}: {e}")
            return []
    
    def update_business_entity(self, entity: BusinessEntity) -> Tuple[bool, str]:
        """Update business entity"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Validate entity exists
            cursor.execute("SELECT id FROM business_entities WHERE id = ?", (entity.id,))
            if not cursor.fetchone():
                return False, "Podmiot nie istnieje"
            
            # Update entity
            cursor.execute("""
                UPDATE business_entities 
                SET external_id = ?, name = ?, nip = ?, agent_id = ?, 
                    billing_preference = ?, active = ?, notes = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                entity.external_id,
                entity.name,
                entity.nip or "",
                entity.agent_id,
                entity.billing_preference,
                1 if entity.active else 0,
                entity.notes or "",
                entity.id
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Updated business entity: {entity.name} (ID: {entity.id})")
            return True, f"Podmiot '{entity.name}' został zaktualizowany"
            
        except Exception as e:
            logger.error(f"❌ Error updating business entity: {e}")
            return False, f"Błąd aktualizacji podmiotu: {str(e)}"
    
    def delete_business_entity(self, entity_id: int) -> Tuple[bool, str]:
        """Soft delete business entity (set active = 0)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Check if entity exists
            cursor.execute("SELECT name FROM business_entities WHERE id = ?", (entity_id,))
            row = cursor.fetchone()
            if not row:
                return False, "Podmiot nie istnieje"
            
            entity_name = row['name']
            
            # Check for existing allocations
            cursor.execute(
                "SELECT COUNT(*) as count FROM cost_allocations_enhanced WHERE business_entity_id = ?",
                (entity_id,)
            )
            allocations_count = cursor.fetchone()['count']
            
            if allocations_count > 0:
                # Soft delete only (has historical data)
                cursor.execute(
                    "UPDATE business_entities SET active = 0, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (entity_id,)
                )
                message = f"Podmiot '{entity_name}' został dezaktywowany (ma dane historyczne)"
            else:
                # Hard delete (no historical data)
                cursor.execute("DELETE FROM business_entities WHERE id = ?", (entity_id,))
                message = f"Podmiot '{entity_name}' został usunięty"
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Deleted business entity: {entity_name} (ID: {entity_id})")
            return True, message
            
        except Exception as e:
            logger.error(f"❌ Error deleting business entity {entity_id}: {e}")
            return False, f"Błąd usuwania podmiotu: {str(e)}"
    
    # ============================================================================
    # LOCATION ASSIGNMENTS MANAGEMENT  
    # ============================================================================
    
    def assign_entity_to_location(self, assignment: FirmLocationAssignment) -> Tuple[bool, str, Optional[int]]:
        """
        Assign business entity to location with room usage
        
        Returns:
            (success, message, assignment_id)
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Validate business entity exists
            cursor.execute("SELECT name FROM business_entities WHERE id = ? AND active = 1", 
                         (assignment.business_entity_id,))
            entity_row = cursor.fetchone()
            if not entity_row:
                return False, "Podmiot nie istnieje lub jest nieaktywny", None
            
            # Validate location exists and get total rooms
            cursor.execute("SELECT name, total_rooms FROM locations_enhanced WHERE id = ? AND active = 1",
                         (assignment.location_id,))
            location_row = cursor.fetchone()
            if not location_row:
                return False, "Lokal nie istnieje lub jest nieaktywny", None
            
            total_rooms = location_row['total_rooms']
            location_name = location_row['name']
            entity_name = entity_row['name']
            
            # Validate room assignment using new validation method
            is_valid, validation_message = self.validate_room_assignment(assignment.location_id, assignment.rooms_used)
            if not is_valid:
                return False, validation_message, None
            
            # Calculate assignment percentage
            assignment_percentage = (assignment.rooms_used / total_rooms) * 100.0
            
            # Check for overlapping assignments
            cursor.execute("""
                SELECT COUNT(*) as count FROM firm_location_assignments 
                WHERE business_entity_id = ? AND location_id = ? AND end_date IS NULL
            """, (assignment.business_entity_id, assignment.location_id))
            
            if cursor.fetchone()['count'] > 0:
                return False, f"Podmiot '{entity_name}' jest już przypisany do lokalu '{location_name}'", None
            
            # Insert assignment
            cursor.execute("""
                INSERT INTO firm_location_assignments 
                (business_entity_id, location_id, rooms_used, assignment_percentage, 
                 start_date, monthly_fixed_cost, cost_sharing_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                assignment.business_entity_id,
                assignment.location_id,
                assignment.rooms_used,
                assignment_percentage,
                assignment.start_date,
                assignment.monthly_fixed_cost,
                assignment.cost_sharing_notes or ""
            ))
            
            assignment_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Assigned entity '{entity_name}' to location '{location_name}': {assignment.rooms_used}/{total_rooms} rooms ({assignment_percentage:.1f}%)")
            return True, f"Przypisano '{entity_name}' do '{location_name}' ({assignment.rooms_used}/{total_rooms} sal)", assignment_id
            
        except Exception as e:
            logger.error(f"❌ Error assigning entity to location: {e}")
            return False, f"Błąd przypisywania do lokalu: {str(e)}", None
    
    def get_entity_locations(self, entity_id: int, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get all location assignments for business entity"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT fla.*, le.name as location_name, le.city, le.total_rooms
                FROM firm_location_assignments fla
                JOIN locations_enhanced le ON fla.location_id = le.id
                WHERE fla.business_entity_id = ?
            """
            params = [entity_id]
            
            if active_only:
                query += " AND fla.end_date IS NULL AND le.active = 1"
            
            query += " ORDER BY fla.start_date DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            assignments = []
            for row in rows:
                assignments.append({
                    'id': row['id'],
                    'business_entity_id': row['business_entity_id'],
                    'location_id': row['location_id'],
                    'location_name': row['location_name'],
                    'city': row['city'],
                    'total_rooms': row['total_rooms'],
                    'rooms_used': row['rooms_used'],
                    'assignment_percentage': row['assignment_percentage'],
                    'start_date': row['start_date'],
                    'end_date': row['end_date'],
                    'monthly_fixed_cost': row['monthly_fixed_cost'],
                    'cost_sharing_notes': row['cost_sharing_notes'] or "",
                    'created_at': row['created_at'],
                    'updated_at': row['updated_at']
                })
            
            return assignments
            
        except Exception as e:
            logger.error(f"❌ Error getting entity locations {entity_id}: {e}")
            return []
    
    def get_location_entities(self, location_id: int, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get all business entities assigned to location"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT fla.*, be.name as entity_name, be.external_id, be.nip,
                       a.first_name, a.last_name, a.city as agent_city
                FROM firm_location_assignments fla
                JOIN business_entities be ON fla.business_entity_id = be.id
                JOIN agents a ON be.agent_id = a.id
                WHERE fla.location_id = ?
            """
            params = [location_id]
            
            if active_only:
                query += " AND fla.end_date IS NULL AND be.active = 1"
            
            query += " ORDER BY a.last_name, a.first_name, be.name"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            entities = []
            for row in rows:
                entities.append({
                    'assignment_id': row['id'],
                    'business_entity_id': row['business_entity_id'],
                    'entity_name': row['entity_name'],
                    'external_id': row['external_id'],
                    'nip': row['nip'] or "",
                    'agent_name': f"{row['first_name']} {row['last_name']}",
                    'agent_city': row['agent_city'] or "",
                    'rooms_used': row['rooms_used'],
                    'assignment_percentage': row['assignment_percentage'],
                    'start_date': row['start_date'],
                    'monthly_fixed_cost': row['monthly_fixed_cost'],
                    'cost_sharing_notes': row['cost_sharing_notes'] or ""
                })
            
            return entities
            
        except Exception as e:
            logger.error(f"❌ Error getting location entities {location_id}: {e}")
            return []
    
    # ============================================================================
    # LOCATION AVAILABILITY METHODS
    # ============================================================================
    
    def get_location_availability(self, location_id: int) -> Dict[str, Any]:
        """
        Get room availability for location
        
        Returns:
            {
                'location_id': int,
                'location_name': str,
                'total_rooms': float,
                'rooms_used': float, 
                'rooms_available': float,
                'usage_percentage': float,
                'current_assignments': [list of assignments],
                'can_assign_rooms': bool
            }
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get location details with room usage
            cursor.execute("""
                SELECT 
                    le.id, le.name, le.city, le.total_rooms,
                    COALESCE(SUM(fla.rooms_used), 0) as rooms_used,
                    (le.total_rooms - COALESCE(SUM(fla.rooms_used), 0)) as rooms_available
                FROM locations_enhanced le
                LEFT JOIN firm_location_assignments fla ON le.id = fla.location_id 
                    AND fla.end_date IS NULL
                WHERE le.id = ? AND le.active = 1
                GROUP BY le.id
            """, (location_id,))
            
            location_row = cursor.fetchone()
            if not location_row:
                return {'error': 'Lokal nie istnieje lub jest nieaktywny'}
            
            total_rooms = float(location_row['total_rooms'])
            rooms_used = float(location_row['rooms_used'])
            rooms_available = float(location_row['rooms_available'])
            
            # Get current assignments
            cursor.execute("""
                SELECT fla.rooms_used, be.name as entity_name, be.external_id,
                       (a.first_name || ' ' || a.last_name) as agent_name
                FROM firm_location_assignments fla
                JOIN business_entities be ON fla.business_entity_id = be.id
                JOIN agents a ON be.agent_id = a.id
                WHERE fla.location_id = ? AND fla.end_date IS NULL
                ORDER BY be.name
            """, (location_id,))
            
            assignments = cursor.fetchall()
            conn.close()
            
            return {
                'location_id': location_id,
                'location_name': location_row['name'],
                'city': location_row['city'] or "",
                'total_rooms': total_rooms,
                'rooms_used': rooms_used,
                'rooms_available': rooms_available,
                'usage_percentage': (rooms_used / total_rooms * 100) if total_rooms > 0 else 0,
                'current_assignments': [
                    {
                        'entity_name': row['entity_name'],
                        'external_id': row['external_id'],
                        'agent_name': row['agent_name'],
                        'rooms_used': float(row['rooms_used'])
                    }
                    for row in assignments
                ],
                'can_assign_rooms': rooms_available > 0,
                'availability_text': f"{rooms_available:.1f} sal dostępnych z {total_rooms:.1f}"
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting location availability {location_id}: {e}")
            return {'error': f'Błąd pobierania dostępności: {str(e)}'}
    
    def get_all_locations_availability(self) -> List[Dict[str, Any]]:
        """Get availability summary for all active locations"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    le.id, le.name, le.city, le.total_rooms,
                    COALESCE(SUM(fla.rooms_used), 0) as rooms_used,
                    (le.total_rooms - COALESCE(SUM(fla.rooms_used), 0)) as rooms_available,
                    COUNT(fla.id) as assignments_count
                FROM locations_enhanced le
                LEFT JOIN firm_location_assignments fla ON le.id = fla.location_id 
                    AND fla.end_date IS NULL
                WHERE le.active = 1
                GROUP BY le.id
                ORDER BY le.name
            """)
            
            locations = cursor.fetchall()
            conn.close()
            
            availability_list = []
            for location in locations:
                total_rooms = float(location['total_rooms'])
                rooms_used = float(location['rooms_used'])
                rooms_available = float(location['rooms_available'])
                
                availability_list.append({
                    'location_id': location['id'],
                    'location_name': location['name'],
                    'city': location['city'] or "",
                    'total_rooms': total_rooms,
                    'rooms_used': rooms_used,
                    'rooms_available': rooms_available,
                    'usage_percentage': (rooms_used / total_rooms * 100) if total_rooms > 0 else 0,
                    'assignments_count': location['assignments_count'] or 0,
                    'can_assign_rooms': rooms_available > 0,
                    'status_text': f"{rooms_used:.1f}/{total_rooms:.1f} sal używanych",
                    'availability_text': f"{rooms_available:.1f} dostępnych"
                })
            
            return availability_list
            
        except Exception as e:
            logger.error(f"❌ Error getting locations availability: {e}")
            return []
    
    def validate_room_assignment(self, location_id: int, rooms_requested: float, exclude_assignment_id: Optional[int] = None) -> Tuple[bool, str]:
        """
        Validate if requested room count can be assigned to location
        
        Args:
            location_id: Target location ID
            rooms_requested: Number of rooms requested (can be fractional)
            exclude_assignment_id: Assignment to exclude from calculation (for updates)
            
        Returns:
            (is_valid, message)
        """
        try:
            if rooms_requested <= 0:
                return False, "Liczba sal musi być większa od 0"
            
            availability = self.get_location_availability(location_id)
            
            if 'error' in availability:
                return False, availability['error']
            
            # If updating existing assignment, add back the rooms from that assignment
            available_rooms = availability['rooms_available']
            if exclude_assignment_id:
                conn = self.get_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT rooms_used FROM firm_location_assignments WHERE id = ?", (exclude_assignment_id,))
                row = cursor.fetchone()
                if row:
                    available_rooms += float(row['rooms_used'])
                conn.close()
            
            if rooms_requested > available_rooms:
                return False, f"Za dużo sal. Dostępne: {available_rooms:.1f}, żądane: {rooms_requested:.1f}"
            
            # Additional validation: can't use more than total rooms
            if rooms_requested > availability['total_rooms']:
                return False, f"Żądana liczba sal ({rooms_requested:.1f}) przekracza łączną liczbę sal w lokalu ({availability['total_rooms']:.1f})"
            
            return True, f"OK - można przypisać {rooms_requested:.1f} sal"
            
        except Exception as e:
            logger.error(f"❌ Error validating room assignment: {e}")
            return False, f"Błąd walidacji: {str(e)}"
    
    # ============================================================================
    # UTILITY METHODS
    # ============================================================================
    
    def get_all_entities_summary(self) -> List[Dict[str, Any]]:
        """Get summary of all business entities with agent and location info"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT 
                    be.*,
                    (a.first_name || ' ' || a.last_name) as agent_name,
                    a.city as agent_city,
                    COUNT(fla.id) as locations_count,
                    GROUP_CONCAT(le.name, ', ') as location_names
                FROM business_entities be
                JOIN agents a ON be.agent_id = a.id
                LEFT JOIN firm_location_assignments fla ON be.id = fla.business_entity_id AND fla.end_date IS NULL
                LEFT JOIN locations_enhanced le ON fla.location_id = le.id AND le.active = 1
                WHERE be.active = 1
                GROUP BY be.id
                ORDER BY a.last_name, a.first_name, be.name
            """)
            
            rows = cursor.fetchall()
            conn.close()
            
            entities = []
            for row in rows:
                entities.append({
                    'id': row['id'],
                    'external_id': row['external_id'],
                    'name': row['name'],
                    'nip': row['nip'] or "",
                    'agent_id': row['agent_id'],
                    'agent_name': row['agent_name'],
                    'agent_city': row['agent_city'] or "",
                    'billing_preference': row['billing_preference'],
                    'locations_count': row['locations_count'] or 0,
                    'location_names': row['location_names'] or "",
                    'created_at': row['created_at'],
                    'notes': row['notes'] or ""
                })
            
            return entities
            
        except Exception as e:
            logger.error(f"❌ Error getting entities summary: {e}")
            return []
    
    def validate_external_ids(self, external_ids: List[str]) -> Dict[str, Any]:
        """
        Validate list of external IDs against database
        
        Returns:
            {
                'valid': [list of valid external_ids],
                'invalid': [list of unknown external_ids],
                'mapped': {external_id: business_entity_info}
            }
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get all existing entities
            placeholders = ','.join(['?'] * len(external_ids))
            cursor.execute(f"""
                SELECT be.external_id, be.id, be.name, be.agent_id,
                       (a.first_name || ' ' || a.last_name) as agent_name
                FROM business_entities be
                JOIN agents a ON be.agent_id = a.id
                WHERE be.external_id IN ({placeholders}) AND be.active = 1
            """, external_ids)
            
            rows = cursor.fetchall()
            conn.close()
            
            mapped = {}
            valid = []
            
            for row in rows:
                external_id = row['external_id']
                valid.append(external_id)
                mapped[external_id] = {
                    'business_entity_id': row['id'],
                    'name': row['name'],
                    'agent_id': row['agent_id'],
                    'agent_name': row['agent_name']
                }
            
            invalid = [ext_id for ext_id in external_ids if ext_id not in valid]
            
            return {
                'valid': valid,
                'invalid': invalid,
                'mapped': mapped,
                'validation_summary': f"{len(valid)}/{len(external_ids)} ID są prawidłowe"
            }
            
        except Exception as e:
            logger.error(f"❌ Error validating external IDs: {e}")
            return {'valid': [], 'invalid': external_ids, 'mapped': {}}

# ============================================================================
# SERVICE INSTANCE
# ============================================================================

_business_entities_service = None

def get_business_entities_service() -> BusinessEntitiesService:
    """Get singleton instance of Business Entities Service"""
    global _business_entities_service
    if _business_entities_service is None:
        _business_entities_service = BusinessEntitiesService()
    return _business_entities_service