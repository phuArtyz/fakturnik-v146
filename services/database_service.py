"""
Database Service - Lokalna baza danych SQLite dla Fakturnika
Created: 2025-07-28
Author: Claude

Hybrydowy system zapisywania danych:
- Faza 1: Zapis równoległy do SQLite + Google Sheets
- Faza 2: Migracja danych z Google Sheets
- Faza 3: Wyłączenie Google Sheets
"""

import sqlite3
import os
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import json
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class DatabaseService:
    """Serwis obsługi lokalnej bazy danych SQLite"""
    
    def __init__(self, db_path: str = 'data/fakturnik.db'):
        self.db_path = db_path
        self._ensure_database_exists()
        self._create_tables()
        logger.info(f"🗄️ DatabaseService initialized with: {db_path}")
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
        finally:
            conn.close()
    
    def _ensure_database_exists(self):
        """Ensure database directory exists"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
            logger.info(f"📁 Created database directory: {db_dir}")
    
    def _create_tables(self):
        """Create all necessary tables if they don't exist"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Main invoices table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS faktury (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lp VARCHAR(10) UNIQUE NOT NULL,
                    
                    -- Invoice data
                    typ VARCHAR(20) DEFAULT 'Faktura',
                    data_dodania DATE,
                    data_wystawienia DATE,
                    numer_faktury TEXT,
                    kontrahent TEXT,
                    przedmiot TEXT,
                    kwota_netto DECIMAL(10,2),
                    vat DECIMAL(10,2),
                    kwota_brutto DECIMAL(10,2),
                    
                    -- Status fields
                    weryfikacja BOOLEAN DEFAULT 0,
                    status_platnosci VARCHAR(20) DEFAULT 'Nieopłacona',
                    termin_platnosci DATE,
                    
                    -- Categorization
                    typ_kosztu VARCHAR(50),
                    kategoria VARCHAR(50),
                    lokal VARCHAR(100),
                    numer_konta VARCHAR(50),
                    nip VARCHAR(20),
                    
                    -- Links and files
                    drive_link TEXT,
                    local_file_path TEXT,
                    
                    -- Currency support
                    currency VARCHAR(3) DEFAULT 'PLN',
                    exchange_rate DECIMAL(10,4) DEFAULT 1.0,
                    
                    -- User tracking
                    dodane_przez VARCHAR(100) DEFAULT 'System',
                    uploaded_by_user_id INTEGER,
                    ajent_id INTEGER,
                    
                    -- Permissions
                    visibility VARCHAR(20) DEFAULT 'ajent',
                    
                    -- Metadata
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    
                    -- Advance payment matching
                    matched_to_invoice_id INTEGER DEFAULT NULL,
                    is_replaced_by_advance BOOLEAN DEFAULT 0,
                    advance_payment_note TEXT DEFAULT NULL,
                    
                    -- Backup synchronization
                    sheets_synced BOOLEAN DEFAULT 1,
                    sheets_sync_date TIMESTAMP,
                    
                    -- Full text search
                    search_text TEXT,
                    
                    -- Soft delete
                    deleted_at TIMESTAMP NULL,
                    deleted_by VARCHAR(100) NULL
                )
            """)
            
            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ajent_id ON faktury(ajent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_data_wystawienia ON faktury(data_wystawienia)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_lokal ON faktury(lokal)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_kategoria ON faktury(kategoria)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_kontrahent ON faktury(kontrahent)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_status ON faktury(status_platnosci)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_deleted_at ON faktury(deleted_at)")
            
            # Invoice history table (audit log)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS faktury_historia (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    faktura_id INTEGER,
                    changed_by_user_id INTEGER,
                    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    field_name VARCHAR(50),
                    old_value TEXT,
                    new_value TEXT,
                    FOREIGN KEY (faktura_id) REFERENCES faktury(id)
                )
            """)
            
            # User notifications table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    type VARCHAR(50),
                    title TEXT,
                    message TEXT,
                    link TEXT,
                    read BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Invoice permissions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS invoice_permissions (
                    invoice_id INTEGER,
                    user_id INTEGER,
                    can_view BOOLEAN DEFAULT 1,
                    can_edit BOOLEAN DEFAULT 0,
                    can_delete BOOLEAN DEFAULT 0,
                    granted_by INTEGER,
                    granted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (invoice_id, user_id),
                    FOREIGN KEY (invoice_id) REFERENCES faktury(id)
                )
            """)
            
            # User views table - for user-specific saved table views
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_views (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    view_name TEXT NOT NULL,
                    view_config TEXT NOT NULL,
                    is_default INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                    UNIQUE(user_id, view_name)
                )
            """)
            
            conn.commit()
            
            # Add soft delete columns if they don't exist (database migration)
            self._add_soft_delete_columns()
            
            logger.info("✅ Database tables created/verified")
    
    def _add_soft_delete_columns(self):
        """Add soft delete columns if they don't exist (database migration)"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if columns exist
            cursor.execute("PRAGMA table_info(faktury)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'deleted_at' not in columns:
                logger.info("🔧 Adding deleted_at column for soft delete...")
                cursor.execute("ALTER TABLE faktury ADD COLUMN deleted_at TIMESTAMP NULL")
                
            if 'deleted_by' not in columns:
                logger.info("🔧 Adding deleted_by column for soft delete...")
                cursor.execute("ALTER TABLE faktury ADD COLUMN deleted_by VARCHAR(100) NULL")
            
            # Add advance payment columns    
            if 'matched_to_invoice_id' not in columns:
                logger.info("🔧 Adding matched_to_invoice_id column for advance payments...")
                cursor.execute("ALTER TABLE faktury ADD COLUMN matched_to_invoice_id INTEGER DEFAULT NULL")
                
            if 'is_replaced_by_advance' not in columns:
                logger.info("🔧 Adding is_replaced_by_advance column...")
                cursor.execute("ALTER TABLE faktury ADD COLUMN is_replaced_by_advance BOOLEAN DEFAULT 0")
                
            if 'advance_payment_note' not in columns:
                logger.info("🔧 Adding advance_payment_note column...")
                cursor.execute("ALTER TABLE faktury ADD COLUMN advance_payment_note TEXT DEFAULT NULL")
            
            # 🔧 SERENA: Add OCR text column
            if 'ocr_text' not in columns:
                logger.info("🔧 Adding ocr_text column for document content...")
                cursor.execute("ALTER TABLE faktury ADD COLUMN ocr_text TEXT DEFAULT NULL")
                
            # Add index if it doesn't exist
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_deleted_at ON faktury(deleted_at)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_matched_to_invoice ON faktury(matched_to_invoice_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_advance_payment ON faktury(is_replaced_by_advance)")
                logger.info("✅ Soft delete and advance payment columns added/verified")
            except Exception as e:
                logger.warning(f"⚠️ Could not create deleted_at index: {e}")
                
            conn.commit()
    
    # === CREATE OPERATIONS ===
    
    def save_invoice(self, invoice_data: Dict[str, Any], user_id: Optional[str] = None) -> Tuple[bool, str]:
        """
        Save invoice to database
        Returns: (success, message/error)
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Prepare data for insertion
                columns = [
                    'lp', 'typ', 'data_dodania', 'data_wystawienia', 'numer_faktury',
                    'kontrahent', 'przedmiot', 'kwota_netto', 'vat', 'kwota_brutto',
                    'weryfikacja', 'status_platnosci', 'potwierdzenie', 'termin_platnosci', 'typ_kosztu',
                    'kategoria', 'lokal', 'numer_konta', 'nip', 'drive_link',
                    'currency', 'exchange_rate', 'dodane_przez', 'uploaded_by_user_id',
                    'ajent_id', 'visibility', 'search_text', 'local_file_path', 'ocr_text'
                ]
                
                # Generate search text for full text search
                search_text = ' '.join([
                    str(invoice_data.get('kontrahent', '')),
                    str(invoice_data.get('numer_faktury', '')),
                    str(invoice_data.get('przedmiot', '')),
                    str(invoice_data.get('nip', '')),
                    str(invoice_data.get('kwota_netto', '')),
                    str(invoice_data.get('vat', '')),
                    str(invoice_data.get('brutto', ''))
                ])
                
                values = [
                    invoice_data.get('lp'),
                    invoice_data.get('typ', 'Faktura'),
                    invoice_data.get('data_dodania', datetime.now().strftime('%Y-%m-%d')),
                    invoice_data.get('data_wystawienia'),
                    invoice_data.get('numer_faktury'),
                    invoice_data.get('kontrahent'),
                    invoice_data.get('przedmiot'),
                    invoice_data.get('kwota_netto'),
                    invoice_data.get('vat'),
                    invoice_data.get('brutto'),  # Note: field name difference
                    invoice_data.get('weryfikacja', False),
                    invoice_data.get('status_platnosci', 'Nieopłacona'),
                    invoice_data.get('potwierdzenie', ''),
                    invoice_data.get('termin_platnosci'),
                    invoice_data.get('typ_kosztu'),
                    invoice_data.get('kategoria'),
                    invoice_data.get('lokal'),
                    invoice_data.get('numer_konta'),
                    invoice_data.get('nip'),
                    invoice_data.get('drive_link'),
                    invoice_data.get('currency', 'PLN'),
                    invoice_data.get('exchange_rate', 1.0),
                    invoice_data.get('dodane_przez', 'System'),
                    user_id,  # uploaded_by_user_id
                    invoice_data.get('ajent_id'),
                    invoice_data.get('visibility', 'ajent'),
                    search_text,
                    invoice_data.get('local_file_path'),
                    invoice_data.get('ocr_text', '')  # 🔧 SERENA: Add OCR text
                ]
                
                # Build INSERT query
                placeholders = ', '.join(['?' for _ in columns])
                query = f"INSERT INTO faktury ({', '.join(columns)}) VALUES ({placeholders})"
                
                cursor.execute(query, values)
                conn.commit()
                
                invoice_id = cursor.lastrowid
                logger.info(f"✅ Invoice saved to database with ID: {invoice_id}, LP: {invoice_data.get('lp')}")
                
                return True, f"Invoice saved with ID: {invoice_id}"
                
        except sqlite3.IntegrityError as e:
            if 'UNIQUE constraint failed: faktury.lp' in str(e):
                logger.error(f"❌ Duplicate LP: {invoice_data.get('lp')}")
                return False, f"Invoice with LP {invoice_data.get('lp')} already exists"
            else:
                logger.error(f"❌ Database integrity error: {e}")
                return False, f"Database error: {str(e)}"
        except Exception as e:
            logger.error(f"❌ Error saving invoice: {e}")
            return False, f"Error saving invoice: {str(e)}"
    
    # === READ OPERATIONS ===
    
    def get_next_lp(self) -> str:
        """Generate next LP number in format YY-NNNNN"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                current_year = datetime.now().year % 100  # 25 for 2025
                year_prefix = f"{current_year:02d}-"
                
                # Find highest number for current year
                cursor.execute("""
                    SELECT lp FROM faktury 
                    WHERE lp LIKE ? 
                    ORDER BY CAST(SUBSTR(lp, 4) AS INTEGER) DESC 
                    LIMIT 1
                """, (f"{year_prefix}%",))
                
                result = cursor.fetchone()
                
                if result:
                    # Extract number part and increment
                    current_number = int(result['lp'].split('-')[1])
                    next_number = current_number + 1
                else:
                    next_number = 1
                
                next_lp = f"{year_prefix}{next_number:05d}"
                logger.info(f"🔢 Generated next LP: {next_lp}")
                return next_lp
                
        except Exception as e:
            logger.error(f"❌ Error generating LP: {e}")
            return f"{datetime.now().year % 100:02d}-00001"
    
    def get_invoices_for_user(self, user_id: str, user_role: str, ajent_id: Optional[int] = None,
                             filters: Optional[Dict[str, Any]] = None, user_permissions: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Get invoices filtered by user permissions
        
        Args:
            user_id: Username of requesting user
            user_role: Role of user (admin, ajent, user) - DEPRECATED, use user_permissions
            ajent_id: Ajent ID for ajent users
            filters: Additional filters (kategoria, lokal, date_range, etc.)
            user_permissions: List of user permissions (preferred over role)
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Base query - exclude soft deleted invoices by default
                query = "SELECT * FROM faktury WHERE deleted_at IS NULL"
                params = []
                
                # Apply permission filters based on user permissions (preferred) or role (fallback)
                permissions = user_permissions or []
                has_view_all = 'view_all_invoices' in permissions
                
                # If user has view_all_invoices permission, show everything (no additional filter)
                if has_view_all:
                    # Admin/centrala with view_all_invoices can see all invoices - no filter needed
                    pass
                else:
                    # Otherwise, show only user's own invoices or agent's invoices
                    if user_role == 'ajent' and ajent_id:
                        query += " AND (ajent_id = ? OR visibility = 'public')"
                        params.append(ajent_id)
                    else:
                        query += " AND (uploaded_by_user_id = ? OR visibility = 'public')"
                        params.append(user_id)
                
                # Apply additional filters
                if filters:
                    # Category filter (supports single value or list for multi-select)
                    if filters.get('kategoria'):
                        kategoria = filters['kategoria']
                        if isinstance(kategoria, list) and len(kategoria) > 0:
                            placeholders = ','.join(['?' for _ in kategoria])
                            query += f" AND kategoria IN ({placeholders})"
                            params.extend(kategoria)
                        elif isinstance(kategoria, str):
                            query += " AND kategoria = ?"
                            params.append(kategoria)
                    
                    # Location filter (supports single value or list for multi-select)
                    if filters.get('lokal'):
                        lokal = filters['lokal']
                        if isinstance(lokal, list) and len(lokal) > 0:
                            placeholders = ','.join(['?' for _ in lokal])
                            query += f" AND lokal IN ({placeholders})"
                            params.extend(lokal)
                        elif isinstance(lokal, str):
                            query += " AND lokal = ?"
                            params.append(lokal)
                    
                    # Status filter (supports single value or list for multi-select)
                    if filters.get('status_platnosci'):
                        status = filters['status_platnosci']
                        if isinstance(status, list) and len(status) > 0:
                            placeholders = ','.join(['?' for _ in status])
                            query += f" AND status_platnosci IN ({placeholders})"
                            params.extend(status)
                        elif isinstance(status, str):
                            query += " AND status_platnosci = ?"
                            params.append(status)
                    
                    if filters.get('date_from'):
                        query += " AND data_wystawienia >= ?"
                        params.append(filters['date_from'])
                    
                    if filters.get('date_to'):
                        query += " AND data_wystawienia <= ?"
                        params.append(filters['date_to'])
                    
                    # Document type filter (supports single value or list for multi-select)
                    if filters.get('typ'):
                        typ = filters['typ']
                        if isinstance(typ, list) and len(typ) > 0:
                            placeholders = ','.join(['?' for _ in typ])
                            query += f" AND typ IN ({placeholders})"
                            params.extend(typ)
                        elif isinstance(typ, str):
                            query += " AND typ = ?"
                            params.append(typ)
                    
                    # Cost type filter (supports single value or list for multi-select)
                    if filters.get('typ_kosztu'):
                        typ_kosztu = filters['typ_kosztu']
                        if isinstance(typ_kosztu, list) and len(typ_kosztu) > 0:
                            placeholders = ','.join(['?' for _ in typ_kosztu])
                            query += f" AND typ_kosztu IN ({placeholders})"
                            params.extend(typ_kosztu)
                        elif isinstance(typ_kosztu, str):
                            query += " AND typ_kosztu = ?"
                            params.append(typ_kosztu)
                    
                    # Verification filter (supports single value or list for multi-select)
                    if filters.get('weryfikacja'):
                        weryfikacja = filters['weryfikacja']
                        if isinstance(weryfikacja, list) and len(weryfikacja) > 0:
                            # Convert boolean values to 1/0 for SQLite
                            bool_values = []
                            for val in weryfikacja:
                                if val is True or val == 'true' or val == '1' or val == 1:
                                    bool_values.append(1)
                                elif val is False or val == 'false' or val == '0' or val == 0:
                                    bool_values.append(0)
                            
                            if bool_values:
                                placeholders = ','.join(['?' for _ in bool_values])
                                query += f" AND weryfikacja IN ({placeholders})"
                                params.extend(bool_values)
                        elif isinstance(weryfikacja, (bool, int, str)):
                            # Single value
                            if weryfikacja is True or weryfikacja == 'true' or weryfikacja == '1' or weryfikacja == 1:
                                query += " AND weryfikacja = 1"
                            elif weryfikacja is False or weryfikacja == 'false' or weryfikacja == '0' or weryfikacja == 0:
                                query += " AND weryfikacja = 0"

                    if filters.get('search'):
                        search_term = filters['search']
                        # Search in text fields and amounts
                        query += """ AND (
                            search_text LIKE ? OR 
                            CAST(kwota_netto AS TEXT) LIKE ? OR 
                            CAST(kwota_brutto AS TEXT) LIKE ? OR
                            CAST(vat AS TEXT) LIKE ?
                        )"""
                        # Add the same search term for each field
                        params.extend([f"%{search_term}%"] * 4)
                
                # Add ordering
                query += " ORDER BY lp DESC"
                
                # Add limit and offset if specified
                if filters and filters.get('limit'):
                    query += " LIMIT ?"
                    params.append(filters['limit'])
                    
                    if filters.get('offset'):
                        query += " OFFSET ?"
                        params.append(filters['offset'])
                
                cursor.execute(query, params)
                
                # Convert Row objects to dictionaries
                invoices = []
                for row in cursor.fetchall():
                    invoice = dict(row)
                    invoices.append(invoice)
                
                logger.info(f"📊 Retrieved {len(invoices)} invoices for user {user_id}")
                return invoices
                
        except Exception as e:
            logger.error(f"❌ Error retrieving invoices: {e}")
            return []
    
    def get_statistics_for_ajent(self, ajent_id: int, month: Optional[str] = None) -> Dict[str, Any]:
        """Get statistics for specific ajent"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Base conditions
                conditions = ["ajent_id = ?"]
                params = [ajent_id]
                
                if month:
                    conditions.append("strftime('%Y-%m', data_wystawienia) = ?")
                    params.append(month)
                
                where_clause = " AND ".join(conditions)
                
                # Total statistics
                cursor.execute(f"""
                    SELECT 
                        COUNT(*) as total_count,
                        SUM(kwota_brutto) as total_brutto,
                        SUM(kwota_netto) as total_netto,
                        AVG(kwota_brutto) as avg_brutto,
                        COUNT(DISTINCT kontrahent) as unique_contractors
                    FROM faktury 
                    WHERE {where_clause}
                """, params)
                
                totals = dict(cursor.fetchone())
                
                # By category
                cursor.execute(f"""
                    SELECT 
                        kategoria,
                        COUNT(*) as count,
                        SUM(kwota_brutto) as sum_brutto
                    FROM faktury 
                    WHERE {where_clause}
                    GROUP BY kategoria
                    ORDER BY sum_brutto DESC
                """, params)
                
                by_category = [dict(row) for row in cursor.fetchall()]
                
                # By status
                cursor.execute(f"""
                    SELECT 
                        status_platnosci,
                        COUNT(*) as count,
                        SUM(kwota_brutto) as sum_brutto
                    FROM faktury 
                    WHERE {where_clause}
                    GROUP BY status_platnosci
                """, params)
                
                by_status = [dict(row) for row in cursor.fetchall()]
                
                return {
                    'totals': totals,
                    'by_category': by_category,
                    'by_status': by_status
                }
                
        except Exception as e:
            logger.error(f"❌ Error getting statistics: {e}")
            return {}
    
    # === UPDATE OPERATIONS ===
    
    def update_invoice(self, invoice_id: int, updates: Dict[str, Any], user_id: int) -> bool:
        """Update invoice with audit trail"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get current values for audit
                cursor.execute("SELECT * FROM faktury WHERE id = ?", (invoice_id,))
                current = dict(cursor.fetchone())
                
                # Build UPDATE query
                set_clauses = []
                params = []
                
                for field, new_value in updates.items():
                    if field in current and current[field] != new_value:
                        set_clauses.append(f"{field} = ?")
                        params.append(new_value)
                        
                        # Add to history
                        cursor.execute("""
                            INSERT INTO faktury_historia 
                            (faktura_id, changed_by_user_id, field_name, old_value, new_value)
                            VALUES (?, ?, ?, ?, ?)
                        """, (invoice_id, user_id, field, current[field], new_value))
                
                if set_clauses:
                    # Add updated_at and mark as needing sync
                    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
                    set_clauses.append("sheets_synced = 0")
                    
                    # Execute update
                    query = f"UPDATE faktury SET {', '.join(set_clauses)} WHERE id = ?"
                    params.append(invoice_id)
                    
                    cursor.execute(query, params)
                    conn.commit()
                    
                    logger.info(f"✅ Updated invoice {invoice_id} with {len(set_clauses)-2} changes")
                    return True
                else:
                    logger.info(f"ℹ️ No changes for invoice {invoice_id}")
                    return True
                    
        except Exception as e:
            logger.error(f"❌ Error updating invoice: {e}")
            return False
    
    # === MIGRATION OPERATIONS ===
    
    def migrate_from_google_sheets(self, sheets_data: List[List[Any]]) -> Dict[str, Any]:
        """
        Migrate data from Google Sheets to local database
        
        Args:
            sheets_data: Raw data from Google Sheets (rows)
            
        Returns:
            Migration statistics
        """
        stats = {
            'total': 0,
            'success': 0,
            'errors': [],
            'duplicates': 0
        }
        
        try:
            for row in sheets_data:
                stats['total'] += 1
                
                # Map Google Sheets columns to database fields
                invoice_data = {
                    'lp': row[0] if len(row) > 0 else None,
                    'typ': row[1] if len(row) > 1 else 'Faktura',
                    'data_dodania': row[2] if len(row) > 2 else None,
                    'data_wystawienia': row[3] if len(row) > 3 else None,
                    'numer_faktury': row[4] if len(row) > 4 else None,
                    'kontrahent': row[5] if len(row) > 5 else None,
                    'przedmiot': row[6] if len(row) > 6 else None,
                    'kwota_netto': row[7] if len(row) > 7 else None,
                    'vat': row[8] if len(row) > 8 else None,
                    'brutto': row[9] if len(row) > 9 else None,
                    'weryfikacja': row[10] if len(row) > 10 else False,
                    'status_platnosci': row[11] if len(row) > 11 else 'Nieopłacona',
                    'termin_platnosci': row[12] if len(row) > 12 else None,
                    'typ_kosztu': row[13] if len(row) > 13 else None,
                    'kategoria': row[14] if len(row) > 14 else None,
                    'lokal': row[15] if len(row) > 15 else None,
                    'numer_konta': row[16] if len(row) > 16 else None,
                    'nip': row[17] if len(row) > 17 else None,
                    'drive_link': row[18] if len(row) > 18 else None,
                    'currency': row[19] if len(row) > 19 else 'PLN',
                    'exchange_rate': row[20] if len(row) > 20 else 1.0,
                    'dodane_przez': row[21] if len(row) > 21 else 'Migration'
                }
                
                # Skip if no LP
                if not invoice_data['lp']:
                    continue
                
                success, message = self.save_invoice(invoice_data)
                
                if success:
                    stats['success'] += 1
                elif 'already exists' in message:
                    stats['duplicates'] += 1
                else:
                    stats['errors'].append({
                        'lp': invoice_data['lp'],
                        'error': message
                    })
            
            logger.info(f"✅ Migration complete: {stats['success']}/{stats['total']} successful")
            return stats
            
        except Exception as e:
            logger.error(f"❌ Migration error: {e}")
            stats['errors'].append({'error': str(e)})
            return stats
    
    # === USER VIEWS OPERATIONS ===
    
    def save_user_view(self, user_id: str, view_name: str, view_config: dict) -> bool:
        """Save a user's custom view configuration"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                view_config_json = json.dumps(view_config)
                
                cursor.execute("""
                    INSERT OR REPLACE INTO user_views 
                    (user_id, view_name, view_config, updated_at)
                    VALUES (?, ?, ?, datetime('now'))
                """, (user_id, view_name, view_config_json))
                
                conn.commit()
                logger.info(f"✅ Saved view '{view_name}' for user {user_id}")
                return True
                
        except Exception as e:
            logger.error(f"❌ Error saving user view: {e}")
            return False
    
    def get_user_views(self, user_id: str) -> list:
        """Get all views for a specific user"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    SELECT view_name, view_config, is_default, created_at, updated_at
                    FROM user_views
                    WHERE user_id = ?
                    ORDER BY updated_at DESC
                """, (user_id,))
                
                views = []
                for row in cursor.fetchall():
                    views.append({
                        'name': row['view_name'],
                        'config': json.loads(row['view_config']),
                        'is_default': bool(row['is_default']),
                        'created_at': row['created_at'],
                        'updated_at': row['updated_at']
                    })
                
                logger.info(f"📋 Retrieved {len(views)} views for user {user_id}")
                return views
                
        except Exception as e:
            logger.error(f"❌ Error retrieving user views: {e}")
            return []
    
    def delete_user_view(self, user_id: str, view_name: str) -> bool:
        """Delete a user's view"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    DELETE FROM user_views
                    WHERE user_id = ? AND view_name = ?
                """, (user_id, view_name))
                
                conn.commit()
                
                if cursor.rowcount > 0:
                    logger.info(f"🗑️ Deleted view '{view_name}' for user {user_id}")
                    return True
                else:
                    logger.warning(f"⚠️ View '{view_name}' not found for user {user_id}")
                    return False
                
        except Exception as e:
            logger.error(f"❌ Error deleting user view: {e}")
            return False


# === SINGLETON INSTANCE ===
_database_service_instance = None

def get_database_service() -> DatabaseService:
    """Get singleton instance of DatabaseService"""
    global _database_service_instance
    if _database_service_instance is None:
        _database_service_instance = DatabaseService()
    return _database_service_instance