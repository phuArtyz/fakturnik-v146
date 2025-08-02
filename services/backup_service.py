#!/usr/bin/env python3
"""
📦 Backup Service - Nocna synchronizacja SQLite → Google Sheets
Fakturnik v1.3 - High Performance Backup System
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any

from services.database_service import get_database_service
from config.settings import SPREADSHEET_ID, GOOGLE_CREDENTIALS_PATH, GOOGLE_SHEETS_SCOPES

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

logger = logging.getLogger(__name__)

class BackupService:
    """⚡ High-performance backup service"""
    
    def __init__(self):
        self.db_service = get_database_service()
        self.stats = {
            'total_checked': 0,
            'needs_sync': 0,
            'synced_success': 0,
            'errors': [],
            'start_time': None,
            'end_time': None
        }
    
    def get_sheets_service(self):
        """Szybka inicjalizacja Google Sheets service"""
        try:
            if not os.path.exists(GOOGLE_CREDENTIALS_PATH):
                raise Exception("Brak Google Sheets credentials")
            
            credentials = Credentials.from_service_account_file(
                GOOGLE_CREDENTIALS_PATH, scopes=GOOGLE_SHEETS_SCOPES
            )
            return build('sheets', 'v4', credentials=credentials)
        except Exception as e:
            logger.error(f"❌ Sheets service init error: {e}")
            raise
    
    def get_modified_invoices(self, hours_back: int = 24) -> List[Dict]:
        """Pobiera faktury zmodyfikowane w ostatnich X godzinach"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours_back)
            
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Faktury zmodyfikowane od cutoff_time ALBO niezsynchronizowane
                query = """
                    SELECT * FROM faktury 
                    WHERE updated_at >= ? OR sheets_synced != 1
                    ORDER BY updated_at DESC
                """
                
                cursor.execute(query, (cutoff_time.isoformat(),))
                
                invoices = []
                for row in cursor.fetchall():
                    invoice = dict(row)
                    invoices.append(invoice)
                
                logger.info(f"📊 Found {len(invoices)} invoices needing sync")
                return invoices
                
        except Exception as e:
            logger.error(f"❌ Error getting modified invoices: {e}")
            return []
    
    def find_invoice_row_in_sheets(self, service, lp: str) -> int:
        """Szuka wiersza faktury w Google Sheets po LP"""
        try:
            # Pobierz kolumnę A (LP) - max 1000 wierszy
            result = service.spreadsheets().values().get(
                spreadsheetId=SPREADSHEET_ID,
                range='A2:A1001'  # Start from row 2, skip header
            ).execute()
            
            values = result.get('values', [])
            
            for i, row in enumerate(values):
                if row and row[0] == lp:
                    return i + 2  # +2 because range starts at A2
            
            return None  # Not found
            
        except Exception as e:
            logger.error(f"❌ Error finding LP {lp} in sheets: {e}")
            return None
    
    def update_invoice_in_sheets(self, service, invoice: Dict, row_number: int) -> bool:
        """Aktualizuje konkretny wiersz w Google Sheets"""
        try:
            # Konwersja daty z YYYY-MM-DD na DD/MM/YYYY
            def convert_date(date_str):
                if not date_str:
                    return ''
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    return date_obj.strftime('%d/%m/%Y')
                except:
                    return date_str
            
            # Przygotuj dane w formacie Google Sheets v1.05
            row_data = [
                invoice.get('lp', ''),
                invoice.get('typ', 'Faktura'),
                convert_date(invoice.get('data_dodania', '')),
                convert_date(invoice.get('data_wystawienia', '')),
                invoice.get('numer_faktury', ''),
                invoice.get('kontrahent', ''),
                invoice.get('przedmiot', ''),
                invoice.get('kwota_netto', ''),
                invoice.get('vat', ''),
                invoice.get('kwota_brutto', ''),
                'TRUE' if invoice.get('weryfikacja', False) else 'FALSE',
                invoice.get('status_platnosci', 'Nieopłacona'),
                invoice.get('potwierdzenie', ''),
                convert_date(invoice.get('termin_platnosci', '')),
                invoice.get('typ_kosztu', ''),
                invoice.get('kategoria', ''),
                invoice.get('lokal', ''),
                invoice.get('numer_konta', ''),
                invoice.get('nip', ''),
                invoice.get('drive_link', ''),
                invoice.get('currency', 'PLN'),
                invoice.get('exchange_rate', 1.0),
                invoice.get('dodane_przez', 'System')
            ]
            
            # Update wiersza
            range_name = f'A{row_number}:W{row_number}'
            values_body = {'values': [row_data]}
            
            service.spreadsheets().values().update(
                spreadsheetId=SPREADSHEET_ID,
                range=range_name,
                valueInputOption='USER_ENTERED',
                body=values_body
            ).execute()
            
            logger.info(f"✅ Updated sheets row {row_number} for LP {invoice['lp']}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error updating LP {invoice['lp']}: {e}")
            return False
    
    def mark_as_synced(self, invoice_ids: List[int]):
        """Oznacza faktury jako zsynchronizowane"""
        try:
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Batch update - wydajne!
                placeholders = ','.join(['?' for _ in invoice_ids])
                query = f"""
                    UPDATE faktury 
                    SET sheets_synced = 1, sheets_sync_date = CURRENT_TIMESTAMP
                    WHERE id IN ({placeholders})
                """
                
                cursor.execute(query, invoice_ids)
                conn.commit()
                
                logger.info(f"✅ Marked {len(invoice_ids)} invoices as synced")
                
        except Exception as e:
            logger.error(f"❌ Error marking as synced: {e}")
    
    def run_backup(self, hours_back: int = 24) -> Dict[str, Any]:
        """🚀 Main backup function - WYSOKIE PERFORMANCE!"""
        self.stats['start_time'] = datetime.now()
        logger.info(f"🌙 === NOCNY BACKUP START ({self.stats['start_time']}) ===")
        
        try:
            # 1. Pobierz zmodyfikowane faktury
            invoices = self.get_modified_invoices(hours_back)
            self.stats['total_checked'] = len(invoices)
            
            if not invoices:
                logger.info("ℹ️ No invoices need syncing")
                return self._finish_backup()
            
            # 2. Inicjalizuj Google Sheets
            service = self.get_sheets_service()
            
            # 3. Process invoices in batches (performance!)
            synced_ids = []
            
            for invoice in invoices:
                try:
                    lp = invoice['lp']
                    self.stats['needs_sync'] += 1
                    
                    # Znajdź wiersz w sheets
                    row_number = self.find_invoice_row_in_sheets(service, lp)
                    
                    if row_number:
                        # Update istniejący
                        success = self.update_invoice_in_sheets(service, invoice, row_number)
                        if success:
                            synced_ids.append(invoice['id'])
                            self.stats['synced_success'] += 1
                    else:
                        # Nowa faktura - skip (powinna być już w sheets przez hybrydowy zapis)
                        logger.warning(f"⚠️ LP {lp} not found in sheets - skipping")
                        continue
                        
                except Exception as e:
                    error_msg = f"LP {invoice.get('lp', 'unknown')}: {str(e)}"
                    self.stats['errors'].append(error_msg)
                    logger.error(f"❌ Invoice error: {error_msg}")
            
            # 4. Mark synced invoices  
            if synced_ids:
                self.mark_as_synced(synced_ids)
            
            return self._finish_backup()
            
        except Exception as e:
            logger.error(f"❌ Critical backup error: {e}")
            self.stats['errors'].append(f"Critical: {str(e)}")
            return self._finish_backup()
    
    def _finish_backup(self) -> Dict[str, Any]:
        """Kończy backup i zwraca statystyki"""
        self.stats['end_time'] = datetime.now()
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        logger.info(f"🎯 === BACKUP COMPLETE ({duration:.1f}s) ===")
        logger.info(f"📊 Checked: {self.stats['total_checked']}")
        logger.info(f"🔄 Needed sync: {self.stats['needs_sync']}")
        logger.info(f"✅ Synced: {self.stats['synced_success']}")
        logger.info(f"❌ Errors: {len(self.stats['errors'])}")
        
        if self.stats['errors']:
            logger.info("❌ Error details:")
            for error in self.stats['errors'][:5]:  # First 5
                logger.info(f"  - {error}")
        
        # Dodaj duration do stats
        self.stats['duration_seconds'] = duration
        self.stats['success_rate'] = (
            self.stats['synced_success'] / self.stats['needs_sync'] * 100
            if self.stats['needs_sync'] > 0 else 100
        )
        
        return self.stats.copy()

# === SINGLETON INSTANCE ===
_backup_service_instance = None

def get_backup_service() -> BackupService:
    """Get singleton backup service"""
    global _backup_service_instance
    if _backup_service_instance is None:
        _backup_service_instance = BackupService()
    return _backup_service_instance

def run_nightly_backup(hours_back: int = 24) -> Dict[str, Any]:
    """🌙 Funkcja do wywołania z cron/scheduler"""
    backup_service = get_backup_service()
    return backup_service.run_backup(hours_back)

def run_manual_sync() -> Dict[str, Any]:
    """🔄 Ręczna synchronizacja z interfejsu - tylko niezsynchronizowane faktury"""
    backup_service = get_backup_service()
    
    # Dla ręcznej synchronizacji sprawdź tylko faktury niezsynchronizowane
    # (hours_back = małe, ale głównie sheets_synced != 1)
    return backup_service.run_manual_sync_specific()

# === DODAJ NA KOŃCU KLASY BackupService ===
BackupService.run_manual_sync_specific = lambda self: self._run_manual_sync_specific()

def _run_manual_sync_specific(self) -> Dict[str, Any]:
    """🔄 Ręczna synchronizacja - tylko faktury niezsynchronizowane"""
    stats = {
        'total_checked': 0,
        'needs_sync': 0,
        'synced_success': 0,
        'errors': [],
        'start_time': datetime.now(),
        'end_time': None
    }
    
    logger.info("🔄 Manual sync - sprawdzam faktury niezsynchronizowane...")
    
    try:
        # Pobierz tylko faktury niezsynchronizowane
        with self.db_service.get_connection() as conn:
            cursor = conn.cursor()
            
            # Faktury z sheets_synced != 1 lub NULL
            query = """
                SELECT * FROM faktury 
                WHERE (sheets_synced != 1 OR sheets_synced IS NULL)
                AND deleted_at IS NULL
                ORDER BY updated_at DESC
            """
            
            cursor.execute(query)
            
            invoices = []
            for row in cursor.fetchall():
                invoice = dict(row)
                invoices.append(invoice)
            
            stats['total_checked'] = len(invoices)
            logger.info(f"📊 Found {len(invoices)} invoices needing sync")
            
            if not invoices:
                logger.info("✅ All invoices are already synced")
                stats['end_time'] = datetime.now()
                stats['duration_seconds'] = (stats['end_time'] - stats['start_time']).total_seconds()
                stats['success_rate'] = 100.0
                return stats
            
            # Uruchom synchronizację
            service = self.get_sheets_service()
            synced_ids = []
            
            for invoice in invoices:
                lp = invoice.get('lp', '')
                
                try:
                    # Znajdź wiersz w sheets
                    row_number = self.find_invoice_row_in_sheets(service, lp)
                    
                    if row_number:
                        # Aktualizuj istniejący wiersz
                        success = self.update_invoice_in_sheets(service, invoice, row_number)
                        if success:
                            synced_ids.append(invoice['id'])
                            stats['synced_success'] += 1
                    else:
                        # Faktura nie istnieje w sheets - może być nowa
                        logger.warning(f"⚠️ LP {lp} not found in sheets - skipping manual sync")
                        continue
                        
                except Exception as e:
                    error_msg = f"LP {invoice.get('lp', 'unknown')}: {str(e)}"
                    stats['errors'].append(error_msg)
                    logger.error(f"❌ {error_msg}")
                    continue
            
            # Oznacz zsynchronizowane faktury
            if synced_ids:
                placeholders = ','.join(['?' for _ in synced_ids])
                query = f"""
                    UPDATE faktury 
                    SET sheets_synced = 1, sheets_sync_date = CURRENT_TIMESTAMP
                    WHERE id IN ({placeholders})
                """
                
                cursor.execute(query, synced_ids)
                conn.commit()
                logger.info(f"✅ Marked {len(synced_ids)} invoices as synced")
            
    except Exception as e:
        logger.error(f"❌ Manual sync error: {e}")
        stats['errors'].append(f"Critical error: {str(e)}")
    
    # Finalizuj stats
    stats['end_time'] = datetime.now()
    duration = (stats['end_time'] - stats['start_time']).total_seconds()
    stats['duration_seconds'] = duration
    
    if stats['total_checked'] > 0:
        stats['success_rate'] = (stats['synced_success'] / stats['total_checked']) * 100
    else:
        stats['success_rate'] = 100.0
    
    logger.info(f"🔄 Manual sync summary: {stats['synced_success']}/{stats['total_checked']} synced")
    
    return stats

BackupService._run_manual_sync_specific = _run_manual_sync_specific