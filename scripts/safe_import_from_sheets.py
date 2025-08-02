#!/usr/bin/env python3
"""
Bezpieczny import danych z Google Sheets
- Zachowuje strukturę tabeli
- Usuwa tylko dane (nie strukturę)
- Importuje nowe dane z Google Sheets
"""

import os
import sys
import sqlite3
from datetime import datetime
import logging
from dotenv import load_dotenv
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Google Sheets configuration
SPREADSHEET_ID = '1DWhiwdK9DpfHvTMohf6FpazLCy7RYhJagxzqAFt0CxE'
RANGE_NAME = 'dane'  # lub nazwa arkusza

def init_google_sheets():
    """Initialize Google Sheets connection"""
    try:
        scope = ['https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive']
        
        # Use service account credentials - try multiple possible paths
        possible_paths = [
            os.getenv('GOOGLE_CREDENTIALS_PATH'),
            'google-credentials.json',
            'faktury-system-credentials.json',
            'workspace-credentials.json',
            'credentials/google-sheets-key.json'
        ]
        
        creds_path = None
        for path in possible_paths:
            if path and os.path.exists(path):
                creds_path = path
                logger.info(f"✅ Używam credentials: {creds_path}")
                break
        
        if not creds_path:
            logger.error(f"❌ Nie znaleziono pliku credentials w żadnej lokalizacji")
            return None, None
            
        creds = ServiceAccountCredentials.from_json_keyfile_name(creds_path, scope)
        client = gspread.authorize(creds)
        
        # Open spreadsheet
        sheet = client.open_by_key(SPREADSHEET_ID)
        worksheet = sheet.get_worksheet(0)  # First worksheet
        
        logger.info(f"✅ Połączono z Google Sheets: {sheet.title}")
        return sheet, worksheet
        
    except Exception as e:
        logger.error(f"❌ Błąd połączenia z Google Sheets: {e}")
        return None, None

def parse_date(date_str):
    """Parse date from various formats"""
    if not date_str or date_str.strip() == '':
        return None
    
    # Remove any extra whitespace
    date_str = date_str.strip()
    
    # Try different date formats
    formats = [
        '%Y-%m-%d',
        '%d.%m.%Y',
        '%d-%m-%Y',
        '%d/%m/%Y',
        '%Y/%m/%d',
        '%d.%m.%y',
        '%d-%m-%y',
        '%m/%d/%Y'  # US format
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
        except ValueError:
            continue
    
    logger.warning(f"⚠️ Nie można sparsować daty: {date_str}")
    return None

def parse_decimal(value_str):
    """Parse decimal from string"""
    if not value_str or value_str.strip() == '':
        return 0.0
    
    # Remove any whitespace and currency symbols
    value_str = value_str.strip().replace('zł', '').replace('PLN', '').replace(' ', '')
    
    # Replace comma with dot for decimal separator
    value_str = value_str.replace(',', '.')
    
    try:
        return float(value_str)
    except ValueError:
        logger.warning(f"⚠️ Nie można sparsować liczby: {value_str}")
        return 0.0

def parse_boolean(value_str):
    """Parse boolean from string"""
    if not value_str:
        return False
    
    value_str = str(value_str).strip().upper()
    return value_str in ['TAK', 'TRUE', '1', 'T', 'Y', 'YES']

def main():
    """Main import function"""
    logger.info("🚀 Rozpoczynam bezpieczny import z Google Sheets...")
    
    # Connect to Google Sheets
    sheet, worksheet = init_google_sheets()
    if not worksheet:
        logger.error("❌ Nie można połączyć z Google Sheets")
        return
    
    # Get all data
    logger.info("📊 Pobieranie danych z Google Sheets...")
    all_values = worksheet.get_all_values()
    
    if len(all_values) < 2:
        logger.error("❌ Brak danych w arkuszu")
        return
    
    # First row is headers
    headers = all_values[0]
    data_rows = all_values[1:]
    
    logger.info(f"📋 Znaleziono {len(data_rows)} wierszy danych")
    logger.info(f"📑 Kolumny: {headers}")
    
    # Map headers to lowercase for easier matching
    header_map = {h.lower().strip(): i for i, h in enumerate(headers)}
    
    # Connect to SQLite
    conn = sqlite3.connect('data/fakturnik.db')
    cursor = conn.cursor()
    
    try:
        # Start transaction
        conn.execute('BEGIN TRANSACTION')
        
        # Count current records
        cursor.execute("SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL")
        current_count = cursor.fetchone()[0]
        logger.info(f"📊 Obecna liczba faktur: {current_count}")
        
        # Create backup of current data in a temporary table
        logger.info("💾 Tworzę kopię zapasową danych w tabeli tymczasowej...")
        cursor.execute("CREATE TEMPORARY TABLE faktury_backup AS SELECT * FROM faktury")
        
        # Delete ALL records (including trash)
        logger.info("🗑️ Czyszczę całą tabelę (włącznie z koszem)...")
        cursor.execute("DELETE FROM faktury")
        deleted_count = cursor.rowcount
        logger.info(f"✅ Usunięto {deleted_count} rekordów (wszystkie, włącznie z koszem)")
        
        # Reset autoincrement
        cursor.execute("DELETE FROM sqlite_sequence WHERE name='faktury'")
        
        # Import new data
        logger.info("📥 Importuję nowe dane...")
        imported_count = 0
        error_count = 0
        
        for row_num, row in enumerate(data_rows, start=2):  # Start from 2 (header is 1)
            try:
                # Skip empty rows
                if not any(row):
                    continue
                
                # Prepare data - map column names from Google Sheets to database fields
                data = {
                    'lp': row[header_map.get('lp', 0)] if 'lp' in header_map else f"25-{str(row_num).zfill(5)}",
                    'typ': row[header_map.get('typ dokumentu', header_map.get('typ', 1))] if len(row) > 1 else 'Faktura',
                    'data_dodania': parse_date(row[header_map.get('data dodania', 2)]) if 'data dodania' in header_map and len(row) > 2 else None,
                    'data_wystawienia': parse_date(row[header_map.get('data wystawienia', 3)]) if 'data wystawienia' in header_map and len(row) > 3 else None,
                    'numer_faktury': row[header_map.get('numer faktury', 4)] if 'numer faktury' in header_map and len(row) > 4 else None,
                    'kontrahent': row[header_map.get('kontrahent', 5)] if 'kontrahent' in header_map and len(row) > 5 else None,
                    'przedmiot': row[header_map.get('przedmiot faktury', header_map.get('przedmiot', 6))] if len(row) > 6 else None,
                    'kwota_netto': parse_decimal(row[header_map.get('kwota netto', 7)]) if 'kwota netto' in header_map and len(row) > 7 else 0,
                    'vat': parse_decimal(row[header_map.get('vat', 8)]) if 'vat' in header_map and len(row) > 8 else 0,
                    'kwota_brutto': parse_decimal(row[header_map.get('kwota brutto', 9)]) if 'kwota brutto' in header_map and len(row) > 9 else 0,
                    'weryfikacja': parse_boolean(row[header_map.get('weryfikacja', 10)]) if 'weryfikacja' in header_map and len(row) > 10 else False,
                    'status_platnosci': row[header_map.get('status płatności', header_map.get('status platnosci', 11))] if len(row) > 11 else 'Nieopłacona',
                    'termin_platnosci': parse_date(row[header_map.get('termin płatności', header_map.get('termin platnosci', 12))]) if len(row) > 12 else None,
                    'typ_kosztu': row[header_map.get('typ kosztu', 13)] if 'typ kosztu' in header_map and len(row) > 13 else None,
                    'kategoria': row[header_map.get('kategoria', 14)] if 'kategoria' in header_map and len(row) > 14 else None,
                    'lokal': row[header_map.get('lokalizacja', header_map.get('lokal', 15))] if len(row) > 15 else None,
                    'numer_konta': row[header_map.get('numer konta', 16)] if 'numer konta' in header_map and len(row) > 16 else None,
                    'nip': row[header_map.get('nip', 17)] if 'nip' in header_map and len(row) > 17 else None,
                    'drive_link': row[header_map.get('google drive', header_map.get('drive link', 18))] if len(row) > 18 else None,
                    'currency': row[header_map.get('waluta', header_map.get('currency', 19))] if len(row) > 19 else 'PLN',
                    'exchange_rate': parse_decimal(row[header_map.get('kurs waluty', header_map.get('exchange rate', 20))]) if len(row) > 20 else 1.0,
                    'dodane_przez': row[header_map.get('dodał', header_map.get('dodane przez', 21))] if len(row) > 21 else 'Import',
                }
                
                # Skip if no contractor (empty row)
                if not data['kontrahent']:
                    continue
                
                # Insert into database
                cursor.execute("""
                    INSERT INTO faktury (
                        lp, typ, data_dodania, data_wystawienia, numer_faktury,
                        kontrahent, przedmiot, kwota_netto, vat, kwota_brutto,
                        weryfikacja, status_platnosci, termin_platnosci, typ_kosztu,
                        kategoria, lokal, numer_konta, nip, drive_link,
                        currency, exchange_rate, dodane_przez,
                        created_at, updated_at, sheets_synced
                    ) VALUES (
                        :lp, :typ, :data_dodania, :data_wystawienia, :numer_faktury,
                        :kontrahent, :przedmiot, :kwota_netto, :vat, :kwota_brutto,
                        :weryfikacja, :status_platnosci, :termin_platnosci, :typ_kosztu,
                        :kategoria, :lokal, :numer_konta, :nip, :drive_link,
                        :currency, :exchange_rate, :dodane_przez,
                        CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1
                    )
                """, data)
                
                imported_count += 1
                
                if imported_count % 10 == 0:
                    logger.info(f"  Zaimportowano {imported_count} rekordów...")
                    
            except Exception as e:
                error_count += 1
                logger.error(f"❌ Błąd w wierszu {row_num}: {e}")
                logger.error(f"   Dane: {row[:5]}...")  # Show first 5 columns
        
        # Commit transaction
        conn.commit()
        
        # Verify import
        cursor.execute("SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL")
        final_count = cursor.fetchone()[0]
        
        logger.info("=" * 50)
        logger.info(f"✅ IMPORT ZAKOŃCZONY POMYŚLNIE!")
        logger.info(f"📊 Usunięto: {deleted_count} rekordów")
        logger.info(f"📥 Zaimportowano: {imported_count} rekordów")
        logger.info(f"❌ Błędów: {error_count}")
        logger.info(f"📋 Końcowa liczba faktur: {final_count}")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"❌ KRYTYCZNY BŁĄD: {e}")
        logger.info("🔄 Przywracam dane z kopii zapasowej...")
        conn.rollback()
        raise
        
    finally:
        conn.close()

if __name__ == "__main__":
    main()