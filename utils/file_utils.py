# utils/file_utils.py
import os
import shutil
import logging
from datetime import datetime, timedelta
import tempfile
import re
from config.settings import ARCHIVE_FOLDER

logger = logging.getLogger(__name__)

def archive_file(original_file, document_type, result_data=None):
    """
    🔧 v1.05 FIX - Archiwizuje plik w folderze /opt/faktury-app/archive/ ze zmienioną nazwą
    
    Args:
        original_file: ścieżka do oryginalnego pliku lub file object
        document_type: 'invoice' lub 'payroll'
        result_data: dict z danymi dokumentu
    
    Returns:
        str: ścieżka do zarchiwizowanego pliku
    """
    try:
        # 🔧 SERENA FIX: Zachowaj oryginalne rozszerzenie pliku
        if hasattr(original_file, 'name'):
            # File object with filename
            original_extension = os.path.splitext(original_file.name)[1].lower()
        elif isinstance(original_file, str):
            # String path
            original_extension = os.path.splitext(original_file)[1].lower()
        else:
            original_extension = '.pdf'  # fallback
        
        if not original_extension:
            original_extension = '.pdf'  # fallback dla plików bez rozszerzenia
        
        # Nowy format: LP_kontrahent_kwota.{original_extension}
        
        if document_type == 'invoice' and result_data:
            # Faktura: LP_kontrahent_kwota.original_extension (np. 25-00001_WILD_MOOSE_10480zl.heic)
            lp = result_data.get('lp', 'NIEZNANE-LP')
            kontrahent = result_data.get('kontrahent', 'NIEZNANY')
            kontrahent = re.sub(r'[^\w\s-]', '', kontrahent)[:25]  # Zwiększony limit do 25 znaków
            kontrahent = kontrahent.replace(' ', '_')
            
            brutto = result_data.get('brutto', 0)
            if isinstance(brutto, (int, float)) and brutto > 0:
                # 🔧 FIX: Zachowaj grosze w nazwie pliku
                kwota_str = f"{brutto:.2f}zl".replace('.', '_')
            else:
                kwota_str = "0_00zl"
            
            filename = f"{lp}_{kontrahent}_{kwota_str}{original_extension}"
            
        elif document_type == 'payroll' and result_data:
            # Rachunek kadrowy: LP_kontrahent_kwota.pdf (podobnie jak faktury)
            entries = result_data.get('entries', [])
            if entries and len(entries) > 0:
                # Użyj danych pierwszej osoby
                first_entry = entries[0]
                lp = first_entry.get('lp', 'NIEZNANE-LP')
                kontrahent = first_entry.get('kontrahent', 'NIEZNANY')
                kontrahent = re.sub(r'[^\w\s-]', '', kontrahent)[:25]
                kontrahent = kontrahent.replace(' ', '_')
                brutto = first_entry.get('brutto', 0)
                if isinstance(brutto, (int, float)) and brutto > 0:
                    # 🔧 FIX: Zachowaj grosze w nazwie pliku
                    kwota_str = f"{brutto:.2f}zl".replace('.', '_')
                else:
                    kwota_str = "0_00zl"
                filename = f"{lp}_{kontrahent}_{kwota_str}{original_extension}"
            else:
                # Fallback jeśli brak entries
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"{timestamp}_PAYROLL_NIEZNANY{original_extension}"
            
        else:
            # Fallback: timestamp_DOKUMENT.original_extension
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_DOKUMENT{original_extension}"
        
        # Ścieżka docelowa
        archive_path = os.path.join(ARCHIVE_FOLDER, filename)
        
        # 🔧 SPRAWDŹ CZY FOLDER ISTNIEJE
        if not os.path.exists(ARCHIVE_FOLDER):
            os.makedirs(ARCHIVE_FOLDER, exist_ok=True)
            logger.info(f"📁 Utworzono folder archiwum: {ARCHIVE_FOLDER}")
        
        # Kopiuj plik
        if hasattr(original_file, 'seek'):
            # File object
            original_file.seek(0)
            with open(archive_path, 'wb') as dest_file:
                dest_file.write(original_file.read())
        else:
            # Ścieżka do pliku
            if os.path.exists(original_file):
                shutil.copy2(original_file, archive_path)
            else:
                logger.warning(f"⚠️ Plik źródłowy nie istnieje: {original_file}")
                return None
        
        logger.info(f"📁 Zarchiwizowano: {filename}")
        return archive_path
        
    except Exception as e:
        logger.error(f"❌ Błąd archiwizacji: {str(e)}")
        return None

def get_archive_stats():
    """Zwraca statystyki archiwum"""
    try:
        if not os.path.exists(ARCHIVE_FOLDER):
            return {'total_files': 0, 'total_size_mb': 0}
        
        total_files = 0
        total_size = 0
        
        for filename in os.listdir(ARCHIVE_FOLDER):
            # 🔧 SERENA FIX: Sprawdź wszystkie typy plików, nie tylko PDF
            if any(filename.lower().endswith(ext) for ext in ['.pdf', '.jpg', '.jpeg', '.png', '.heic']):
                filepath = os.path.join(ARCHIVE_FOLDER, filename)
                if os.path.isfile(filepath):
                    total_files += 1
                    total_size += os.path.getsize(filepath)
        
        return {
            'total_files': total_files,
            'total_size_mb': round(total_size / (1024 * 1024), 2)
        }
        
    except Exception as e:
        logger.error(f"❌ Błąd statystyk archiwum: {str(e)}")
        return {'total_files': 0, 'total_size_mb': 0}

def cleanup_temp_files(file_paths):
    """🔧 v1.05 - Czyści tymczasowe pliki PO upload do Google Drive"""
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.unlink(file_path)
                logger.info(f"🗑️ Usunięto temp plik: {file_path}")
        except Exception as e:
            logger.warning(f"⚠️ Nie udało się usunąć {file_path}: {str(e)}")

def schedule_file_cleanup():
    """🆕 v1.05 - Scheduled cleanup starych plików tymczasowych"""
    try:
        from config.settings import UPLOAD_FOLDER
        
        # Usuń pliki tymczasowe starsze niż 24h
        temp_dirs = [tempfile.gettempdir(), UPLOAD_FOLDER]
        
        for temp_dir in temp_dirs:
            if not os.path.exists(temp_dir):
                continue
                
            for filename in os.listdir(temp_dir):
                # 🔧 SERENA FIX: Czyść wszystkie typy dokumentów, nie tylko PDF
                is_document = any(filename.lower().endswith(ext) for ext in ['.pdf', '.jpg', '.jpeg', '.png', '.heic'])
                if is_document or filename.startswith('tmp'):
                    filepath = os.path.join(temp_dir, filename)
                    
                    if os.path.isfile(filepath):
                        # Sprawdź wiek pliku
                        file_age = datetime.now() - datetime.fromtimestamp(os.path.getmtime(filepath))
                        
                        if file_age > timedelta(hours=24):
                            try:
                                os.unlink(filepath)
                                logger.info(f"🧹 Usunięto stary plik: {filename}")
                            except Exception:
                                pass
        
        logger.info("🧹 Scheduled cleanup zakończony")
        
    except Exception as e:
        logger.error(f"❌ Błąd scheduled cleanup: {str(e)}")

def allowed_file(filename):
    """Sprawdza czy plik ma dozwolone rozszerzenie"""
    from config.settings import ALLOWED_EXTENSIONS
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_size_mb(file_path):
    """Zwraca rozmiar pliku w MB"""
    try:
        if os.path.exists(file_path):
            size_bytes = os.path.getsize(file_path)
            return round(size_bytes / (1024 * 1024), 2)
        return 0
    except Exception as e:
        logger.error(f"❌ Błąd sprawdzania rozmiaru: {str(e)}")
        return 0

def ensure_directory_exists(directory_path):
    """Upewnia się że folder istnieje"""
    try:
        if not os.path.exists(directory_path):
            os.makedirs(directory_path, exist_ok=True)
            logger.info(f"📁 Utworzono folder: {directory_path}")
            return True
        return True
    except Exception as e:
        logger.error(f"❌ Błąd tworzenia folderu {directory_path}: {str(e)}")
        return False
