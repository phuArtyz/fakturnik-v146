#!/usr/bin/env python3
"""
Skrypt migracji danych z Google Sheets do SQLite
Fakturnik v1.3 - Database Migration Script
"""

import os
import sys
import logging
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.database_service import get_database_service
from config.settings import SPREADSHEET_ID, GOOGLE_SHEETS_SCOPES, GOOGLE_CREDENTIALS_PATH
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def convert_date_from_sheets(date_str):
    """Konwertuje datę z Google Sheets (DD/MM/YYYY) na YYYY-MM-DD"""
    if not date_str or date_str == '':
        return None
    try:
        # Try DD/MM/YYYY format first
        if '/' in date_str:
            date_obj = datetime.strptime(date_str, '%d/%m/%Y')
        else:
            # Try YYYY-MM-DD format
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        return date_obj.strftime('%Y-%m-%d')
    except ValueError:
        logger.warning(f"⚠️ Cannot parse date: {date_str}")
        return None

def get_sheets_data():
    """Pobiera wszystkie dane z Google Sheets"""
    try:
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            logger.error("❌ Brak pliku credentials Google Sheets")
            return []
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Pobierz wszystkie dane (zakładając max 10000 wierszy)
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, 
            range='A2:V10000'  # From row 2 to avoid headers
        ).execute()
        
        values = result.get('values', [])
        logger.info(f"📊 Pobrano {len(values)} wierszy z Google Sheets")
        return values
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania danych z Google Sheets: {e}")
        return []

def convert_sheets_row_to_invoice_data(row):
    """Konwertuje wiersz z Google Sheets na format invoice_data"""
    try:
        # Google Sheets structure v1.05:
        # A=LP, B=Typ, C=Data_dodania, D=Data_wystawienia, E=Numer, F=Kontrahent, 
        # G=Przedmiot, H=Netto, I=VAT, J=Brutto, K=Weryfikacja, L=Status, 
        # M=Termin_płatności, N=Typ_kosztu, O=Kategoria, P=Lokal, Q=Konto, 
        # R=NIP, S=Drive_link, T=Currency, U=Exchange_rate, V=Dodane_przez
        
        invoice_data = {
            'lp': row[0] if len(row) > 0 else '',
            'typ': row[1] if len(row) > 1 else 'Faktura',
            'data_dodania': convert_date_from_sheets(row[2] if len(row) > 2 else ''),
            'data_wystawienia': convert_date_from_sheets(row[3] if len(row) > 3 else ''),
            'numer_faktury': row[4] if len(row) > 4 else '',
            'kontrahent': row[5] if len(row) > 5 else '',
            'przedmiot': row[6] if len(row) > 6 else '',
            'kwota_netto': float(row[7]) if len(row) > 7 and row[7] and str(row[7]).replace('.','').replace(',','').isdigit() else 0.0,
            'vat': float(row[8]) if len(row) > 8 and row[8] and str(row[8]).replace('.','').replace(',','').isdigit() else 0.0,
            'brutto': float(row[9]) if len(row) > 9 and row[9] and str(row[9]).replace('.','').replace(',','').isdigit() else 0.0,
            'weryfikacja': bool(row[10]) if len(row) > 10 and row[10] else False,
            'status_platnosci': row[11] if len(row) > 11 else 'Nieopłacona',
            'termin_platnosci': convert_date_from_sheets(row[12] if len(row) > 12 else ''),
            'typ_kosztu': row[13] if len(row) > 13 else '',
            'kategoria': row[14] if len(row) > 14 else '',
            'lokal': row[15] if len(row) > 15 else '',
            'numer_konta': row[16] if len(row) > 16 else '',
            'nip': row[17] if len(row) > 17 else '',
            'drive_link': row[18] if len(row) > 18 else '',
            'currency': row[19] if len(row) > 19 else 'PLN',
            'exchange_rate': float(row[20]) if len(row) > 20 and row[20] else 1.0,
            'dodane_przez': row[21] if len(row) > 21 else 'Migration',
        }
        
        # Skip empty rows
        if not invoice_data['lp']:
            return None
            
        return invoice_data
        
    except Exception as e:
        logger.error(f"❌ Błąd konwersji wiersza: {e}")
        return None

def migrate_data():
    """Główna funkcja migracji"""
    logger.info("🚀 === ROZPOCZYNAM MIGRACJĘ Z GOOGLE SHEETS DO SQLITE ===")
    
    # 1. Pobierz dane z Google Sheets
    sheets_data = get_sheets_data()
    if not sheets_data:
        logger.error("❌ Brak danych do migracji")
        return False
    
    # 2. Inicjalizuj database service
    db_service = get_database_service()
    
    # 3. Konwertuj i zapisz dane
    stats = {
        'total': 0,
        'success': 0,
        'duplicates': 0, 
        'errors': []
    }
    
    for i, row in enumerate(sheets_data):
        stats['total'] += 1
        
        # Konwertuj wiersz
        invoice_data = convert_sheets_row_to_invoice_data(row)
        if not invoice_data:
            continue
            
        # Zapisz do SQLite
        success, message = db_service.save_invoice(invoice_data)
        
        if success:
            stats['success'] += 1
            if i % 100 == 0:  # Progress update every 100 rows
                logger.info(f"📊 Postęp: {i}/{len(sheets_data)} ({stats['success']} zapisanych)")
        elif 'already exists' in message:
            stats['duplicates'] += 1
        else:
            stats['errors'].append({
                'lp': invoice_data.get('lp', 'unknown'),
                'error': message
            })
    
    # 4. Podsumowanie
    logger.info("🎯 === MIGRACJA ZAKOŃCZONA ===")
    logger.info(f"📊 Łącznie wierszy: {stats['total']}")
    logger.info(f"✅ Zapisano pomyślnie: {stats['success']}")
    logger.info(f"🔄 Duplikaty (pominięte): {stats['duplicates']}")
    logger.info(f"❌ Błędy: {len(stats['errors'])}")
    
    if stats['errors']:
        logger.info("❌ Lista błędów:")
        for error in stats['errors'][:10]:  # Show first 10 errors
            logger.info(f"  - {error['lp']}: {error['error']}")
        if len(stats['errors']) > 10:
            logger.info(f"  ... i {len(stats['errors']) - 10} więcej")
    
    success_rate = (stats['success'] / stats['total']) * 100 if stats['total'] > 0 else 0
    logger.info(f"📈 Skuteczność migracji: {success_rate:.1f}%")
    
    return success_rate > 80  # Success if >80% migrated

if __name__ == "__main__":
    try:
        success = migrate_data()
        if success:
            logger.info("🎉 Migracja zakończona pomyślnie!")
            sys.exit(0)
        else:
            logger.error("❌ Migracja nieudana")
            sys.exit(1)
    except KeyboardInterrupt:
        logger.info("⚠️ Migracja przerwana przez użytkownika")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Krytyczny błąd migracji: {e}")
        sys.exit(1)