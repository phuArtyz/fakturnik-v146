#!/usr/bin/env python3
"""
Location Migration Service - v1.46
Migrates text-based location names to location_id foreign keys
"""

import sqlite3
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LocationMigrationService:
    def __init__(self, db_path: str = "data/fakturnik.db"):
        self.db_path = db_path
        self.location_mapping: Dict[str, int] = {}
        
    def connect_db(self) -> sqlite3.Connection:
        """Connect to database"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
        
    def load_location_mapping(self) -> Dict[str, int]:
        """Load location name -> ID mapping from locations table"""
        logger.info("🔍 Loading location mapping from locations table...")
        
        with self.connect_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, nazwa, miasto
                FROM locations 
                WHERE deleted_at IS NULL
                ORDER BY id
            """)
            
            mapping = {}
            for row in cursor.fetchall():
                location_id = row['id']
                nazwa = row['nazwa']
                miasto = row['miasto']
                
                # Direct mapping
                mapping[nazwa] = location_id
                
                # Add miasto as key for CENTRALA special case
                if nazwa == "CENTRALA":
                    mapping["CENTRALA"] = location_id
                    
                logger.info(f"  ✅ {location_id}: {nazwa}")
                
        logger.info(f"✅ Loaded {len(mapping)} location mappings")
        self.location_mapping = mapping
        return mapping
        
    def create_missing_locations(self, missing_names: List[str]) -> Dict[str, int]:
        """Create missing locations in locations table"""
        logger.info(f"🆕 Creating {len(missing_names)} missing locations...")
        
        new_mappings = {}
        
        with self.connect_db() as conn:
            cursor = conn.cursor()
            
            for name in missing_names:
                try:
                    # Try to extract city from name
                    if ", " in name:
                        parts = name.split(", ")
                        miasto = parts[0]
                        ulica = ", ".join(parts[1:]) if len(parts) > 1 else ""
                    else:
                        miasto = name
                        ulica = ""
                    
                    cursor.execute("""
                        INSERT INTO locations (nazwa, miasto, ulica, status, created_at, created_by)
                        VALUES (?, ?, ?, 'aktywny', CURRENT_TIMESTAMP, 'migration_v1.46')
                    """, (name, miasto, ulica))
                    
                    location_id = cursor.lastrowid
                    new_mappings[name] = location_id
                    self.location_mapping[name] = location_id
                    
                    logger.info(f"  ✅ Created: {location_id} - {name} ({miasto})")
                    
                except Exception as e:
                    logger.error(f"  ❌ Failed to create location '{name}': {e}")
                    
            conn.commit()
            
        logger.info(f"✅ Created {len(new_mappings)} new locations")
        return new_mappings
        
    def find_location_id(self, lokal_text: str) -> Optional[int]:
        """Find location_id for given lokal text with fuzzy matching"""
        if not lokal_text or lokal_text.strip() == "":
            return None
            
        lokal_text = lokal_text.strip()
        
        # 1. Exact match
        if lokal_text in self.location_mapping:
            return self.location_mapping[lokal_text]
        
        # 2. Try fuzzy matching for common variations
        for location_name, location_id in self.location_mapping.items():
            # Check if lokal_text is contained in location_name or vice versa
            if lokal_text.lower() in location_name.lower():
                logger.info(f"  🎯 Fuzzy match: '{lokal_text}' -> '{location_name}' (ID: {location_id})")
                return location_id
            elif location_name.lower() in lokal_text.lower():
                logger.info(f"  🎯 Fuzzy match: '{lokal_text}' -> '{location_name}' (ID: {location_id})")
                return location_id
                
        return None
        
    def migrate_faktury_locations(self) -> Tuple[int, int]:
        """Migrate faktury.lokal to faktury.location_id"""
        logger.info("📋 Migrating faktury table locations...")
        
        updated = 0
        missing = 0
        missing_locations = set()
        
        with self.connect_db() as conn:
            cursor = conn.cursor()
            
            # Get all faktury with lokal but no location_id
            cursor.execute("""
                SELECT id, lokal
                FROM faktury 
                WHERE lokal IS NOT NULL 
                AND lokal <> ''
                AND location_id IS NULL
                ORDER BY id
            """)
            
            faktury = cursor.fetchall()
            logger.info(f"Found {len(faktury)} faktury to migrate")
            
            for faktura in faktury:
                faktura_id = faktura['id']
                lokal = faktura['lokal']
                
                location_id = self.find_location_id(lokal)
                
                if location_id:
                    cursor.execute("""
                        UPDATE faktury 
                        SET location_id = ? 
                        WHERE id = ?
                    """, (location_id, faktura_id))
                    updated += 1
                    
                    if updated % 50 == 0:
                        logger.info(f"  Updated {updated} faktury...")
                        
                else:
                    missing += 1
                    missing_locations.add(lokal)
                    logger.warning(f"  ❌ No location found for faktura {faktura_id}: '{lokal}'")
                    
            conn.commit()
            
        logger.info(f"✅ Faktury migration complete: {updated} updated, {missing} missing")
        
        if missing_locations:
            logger.info("🔍 Missing locations found:")
            for loc in sorted(missing_locations):
                logger.info(f"  - {loc}")
                
        return updated, missing
        
    def migrate_business_units_locations(self) -> Tuple[int, int]:
        """Migrate business_units.location_name to business_units.location_id"""
        logger.info("🏢 Migrating business_units table locations...")
        
        updated = 0
        missing = 0
        missing_locations = set()
        
        with self.connect_db() as conn:
            cursor = conn.cursor()
            
            # Get all business_units with location_name but no location_id
            cursor.execute("""
                SELECT id, location_name
                FROM business_units 
                WHERE location_name IS NOT NULL 
                AND location_name <> ''
                AND location_id IS NULL
                AND deleted_at IS NULL
                ORDER BY id
            """)
            
            business_units = cursor.fetchall()
            logger.info(f"Found {len(business_units)} business units to migrate")
            
            for bu in business_units:
                bu_id = bu['id']
                location_name = bu['location_name']
                
                location_id = self.find_location_id(location_name)
                
                if location_id:
                    cursor.execute("""
                        UPDATE business_units 
                        SET location_id = ? 
                        WHERE id = ?
                    """, (location_id, bu_id))
                    updated += 1
                    
                else:
                    missing += 1
                    missing_locations.add(location_name)
                    logger.warning(f"  ❌ No location found for business unit {bu_id}: '{location_name}'")
                    
            conn.commit()
            
        logger.info(f"✅ Business units migration complete: {updated} updated, {missing} missing")
        
        if missing_locations:
            logger.info("🔍 Missing locations found:")
            for loc in sorted(missing_locations):
                logger.info(f"  - {loc}")
                
        return updated, missing
        
    def verify_migration(self) -> Dict[str, int]:
        """Verify migration results"""
        logger.info("🔍 Verifying migration results...")
        
        with self.connect_db() as conn:
            cursor = conn.cursor()
            
            # Check faktury
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN location_id IS NOT NULL THEN 1 ELSE 0 END) as with_location_id,
                    SUM(CASE WHEN lokal IS NOT NULL AND lokal <> '' THEN 1 ELSE 0 END) as with_lokal_text
                FROM faktury
            """)
            faktury_stats = cursor.fetchone()
            
            # Check business_units
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN location_id IS NOT NULL THEN 1 ELSE 0 END) as with_location_id,
                    SUM(CASE WHEN location_name IS NOT NULL AND location_name <> '' THEN 1 ELSE 0 END) as with_location_text
                FROM business_units
                WHERE deleted_at IS NULL
            """)
            bu_stats = cursor.fetchone()
            
        results = {
            'faktury_total': faktury_stats['total'],
            'faktury_with_location_id': faktury_stats['with_location_id'],
            'faktury_with_lokal_text': faktury_stats['with_lokal_text'],
            'business_units_total': bu_stats['total'],
            'business_units_with_location_id': bu_stats['with_location_id'],
            'business_units_with_location_text': bu_stats['with_location_text'],
        }
        
        logger.info("📊 Migration verification results:")
        logger.info(f"  Faktury: {results['faktury_with_location_id']}/{results['faktury_total']} have location_id")
        logger.info(f"  Business Units: {results['business_units_with_location_id']}/{results['business_units_total']} have location_id")
        
        return results
        
    def run_full_migration(self) -> Dict[str, any]:
        """Run complete location migration process"""
        logger.info("🚀 Starting Location Migration v1.46...")
        start_time = datetime.now()
        
        try:
            # 1. Load existing location mappings
            self.load_location_mapping()
            
            # 2. Migrate faktury
            faktury_updated, faktury_missing = self.migrate_faktury_locations()
            
            # 3. Migrate business_units
            bu_updated, bu_missing = self.migrate_business_units_locations()
            
            # 4. Verify results
            verification = self.verify_migration()
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            results = {
                'success': True,
                'duration_seconds': duration,
                'faktury_updated': faktury_updated,
                'faktury_missing': faktury_missing,
                'business_units_updated': bu_updated,
                'business_units_missing': bu_missing,
                'verification': verification
            }
            
            logger.info(f"✅ Location Migration v1.46 completed successfully in {duration:.2f}s")
            logger.info(f"📋 Updated: {faktury_updated} faktury, {bu_updated} business units")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Location Migration failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }

def main():
    """Run migration from command line"""
    migration = LocationMigrationService()
    results = migration.run_full_migration()
    
    if results['success']:
        print("✅ Migration completed successfully!")
    else:
        print(f"❌ Migration failed: {results['error']}")
        
if __name__ == "__main__":
    main()