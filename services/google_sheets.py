# services/google_sheets.py - Google Sheets operations
import logging
import json
import os
import re
from datetime import datetime
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from config.settings import SPREADSHEET_ID, GOOGLE_SHEETS_SCOPES, GOOGLE_CREDENTIALS_PATH
from services.database_service import get_database_service

logger = logging.getLogger(__name__)

def get_next_lp_v105():
    """🆕 v1.05 - Pobiera następny LP w formacie 25-00001"""
    try:
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            return "25-00001"
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Pobierz kolumnę A (LP) z nowej struktury
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, range='A2:A'
        ).execute()
        
        values = result.get('values', [])
        current_year = datetime.now().year % 100  # 25 dla 2025
        
        # Znajdź najwyższy numer dla obecnego roku
        max_number = 0
        year_pattern = f"{current_year:02d}-"
        
        for row in values:
            if row and row[0]:
                lp_value = str(row[0])
                if lp_value.startswith(year_pattern):
                    try:
                        number = int(lp_value.split('-')[1])
                        max_number = max(max_number, number)
                    except (ValueError, IndexError):
                        continue
        
        # 🔄 HYBRYDOWE LP: Sprawdź również SQLite
        max_number_sqlite = 0
        try:
            db_service = get_database_service()
            sqlite_next_lp = db_service.get_next_lp()
            
            # Wyciągnij numer z SQLite LP
            if sqlite_next_lp.startswith(year_pattern):
                try:
                    sqlite_number = int(sqlite_next_lp.split('-')[1])
                    max_number_sqlite = sqlite_number - 1  # get_next_lp zwraca już następny
                except (ValueError, IndexError):
                    pass
        except Exception as sqlite_error:
            logger.warning(f"⚠️ SQLite LP error: {sqlite_error}")
        
        # Użyj wyższego numeru
        max_number = max(max_number, max_number_sqlite)
        next_number = max_number + 1
        next_lp = f"{current_year:02d}-{next_number:05d}"
        
        logger.info(f"🔢 Hybrydowy LP: {next_lp} (Sheets: {max_number-max_number_sqlite}, SQLite: {max_number_sqlite})")
        return next_lp
        
    except Exception as e:
        logger.error(f"❌ Błąd LP: {str(e)}")
        return f"{datetime.now().year % 100:02d}-00001"

def check_duplicates_local(kontrahent, kwota_netto, kwota_brutto, data, numer_faktury=None, nip=None, document_type=None):
    """🆕 IMPROVED: Sprawdza duplikaty używając lokalnej bazy SQLite (szybsze)"""
    try:
        logger.info(f"🔍 === SPRAWDZANIE DUPLIKATÓW (LOKALNA BAZA) ===")
        logger.info(f"🔍 INPUT: kontrahent='{kontrahent}', netto={kwota_netto}, brutto={kwota_brutto}, data='{data}', numer='{numer_faktury}', nip='{nip}', typ='{document_type}'")
        
        # 🔍 SERENA DEBUG: Sprawdź które pola OCR wypełnił
        ocr_quality = {
            'has_nip': bool(nip and str(nip).strip()),
            'has_numer': bool(numer_faktury and str(numer_faktury).strip()),
            'has_brutto': bool(kwota_brutto and float(kwota_brutto) > 0),
            'has_netto': bool(kwota_netto and float(kwota_netto) > 0),
            'has_kontrahent': bool(kontrahent and str(kontrahent).strip())
        }
        logger.info(f"🔍 SERENA OCR QUALITY: {ocr_quality}")
        
        if not (ocr_quality['has_nip'] and ocr_quality['has_numer'] and (ocr_quality['has_brutto'] or ocr_quality['has_netto'])):
            logger.warning(f"⚠️ SERENA: Niewystarczające dane OCR do wykrycia duplikatów!")
            logger.warning(f"⚠️ WYMAGANE: NIP + numer_faktury + (brutto LUB netto)")
            if not ocr_quality['has_nip']: logger.warning(f"❌ Brak NIP: '{nip}'")
            if not ocr_quality['has_numer']: logger.warning(f"❌ Brak numeru: '{numer_faktury}'") 
            if not (ocr_quality['has_brutto'] or ocr_quality['has_netto']): logger.warning(f"❌ Brak kwoty: brutto={kwota_brutto}, netto={kwota_netto}")
        
        from services.database_service import get_database_service
        db_service = get_database_service()
        
        # Przygotuj filtry dla bazy danych
        filters = {
            'limit': 500,  # Sprawdź ostatnie 500 dokumentów
            'typ': document_type if document_type else ['Faktura', 'Faktura uproszczona', 'Faktura zaliczkowa', 'Korekta', 'Rachunek']
        }
        
        # Pobierz dokumenty z lokalnej bazy
        with db_service.get_connection() as conn:
            cursor = conn.cursor()
            
            # Buduj query dla sprawdzania duplikatów
            if document_type:
                query = """
                    SELECT lp, typ, kontrahent, kwota_netto, kwota_brutto, data_wystawienia, 
                           numer_faktury, nip 
                    FROM faktury 
                    WHERE typ = ? AND (deleted = 0 OR deleted IS NULL)
                    ORDER BY created_at DESC 
                    LIMIT 500
                """
                cursor.execute(query, (document_type,))
            else:
                # Sprawdź wszystkie typy faktur
                query = """
                    SELECT lp, typ, kontrahent, kwota_netto, kwota_brutto, data_wystawienia, 
                           numer_faktury, nip 
                    FROM faktury 
                    WHERE typ IN ('Faktura', 'Faktura uproszczona', 'Faktura zaliczkowa', 'Korekta', 'Rachunek')
                      AND (deleted = 0 OR deleted IS NULL)
                    ORDER BY created_at DESC 
                    LIMIT 500
                """
                cursor.execute(query)
        
            documents = cursor.fetchall()
        duplicates = []
        
        logger.info(f"📊 Sprawdzam {len(documents)} dokumentów z lokalnej bazy")
        
        for row in documents:
            try:
                row_lp = row[0]
                row_typ = row[1] 
                row_kontrahent = row[2] or ""
                row_netto = float(row[3]) if row[3] else 0
                row_brutto = float(row[4]) if row[4] else 0
                row_data = row[5] or ""
                row_numer_faktury = row[6] or ""
                row_nip = row[7] or ""
                
                # NOWA LOGIKA DUPLIKATÓW (identyczna jak w oryginalnej funkcji):
                # 1. Ten sam typ dokumentu (już przefiltrowane w query)
                # 2. NIP + numer faktury muszą się zgadzać
                # 3. Kwota (netto lub brutto) musi się zgadzać
                
                # 🔧 STRICT MATCH: Sprawdź NIP (tylko exact match)
                nip_match = False
                if nip and row_nip:
                    nip_norm = ''.join(filter(str.isdigit, str(nip)))
                    row_nip_norm = ''.join(filter(str.isdigit, str(row_nip)))
                    
                    # Tylko dokładne dopasowanie NIP
                    if nip_norm == row_nip_norm and len(nip_norm) == 10:
                        nip_match = True
                        logger.info(f"✅ NIP EXACT MATCH: '{nip}' == '{row_nip}'")
                    else:
                        logger.info(f"❌ NIP NO MATCH: '{nip_norm}' != '{row_nip_norm}'")
                
                # 🔧 STRICT MATCH: Sprawdź numer faktury (tylko exact match)
                numer_match = False
                if numer_faktury and row_numer_faktury:
                    # Porównanie dokładne bez normalizacji
                    if str(numer_faktury).strip() == str(row_numer_faktury).strip():
                        numer_match = True
                        logger.info(f"✅ NUMER EXACT MATCH: '{numer_faktury}' == '{row_numer_faktury}'")
                    else:
                        logger.info(f"❌ NUMER NO MATCH: '{numer_faktury}' != '{row_numer_faktury}'")
                
                # 🔧 STRICT MATCH: Sprawdź kwotę (brutto FIRST, potem netto fallback)
                kwota_match = False
                kwota_type = None
                
                # Priorytet 1: Kwota brutto
                if kwota_brutto and row_brutto and abs(float(kwota_brutto) - row_brutto) < 0.01:
                    kwota_match = True
                    kwota_type = 'brutto'
                    logger.info(f"✅ KWOTA BRUTTO EXACT MATCH: {kwota_brutto} == {row_brutto}")
                # Priorytet 2: Kwota netto (fallback)
                elif kwota_netto and row_netto and abs(float(kwota_netto) - row_netto) < 0.01:
                    kwota_match = True
                    kwota_type = 'netto'
                    logger.info(f"✅ KWOTA NETTO EXACT MATCH: {kwota_netto} == {row_netto}")
                else:
                    logger.info(f"❌ KWOTA NO MATCH: brutto {kwota_brutto} != {row_brutto}, netto {kwota_netto} != {row_netto}")
                    logger.info(f"   OCR: brutto={kwota_brutto}, netto={kwota_netto}")
                    logger.info(f"   DB:  brutto={row_brutto}, netto={row_netto}")
                
                # 🔧 STRICT: DUPLIKAT = wszystkie 3 kluczowe warunki muszą być spełnione (typ już sprawdzony w query)
                if nip_match and numer_match and kwota_match:
                    logger.info(f"🚨 DUPLIKAT ZNALEZIONY! Match type: {kwota_type}")
                    logger.info(f"🚨 LP: {row_lp}, Typ: {row_typ}, Kontrahent: {row_kontrahent}")
                    logger.info(f"🚨 NIP: {nip} == {row_nip}")
                    logger.info(f"🚨 Numer: {numer_faktury} == {row_numer_faktury}")
                    logger.info(f"🚨 Kwota {kwota_type}: OCR vs DB match")
                    
                    duplicates.append({
                        'lp_number': row_lp,  # upload.js expects lp_number
                        'lp': row_lp,  # Also add standard lp field
                        'typ': row_typ,
                        'kontrahent': row_kontrahent,
                        'kwota_netto': row_netto,
                        'kwota_brutto': row_brutto,
                        'data_wystawienia': row_data,  # upload.js expects data_wystawienia
                        'numer_faktury': row_numer_faktury,
                        'nip': row_nip,
                        'typ_duplikatu': f'strict_exact_match_{kwota_type}',
                        'match_details': {
                            'nip_match': True,
                            'numer_match': True, 
                            'kwota_match': True,
                            'kwota_type': kwota_type
                        }
                    })
                    
            except (ValueError, TypeError) as e:
                continue
        
        logger.info(f"🔍 === WYNIK SPRAWDZANIA DUPLIKATÓW (LOKALNA BAZA) ===")
        logger.info(f"🔍 Znaleziono {len(duplicates)} duplikatów")
        
        return duplicates
        
    except Exception as e:
        logger.error(f"❌ Błąd check_duplicates_local: {str(e)}")
        # Fallback do Google Sheets
        logger.info("🔄 Fallback do Google Sheets...")
        return check_duplicates(kontrahent, kwota_netto, kwota_brutto, data, numer_faktury, nip, document_type)

def check_duplicates(kontrahent, kwota_netto, kwota_brutto, data, numer_faktury=None, nip=None, document_type=None):
    """🆕 NOWA LOGIKA DUPLIKATÓW:
    1. Ten sam typ dokumentu
    2. NIP + numer faktury  
    3. Kwota (netto lub brutto - dowolna z nich)"""
    try:
        print(f"🚨 DEBUG: check_duplicates WYWOŁANA! nip={nip}, numer={numer_faktury}, kwota_netto={kwota_netto}")
        logger.info(f"🔍 === SPRAWDZANIE DUPLIKATÓW ===")
        logger.info(f"🔍 INPUT: kontrahent='{kontrahent}', netto={kwota_netto}, brutto={kwota_brutto}, data='{data}', numer='{numer_faktury}', nip='{nip}', typ='{document_type}'")
        
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            logger.warning("⚠️ Brak credentials!")
            return []
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Pobierz ostatnie 300 wpisów
        logger.info("📊 Pobieram dane z Google Sheets...")
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, 
            range='A2:Z301'  # 300 wierszy
        ).execute()
        
        values = result.get('values', [])
        duplicates = []
        
        # Debug usunięty - był zapis do /tmp/
        
        # Parse data do porównania
        try:
            target_date = datetime.strptime(data, '%Y-%m-%d')
        except ValueError:
            logger.error(f"❌ Błąd parsowania daty: {data}")
            return []
        

        

        faktury_found = 0
        checked_count = 0
        
        for i, row in enumerate(values):
            if len(row) < 10:  # Minimalne kolumny
                continue
            
            checked_count += 1
            
            try:
                row_lp = row[0] if len(row) > 0 else ""
                row_typ = row[1] if len(row) > 1 else ""  # Kolumna B - Typ dokumentu
                row_kontrahent = row[5] if len(row) > 5 else ""  # Kolumna F
                # 🔧 FIX: Bezpieczne parsowanie polskich liczb (spacje + przecinek → kropka)
                try:
                    row_brutto_str = row[9] if len(row) > 9 else "0"
                    if row_brutto_str:
                        # 🔧 FIX: Usuń ALL spacje (zwykłe + non-breaking \xa0), zł i zamień przecinek na kropkę
                        cleaned = str(row_brutto_str).replace(' ', '').replace('\xa0', '').replace('zł', '').replace(',', '.').strip()
                        row_brutto = float(cleaned) if cleaned else 0
                    else:
                        row_brutto = 0
                except (ValueError, TypeError):
                    row_brutto = 0
                row_data = row[3] if len(row) > 3 else ""  # Kolumna D (Data wystawienia)
                row_numer_faktury = row[4] if len(row) > 4 else ""  # Kolumna E (Numer faktury)
                row_nip = row[17] if len(row) > 17 else ""  # Kolumna R (NIP)
                
                # 🔧 KRYTYCZNA POPRAWKA: Duplikatem może być tylko dokument tego samego typu
                # Sprawdzaj duplikaty tylko wśród dokumentów tego samego typu co aktualnie dodawany
                if document_type and row_typ == document_type:
                    pass  # Sprawdź duplikaty tego samego typu
                elif not document_type and row_typ in ['Faktura', 'Faktura uproszczona', 'Faktura zaliczkowa', 'Korekta', 'Rachunek']:
                    pass  # Fallback dla starych wywołań bez document_type
                else:
                    continue  # Pomiń inne typy dokumentów
                
                if True:  # Zastąpienie poprzedniego if
                    faktury_found += 1
                    
                    # 🆕 NOWA LOGIKA DUPLIKATÓW:
                    # 1. Ten sam typ dokumentu (już sprawdzone wyżej)
                    # 2. NIP + numer faktury muszą się zgadzać
                    # 3. Kwota (netto lub brutto) musi się zgadzać
                    
                    # Sprawdź NIP (dokładne + podobieństwo dla błędów OCR)
                    nip_match = False
                    if nip and row_nip:
                        nip_norm = ''.join(filter(str.isdigit, str(nip)))
                        row_nip_norm = ''.join(filter(str.isdigit, str(row_nip)))
                        
                        # Dokładne dopasowanie
                        if nip_norm == row_nip_norm and len(nip_norm) == 10:
                            nip_match = True
                            logger.info(f"✅ NIP EXACT MATCH: '{nip}' == '{row_nip}'")
                        # Podobieństwo NIP (max 2 różne cyfry dla błędów OCR)
                        elif len(nip_norm) == 10 and len(row_nip_norm) == 10:
                            diff_count = sum(1 for a, b in zip(nip_norm, row_nip_norm) if a != b)
                            if diff_count <= 2:  # Maksymalnie 2 różne cyfry
                                nip_match = True
                                logger.info(f"✅ NIP SIMILAR MATCH ({diff_count} diffs): '{nip}' ≈ '{row_nip}'")
                            else:
                                logger.info(f"❌ NIP NO MATCH ({diff_count} diffs): '{nip_norm}' != '{row_nip_norm}'")
                        else:
                            logger.info(f"❌ NIP NO MATCH: '{nip_norm}' != '{row_nip_norm}'")
                    
                    # Sprawdź numer faktury
                    numer_match = False
                    if numer_faktury and row_numer_faktury:
                        numer_norm = numer_faktury.strip().replace(' ', '').replace('/', '').replace('\\', '').replace('-', '').lower()
                        row_numer_norm = row_numer_faktury.strip().replace(' ', '').replace('/', '').replace('\\', '').replace('-', '').lower()
                        if numer_norm == row_numer_norm and len(numer_norm) > 0:
                            numer_match = True
                            logger.info(f"✅ NUMER MATCH: '{numer_faktury}' == '{row_numer_faktury}'")
                        else:
                            logger.info(f"❌ NUMER NO MATCH: '{numer_norm}' != '{row_numer_norm}'")
                    
                    # Sprawdź kwotę (netto lub brutto)
                    kwota_match = False
                    try:
                        # Pobierz kwotę netto z bazy
                        row_netto_str = row[7] if len(row) > 7 else "0"  # Kolumna H
                        if row_netto_str:
                            cleaned = str(row_netto_str).replace(' ', '').replace('\xa0', '').replace('zł', '').replace(',', '.').strip()
                            row_netto = float(cleaned) if cleaned else 0
                        else:
                            row_netto = 0
                            
                        # Porównaj kwoty z tolerancją 0.01
                        if kwota_netto and abs(float(kwota_netto) - row_netto) < 0.01:
                            kwota_match = True
                            logger.info(f"✅ KWOTA NETTO MATCH: {kwota_netto} == {row_netto}")
                        elif kwota_brutto and abs(float(kwota_brutto) - row_brutto) < 0.01:
                            kwota_match = True
                            logger.info(f"✅ KWOTA BRUTTO MATCH: {kwota_brutto} == {row_brutto}")
                    except (ValueError, TypeError) as e:
                        logger.error(f"❌ Błąd porównania kwot: {str(e)}")
                    
                    # DUPLIKAT = wszystkie 3 warunki muszą być spełnione
                    if nip_match and numer_match and kwota_match:
                        logger.info(f"🚨 DUPLIKAT ZNALEZIONY!")
                        logger.info(f"🚨 LP: {row_lp}, Typ: {row_typ}, Kontrahent: {row_kontrahent}")
                        logger.info(f"🚨 NIP: {row_nip}, Numer: {row_numer_faktury}, Brutto: {row_brutto}")
                        logger.info(f"🚨 Kwota match: {kwota_match} (nowe: netto={kwota_netto}, brutto={kwota_brutto})")
                        duplicates.append({
                            'lp': row_lp,
                            'typ': row_typ,
                            'kontrahent': row_kontrahent,
                            'kwota_netto': row_netto,
                            'kwota_brutto': row_brutto,
                            'kwota': row_brutto,  # Dla wyświetlania używamy brutto
                            'data': row_data,
                            'numer_faktury': row_numer_faktury,
                            'nip': row_nip,
                            'typ_duplikatu': 'nip_numer_kwota'
                        })
                    else:
                        # Debug info gdy nie ma duplikatu
                        logger.info(f"❌ NO DUPLICATE: nip_match={nip_match}, numer_match={numer_match}, kwota_match={kwota_match}")
                        
            except (ValueError, IndexError, TypeError) as e:
                continue
        
        
        logger.info(f"🔍 === WYNIK SPRAWDZANIA DUPLIKATÓW ===")
        logger.info(f"🔍 Znaleziono {len(duplicates)} duplikatów")
        if duplicates:
            for dup in duplicates:
                logger.info(f"🔍 DUPLIKAT: LP {dup['lp']} - {dup['kontrahent']} - {dup['kwota']} PLN")
        else:
            logger.info(f"🔍 Brak duplikatów - faktura jest unikalna")
        return duplicates
        
    except Exception as e:
        logger.error(f"❌ Błąd check duplicates: {str(e)}")
        return []

def check_payroll_duplicates(kontrahent, kwota, data):
    """🆕 Sprawdza duplikaty rachunków kadrowych w ostatnich 200 wpisach"""
    try:
        logger.info(f"🔍 === SPRAWDZANIE DUPLIKATÓW PAYROLL ===")
        logger.info(f"🔍 Szukam: {kontrahent} | {kwota} PLN | {data}")
        
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            logger.warning("⚠️ Brak google-credentials.json - pomijam sprawdzanie duplikatów")
            return []
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Pobierz ostatnie 200 wpisów (mniej niż faktury bo rachunki rzadsze)
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, 
            range='A2:T201'  # 200 wierszy + nagłówki
        ).execute()
        
        values = result.get('values', [])
        duplicates = []
        
        logger.info(f"📄 Pobrano {len(values)} wierszy z Google Sheets")
        
        # Parse data do porównania
        try:
            target_date = datetime.strptime(data, '%Y-%m-%d')
        except ValueError:
            logger.error(f"❌ Błędny format daty: {data}")
            return []
        
        payroll_rows_found = 0
        for i, row in enumerate(values):
            if len(row) < 10:  # Minimalne kolumny
                continue
                
            try:
                row_lp = row[0] if len(row) > 0 else ""
                row_typ = row[1] if len(row) > 1 else ""  # Kolumna B (Typ)
                row_kontrahent = row[5] if len(row) > 5 else ""  # Kolumna F
                # 🔧 FIX: Bezpieczne parsowanie polskich liczb (spacje + przecinek → kropka)
                try:
                    row_brutto_str = row[9] if len(row) > 9 else "0"
                    if row_brutto_str:
                        # 🔧 FIX: Usuń ALL spacje (zwykłe + non-breaking \xa0), zł i zamień przecinek na kropkę
                        cleaned = str(row_brutto_str).replace(' ', '').replace('\xa0', '').replace('zł', '').replace(',', '.').strip()
                        row_brutto = float(cleaned) if cleaned else 0
                    else:
                        row_brutto = 0
                except (ValueError, TypeError):
                    row_brutto = 0
                row_data = row[3] if len(row) > 3 else ""  # Kolumna D (Data wystawienia)
                row_kategoria = row[14] if len(row) > 14 else ""  # Kolumna O (Kategoria) - PRZESUNIĘTE
                
                # Sprawdź tylko rachunki kadrowe (Typ = "Rachunek" i Kategoria = "Wynagrodzenia")
                if row_typ == "Rachunek" and row_kategoria == "Wynagrodzenia":
                    payroll_rows_found += 1
                    logger.info(f"💰 Znaleziono rachunek kadrowy {payroll_rows_found}: {row_lp} | {row_kontrahent} | {row_brutto} PLN | {row_data}")
                    
                    # Sprawdź podobieństwo kontrahenta (dokładne match dla rachunków)
                    if kontrahent.lower().strip() == row_kontrahent.lower().strip():
                        logger.info(f"✅ Match kontrahent: '{kontrahent}' == '{row_kontrahent}'")
                        
                        # Sprawdź podobieństwo kwoty (±5% dla rachunków kadrowych)
                        kwota_diff = abs(row_brutto - kwota)
                        kwota_tolerance = kwota * 0.05
                        logger.info(f"💰 Porównanie kwot: {row_brutto} vs {kwota} (diff: {kwota_diff}, tolerance: {kwota_tolerance})")
                        
                        if kwota_diff <= kwota_tolerance:
                            logger.info(f"✅ Match kwota")
                            
                            # Sprawdź datę (±10 dni dla rachunków)
                            try:
                                row_date = datetime.strptime(row_data, '%Y-%m-%d')
                                date_diff = abs((target_date - row_date).days)
                                logger.info(f"📅 Porównanie dat: {row_data} vs {data} (diff: {date_diff} dni)")
                                
                                if date_diff <= 10:
                                    logger.warning(f"❌❌❌ DUPLIKAT ZNALEZIONY: {row_lp} {row_kontrahent} {row_brutto} PLN")
                                    duplicates.append({
                                        'lp': row_lp,
                                        'kontrahent': row_kontrahent,
                                        'kwota': row_brutto,
                                        'data': row_data,
                                        'typ': 'Rachunek kadrowy'
                                    })
                                else:
                                    logger.info(f"ℹ️ Data za daleka: {date_diff} dni")
                            except ValueError:
                                logger.error(f"❌ Błędny format daty w sheets: {row_data}")
                                pass
                        else:
                            logger.info(f"ℹ️ Kwota za różna: {kwota_diff} > {kwota_tolerance}")
                    else:
                        # Tylko dla pierwszych 3 rachunków pokaż debug
                        if payroll_rows_found <= 3:
                            logger.info(f"ℹ️ Różny kontrahent: '{kontrahent}' != '{row_kontrahent}'")
                            
            except (ValueError, IndexError):
                continue
        
        logger.info(f"📄 Przeszukano {payroll_rows_found} rachunków kadrowych")
        logger.info(f"💰 Znaleziono {len(duplicates)} potencjalnych duplikatów rachunków kadrowych")
        
        if len(duplicates) > 0:
            logger.warning("❌❌❌ UWAGA: ZNALEZIONO DUPLIKATY RACHUNKÓW KADROWYCH!")
            for dup in duplicates:
                logger.warning(f"❌ {dup['lp']}: {dup['kontrahent']} - {dup['kwota']} PLN")
        
        return duplicates
        
    except Exception as e:
        logger.error(f"❌ Błąd check payroll duplicates: {str(e)}")
        return []

def detect_proforma_match_v2(kontrahent, kwota, invoice_text, invoice_date=None, invoice_nip=None):
    """🆕 IMPROVED: Szuka proformy używając cache + lokalna baza + Google Sheets fallback"""
    try:
        logger.info(f"🔍 === DETECT PROFORMA MATCH V2 (CACHE + LOCAL DB) ===")
        logger.info(f"🔍 Szukam proformy dla: {kontrahent}, {kwota} PLN, data: {invoice_date}")
        
        # ETAP 1: Sprawdź cache proform w system_memory
        from services.system_memory import get_system_memory
        system_memory = get_system_memory()
        
        # Sprawdź wzorce tekstowe w fakturze
        proforma_patterns = [
            r'do proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',
            r'proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',
            r'podstawie proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',
            r'na podstawie.*?proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',
            r'z proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',
        ]
        
        referenced_proforma = None
        for pattern in proforma_patterns:
            match = re.search(pattern, invoice_text, re.IGNORECASE)
            if match:
                referenced_proforma = match.group(1)
                logger.info(f"✅ ZNALEZIONO odniesienie do proformy: '{referenced_proforma}'")
                break
        
        # Jeśli znaleziono referencję, szukaj w cache
        if referenced_proforma:
            cached_proforma = system_memory.find_proforma_by_reference(referenced_proforma)
            if cached_proforma:
                logger.info(f"✅ CACHE HIT: Znaleziono proformę w cache: {cached_proforma.get('lp')}")
                return {
                    'lp': cached_proforma.get('lp'),
                    'kontrahent': cached_proforma.get('kontrahent'),
                    'kwota': cached_proforma.get('brutto'),
                    'match_type': 'cache_reference',
                    'source': 'system_memory_cache'
                }
        
        # ETAP 2: Szukaj po podobieństwie w cache
        cached_proforma = system_memory.find_proforma_by_pattern(kontrahent, kwota, tolerance=0.05)
        if cached_proforma:
            logger.info(f"✅ CACHE HIT: Znaleziono proformę po podobieństwie: {cached_proforma.get('lp')}")
            return {
                'lp': cached_proforma.get('lp'),
                'kontrahent': cached_proforma.get('kontrahent'),
                'kwota': cached_proforma.get('brutto'),
                'match_type': 'cache_similarity',
                'source': 'system_memory_cache'
            }
        
        # ETAP 3: Sprawdź lokalną bazę danych
        try:
            from services.database_service import get_database_service
            db_service = get_database_service()
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Szukaj proform z statusem "Opłacona" w lokalnej bazie
                query = """
                    SELECT lp, kontrahent, kwota_brutto, numer_faktury, nip, data_wystawienia
                    FROM faktury 
                    WHERE typ = 'Proforma' AND status_platnosci = 'Opłacona'
                    ORDER BY data_wystawienia DESC
                    LIMIT 100
                """
                
                cursor.execute(query)
                local_proformy = cursor.fetchall()
                
                logger.info(f"📊 Sprawdzam {len(local_proformy)} proform z lokalnej bazy")
                
                # Sprawdź referencję numeryczną
                if referenced_proforma:
                    for row in local_proformy:
                        row_lp, row_kontrahent, row_brutto, row_numer, row_nip, row_data = row
                        
                        if (referenced_proforma in str(row_numer) or 
                            str(row_numer).endswith(referenced_proforma)):
                            logger.info(f"✅ LOCAL DB HIT: Znaleziono proformę po numerze: {row_lp}")
                            return {
                                'lp': row_lp,
                                'kontrahent': row_kontrahent,
                                'kwota': float(row_brutto),
                                'match_type': 'local_db_reference',
                                'source': 'local_database'
                            }
                
                # Sprawdź podobieństwo kontrahent + kwota
                for row in local_proformy:
                    row_lp, row_kontrahent, row_brutto, row_numer, row_nip, row_data = row
                    
                    if (kontrahent.lower() in str(row_kontrahent).lower() or 
                        str(row_kontrahent).lower() in kontrahent.lower()):
                        
                        if abs(float(row_brutto) - kwota) <= (kwota * 0.05):
                            logger.info(f"✅ LOCAL DB HIT: Znaleziono proformę po podobieństwie: {row_lp}")
                            return {
                                'lp': row_lp,
                                'kontrahent': row_kontrahent,
                                'kwota': float(row_brutto),
                                'match_type': 'local_db_similarity',
                                'source': 'local_database'
                            }
            
        except Exception as db_error:
            logger.warning(f"⚠️ Błąd lokalnej bazy: {db_error}")
        
        # ETAP 4: Fallback do Google Sheets
        logger.info("🔄 Fallback do Google Sheets...")
        sheets_result = detect_proforma_match(kontrahent, kwota, invoice_text, invoice_date, invoice_nip)
        
        if sheets_result:
            sheets_result['source'] = 'google_sheets_fallback'
            
            # Dodaj znalezioną proformę do cache dla przyszłych wyszukiwań
            proforma_data = {
                'lp': sheets_result.get('lp'),
                'kontrahent': sheets_result.get('kontrahent'),
                'brutto': sheets_result.get('kwota'),
                'numer_faktury': referenced_proforma or '',
                'status': 'Opłacona',
                'data_wystawienia': invoice_date,
                'nip': invoice_nip or '',
                'last_updated': datetime.now().isoformat(),
                'source': 'google_sheets_import'
            }
            system_memory.add_proforma_to_cache(proforma_data)
            
        return sheets_result
        
    except Exception as e:
        logger.error(f"❌ Błąd detect_proforma_match_v2: {str(e)}")
        # Ultimate fallback
        return detect_proforma_match(kontrahent, kwota, invoice_text, invoice_date, invoice_nip)

def detect_proforma_match(kontrahent, kwota, invoice_text, invoice_date=None, invoice_nip=None):
    """🆕 Szuka proformy do zastąpienia - IMPROVED PATTERNS + INTENSIVE DEBUG"""
    try:
        logger.info(f"🔍 === DETECT PROFORMA MATCH ===")
        logger.info(f"🔍 Szukam proformy dla: {kontrahent}, {kwota} PLN, data: {invoice_date}")
        logger.info(f"🔍 STRATEGIA: ETAP 1 (tekst) → ETAP 2 (kontrahent+kwota+faktura PO proformie 0-60dni) → FALLBACK (kontrahent+kwota)")
        
        # 🔧 IMPROVED: Lepsze patterns dla polskich faktur - wszystkie odmiany
        proforma_patterns = [
            r'do proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',  # do proformy/proformą nr
            r'proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',     # proforma/proformy/proformą nr  
            r'podstawie proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',  # podstawie proformy/proformą nr
            r'do faktury proforma[\s]*([0-9\-\/]+)',
            r'w związku z proformą[\s]*([0-9\-\/]+)',
            r'wystawiona na podstawie.*?proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',  # długa fraza
            r'na podstawie.*?proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',  # 🆕 KLUCZOWY dla Wild Moose
            r'faktury.*?proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',  # opis faktury z proformą
            r'z proform[yaeyą][\s]*nr[\s:]*([0-9\-\/]+)',    # 🆕 "z proformą nr"
            r'proform[yaeyą][\s]+([0-9\-\/]+)',              # 🆕 bez słowa "nr"
        ]
        
        referenced_proforma = None
        matched_pattern = None
        
        # 🔍 DEBUG: Pokaż fragment tekstu
        invoice_fragment = invoice_text[:500] if len(invoice_text) > 500 else invoice_text
        logger.info(f"🔍 Fragment tekstu (pierwsze 500 znaków):\n{invoice_fragment}")
        
        for i, pattern in enumerate(proforma_patterns):
            logger.info(f"🔍 Test pattern {i}: {pattern}")
            match = re.search(pattern, invoice_text, re.IGNORECASE)
            if match:
                referenced_proforma = match.group(1)
                matched_pattern = i
                logger.info(f"✅ ZNALEZIONO proformę: '{referenced_proforma}' przez pattern {i}")
                break
            else:
                logger.info(f"❌ Pattern {i} nie pasuje")
        
        if not referenced_proforma:
            logger.info("❌ Nie znaleziono odniesienia do proformy w tekście")
            # Sprawdź podobieństwo bez LP (fallback)
        else:
            logger.info(f"🎯 Znaleziono LP proformy: {referenced_proforma} (pattern {matched_pattern})")
        
        # Pobierz dane z Sheets
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            return None
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Szukaj proform (Typ = "Proforma", Status != "Zastąpiona")
        logger.info("🔍 Szukam proform w Google Sheets...")
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, 
            range='A2:Z1000'
        ).execute()
        
        values = result.get('values', [])
        logger.info(f"📄 Pobrano {len(values)} wierszy z Google Sheets")
        
        proforms_found = 0
        document_types_found = {}  # 🆕 DEBUG: Zbierz wszystkie typy dokumentów
        
        for i, row in enumerate(values):
            if len(row) < 2:  # 🔧 FIX: Wystarczy 2 kolumny (LP + Typ)
                continue
                
            try:
                row_lp = row[0] if len(row) > 0 else ""
                row_typ = row[1] if len(row) > 1 else ""  # Kolumna B (Typ)
                row_kontrahent = row[5] if len(row) > 5 else ""  # Kolumna F
                
                # 🔧 FIX: Bezpieczne parsowanie liczb ze spacjami i przecinkami
                try:
                    row_brutto_str = row[9] if len(row) > 9 else "0"
                    if row_brutto_str:
                        # 🔧 FIX: Usuń ALL spacje (zwykłe + non-breaking \xa0), zł i zamień przecinek na kropkę
                        cleaned = str(row_brutto_str).replace(' ', '').replace('\xa0', '').replace('zł', '').replace(',', '.').strip()
                        row_brutto = float(cleaned) if cleaned else 0
                    else:
                        row_brutto = 0
                except (ValueError, TypeError):
                    row_brutto = 0
                
                row_status = row[11] if len(row) > 11 else "Aktywna"  # Kolumna L (Status)
                row_nip = row[17] if len(row) > 17 else ""  # Kolumna R (NIP)
                
                try:
                    # 🔧 FIX: Poprawne parsowanie kwot z non-breaking space i zł
                    row_netto_str = str(row[7]) if len(row) > 7 and row[7] else "0"
                    row_vat_str = str(row[8]) if len(row) > 8 and row[8] else "0"
                    
                    netto_cleaned = row_netto_str.replace(' ', '').replace('\xa0', '').replace('zł', '').replace(',', '.').strip()
                    vat_cleaned = row_vat_str.replace(' ', '').replace('\xa0', '').replace('zł', '').replace(',', '.').strip()
                    
                    row_netto = float(netto_cleaned) if netto_cleaned else 0
                    row_vat = float(vat_cleaned) if vat_cleaned else 0
                except (ValueError, TypeError):
                    row_netto = 0
                    row_vat = 0
                
                # 🆕 DEBUG: Zbierz typy dokumentów
                if row_typ:
                    if row_typ in document_types_found:
                        document_types_found[row_typ] += 1
                    else:
                        document_types_found[row_typ] = 1
                
                # 🔧 SPRAWDŹ RÓŻNE WARIANTY TYPU
                is_proforma = False
                if row_typ:
                    row_typ_clean = row_typ.strip()
                    if (row_typ_clean == "Proforma" or 
                        row_typ_clean == "proforma" or
                        "Proforma" in row_typ_clean or
                        "PROFORMA" in row_typ_clean.upper()):
                        is_proforma = True
                        
                if is_proforma:
                    proforms_found += 1
                    logger.info(f"✅ ZNALEZIONO PROFORMĘ: {row_lp} | {row_kontrahent} | {row_brutto} PLN")
                    
                    row_numer_faktury = row[4] if len(row) > 4 else ""  # Kolumna E dla debug
                    
                    if proforms_found <= 5:  # Debug pierwszych 5
                        logger.info(f"📄 Proforma {proforms_found}: LP={row_lp} | Numer={row_numer_faktury} | {row_kontrahent} | {row_brutto} PLN | Status: {row_status}")
                
                if not is_proforma:
                    continue
                    
                if row_status == "Zastąpiona":
                    continue
                
                # Sprawdź czy LP się zgadza (jeśli było w tekście)
                if referenced_proforma:
                    # 🔧 FIXED: Szukaj w kolumnie E (numer_faktury), nie A (LP)
                    row_numer_faktury = row[4] if len(row) > 4 else ""  # Kolumna E (Numer faktury)
                    
                    # Porównaj z numerem faktury kontrahenta
                    if (referenced_proforma in row_numer_faktury or 
                        row_numer_faktury.endswith(referenced_proforma) or
                        referenced_proforma.replace('/', '').replace('-', '') in row_numer_faktury.replace('/', '').replace('-', '')):
                        logger.info(f"✅ Znaleziono proformę po NUMERZE FAKTURY: {row_lp} (numer: {row_numer_faktury}, szukane: {referenced_proforma})")
                        return {
                            'lp': row_lp,
                            'kontrahent': row_kontrahent,
                            'kwota': row_brutto,
                            'row_index': i + 2,  # +2 bo liczymy od A2
                            'match_type': 'text_reference'  # 🆕 ETAP 1
                        }
                
                # ETAP 2: Sprawdź podobieństwo kontrahenta + kwota + data (±30 dni) - jeśli nie było LP w tekście
                if not referenced_proforma and invoice_date:
                    # Parse daty faktury
                    try:
                        from datetime import datetime
                        # Użyj przekazanej daty faktury
                        if isinstance(invoice_date, str):
                            invoice_date_obj = datetime.strptime(invoice_date, '%Y-%m-%d')
                        else:
                            invoice_date_obj = invoice_date
                        
                        row_data_wystawienia = row[3] if len(row) > 3 else ""  # Kolumna D
                        if row_data_wystawienia:
                            proforma_date = datetime.strptime(row_data_wystawienia, '%Y-%m-%d')
                            # Sprawdź datę: faktura MUSI być PO proformie (nie wcześniej)
                            date_diff = (invoice_date_obj - proforma_date).days  # Bez abs()!
                            
                            # Sprawdź podobieństwo: kontrahent + kwota ±5% + faktura PO proformie (0-60 dni)
                            if (kontrahent.lower() in row_kontrahent.lower() or row_kontrahent.lower() in kontrahent.lower()):
                                if abs(row_brutto - kwota) <= (kwota * 0.05):  # ±5% tolerancja kwoty
                                    if 0 <= date_diff <= 60:  # 🔧 FIXED: Faktura 0-60 dni PO proformie
                                        logger.info(f"✅ ETAP 2: Znaleziono proformę po PODOBIEŃSTWIE: {row_lp}")
                                        logger.info(f"   Kontrahent: {row_kontrahent} ≈ {kontrahent}")
                                        logger.info(f"   Kwota: {row_brutto} ≈ {kwota} (diff: {abs(row_brutto - kwota)})")
                                        logger.info(f"   Data: Proforma {row_data_wystawienia} → Faktura {invoice_date} (+{date_diff} dni) ✅")
                                        return {
                                            'lp': row_lp,
                                            'kontrahent': row_kontrahent,
                                            'kwota': row_brutto,
                                            'row_index': i + 2,
                                            'match_type': 'similarity'  # Dodaj info o typie match
                                        }
                                    else:
                                        if date_diff < 0:
                                            logger.info(f"⏰ Odrzucam: Faktura {invoice_date} PRZED proformą {row_data_wystawienia} ({date_diff} dni)")
                                        else:
                                            logger.info(f"⏰ Odrzucam: Za duża różnica czasu {date_diff} dni (max 60)")
                    except (ValueError, AttributeError) as e:
                        logger.warning(f"⚠️ Błąd parse daty w ETAP 2: {e}")
                        pass
                
                # 🎯 NOWA STRATEGIA: Sprawdź dokładne dopasowanie kwot (netto, VAT, brutto) + NIP
                kwota_netto_match = abs(row_netto - kwota) < 0.01 if kwota > 0 else False
                kwota_brutto_match = abs(row_brutto - kwota) <= (kwota * 0.01)  # ±1% tolerancja
                kontrahent_match = kontrahent.lower().strip() == row_kontrahent.lower().strip()
                nip_match = (invoice_nip and row_nip and 
                           invoice_nip.replace('-', '').replace(' ', '') == row_nip.replace('-', '').replace(' ', ''))
                
                # Jeśli dokładne dopasowanie: NIP + kwoty (najlepsze dopasowanie)
                if nip_match and kwota_brutto_match:
                    logger.info(f"✅ ZNALEZIONO SUPER DOPASOWANIE (NIP + KWOTA): {row_lp}")
                    return {
                        'lp': row_lp,
                        'kontrahent': row_kontrahent,
                        'kwota': row_brutto,
                        'row_index': i + 2,
                        'match_type': 'nip_and_amount_match'  # 🆕 NAJLEPSZE DOPASOWANIE
                    }
                
                # Jeśli dokładne dopasowanie kontrahenta i kwoty (bez NIP)
                elif kontrahent_match and kwota_brutto_match:
                    logger.info(f"✅ ZNALEZIONO DOKŁADNE DOPASOWANIE: {row_lp}")
                    return {
                        'lp': row_lp,
                        'kontrahent': row_kontrahent,
                        'kwota': row_brutto,
                        'row_index': i + 2,
                        'match_type': 'exact_match'  # 🆕 DOKŁADNE DOPASOWANIE
                    }
                
                # 🆕 NOWY: Proste dopasowanie po LP jeśli ma mało kolumn
                elif len(row) < 10 and row_lp:  # Arkusz o podstawowej strukturze
                    logger.info(f"✅ ZNALEZIONO PROFORMĘ (PODSTAWOWE DOPASOWANIE): {row_lp}")
                    return {
                        'lp': row_lp,
                        'kontrahent': row_kontrahent or 'Nieznany',
                        'kwota': row_brutto or 0,
                        'row_index': i + 2,
                        'match_type': 'basic_match'  # 🆕 PODSTAWOWE DOPASOWANIE
                    }
                
                # FALLBACK: Sprawdź tylko kontrahent + kwota (bez daty) - najszerszy zakres
                if kontrahent.lower() in row_kontrahent.lower() or row_kontrahent.lower() in kontrahent.lower():
                    if abs(row_brutto - kwota) <= (kwota * 0.15):  # ±15% tolerancja
                        logger.info(f"✅ FALLBACK: Znaleziono proformę po podobieństwie: {row_lp} (kontrahent + kwota bez daty)")
                        return {
                            'lp': row_lp,
                            'kontrahent': row_kontrahent,
                            'kwota': row_brutto,
                            'row_index': i + 2,
                            'match_type': 'basic_similarity'  # 🆕 FALLBACK
                        }
                        
            except (ValueError, IndexError):
                continue
        
        logger.info(f"📄 Przeszukano {proforms_found} proform, nie znaleziono pasującej")
        logger.info("❌ === PROFORMA MATCH RESULT: Brak ===")
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd detect proforma: {str(e)}")
        return None


def detect_existing_invoice_for_proforma_v2(proforma_number, kontrahent, kwota, proforma_text, proforma_date=None):
    """🆕 IMPROVED: Szuka faktury dla proformy używając cache + Google Sheets jako fallback"""
    try:
        logger.info(f"🔍 === SZUKAM FAKTURY DLA PROFORMY V2 (CACHE) ===")
        logger.info(f"🔍 Proforma: {proforma_number}, {kontrahent}, {kwota} PLN")
        
        # ETAP 1: Sprawdź cache proform w system_memory
        from services.system_memory import get_system_memory
        system_memory = get_system_memory()
        
        # Sprawdź czy ta proforma może być już obsłużona (czy istnieje powiązana faktura w cache)
        # TO DO: W przyszłości można dodać cache faktur również
        
        # ETAP 2: Szukaj w Google Sheets (fallback)
        return detect_existing_invoice_for_proforma(proforma_number, kontrahent, kwota, proforma_text, proforma_date)
        
    except Exception as e:
        logger.error(f"❌ Błąd detect existing invoice v2: {str(e)}")
        return None

def detect_existing_invoice_for_proforma(proforma_number, kontrahent, kwota, proforma_text, proforma_date=None):
    """🆕 Szuka faktury dla dodawanej proformy (mechanizm odwrotny)"""
    try:
        logger.info(f"🔍 === SZUKAM FAKTURY DLA PROFORMY ===")
        logger.info(f"🔍 Proforma: {proforma_number}, {kontrahent}, {kwota} PLN, data: {proforma_date}")
        
        # Wzorce do szukania w fakturach (odwrotność proforma_patterns)
        invoice_patterns = [
            rf'do proform[yaeyą][\s]*nr[\s:]*{re.escape(proforma_number)}',
            rf'proform[yaeyą][\s]*nr[\s:]*{re.escape(proforma_number)}', 
            rf'podstawie proform[yaeyą][\s]*nr[\s:]*{re.escape(proforma_number)}',
            rf'do faktury proforma[\s]*{re.escape(proforma_number)}',
            rf'w związku z proformą[\s]*{re.escape(proforma_number)}',
            rf'wystawiona na podstawie.*?proform[yaeyą][\s]*nr[\s:]*{re.escape(proforma_number)}',
            rf'na podstawie.*?proform[yaeyą][\s]*nr[\s:]*{re.escape(proforma_number)}',
            rf'z proform[yaeyą][\s]*nr[\s:]*{re.escape(proforma_number)}',
        ]
        
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            return None
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Pobierz wszystkie faktury
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, 
            range='A2:Z1000'
        ).execute()
        
        values = result.get('values', [])
        invoices_found = 0
        
        for i, row in enumerate(values):
            if len(row) < 2:
                continue
                
            row_typ = row[1] if len(row) > 1 else ""
            
            # Szukaj tylko faktur (nie proform)
            is_invoice = False
            if row_typ:
                row_typ_clean = row_typ.strip()
                if (row_typ_clean == "Faktura" or 
                    "Faktura" in row_typ_clean or
                    "FAKTURA" in row_typ_clean.upper()):
                    is_invoice = True
                    
            if not is_invoice:
                continue
                
            invoices_found += 1
            row_kontrahent = row[5] if len(row) > 5 else ""  # F - Kontrahent
            row_brutto = float(row[9]) if len(row) > 9 and row[9] else 0  # J - Brutto
            row_data_wystawienia = row[3] if len(row) > 3 else ""  # D - Data wystawienia
            row_lp = row[0] if len(row) > 0 else ""  # A - LP
            
            # Sprawdź czy faktura zawiera odniesienie do naszej proformy
            # (sprawdzamy kolumnę opisową lub całą linię)
            row_text = " ".join(str(cell) for cell in row if cell)
            
            for pattern in invoice_patterns:
                if re.search(pattern, row_text, re.IGNORECASE):
                    logger.info(f"✅ ZNALEZIONO FAKTURĘ z odniesieniem do proformy: {row_lp}")
                    logger.info(f"   Pattern: {pattern}")
                    logger.info(f"   Kontrahent: {row_kontrahent} vs {kontrahent}")
                    logger.info(f"   Kwota: {row_brutto} vs {kwota}")
                    
                    # Sprawdź zgodność kontrahenta i kwoty
                    if (kontrahent.lower() in row_kontrahent.lower() or row_kontrahent.lower() in kontrahent.lower()):
                        if abs(row_brutto - kwota) <= (kwota * 0.05):  # ±5% tolerancja
                            return {
                                'lp': row_lp,
                                'kontrahent': row_kontrahent,
                                'kwota': row_brutto,
                                'row_index': i + 2,
                                'match_reason': f'Odniesienie do proformy {proforma_number}'
                            }
            
            # Fallback: sprawdź podobieństwo bez wzorca tekstowego
            if proforma_date and row_data_wystawienia:
                try:
                    from datetime import datetime
                    if isinstance(proforma_date, str):
                        proforma_date_obj = datetime.strptime(proforma_date, '%Y-%m-%d')
                    else:
                        proforma_date_obj = proforma_date
                        
                    if row_data_wystawienia:
                        invoice_date = datetime.strptime(row_data_wystawienia, '%Y-%m-%d')
                        date_diff = (invoice_date - proforma_date_obj).days
                        
                        # Faktura 0-60 dni PO proformie + zgodność kontrahenta i kwoty
                        if (kontrahent.lower() in row_kontrahent.lower() or row_kontrahent.lower() in kontrahent.lower()):
                            if abs(row_brutto - kwota) <= (kwota * 0.05):
                                if 0 <= date_diff <= 60:
                                    logger.info(f"✅ FALLBACK: Znaleziono fakturę po podobieństwie: {row_lp}")
                                    return {
                                        'lp': row_lp,
                                        'kontrahent': row_kontrahent,
                                        'kwota': row_brutto,
                                        'row_index': i + 2,
                                        'match_reason': f'Podobieństwo (kontrahent+kwota+data: +{date_diff}dni)'
                                    }
                except (ValueError, AttributeError):
                    pass
        
        logger.info(f"❌ Przeszukano {invoices_found} faktur, nie znaleziono pasującej dla proformy {proforma_number}")
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd detect existing invoice: {str(e)}")
        return None


def update_proforma_status(row_index=None, new_status="Zastąpiona", zero_amounts=True, proforma_lp=None):
    """🆕 Aktualizuje status proformy i zeruje kwoty
    🔧 FIXED: Używa LP zamiast row_index aby uniknąć problemów z przesuwaniem wierszy"""
    try:
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            return False
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # 🔧 FIXED: Jeśli podano proforma_lp, znajdź aktualny row_index
        if proforma_lp and not row_index:
            logger.info(f"🔍 Szukam aktualnej pozycji proformy LP: {proforma_lp}")
            result = service.spreadsheets().values().get(
                spreadsheetId=SPREADSHEET_ID, 
                range='A2:L1000'
            ).execute()
            values = result.get('values', [])
            
            for i, row in enumerate(values):
                if len(row) >= 2:
                    row_lp = row[0] if len(row) > 0 else ""  # Kolumna A (LP)
                    row_typ = row[1] if len(row) > 1 else ""  # Kolumna B (Typ)
                    
                    if row_lp == proforma_lp and row_typ == "Proforma":
                        row_index = i + 2  # +2 bo start od A2
                        logger.info(f"✅ Znaleziono proformę {proforma_lp} w wierszu {row_index}")
                        break
            
            if not row_index:
                logger.error(f"❌ Nie znaleziono proformy LP: {proforma_lp}")
                return False
        
        if not row_index:
            logger.error("❌ Brak row_index i proforma_lp!")
            return False
        
        logger.info(f"🔧 Aktualizuję proformę w wierszu {row_index}: status='{new_status}', zero_amounts={zero_amounts}")
        
        updates = []
        
        # Aktualizuj status (kolumna L)
        updates.append({
            'range': f'L{row_index}',
            'values': [[new_status]]
        })
        
        # Opcjonalnie wyzeruj kwoty
        if zero_amounts:
            # Netto (H), VAT (I), Brutto (J)
            updates.extend([
                {'range': f'H{row_index}', 'values': [[0]]},
                {'range': f'I{row_index}', 'values': [[0]]},
                {'range': f'J{row_index}', 'values': [[0]]}
            ])
        
        # Wykonaj batch update
        body = {
            'valueInputOption': 'RAW',
            'data': updates
        }
        
        service.spreadsheets().values().batchUpdate(
            spreadsheetId=SPREADSHEET_ID,
            body=body
        ).execute()
        
        logger.info(f"✅ Zaktualizowano proformę w wierszu {row_index}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Błąd update proforma: {str(e)}")
        return False


def add_proforma_as_paid(invoice_data, proforma_number, existing_invoice):
    """🆕 Dodaje proformę jako opłaconą z kwotami 0"""
    try:
        logger.info(f"💰 === DODAJĘ PROFORMĘ JAKO OPŁACONĄ ===")
        logger.info(f"💰 Proforma nr: {proforma_number}")
        logger.info(f"💰 Powiązana faktura LP: {existing_invoice['lp']}")
        
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            return False
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Pobierz kolejny LP
        new_lp = get_next_lp_v105()
        
        # Przygotuj dane proformy z kwotami 0 (v1.05 struktura)
        row_data = [
            new_lp,                                          # A - LP
            "Proforma",                                     # B - Typ
            convert_date_format(datetime.now().strftime('%Y-%m-%d')),  # C - Data dodania
            convert_date_format(invoice_data.get('data_wystawienia', '')),  # D - Data wystawienia
            proforma_number,                                # E - Numer faktury (numer proformy)
            invoice_data.get('kontrahent', ''),             # F - Kontrahent
            invoice_data.get('przedmiot', ''),              # G - Przedmiot
            0.0,                                           # H - Netto (0)
            0.0,                                           # I - VAT (0)
            0.0,                                           # J - Brutto (0)
            False,                                         # K - Weryfikacja
            "Opłacona",                                    # L - Status płatności (Opłacona!)
            convert_date_format(invoice_data.get('termin_platnosci', '')),  # M - Termin płatności
            invoice_data.get('typ_kosztu', ''),            # N - Typ kosztu
            invoice_data.get('kategoria', ''),             # O - Kategoria
            invoice_data.get('lokal', ''),                 # P - Lokal
            invoice_data.get('numer_konta', ''),           # Q - Konto
            invoice_data.get('nip', ''),                   # R - NIP
            '',                                            # S - Drive link
            'PLN',                                         # T - Waluta
            1.0,                                           # U - Kurs
            invoice_data.get('dodane_przez', 'System'),    # V - Dodane przez
        ]
        
        # Znajdź pierwszy pusty wiersz
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID,
            range='A:A'
        ).execute()
        
        values = result.get('values', [])
        next_row = len(values) + 1
        
        # Dodaj dane
        range_name = f'A{next_row}:V{next_row}'
        body = {'values': [row_data]}
        
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=range_name,
            valueInputOption='RAW',
            body=body
        ).execute()
        
        logger.info(f"✅ Proforma dodana jako opłacona: LP {new_lp} w wierszu {next_row}")
        logger.info(f"✅ Kwoty: 0.00 PLN (wszystkie), Status: Opłacona")
        logger.info(f"✅ Uwagi: Proforma opłacona przez fakturę LP{existing_invoice['lp']}")
        
        return {
            'success': True,
            'lp': new_lp,
            'row': next_row,
            'message': f"Proforma nr {proforma_number} dodana jako opłacona (powiązana z fakturą LP{existing_invoice['lp']})"
        }
        
    except Exception as e:
        logger.error(f"❌ Błąd dodawania proformy jako opłaconej: {str(e)}")
        return False

# ==================== FUNKCJE POMOCNICZE ====================

        # 🔧 FIX: METODA 3 - Szukaj polskiego formatu konta (26 cyfr bez PL)
        polish_pattern = r'(\d{2})\s+(\d{4})\s+(\d{4})\s+(\d{4})\s+(\d{4})\s+(\d{4})\s+(\d{4})'
        polish_match = re.search(polish_pattern, text)
        if polish_match:
            account_digits = ''.join(polish_match.groups())
            if len(account_digits) == 26:
                polish_account = 'PL' + account_digits
                logger.info(f"✅ Znaleziono polskie konto: {polish_account}")
                return polish_account

        logger.warning("⚠️ Nie znaleziono numeru konta")
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd szukania konta: {str(e)}")
        return None


def save_to_google_sheets_v105(invoice_data, user_id=None):
    """🆕 v1.05 - Zapisuje dane do Google Sheets z nową strukturą + waluty"""
    try:
        # 🆕 HYBRID SAVE: Najpierw zapisz do lokalnej bazy danych
        from services.database_service import get_database_service
        db_service = get_database_service()
        
        # Przygotuj dane dla bazy (dopasuj nazwy pól)
        db_data = invoice_data.copy()
        if 'brutto' in db_data and 'kwota_brutto' not in db_data:
            db_data['kwota_brutto'] = db_data['brutto']
        
        # Zapisz do lokalnej bazy
        logger.info(f"🔍 PRÓBA ZAPISU DO SQLITE: LP={db_data.get('lp')}, kontrahent={db_data.get('kontrahent')}")
        db_success, db_message = db_service.save_invoice(db_data, user_id)
        if not db_success:
            logger.error(f"❌ BŁĄD ZAPISU DO SQLITE: {db_message}")
            logger.error(f"❌ Dane które próbowano zapisać: {db_data}")
            # NIE przerywaj - kontynuuj zapis do Google Sheets jako backup
        else:
            logger.info(f"✅ SUKCES ZAPISU DO SQLITE: LP={db_data.get('lp')}")
        
        # Kontynuuj zapis do Google Sheets
        credentials_path = GOOGLE_CREDENTIALS_PATH
        
        if not os.path.exists(credentials_path):
            return False, "Brak konfiguracji Google Sheets"
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # 🔧 FIX: Konwertuj daty z YYYY-MM-DD na DD/MM/YYYY dla Google Sheets
        def convert_date_format(date_str):
            """Konwertuje datę z YYYY-MM-DD na DD/MM/YYYY"""
            if not date_str or date_str == '':
                return ''
            try:
                # Parse YYYY-MM-DD
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                # Format jako DD/MM/YYYY - Google Sheets rozpozna jako datę
                return date_obj.strftime('%d/%m/%Y')
            except ValueError:
                # Jeśli już jest w innym formacie lub błędny, zwróć bez zmian
                return date_str
        
        # v1.05 NOWA STRUKTURA Z TERMINEM PŁATNOŚCI + DODANE PRZEZ: 
        # LP | Typ | Data_dodania | Data_wystawienia | Numer | Kontrahent | Przedmiot | Netto | VAT | Brutto | Weryfikacja | Status | Potwierdzenie | Termin_płatności | Typ_kosztu | Kategoria | Lokal | Konto | NIP | Drive_link | Currency | Exchange_rate | Dodane_przez
        
        row_data = [
            invoice_data.get('lp', ''),                    # A - LP
            invoice_data.get('typ', 'Faktura'),            # B - Typ
            convert_date_format(invoice_data.get('data_dodania', '')),  # C - Data dodania (DD/MM/YYYY)
            convert_date_format(invoice_data.get('data_wystawienia', '')),  # D - Data wystawienia (DD/MM/YYYY)
            invoice_data.get('numer_faktury', ''),         # E - Numer faktury
            invoice_data.get('kontrahent', ''),            # F - Kontrahent
            invoice_data.get('przedmiot', ''),             # G - Przedmiot
            invoice_data.get('kwota_netto', ''),           # H - Netto
            invoice_data.get('vat', ''),                   # I - VAT
            invoice_data.get('brutto', ''),                # J - Brutto
            invoice_data.get('weryfikacja', False),        # K - Weryfikacja
            invoice_data.get('status_platnosci', 'Nieopłacona'),  # L - Status
            invoice_data.get('potwierdzenie', ''),         # M - Potwierdzenie
            convert_date_format(invoice_data.get('termin_platnosci', '')),  # N - Termin płatności (DD/MM/YYYY)
            invoice_data.get('typ_kosztu', ''),            # O - Typ kosztu (PRZESUNIĘTE)
            invoice_data.get('kategoria', ''),             # P - Kategoria (PRZESUNIĘTE)
            invoice_data.get('lokal', ''),                 # Q - Lokal (PRZESUNIĘTE)
            invoice_data.get('numer_konta', ''),           # R - Konto (PRZESUNIĘTE)
            invoice_data.get('nip', ''),                   # S - NIP (PRZESUNIĘTE)
            invoice_data.get('drive_link', ''),            # T - Drive link (PRZESUNIĘTE)
            invoice_data.get('currency', 'PLN'),           # U - Waluta (PRZESUNIĘTE)
            invoice_data.get('exchange_rate', 1.0),        # V - Kurs (PRZESUNIĘTE)
            invoice_data.get('dodane_przez', 'System'),    # W - Dodane przez
        ]
        
        # Insert na górze (najnowsze na początku)
        insert_request = {
            'requests': [{
                'insertRange': {
                    'range': {
                        'sheetId': 0,
                        'startRowIndex': 1,
                        'endRowIndex': 2
                    },
                    'shiftDimension': 'ROWS'
                }
            }]
        }
        
        service.spreadsheets().batchUpdate(
            spreadsheetId=SPREADSHEET_ID,
            body=insert_request
        ).execute()
        
        # Zapisz dane
        values_body = {'values': [row_data]}
        
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range='A2:W2',  # 🆕 v1.05 Rozszerzone do kolumny W (dodane przez)
            valueInputOption='USER_ENTERED',  # 🆕 USER_ENTERED rozpoznaje daty automatycznie
            body=values_body
        ).execute()
        
        # 🆕 EXPLICIT DATE FORMATTING - formatuj kolumny dat jako DATE
        format_request = {
            'requests': [{
                'repeatCell': {
                    'range': {
                        'sheetId': 0,
                        'startRowIndex': 1,  # Wiersz 2 (0-indexed)
                        'endRowIndex': 2,
                        'startColumnIndex': 2,  # Kolumna C (data dodania) - 0-indexed 
                        'endColumnIndex': 3    # Tylko kolumna C
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'numberFormat': {
                                'type': 'DATE',
                                'pattern': 'dd/mm/yyyy'
                            }
                        }
                    },
                    'fields': 'userEnteredFormat.numberFormat'
                }
            }, {
                'repeatCell': {
                    'range': {
                        'sheetId': 0,
                        'startRowIndex': 1,  # Wiersz 2 (0-indexed)
                        'endRowIndex': 2,
                        'startColumnIndex': 3,  # Kolumna D (data wystawienia) - 0-indexed
                        'endColumnIndex': 4    # Tylko kolumna D
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'numberFormat': {
                                'type': 'DATE',
                                'pattern': 'dd/mm/yyyy'
                            }
                        }
                    },
                    'fields': 'userEnteredFormat.numberFormat'
                }
            }, {
                'repeatCell': {
                    'range': {
                        'sheetId': 0,
                        'startRowIndex': 1,  # Wiersz 2 (0-indexed)
                        'endRowIndex': 2,
                        'startColumnIndex': 13,  # Kolumna N (termin płatności) - 0-indexed
                        'endColumnIndex': 14     # Tylko kolumna N
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'numberFormat': {
                                'type': 'DATE',
                                'pattern': 'dd/mm/yyyy'
                            }
                        }
                    },
                    'fields': 'userEnteredFormat.numberFormat'
                }
            }]
        }
        
        service.spreadsheets().batchUpdate(
            spreadsheetId=SPREADSHEET_ID,
            body=format_request
        ).execute()
        
        logger.info(f"✅ Zapisano do Google Sheets v1.05 (LP: {invoice_data.get('lp')}, {invoice_data.get('currency', 'PLN')})")
        
        # 🔄 HYBRYDOWY ZAPIS: Zapisz również do SQLite bazy danych
        try:
            db_service = get_database_service()
            sqlite_success, sqlite_message = db_service.save_invoice(invoice_data, user_id)
            
            if sqlite_success:
                logger.info(f"✅ Zapisano do SQLite (LP: {invoice_data.get('lp')})")
            else:
                logger.warning(f"⚠️ SQLite zapis nieudany: {sqlite_message}")
                # Nie przerywamy procesu - Google Sheets zapisane pomyślnie
                
        except Exception as sqlite_error:
            logger.error(f"❌ Błąd zapisu SQLite: {sqlite_error}")
            # Nie przerywamy procesu - Google Sheets zapisane pomyślnie
        
        return True, f"✅ Zapisano (LP: {invoice_data.get('lp')})"
        
    except Exception as e:
        logger.error(f"❌ Błąd Google Sheets v1.05: {str(e)}")
        return False, f"❌ Błąd: {str(e)}"


def get_next_lp():
    """Legacy wrapper"""
    return get_next_lp_v105()

def save_to_google_sheets(invoice_data):
    """Legacy wrapper - używa v1.05"""
    return save_to_google_sheets_v105(invoice_data)

def find_original_invoice_by_number(invoice_number: str) -> dict:
    """
    🔍 Wyszukuje oryginalną fakturę po numerze w Google Sheets
    Zwraca kategorie i lokal z oryginalnej faktury dla dziedziczenia w korekcie
    """
    try:
        if not invoice_number:
            return {'found': False}
        
        logger.info(f"🔍 Szukam oryginalnej faktury: {invoice_number}")
        
        # Pobierz wszystkie dane z arkusza
        service = initialize_sheets_service()
        range_name = 'A:U'  # v1.05 structure - do kolumny U
        
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=range_name
        ).execute()
        
        rows = result.get('values', [])
        if len(rows) <= 1:  # Tylko nagłówek lub brak danych
            logger.warning("📋 Brak danych w Google Sheets")
            return {'found': False}
        
        # Struktura v1.05: LP | Typ | Data_dodania | Data_wystawienia | Numer | Kontrahent | ...
        # Kolumna E (index 4) = Numer faktury
        # Kolumna O (index 14) = Kategoria  
        # Kolumna P (index 15) = Lokal
        
        header = rows[0] if rows else []
        logger.info(f"📋 Struktura arkusza: {len(header)} kolumn")
        
        # Różne formaty numerów do dopasowania
        normalized_search = invoice_number.upper().replace(' ', '').replace('-', '').replace('/', '')
        
        for i, row in enumerate(rows[1:], start=2):  # Pomijamy nagłówek, numerujemy od 2
            if len(row) <= 4:  # Brak kolumny z numerem
                continue
                
            row_invoice_number = row[4] if len(row) > 4 else ''  # Kolumna E
            
            if not row_invoice_number:
                continue
                
            # Normalizuj numer z arkusza dla porównania
            normalized_row = str(row_invoice_number).upper().replace(' ', '').replace('-', '').replace('/', '')
            
            # Sprawdź różne dopasowania
            if (normalized_search == normalized_row or 
                invoice_number.upper() in row_invoice_number.upper() or
                row_invoice_number.upper() in invoice_number.upper()):
                
                kategoria = row[14] if len(row) > 14 else ''  # Kolumna O
                lokal = row[15] if len(row) > 15 else ''      # Kolumna P
                kontrahent = row[5] if len(row) > 5 else ''   # Kolumna F
                
                logger.info(f"✅ Znaleziono oryginalną fakturę w wierszu {i}")
                logger.info(f"📋 Kontrahent: {kontrahent}")
                logger.info(f"📂 Kategoria: {kategoria}")
                logger.info(f"📍 Lokal: {lokal}")
                
                return {
                    'found': True,
                    'row': i,
                    'invoice_number': row_invoice_number,
                    'kontrahent': kontrahent,
                    'kategoria': kategoria,
                    'lokal': lokal,
                    'raw_row': row
                }
        
        logger.warning(f"❌ Nie znaleziono faktury: {invoice_number}")
        return {'found': False}
        
    except Exception as e:
        logger.error(f"❌ Błąd wyszukiwania faktury: {e}")
        return {'found': False, 'error': str(e)}

def update_drive_link_by_lp(lp, drive_link):
    """
    🔗 Aktualizuje link Google Drive dla faktury o danym LP
    """
    try:
        if not lp or not drive_link:
            return False, "Brak LP lub drive_link"
        
        logger.info(f"🔗 Aktualizuję Google Drive link dla LP: {lp}")
        
        # 🆕 HYBRID UPDATE: Najpierw zaktualizuj lokalną bazę danych
        from services.database_service import get_database_service
        db_service = get_database_service()
        
        # Znajdź fakturę po LP i zaktualizuj drive_link
        with db_service.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM faktury WHERE lp = ?", (lp,))
            result = cursor.fetchone()
            
            if result:
                invoice_id = result['id']
                update_success = db_service.update_invoice(
                    invoice_id=invoice_id,
                    updates={'drive_link': drive_link},
                    user_id='System'  # System update
                )
                if update_success:
                    logger.info(f"✅ Zaktualizowano drive_link w lokalnej bazie dla LP: {lp}")
                else:
                    logger.warning(f"⚠️ Nie udało się zaktualizować lokalnej bazy dla LP: {lp}")
            else:
                logger.warning(f"⚠️ Nie znaleziono faktury z LP {lp} w lokalnej bazie")
        
        credentials_path = GOOGLE_CREDENTIALS_PATH
        if not os.path.exists(credentials_path):
            return False, "Brak konfiguracji Google Sheets"
        
        credentials = Credentials.from_service_account_file(
            credentials_path, scopes=GOOGLE_SHEETS_SCOPES
        )
        service = build('sheets', 'v4', credentials=credentials)
        
        # Pobierz wszystkie dane z arkusza (kolumna A dla LP)
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, 
            range='A:S'  # Do kolumny S (Drive link)
        ).execute()
        
        values = result.get('values', [])
        
        # Znajdź wiersz z danym LP
        row_index = None
        for i, row in enumerate(values):
            if len(row) > 0 and str(row[0]).strip() == str(lp).strip():
                row_index = i + 1  # +1 bo Google Sheets numeruje od 1
                logger.info(f"✅ Znaleziono LP {lp} w wierszu {row_index}")
                break
        
        if not row_index:
            logger.warning(f"❌ Nie znaleziono LP: {lp}")
            return False, f"Nie znaleziono faktury z LP: {lp}"
        
        # Aktualizuj kolumnę S (Drive link) - indeks 18 (S = 19 - 1)
        update_range = f'S{row_index}'
        values_body = {'values': [[drive_link]]}
        
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=update_range,
            valueInputOption='USER_ENTERED',
            body=values_body
        ).execute()
        
        logger.info(f"✅ Zaktualizowano Google Drive link dla LP {lp}")
        return True, "Google Drive link zaktualizowany"
        
    except Exception as e:
        logger.error(f"❌ Błąd aktualizacji drive_link: {e}")
        return False, f"Błąd aktualizacji: {str(e)}"
