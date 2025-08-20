# services/google_drive.py
# 🆕 v1.05 GOOGLE DRIVE SERVICE + UPLOAD FIX 📁
# Automatyczna archiwizacja dokumentów z kontrolą uprawnień

import logging
import os
import re
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from config.settings import (
    GOOGLE_DRIVE_FOLDER_ID, GOOGLE_DRIVE_SCOPES, GOOGLE_CREDENTIALS_PATH
)

logger = logging.getLogger(__name__)

def initialize_google_drive():
    """Inicjalizuje Google Drive API z error handling"""
    try:
        if not os.path.exists(GOOGLE_CREDENTIALS_PATH):
            logger.warning("❌ Brak Google credentials")
            return None
        
        credentials = Credentials.from_service_account_file(
            GOOGLE_CREDENTIALS_PATH, 
            scopes=GOOGLE_DRIVE_SCOPES
        )
        
        drive_service = build('drive', 'v3', credentials=credentials)
        
        # 🔧 FIX: Test połączenia z folderem (wspiera dyski współdzielone)
        try:
            folder_info = drive_service.files().get(
                fileId=GOOGLE_DRIVE_FOLDER_ID,
                supportsAllDrives=True  # 🆕 Obsługa dysków współdzielonych
            ).execute()
            logger.info(f"✅ Google Drive OK! Folder: {folder_info.get('name')}")
        except Exception as folder_error:
            logger.error(f"❌ Błąd dostępu do folderu {GOOGLE_DRIVE_FOLDER_ID}: {folder_error}")
            return None
        
        return drive_service
        
    except Exception as e:
        logger.error(f"❌ Błąd Google Drive init: {str(e)}")
        return None

def get_drive_service():
    """Alias dla initialize_google_drive() - dla kompatybilności z workflow"""
    return initialize_google_drive()

def upload_to_google_drive(file_path, lp_number, kontrahent, kwota_brutto):
    """🔧 v1.06 FIX - Upload pliku do Google Drive z nazwą opartą na danych zatwierdzonych przez użytkownika"""
    try:
        logger.info(f"📁 Rozpoczynam upload: {file_path}")
        
        drive_service = initialize_google_drive()
        if not drive_service:
            return None, "Google Drive nie jest dostępny"
        
        # Sprawdź czy plik istnieje
        if not os.path.exists(file_path):
            logger.error(f"❌ Plik nie istnieje: {file_path}")
            return None, f"Plik nie istnieje: {file_path}"
        
        file_size = os.path.getsize(file_path)
        logger.info(f"📄 Rozmiar pliku: {file_size} bajtów")
        
        # Czyść nazwę kontrahenta dla nazwy pliku - lepsze oczyszczanie
        clean_kontrahent = re.sub(r'[^\w\s\-ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]', '', kontrahent)  # Zachowaj polskie znaki
        clean_kontrahent = clean_kontrahent.strip()[:35]  # Zwiększ limit znaków
        clean_kontrahent = re.sub(r'\s+', '_', clean_kontrahent)  # Zamień wielokrotne spacje na pojedyncze podkreślenia
        
        # Jeśli kontrahent jest pusty po oczyszczeniu
        if not clean_kontrahent:
            clean_kontrahent = "NIEZNANY_KONTRAHENT"
        
        # 🔧 SERENA FIX: Zachowaj oryginalne rozszerzenie pliku
        original_extension = os.path.splitext(file_path)[1].lower()
        # ❌ USUNIĘTO: Nie zmieniaj rozszerzenia na .pdf dla JPG/HEIC plików!
        # Original bug: if not original_extension: original_extension = '.pdf'
        
        # Format nazwy: 25-00001_KONTRAHENT_1230zl.pdf (z oryginalnym rozszerzeniem)
        if isinstance(kwota_brutto, (int, float)) and kwota_brutto > 0:
            kwota_str = f"{kwota_brutto:.0f}zl"
        else:
            kwota_str = "0zl"
        
        new_filename = f"{lp_number}_{clean_kontrahent}_{kwota_str}{original_extension}"
        logger.info(f"📝 Nowa nazwa pliku: {new_filename}")
        logger.info(f"📊 Użyte dane: LP={lp_number}, Kontrahent='{kontrahent}' -> '{clean_kontrahent}', Kwota brutto={kwota_brutto}")
        
        # 🔧 FIX: Sprawdź uprawnienia do folderu
        try:
            folder_perms = drive_service.permissions().list(
                fileId=GOOGLE_DRIVE_FOLDER_ID,
                supportsAllDrives=True  # 🆕 Obsługa dysków współdzielonych
            ).execute()
            logger.info(f"🔒 Uprawnienia folderu: {len(folder_perms.get('permissions', []))} pozycji")
        except Exception as perm_error:
            logger.warning(f"⚠️ Nie można sprawdzić uprawnień: {perm_error}")
        
        # Metadata pliku z poprawkami
        file_metadata = {
            'name': new_filename,
            'parents': [GOOGLE_DRIVE_FOLDER_ID],
            'description': f'Faktura LP {lp_number} - {kontrahent} - {kwota_str}'
        }
        
        logger.info(f"📋 Metadata: {file_metadata}")
        
        # 🔧 v1.46.10: Prawidłowy mimetype na podstawie rozszerzenia
        import os
        original_extension = os.path.splitext(file_path)[1].lower()
        
        mimetype_mapping = {
            '.pdf': 'application/pdf',
            '.jpg': 'image/jpeg', 
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.heic': 'image/heic',
            '.heif': 'image/heif'
        }
        
        correct_mimetype = mimetype_mapping.get(original_extension, 'application/pdf')
        logger.info(f"📋 Detected extension: {original_extension} → mimetype: {correct_mimetype}")
        
        try:
            media = MediaFileUpload(
                file_path, 
                mimetype=correct_mimetype,
                resumable=True  # 🆕 Dodano resumable upload
            )
            logger.info("📤 MediaFileUpload utworzony")
        except Exception as media_error:
            logger.error(f"❌ Błąd MediaFileUpload: {media_error}")
            return None, f"Błąd przygotowania upload: {media_error}"
        
        # Upload pliku z większym timeout
        try:
            logger.info("🚀 Rozpoczynam upload...")
            uploaded_file = drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id,name,webViewLink,parents',  # 🆕 Dodano parents do sprawdzenia
                supportsAllDrives=True  # 🆕 Obsługa dysków współdzielonych
            ).execute()
            
            file_id = uploaded_file.get('id')
            file_name = uploaded_file.get('name')
            file_link = uploaded_file.get('webViewLink')
            file_parents = uploaded_file.get('parents', [])
            
            logger.info(f"✅ Upload sukces! ID: {file_id}")
            logger.info(f"📂 Nazwa: {file_name}")
            logger.info(f"👨‍👩‍👧‍👦 Parents: {file_parents}")
            logger.info(f"🔗 Link: {file_link}")
            
            # 🔧 FIX: Sprawdź czy plik rzeczywiście jest w folderze
            if GOOGLE_DRIVE_FOLDER_ID in file_parents:
                logger.info("✅ Plik poprawnie umieszczony w folderze!")
            else:
                logger.warning(f"⚠️ Plik może nie być w docelowym folderze. Expected: {GOOGLE_DRIVE_FOLDER_ID}, Got: {file_parents}")
            
            return file_link, f"✅ Uploaded: {new_filename}"
            
        except Exception as upload_error:
            logger.error(f"❌ Błąd upload: {upload_error}")
            return None, f"❌ Upload failed: {str(upload_error)}"
        
    except Exception as e:
        logger.error(f"❌ Błąd upload Drive: {str(e)}")
        return None, f"❌ Błąd: {str(e)}"

def test_google_drive_connection():
    """🧪 Test funkcja do diagnostyki Google Drive"""
    try:
        logger.info("🧪 Test Google Drive connection...")
        
        drive_service = initialize_google_drive()
        if not drive_service:
            return False, "Nie udało się zainicjalizować Drive service"
        
        # Test 1: Sprawdź folder docelowy
        try:
            folder_info = drive_service.files().get(
                fileId=GOOGLE_DRIVE_FOLDER_ID,
                fields='id,name,parents,permissions',
                supportsAllDrives=True  # 🆕 Obsługa dysków współdzielonych
            ).execute()
            
            logger.info(f"✅ Folder exists: {folder_info.get('name')}")
            logger.info(f"📁 Folder ID: {folder_info.get('id')}")
            logger.info(f"👨‍👩‍👧‍👦 Parents: {folder_info.get('parents', [])}")
            
        except Exception as folder_error:
            return False, f"Błąd dostępu do folderu: {folder_error}"
        
        # Test 2: Lista plików w folderze (ostatnie 5)
        try:
            files_result = drive_service.files().list(
                q=f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents",
                pageSize=5,
                fields="files(id,name,createdTime)",
                supportsAllDrives=True,  # 🆕 Obsługa dysków współdzielonych
                includeItemsFromAllDrives=True  # 🆕 Pokaż pliki z dysków współdzielonych
            ).execute()
            
            files = files_result.get('files', [])
            logger.info(f"📋 Plików w folderze: {len(files)}")
            
            for file_info in files[:3]:
                logger.info(f"  📄 {file_info.get('name')} (ID: {file_info.get('id')})")
            
        except Exception as list_error:
            logger.warning(f"⚠️ Nie można listować plików: {list_error}")
        
        return True, "Google Drive connection OK"
        
    except Exception as e:
        return False, f"Test failed: {str(e)}"

def get_drive_folder_stats():
    """📊 Statystyki folderu Google Drive"""
    try:
        drive_service = initialize_google_drive()
        if not drive_service:
            return None
        
        # Lista wszystkich plików w folderze
        files_result = drive_service.files().list(
            q=f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents",
            fields="files(id,name,size,createdTime,mimeType)",
            supportsAllDrives=True,  # 🆕 Obsługa dysków współdzielonych
            includeItemsFromAllDrives=True  # 🆕 Pokaż pliki z dysków współdzielonych
        ).execute()
        
        files = files_result.get('files', [])
        
        total_files = len(files)
        total_size = 0
        pdf_count = 0
        
        for file_info in files:
            if file_info.get('size'):
                total_size += int(file_info.get('size', 0))
            if file_info.get('mimeType') == 'application/pdf':
                pdf_count += 1
        
        return {
            'total_files': total_files,
            'pdf_files': pdf_count,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'folder_id': GOOGLE_DRIVE_FOLDER_ID
        }
        
    except Exception as e:
        logger.error(f"❌ Błąd stats: {str(e)}")
        return None
