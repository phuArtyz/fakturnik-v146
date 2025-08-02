#!/usr/bin/env python3
"""
Google Sheets Importer Service
Jednorazowy import danych z Google Sheets do SQLite bazy
"""

import logging
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from config.settings import SPREADSHEET_ID, GOOGLE_SHEETS_SCOPES, GOOGLE_CREDENTIALS_PATH
from services.database_service import get_database_service

logger = logging.getLogger(__name__)

class GoogleSheetsImporter:
    """Service do importu danych z Google Sheets"""
    
    def __init__(self):
        self.db_service = get_database_service()
        self.sheets_service = None
        self._initialize_sheets_service()
    
    def _initialize_sheets_service(self):
        """Inicjalizuje połączenie z Google Sheets API"""
        try:
            if not os.path.exists(GOOGLE_CREDENTIALS_PATH):
                logger.error(f"❌ Google credentials file not found: {GOOGLE_CREDENTIALS_PATH}")
                return False
            
            credentials = Credentials.from_service_account_file(
                GOOGLE_CREDENTIALS_PATH, scopes=GOOGLE_SHEETS_SCOPES
            )
            self.sheets_service = build('sheets', 'v4', credentials=credentials)
            logger.info("✅ Google Sheets service initialized")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Google Sheets service: {e}")
            return False
    
    def get_sheets_data(self, range_name: str = 'A1:Z') -> List[List[str]]:
        """Pobiera dane z Google Sheets"""
        try:
            if not self.sheets_service:
                logger.error("❌ Google Sheets service not initialized")
                return []
            
            logger.info(f"📊 Fetching data from Google Sheets range: {range_name}")
            
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=SPREADSHEET_ID,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            logger.info(f"✅ Retrieved {len(values)} rows from Google Sheets")
            
            return values
            
        except Exception as e:
            logger.error(f"❌ Error fetching data from Google Sheets: {e}")
            return []
    
    def parse_sheets_row(self, row: List[str], headers: List[str]) -> Optional[Dict]:
        """Parsuje pojedynczy wiersz z Google Sheets do formatu bazy danych"""
        try:
            # Sprawdź czy wiersz ma wystarczającą ilość kolumn
            if len(row) < 3:  # Minimum: LP, data, kontrahent
                return None
            
            # Mapowanie kolumn według rzeczywistej struktury Google Sheets
            # ["L.P.","TYP dokumentu","Data dodania do systemu","Data wystawienia","Numer faktury","Kontrahent","przedmiot faktury","kwota netto","vat","brutto","weryfikacja","Status płatności","Termin Płatności","typ kosztu","kategoria","Lokalizacja","numer konta","NIP","link do pliku w google","Kolumna nr 1"]
            column_mapping = {
                0: 'lp',                    # A - L.P.
                1: 'typ_dokumentu',         # B - TYP dokumentu (skip)
                2: 'data_dodania',          # C - Data dodania do systemu (skip)
                3: 'data_wystawienia',      # D - Data wystawienia
                4: 'numer_faktury',         # E - Numer faktury
                5: 'kontrahent',            # F - Kontrahent
                6: 'przedmiot',             # G - przedmiot faktury (fixed: was 'opis')
                7: 'kwota_netto',           # H - kwota netto
                8: 'vat',                   # I - vat
                9: 'kwota_brutto',          # J - brutto
                10: 'weryfikacja',          # K - weryfikacja
                11: 'status_platnosci',     # L - Status płatności
                12: 'potwierdzenie',        # M - Potwierdzenie
                13: 'termin_platnosci',     # N - Termin Płatności
                14: 'typ_kosztu',           # O - typ kosztu
                15: 'kategoria',            # P - kategoria
                16: 'lokal',                # Q - Lokalizacja (lokal)
                17: 'numer_konta',          # R - numer konta (fixed: was 'bank_account')
                18: 'nip',                  # S - NIP
                19: 'drive_link'            # T - link do pliku w google (fixed: was 'google_drive_link')
                # T - Kolumna nr 1 (skip)
            }
            
            invoice_data = {}
            
            # Mapuj kolumny
            for i, value in enumerate(row):
                if i in column_mapping and value and value.strip():
                    field_name = column_mapping[i]
                    # Skip fields we don't want to import
                    if field_name in ['typ_dokumentu', 'data_dodania']:
                        continue
                    invoice_data[field_name] = value.strip()
            
            # Walidacja wymaganych pól
            if not invoice_data.get('lp'):
                return None
            
            if not invoice_data.get('kontrahent'):
                return None
            
            # Przekształcenia danych
            invoice_data = self._transform_invoice_data(invoice_data)
            
            return invoice_data
            
        except Exception as e:
            logger.error(f"❌ Error parsing row: {e}")
            return None
    
    def _transform_invoice_data(self, data: Dict) -> Dict:
        """Przekształca dane do formatu zgodnego z bazą danych"""
        try:
            # Przekształć daty (tylko te które istnieją w tabeli)
            for date_field in ['data_wystawienia', 'termin_platnosci']:
                if date_field in data:
                    data[date_field] = self._parse_date(data[date_field])
            
            # Przekształć kwoty
            for amount_field in ['kwota_netto', 'vat', 'kwota_brutto']:
                if amount_field in data:
                    data[amount_field] = self._parse_amount(data[amount_field])
            
            # Oblicz kwotę brutto jeśli jest pusta (netto + VAT)
            if ('kwota_brutto' not in data or data['kwota_brutto'] == 0) and 'kwota_netto' in data and 'vat' in data:
                data['kwota_brutto'] = data['kwota_netto'] + data['vat']
            
            # Przekształć weryfikację
            if 'weryfikacja' in data:
                weryfikacja_value = data['weryfikacja'].lower()
                data['weryfikacja'] = weryfikacja_value in ['tak', 'yes', '1', 'true', '✓']
            
            # Dodaj metadane i wymagane pola (tylko te które istnieją w tabeli)
            data['dodane_przez'] = 'sheets_import'
            
            # Ustaw domyślny typ dokumentu jeśli nie ma
            if 'typ' not in data:
                data['typ'] = 'Faktura'
            
            # Ustaw sheets_synced (pole istnieje w tabeli)
            data['sheets_synced'] = True
            
            # Sprawdź i popraw długość LP (VARCHAR(10) limit)
            if 'lp' in data and len(str(data['lp'])) > 10:
                logger.warning(f"⚠️ LP too long, truncating: {data['lp']}")
                data['lp'] = str(data['lp'])[:10]
            
            return data
            
        except Exception as e:
            logger.error(f"❌ Error transforming data: {e}")
            return data
    
    def _parse_date(self, date_str: str) -> Optional[str]:
        """Parsuje datę z różnych formatów"""
        if not date_str or date_str.strip() == '':
            return None
        
        date_formats = [
            '%Y-%m-%d',         # 2025-01-30
            '%d.%m.%Y',         # 30.01.2025
            '%d/%m/%Y',         # 30/01/2025
            '%m/%d/%Y',         # 01/30/2025
            '%d-%m-%Y',         # 30-01-2025
        ]
        
        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(date_str.strip(), fmt)
                return parsed_date.strftime('%Y-%m-%d')
            except ValueError:
                continue
        
        logger.warning(f"⚠️ Could not parse date: {date_str}")
        return None
    
    def _parse_amount(self, amount_str: str) -> float:
        """Parsuje kwotę z różnych formatów"""
        if not amount_str or amount_str.strip() == '':
            return 0.0
        
        try:
            # Usuń znaki waluty i spacje, ale zachowaj polskie formatowanie
            cleaned = amount_str.replace('zł', '').replace('PLN', '').strip()
            # Polskie formatowanie: 1 400,50 -> zamień spacje na nic i przecinek na kropkę
            cleaned = cleaned.replace(' ', '').replace(',', '.')
            return float(cleaned)
        except ValueError:
            logger.warning(f"⚠️ Could not parse amount: {amount_str}")
            return 0.0
    
    def check_duplicate(self, invoice_data: Dict) -> Optional[int]:
        """Sprawdza czy faktura już istnieje w bazie"""
        try:
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Sprawdź po LP (najdokładniejsze)
                if invoice_data.get('lp'):
                    cursor.execute("SELECT id FROM faktury WHERE lp = ?", (invoice_data['lp'],))
                    result = cursor.fetchone()
                    if result:
                        return result[0]
                
                # Sprawdź po kontrahent + kwota + data (fallback)
                if all(k in invoice_data for k in ['kontrahent', 'kwota_brutto', 'data_wystawienia']):
                    cursor.execute("""
                        SELECT id FROM faktury 
                        WHERE kontrahent = ? AND kwota_brutto = ? AND data_wystawienia = ?
                    """, (
                        invoice_data['kontrahent'],
                        invoice_data['kwota_brutto'],
                        invoice_data['data_wystawienia']
                    ))
                    result = cursor.fetchone()
                    if result:
                        return result[0]
                
                return None
                
        except Exception as e:
            logger.error(f"❌ Error checking duplicates: {e}")
            return None
    
    def insert_invoice(self, invoice_data: Dict) -> Optional[int]:
        """Wstawia fakturę do bazy danych"""
        try:
            logger.info(f"🔄 Attempting to insert invoice: {invoice_data.get('lp', 'N/A')}")
            logger.info(f"📊 Invoice data fields: {list(invoice_data.keys())}")
            
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Przygotuj kolumny i wartości
                columns = []
                values = []
                placeholders = []
                
                for field, value in invoice_data.items():
                    if value is not None:
                        columns.append(field)
                        values.append(value)
                        placeholders.append('?')
                        logger.debug(f"  📝 Field {field}: {value}")
                
                # Dodaj timestamp
                columns.append('data_dodania')
                values.append(datetime.now().isoformat())
                placeholders.append('?')
                
                sql = f"""
                    INSERT INTO faktury ({', '.join(columns)})
                    VALUES ({', '.join(placeholders)})
                """
                
                logger.info(f"🔍 SQL query: {sql}")
                logger.info(f"🔍 SQL values: {values}")
                
                cursor.execute(sql, values)
                invoice_id = cursor.lastrowid
                conn.commit()
                
                logger.info(f"✅ Inserted invoice {invoice_data.get('lp', 'N/A')} with ID {invoice_id}")
                return invoice_id
                
        except Exception as e:
            logger.error(f"❌ Error inserting invoice {invoice_data.get('lp', 'N/A')}: {e}")
            logger.error(f"❌ Exception type: {type(e).__name__}")
            logger.error(f"❌ Invoice data: {invoice_data}")
            import traceback
            logger.error(f"❌ Full traceback: {traceback.format_exc()}")
            return None
    
    def import_from_sheets(self, start_row: int = 2, limit: Optional[int] = None) -> Dict:
        """Główna funkcja importu z Google Sheets"""
        try:
            logger.info(f"🚀 Starting Google Sheets import from row {start_row}")
            
            # Pobierz dane z Sheets
            sheets_data = self.get_sheets_data()
            
            if not sheets_data:
                return {
                    'success': False,
                    'error': 'No data retrieved from Google Sheets',
                    'stats': {'processed': 0, 'imported': 0, 'skipped': 0, 'errors': 0}
                }
            
            # Pobierz nagłówki (pierwsza linia)
            headers = sheets_data[0] if sheets_data else []
            
            # Przetwórz dane
            stats = {
                'processed': 0,
                'imported': 0,
                'skipped': 0,
                'errors': 0,
                'duplicates': 0
            }
            
            imported_invoices = []
            
            for i, row in enumerate(sheets_data[start_row-1:], start=start_row):
                if limit and stats['processed'] >= limit:
                    break
                
                stats['processed'] += 1
                
                # Parsuj wiersz
                invoice_data = self.parse_sheets_row(row, headers)
                
                if not invoice_data:
                    stats['skipped'] += 1
                    continue
                
                # Sprawdź duplikaty
                existing_id = self.check_duplicate(invoice_data)
                if existing_id:
                    stats['duplicates'] += 1
                    logger.info(f"⚠️ Duplicate found for {invoice_data.get('lp', 'N/A')}, skipping")
                    continue
                
                # Wstaw do bazy
                invoice_id = self.insert_invoice(invoice_data)
                
                if invoice_id:
                    stats['imported'] += 1
                    imported_invoices.append({
                        'id': invoice_id,
                        'lp': invoice_data.get('lp'),
                        'kontrahent': invoice_data.get('kontrahent')
                    })
                else:
                    stats['errors'] += 1
            
            logger.info(f"✅ Import completed: {stats}")
            
            return {
                'success': True,
                'stats': stats,
                'imported_invoices': imported_invoices[:10]  # Show first 10 for preview
            }
            
        except Exception as e:
            logger.error(f"❌ Error during import: {e}")
            return {
                'success': False,
                'error': str(e),
                'stats': {'processed': 0, 'imported': 0, 'skipped': 0, 'errors': 0}
            }

# Global instance
_importer_instance = None

def get_sheets_importer() -> GoogleSheetsImporter:
    """Get singleton instance of GoogleSheetsImporter"""
    global _importer_instance
    if _importer_instance is None:
        _importer_instance = GoogleSheetsImporter()
    return _importer_instance