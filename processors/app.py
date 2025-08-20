#!/usr/bin/env python3
# 🚀 SYSTEM ANALIZY FAKTUR v1.08 - Pamięć Kontrahentów
# Only Flask routes - all logic in modules  
# Date: 15 listopada 2024 - Inteligentna pamięć kontrahentów

import logging
import os
import tempfile
import shutil
import zipfile
from datetime import datetime
from flask import Flask, request, render_template, jsonify, send_file, abort, Response
import json
import time

import threading

# Configuration
from config.settings import (
    OPENAI_API_KEY, UPLOAD_FOLDER, ARCHIVE_FOLDER, 
    LOKALE, KATEGORIE, TYP_DOKUMENTU_OPTIONS, TYP_KOSZTU_OPTIONS,
    STATUS_PLATNOSCI_OPTIONS, SUPPORTED_CURRENCIES, MAX_FILE_SIZE,
    MAX_SINGLE_FILE_SIZE, PAYROLL_BANK_ACCOUNTS_FILE
)

# Services
from services.currency_service import get_exchange_rate
from services.google_drive import upload_to_google_drive, initialize_google_drive
from services.google_sheets import save_to_google_sheets_v105, get_next_lp_v105, update_proforma_status
from services.openai_service import analyze_invoice_with_ai

# Processors  
from processors.pdf_processor import extract_text_from_pdf, extract_text_from_document, split_pdf_by_pages, extract_files_from_zip, is_single_multi_page_document, is_image_file
from processors.invoice_processor import process_single_document
from processors.payroll_processor import (
    process_payroll_document, prepare_payroll_data_for_sheets,
    get_bank_account_for_person, save_bank_account_for_person
)

# Utils
from utils.file_utils import (
    archive_file, get_archive_stats, cleanup_temp_files, 
    schedule_file_cleanup
)
from utils.text_utils import save_kontrahent_learning  # 🆕 NOWY: System uczący się

# Flask app setup
app = Flask(__name__)
app.secret_key = 'faktury-produkcja-2025-secret-key'
logger = logging.getLogger(__name__)

# Create directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(ARCHIVE_FOLDER, exist_ok=True)

# ==================== PROGRESS TRACKING ====================
# Dla Server-Sent Events progress updates

# ==================== FILE HELPERS ====================

ALLOWED_EXTENSIONS = {'pdf', 'zip', 'jpg', 'jpeg', 'png', 'heic'}
MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB dla obrazów

def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ==================== BATCH PROCESSING HELPERS ====================

def fix_batch_lp_duplicates(results):
    """🆕 FIX: Naprawia duplikaty LP w batch processing - każda faktura dostaje unikatowy LP"""
    try:
        logger.info(f"🆕 === NAPRAWKA LP BATCH: {len(results)} dokumentów ===")
        logger.info(f"🆕 Problem: Wszystkie faktury w batch mają ten sam LP")
        logger.info(f"🆕 Rozwiązanie: Przypisz unikalne LP kolejno")
        
        # Filtruj tylko faktury (nie payroll)
        invoices = [r for r in results if r.get('success') and r.get('type') == 'invoice']
        
        if len(invoices) <= 1:
            logger.info(f"🆕 Brak potrzeby naprawy - {len(invoices)} faktury")
            return
        
        # Pobierz bazowy LP
        base_lp = get_next_lp_v105()
        logger.info(f"🆕 Bazowy LP: {base_lp}")
        
        # Parsuj bazowy LP (format: 25-00123)
        try:
            year_part, number_part = base_lp.split('-')
            base_number = int(number_part)
        except (ValueError, AttributeError):
            logger.error(f"❌ Błędny format LP: {base_lp}")
            return
        
        # Przypisz unikalny LP każdej fakturze
        for i, invoice in enumerate(invoices):
            new_number = base_number + i
            new_lp = f"{year_part}-{new_number:05d}"
            
            # Zaktualizuj LP w danych faktury
            if 'data' in invoice:
                old_lp = invoice['data'].get('lp', 'UNKNOWN')
                invoice['data']['lp'] = new_lp
                logger.info(f"🆕 Faktura {i+1}: {old_lp} → {new_lp} ({invoice.get('filename', 'unknown')})")
        
        logger.info(f"✅ Naprawiono LP dla {len(invoices)} faktur w batch")
        
    except Exception as e:
        logger.error(f"❌ Błąd naprawy LP batch: {str(e)}")
        # Nie blokuj procesu - to tylko poprawa LP

# ==================== SYSTEM MEMORY v1.10 ====================
# Import SystemMemory dla persystentnych kategorii/lokali
from services.system_memory import get_system_memory

# ==================== FLASK ROUTES ====================

@app.route('/')
def index():
    """Główna strona"""
    return render_template('index.html', 
                         lokale=LOKALE, 
                         kategorie=KATEGORIE,
                         typ_dokumentu_options=TYP_DOKUMENTU_OPTIONS,
                         typ_kosztu_options=TYP_KOSZTU_OPTIONS,
                         status_platnosci_options=STATUS_PLATNOSCI_OPTIONS,
                         supported_currencies=SUPPORTED_CURRENCIES)

@app.route('/upload', methods=['POST'])
def upload_file():
    """GŁÓWNY ENDPOINT v1.08"""
    logger.info("🚀 === UPLOAD v1.08 ===")
    
    if 'file' not in request.files and 'files' not in request.files:
        return jsonify({'error': 'Brak pliku'}), 400
    
    # Multiple files
    if 'files' in request.files:
        files = request.files.getlist('files')
        if not files or all(f.filename == '' for f in files):
            return jsonify({'error': 'Nie wybrano plików'}), 400
        
        return process_multiple_files(files)
    
    # Single file
    else:
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'Nie wybrano pliku'}), 400
        
        return process_single_file(file)

def process_single_file(file):
    """Przetwarza pojedynczy plik"""
    try:
        if not allowed_file(file.filename):
            return jsonify({'error': 'Nieprawidłowy format - dozwolone: PDF, ZIP, JPG, PNG, HEIC'}), 400
        
        file.seek(0, os.SEEK_END)
        file_length = file.tell()
        file.seek(0)
        
        # Sprawdź limit rozmiaru - 10MB dla obrazów
        is_image = is_image_file(file.filename)
        size_limit = MAX_IMAGE_SIZE if is_image else MAX_FILE_SIZE
        
        if file_length > size_limit:
            size_mb = size_limit // 1024 // 1024
            return jsonify({'error': f'Plik za duży (max {size_mb}MB)'}), 400
        
        documents_to_process = []
        temp_files = []
        
        if file.filename.lower().endswith('.zip'):
            extracted_files, temp_dir = extract_files_from_zip(file)
            if not extracted_files:
                return jsonify({'error': 'Brak plików PDF w ZIP'}), 400
            documents_to_process = extracted_files
            temp_files.append(temp_dir)
            
        # Obsługa obrazów (JPG, PNG, HEIC)
        elif is_image_file(file.filename):
            logger.info(f"🖼️ Przetwarzanie obrazu: {file.filename}")
            
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
            file.seek(0)
            temp_file.write(file.read())
            temp_file.close()
            
            documents_to_process = [{
                'filename': file.filename,
                'filepath': temp_file.name,
                'original_file': file
            }]
            temp_files.append(temp_file.name)
            
        elif file.filename.lower().endswith('.pdf'):
            try:
                import PyPDF2
                file.seek(0)
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)
                
                if num_pages > 1:
                    # 🆕 NAPRAWKA: Sprawdź czy to JEDEN dokument czy WIELE
                    file.seek(0)
                    if is_single_multi_page_document(file):
                        # JEDEN dokument (np. 3-str. proforma) - NIE dziel!
                        logger.info(f"✅ Wielostronicowy dokument rozpoznany jako JEDEN - nie dzielę na strony")
                        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
                        file.seek(0)
                        temp_file.write(file.read())
                        temp_file.close()
                        
                        documents_to_process = [{
                            'filename': file.filename,
                            'filepath': temp_file.name,
                            'original_file': file
                        }]
                        temp_files.append(temp_file.name)
                    else:
                        # WIELE dokumentów - dziel na strony (logika dotychczasowa)
                        logger.info(f"📄 Wielostronicowy PDF - dzielę na {num_pages} osobnych dokumentów")
                        file.seek(0)
                        pages, temp_page_files = split_pdf_by_pages(file)
                        documents_to_process = pages
                        temp_files.extend(temp_page_files)
                else:
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
                    file.seek(0)
                    temp_file.write(file.read())
                    temp_file.close()
                    
                    documents_to_process = [{
                        'filename': file.filename,
                        'filepath': temp_file.name,
                        'original_file': file
                    }]
                    temp_files.append(temp_file.name)
                    
            except Exception as e:
                return jsonify({'error': f'Błąd analizy PDF: {str(e)}'}), 500
        
        # Przetwórz dokumenty
        results = []
        for doc in documents_to_process:
            result = process_single_document(
                doc['filepath'], 
                doc['filename'],
                original_file=doc.get('original_file')
            )
            results.append(result)
        
        # 🆕 FIX LP BATCH: Napraw duplikaty LP w batch processing
        # Problem: Każda faktura w batch wywołuje get_next_lp_v105() w tym samym czasie
        # Skutek: Wszystkie dostaną ten sam LP (np. 25-00123, 25-00123, 25-00123)
        # Rozwiązanie: Przypisz unikalne LP: 25-00123, 25-00124, 25-00125
        if len(results) > 1:
            fix_batch_lp_duplicates(results)
        
        if 'temp_dir' in locals():
            shutil.rmtree(temp_dir, ignore_errors=True)
        
        # Zwróć wyniki
        if len(results) == 1:
            result = results[0]
            if result['success']:
                if result['type'] == 'invoice':
                    # Dodaj ścieżkę do podglądu
                    preview_filename = None
                    if temp_files and len(temp_files) > 0:
                        preview_filename = os.path.basename(temp_files[0])
                    
                    return jsonify({
                        'success': True,
                        'data': result['data'],
                        'duplicates': result.get('duplicates', []),
                        'proforma_match': result.get('proforma_match'),
                        'file_path': result.get('file_path'),
                        'temp_files': temp_files,
                        'preview_file': preview_filename,
                        'debug': {'filename': result['filename']}
                    })
                elif result['type'] == 'payroll':
                    return jsonify({
                        'success': True,
                        'payroll': True,
                        'entries': result['entries'],
                        'missing_accounts': result['missing_accounts'],
                        'count': result['count'],
                        'duplicates': result.get('duplicates', []),  # 🆕 FIX: Dodaj duplikaty
                        'has_duplicates': result.get('has_duplicates', False),  # 🆕 FIX: Dodaj flagę
                        'temp_files': temp_files,
                        'debug': {'filename': result['filename']}
                    })
            else:
                cleanup_temp_files(temp_files)
                return jsonify({'error': result['error']}), 500
        
        else:
            return jsonify({
                'success': True,
                'batch': True,
                'results': results,
                'temp_files': temp_files,
                'total_documents': len(results),
                'successful': len([r for r in results if r['success']]),
                'failed': len([r for r in results if not r['success']])
            })
        
    except Exception as e:
        logger.error(f"❌ Błąd: {str(e)}")
        if 'temp_files' in locals():
            cleanup_temp_files(temp_files)
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

def process_multiple_files(files):
    """Przetwarza wiele plików"""
    try:
        documents_to_process = []
        temp_files = []
        
        total_size = 0
        for file in files:
            if not allowed_file(file.filename):
                continue
            
            file.seek(0, os.SEEK_END)
            file_size = file.tell()
            file.seek(0)
            
            total_size += file_size
            
            if file_size > MAX_SINGLE_FILE_SIZE:
                continue
            
            temp_file = tempfile.NamedTemporaryFile(delete=False, 
                                                  suffix=f".{file.filename.split('.')[-1]}")
            file.seek(0)
            temp_file.write(file.read())
            temp_file.close()
            
            documents_to_process.append({
                'filename': file.filename,
                'filepath': temp_file.name,
                'original_file': file
            })
            temp_files.append(temp_file.name)
        
        if total_size > MAX_FILE_SIZE:
            cleanup_temp_files(temp_files)
            return jsonify({'error': f'Łączny rozmiar za duży (max {MAX_FILE_SIZE//1024//1024}MB)'}), 400
        
        if not documents_to_process:
            return jsonify({'error': 'Brak prawidłowych plików'}), 400
        
        results = []
        for doc in documents_to_process:
            result = process_single_document(
                doc['filepath'], 
                doc['filename'],
                original_file=doc.get('original_file')
            )
            results.append(result)
        
        # 🆕 FIX LP BATCH: Napraw duplikaty LP w batch processing
        # Problem: Każda faktura w batch wywołuje get_next_lp_v105() w tym samym czasie
        # Skutek: Wszystkie dostaną ten sam LP (np. 25-00123, 25-00123, 25-00123)
        # Rozwiązanie: Przypisz unikalne LP: 25-00123, 25-00124, 25-00125
        if len(results) > 1:
            fix_batch_lp_duplicates(results)
        
        return jsonify({
            'success': True,
            'batch': True,
            'results': results,
            'temp_files': temp_files,
            'total_documents': len(results),
            'successful': len([r for r in results if r['success']]),
            'failed': len([r for r in results if not r['success']])
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd batch: {str(e)}")
        if 'temp_files' in locals():
            cleanup_temp_files(temp_files)
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

# ==================== PROGRESS ENDPOINT ====================

@app.route('/upload_progress', methods=['POST'])
def upload_progress():
    """📊 Upload z progress bar przez Server-Sent Events"""
    if 'file' not in request.files:
        return jsonify({'error': 'Brak pliku'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Nie wybrano pliku'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Nieprawidłowy format - dozwolone: PDF, ZIP, JPG, PNG, HEIC'}), 400
    
    def generate():
        temp_filename = None
        try:
            # 1. Upload (10%)
            yield f'data: {json.dumps({"progress": 10, "stage": "Upload pliku..."})}\n\n'
            
            # Zapisz plik tymczasowo - NOWE PODEJŚCIE
            import os
            temp_filename = os.path.join(tempfile.gettempdir(), 
                                       f"upload_{int(time.time())}_{file.filename}")
            
            logger.info(f"📄 Zapisuję plik do: {temp_filename}")
            file.save(temp_filename)
            logger.info(f"📄 Plik zapisany, rozmiar: {os.path.getsize(temp_filename)} bytes")
            
            # 2. Przygotowanie (20%)
            yield f'data: {json.dumps({"progress": 20, "stage": "Przygotowanie dokumentu..."})}\n\n'
            time.sleep(0.2)  # Daj czas na update UI
            
            # 3. OCR + AI (30-60%)
            yield f'data: {json.dumps({"progress": 30, "stage": "Rozpoznawanie tekstu (OCR)..."})}\n\n'
            
            # Przetwórz dokument - używamy zapisanego pliku!
            logger.info(f"📄 Rozpoczynam przetwarzanie: {temp_filename}")
            result = process_single_document(
                temp_filename,
                file.filename,
                original_file=None  # Nie przekazujemy file object
            )
            logger.info(f"📄 Przetwarzanie zakończone: {result.get('success', False)}")
            
            yield f'data: {json.dumps({"progress": 60, "stage": "Analiza AI..."})}\n\n'
            time.sleep(0.2)
            
            # 4. Sprawdzanie duplikatów (70-80%)
            if result.get('success') and result.get('type') == 'invoice':
                yield f'data: {json.dumps({"progress": 70, "stage": "Sprawdzam duplikaty..."})}\n\n'
                time.sleep(0.2)
                
                yield f'data: {json.dumps({"progress": 80, "stage": "Sprawdzam proformy..."})}\n\n'
                time.sleep(0.2)
                
                # Dodaj preview file jeśli istnieje
                if result.get('temp_files') and len(result['temp_files']) > 0:
                    result['preview_file'] = os.path.basename(result['temp_files'][0])
            
            # 5. Finalizacja (90-100%)
            yield f'data: {json.dumps({"progress": 90, "stage": "Przygotowuję formularz..."})}\n\n'
            time.sleep(0.2)
            
            # 6. Gotowe - zwróć wynik
            yield f'data: {json.dumps({"progress": 100, "stage": "Gotowe!", "result": result})}\n\n'
            
        except Exception as e:
            logger.error(f"❌ Błąd progress upload: {str(e)}")
            yield f'data: {json.dumps({"error": str(e), "progress": 0, "stage": "Błąd"})}\n\n'
        finally:
            # Cleanup temp file
            try:
                if temp_filename and os.path.exists(temp_filename):
                    os.unlink(temp_filename)
                    logger.info(f"📄 Usunięto plik tymczasowy: {temp_filename}")
            except Exception as e:
                logger.error(f"❌ Błąd usuwania pliku tymczasowego: {e}")
    
    response = Response(generate(), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Connection'] = 'keep-alive'
    response.headers['Access-Control-Allow-Origin'] = '*'
    return response

@app.route('/save_v105', methods=['POST'])
def save_v105():
    """Zapisuje fakturę v1.08 z pamięcią kontrahentów"""
    try:
        # 🔧 FIX: Obsługa zarówno JSON jak i FormData
        if request.is_json:
            # JSON format (z script.js)
            data = request.json
            logger.info("💾 === SAVE v1.07 - SYNOLOGY UPLOAD (JSON) ===")
        else:
            # FormData format (z editor.html)
            data = request.form.to_dict()
            logger.info("💾 === SAVE v1.07 - SYNOLOGY UPLOAD (FormData) ===")
            
            # Konwersja wartości numerycznych z FormData
            for key in ['brutto', 'netto', 'vat', 'lp']:
                if key in data and data[key]:
                    try:
                        data[key] = float(data[key])
                    except (ValueError, TypeError):
                        logger.warning(f"⚠️ Nie można przekonwertować {key}='{data[key]}' na liczbę")
                        data[key] = 0.0
        
        if not data:
            logger.error("❌ Brak danych w request")
            return jsonify({'success': False, 'error': 'Brak danych w żądaniu'}), 400
        
        # 🆕 UCZENIE PARSERA: Sprawdź czy użytkownik poprawiał dane
        try:
            from services.universal_parser import learn_from_correction
            
            # Pobierz oryginalne dane z hidden fields
            original_data = {}
            corrected_data = {}
            has_corrections = False
            
            fields_to_check = [
                'kontrahent', 'nip', 'kwota_netto', 'vat', 'brutto',
                'numer_faktury', 'data_wystawienia', 'termin_platnosci',
                'typ', 'kategoria', 'lokal'
            ]
            
            for field in fields_to_check:
                original_key = f'original_{field}'
                original_value = data.get(original_key, '')
                current_value = data.get(field, '')
                
                if original_value and current_value:
                    # Konwersja do string dla porównania
                    orig_str = str(original_value).strip()
                    curr_str = str(current_value).strip()
                    
                    # Sprawdź czy wartość się zmieniła
                    if orig_str != curr_str and curr_str != '':
                        has_corrections = True
                        original_data[field] = original_value
                        corrected_data[field] = current_value
                        logger.info(f"🔄 Poprawka {field}: '{orig_str}' → '{curr_str}'")
            
            # Jeśli były poprawki - ucz parser
            if has_corrections:
                document_text = data.get('original_document_text', '')
                filename = data.get('filename', 'unknown')
                
                logger.info(f"🎓 Wykryto {len(corrected_data)} poprawek - uczę parser...")
                
                learn_from_correction(
                    original_data=original_data,
                    corrected_data=corrected_data,
                    document_text=document_text,
                    filename=filename
                )
                
                logger.info(f"✅ Parser nauczył się z poprawek użytkownika")
            else:
                logger.info(f"📚 Brak poprawek - dane były poprawnie rozpoznane")
                
        except Exception as learning_error:
            logger.warning(f"⚠️ Błąd uczenia parsera: {learning_error}")
            # Nie blokuj zapisu jeśli uczenie się nie udało
        
        # 🆕 PAMIĘĆ KONTRAHENTÓW: Zapisz wybory użytkownika
        try:
            from services.universal_parser import update_contractor_memory
            
            kontrahent = data.get('kontrahent', '')
            if kontrahent:
                # Przygotuj dane faktury
                invoice_data = {
                    'kontrahent': kontrahent,
                    'nip': data.get('nip', ''),
                    'typ': data.get('typ', 'Faktura'),
                    'brutto': data.get('brutto', 0),
                    'numer': data.get('numer', '')
                }
                
                # Przygotuj wybory użytkownika
                user_selections = {
                    'kategoria': data.get('kategoria', ''),
                    'lokal': data.get('lokal', ''),
                    'typ_kosztu': data.get('typ_kosztu', 'Stały')
                }
                
                # Zaktualizuj pamięć
                update_contractor_memory(kontrahent, invoice_data, user_selections)
                logger.info(f"💾 Zaktualizowano pamięć dla kontrahenta: {kontrahent}")
                
        except Exception as memory_error:
            logger.warning(f"⚠️ Nie udało się zaktualizować pamięci: {memory_error}")
        
        # 🔧 FIX: Archiwizuj plik lokalnie Z EDYTOWANYMI DANYMI
        temp_file_path = data.get('temp_file_path', '')
        original_filename = data.get('original_filename', '')
        
        if temp_file_path and os.path.exists(temp_file_path):
            # Archiwizuj z edytowanymi danymi
            from utils.file_utils import archive_file
            
            archive_path = archive_file(temp_file_path, 'invoice', {
                'lp': data.get('lp', 'UNKNOWN'),
                'kontrahent': data.get('kontrahent', 'NIEZNANY'),
                'brutto': data.get('brutto', 0)
            })
            
            logger.info(f"✅ Plik zarchiwizowany z edytowanymi danymi: {archive_path}")
            
            # Aktualizuj ścieżkę dla Synology
            data['file_path'] = archive_path if archive_path else temp_file_path
        else:
            archive_path = data.get('file_path', '')
        
        # 🆕 v1.07: Upload na Synology NAS przez File Station API - WYŁĄCZONE
        # synology_link = None
        # synology_message = "Brak pliku"
        # 
        # if archive_path and os.path.exists(archive_path):
        #     from services.synology_storage import upload_to_synology
        #     
        #     synology_link, synology_message = upload_to_synology(
        #         archive_path,
        #         data.get('lp', ''),
        #         data.get('kontrahent', ''),
        #         data.get('kwota_netto', 0)
        #     )
        #     
        #     if synology_link:
        #         data['drive_link'] = synology_link
        #         logger.info(f"✅ Upload Synology: {synology_message}")
        #     else:
        #         logger.error(f"❌ Błąd Synology: {synology_message}")
        #         data['drive_link'] = ''
        # else:
        #     data['drive_link'] = ''
        
        # 🆕 GOOGLE DRIVE UPLOAD - Workspace
        drive_link = None
        drive_message = "Brak pliku"
        
        if archive_path and os.path.exists(archive_path):
            # Upload do Google Drive
            drive_link, drive_message = upload_to_google_drive(
                archive_path,
                data.get('lp', ''),
                data.get('kontrahent', ''),
                data.get('kwota_netto', 0)
            )
            
            if drive_link:
                data['drive_link'] = drive_link
                logger.info(f"✅ Upload Google Drive: {drive_message}")
            else:
                logger.error(f"❌ Błąd Google Drive: {drive_message}")
                data['drive_link'] = ''
        else:
            data['drive_link'] = ''
        
        # Zapisz do Google Sheets
        success, message = save_to_google_sheets_v105(data)
        
        # 🆕 NOWY: SYSTEM UCZĄCY SIĘ - zapamiętaj przypisanie kontrahenta
        if success:
            try:
                # Pobierz niezbędne dane
                nip = data.get('nip', '')
                kontrahent = data.get('kontrahent', '')
                lokal = data.get('lokal', '')
                kategoria = data.get('kategoria', '')
                status_platnosci = data.get('status_platnosci', '')
                
                # Zapisz learning TYLKO jeśli mamy kompletne dane
                if kontrahent and lokal and kategoria:
                    learning_success = save_kontrahent_learning(
                        nip=nip,
                        kontrahent_name=kontrahent,
                        lokal=lokal,
                        kategoria=kategoria,
                        status_platnosci=status_platnosci
                    )
                    
                    if learning_success:
                        logger.info(f"🤖 UCZENIE SIĘ: Zapamiętałem '{kontrahent}' → {lokal}, {kategoria}, {status_platnosci}")
                    else:
                        logger.warning(f"⚠️ Nie udało się zapamiętać kontrahenta '{kontrahent}'")
                else:
                    logger.info(f"📚 Brak kompletnych danych do nauki - pomijam learning")
                    
            except Exception as learning_error:
                # Nie blokuj zapisu jeśli learning się nie udał
                logger.error(f"❌ Błąd learning: {learning_error}")
        
        # Cleanup temp files
        temp_files = data.get('temp_files', [])
        if temp_files:
            cleanup_temp_files(temp_files)
            logger.info(f"🗑️ Usunięto {len(temp_files)} plików tymczasowych")
        
        return jsonify({
            'success': success, 
            'message': message,
            'synology_uploaded': False,  # Synology wyłączone
            'synology_message': 'Synology wyłączone',
            'local_archive': True,  # Zachowane lokalne archiwum
            'drive_uploaded': drive_link is not None,  # 🆕 Google Drive włączony!
            'drive_link': drive_link,
            'drive_message': drive_message
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd save v1.07: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/kontrahenci_stats')
def kontrahenci_stats():
    """🆕 API statystyk bazy kontrahentów - system uczący się"""
    try:
        from utils.text_utils import get_baza_kontrahentow_stats
        
        stats = get_baza_kontrahentow_stats()
        
        return jsonify({
            'success': True,
            'stats': stats,
            'message': f'Baza kontrahentów: {stats["total"]} wpisów'
        })
        
    except Exception as e:
        logger.error(f'❌ Błąd kontrahenci_stats: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/save', methods=['POST'])
def save_data():
    """Legacy endpoint"""
    return save_v105()

@app.route('/save_payroll', methods=['POST'])
def save_payroll():
    """Zapisuje wynagrodzenia z statusami płatności"""
    try:
        data = request.json
        entries = data.get('entries', [])
        bank_accounts = data.get('bank_accounts', {})
        payment_statuses = data.get('payment_statuses', {})  # 🆕 NOWY: Statusy płatności
        
        # Zapisz numery kont
        for name, account in bank_accounts.items():
            if account.strip():
                save_bank_account_for_person(name, account.strip())
        
        saved_count = 0
        errors = []
        
        for entry in entries:
            # Dodaj numer konta jeśli podano
            if entry['kontrahent'] in bank_accounts:
                entry['numer_konta'] = bank_accounts[entry['kontrahent']]
            
            # 🆕 NOWY: Dodaj status płatności jeśli podano
            if entry['kontrahent'] in payment_statuses:
                entry['status_platnosci'] = payment_statuses[entry['kontrahent']]
                logger.info(f"💰 Status płatności dla {entry['kontrahent']}: {payment_statuses[entry['kontrahent']]}")
            
            success, message = save_to_google_sheets_v105(entry)
            if success:
                saved_count += 1
            else:
                errors.append(f"{entry['kontrahent']}: {message}")
        
        # Cleanup
        temp_files = data.get('temp_files', [])
        if temp_files:
            cleanup_temp_files(temp_files)
        
        if saved_count > 0:
            return jsonify({
                'success': True,
                'message': f'Zapisano {saved_count} wynagrodzeń',
                'saved_count': saved_count,
                'errors': errors
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Nie udało się zapisać żadnego wynagrodzenia',
                'errors': errors
            }), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/get_bank_accounts')
def get_bank_accounts():
    """API numerów kont"""
    from processors.payroll_processor import load_bank_accounts
    accounts = load_bank_accounts()
    return jsonify({'accounts': accounts})

@app.route('/save_bank_account', methods=['POST'])
def save_bank_account():
    """Zapisuje numer konta"""
    try:
        data = request.json
        name = data.get('name', '').strip()
        account = data.get('account', '').strip()
        
        if not name or not account:
            return jsonify({'success': False, 'error': 'Brak nazwy lub konta'}), 400
        
        success = save_bank_account_for_person(name, account)
        if success:
            return jsonify({'success': True, 'message': f'Zapisano konto dla {name}'})
        else:
            return jsonify({'success': False, 'error': 'Błąd zapisu'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/preview/<path:filename>')
def preview_file(filename):
    """Serwuje plik do podglądu w przeglądarce"""
    try:
        # Bezpieczeństwo - sprawdź czy plik jest w dozwolonym folderze
        # Akceptuj pliki z /tmp/ (podczas edycji) lub z archiwum
        safe_path = None
        
        # Sprawdź w plikach tymczasowych
        if filename.startswith('tmp'):
            temp_path = os.path.join('/tmp', os.path.basename(filename))
            if os.path.exists(temp_path) and os.path.isfile(temp_path):
                safe_path = temp_path
        
        # Sprawdź w archiwum
        elif filename.startswith('archive'):
            archive_path = os.path.join(ARCHIVE_FOLDER, os.path.basename(filename))
            if os.path.exists(archive_path) and os.path.isfile(archive_path):
                safe_path = archive_path
        
        # Bezpośrednia ścieżka do /tmp/ (dla plików tymczasowych)
        else:
            # Sprawdź czy to jest bezpieczna nazwa pliku
            if '..' not in filename and '/' not in filename:
                temp_path = os.path.join('/tmp', filename)
                if os.path.exists(temp_path) and os.path.isfile(temp_path):
                    safe_path = temp_path
        
        if not safe_path:
            logger.warning(f"❌ Próba dostępu do niedozwolonego pliku: {filename}")
            abort(404)
        
        # Określ typ MIME na podstawie rozszerzenia
        file_ext = os.path.splitext(safe_path)[1].lower()
        mime_types = {
            '.pdf': 'application/pdf',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.heic': 'image/heic'
        }
        
        mime_type = mime_types.get(file_ext, 'application/octet-stream')
        
        # Zwróć plik
        return send_file(safe_path, mimetype=mime_type)
        
    except Exception as e:
        logger.error(f"❌ Błąd preview: {str(e)}")
        abort(500)

@app.route('/update_proforma', methods=['POST'])
def update_proforma():
    """🆕 Zastępuje proformę fakturą - zeruje kwoty i ustawia status 'Zastąpiona'"""
    try:
        data = request.json
        row_index = data.get('row_index')
        zero_amounts = data.get('zero_amounts', True)
        
        if not row_index:
            return jsonify({'success': False, 'error': 'Brak row_index'}), 400
        
        logger.info(f"🔄 Zastępowanie proformy w wierszu {row_index}")
        
        # Wywołaj funkcję z google_sheets.py
        success = update_proforma_status(
            row_index=row_index,
            new_status="Zastąpiona",
            zero_amounts=zero_amounts
        )
        
        if success:
            logger.info(f"✅ Proforma w wierszu {row_index} zastąpiona")
            return jsonify({
                'success': True,
                'message': f'Proforma zastąpiona (wiersz {row_index})'
            })
        else:
            return jsonify({'success': False, 'error': 'Błąd aktualizacji proformy'}), 500
            
    except Exception as e:
        logger.error(f"❌ Błąd update_proforma: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/archive')
def archive_stats():
    """API statystyk archiwum"""
    try:
        stats = get_archive_stats()
        
        # Lista ostatnich plików
        recent_files = []
        if os.path.exists(ARCHIVE_FOLDER):
            files = []
            for filename in os.listdir(ARCHIVE_FOLDER):
                if filename.endswith('.pdf'):
                    filepath = os.path.join(ARCHIVE_FOLDER, filename)
                    if os.path.isfile(filepath):
                        files.append({
                            'filename': filename,
                            'mtime': os.path.getmtime(filepath),
                            'size': os.path.getsize(filepath)
                        })
            
            files.sort(key=lambda x: x['mtime'], reverse=True)
            
            for file_info in files[:10]:
                recent_files.append({
                    'filename': file_info['filename'],
                    'date': datetime.fromtimestamp(file_info['mtime']).strftime('%Y-%m-%d %H:%M'),
                    'size_kb': round(file_info['size'] / 1024, 1)
                })
        
        return jsonify({
            'success': True,
            'stats': stats,
            'recent_files': recent_files,
            'archive_folder': ARCHIVE_FOLDER
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/test')
def test():
    """Test endpoint v1.08 Pamięć Kontrahentów"""
    try:
        # Test modułów
        from services.google_sheets import get_next_lp_v105
        from services.currency_service import get_exchange_rate
        
        next_lp = get_next_lp_v105()
        
        archive_stats_data = get_archive_stats()
        
        return jsonify({
            'status': 'OK',
            'version': 'v1.10 - Unified System Memory 🧠',
            'timestamp': datetime.now().isoformat(),
            'app_lines': '~440 (was 2500+)',
            'modules_count': 12,
            'openai_configured': bool(OPENAI_API_KEY),
            'synology_upload': True,
            'local_archive': True,
            'archive_stats': archive_stats_data,
            'next_lp': next_lp,
            'lokale_count': len(LOKALE),
            'kategorie_count': len(KATEGORIE),
            'supported_currencies': SUPPORTED_CURRENCIES,
            'system_memory': {
                'enabled': True,
                'file': '/opt/faktury-app/system_memory.json',
                'persystentne_kategorie': '✅ TAK',
                'persystentne_lokale': '✅ TAK',
                'unified_data': '✅ JEDEN PLIK'
            },
            'refactoring': {
                'config': '✅ config/settings.py (dynamic)',
                'utils': '✅ utils/text_utils.py + file_utils.py',
                'services': '✅ 7 services modules',
                'processors': '✅ 3 processors modules',
                'app_cleanup': '✅ Only Flask routes',
                'storage_v110': '🧠 Unified System Memory'
            }
        })
    except Exception as e:
        return jsonify({'status': 'ERROR', 'error': str(e)}), 500

@app.route('/manage')
def manage():
    """Strona zarządzania"""
    # Przykładowe mapowania NIP (w przyszłości z bazy danych)
    nip_mapping = {}
    
    # Dodaj statystyki bazy kontrahentów
    from utils.text_utils import get_baza_kontrahentow_stats
    kontrahenci_stats = get_baza_kontrahentow_stats()
    
    return render_template('manage.html', 
                         lokale=LOKALE, 
                         kategorie=KATEGORIE,
                         nip_mapping=nip_mapping,
                         kontrahenci_stats=kontrahenci_stats,
                         status_options=STATUS_PLATNOSCI_OPTIONS,
                         typ_kosztu_options=TYP_KOSZTU_OPTIONS,
                         typ_dokumentu_options=TYP_DOKUMENTU_OPTIONS,
                         supported_currencies=SUPPORTED_CURRENCIES)

@app.route('/cleanup_temp', methods=['POST'])
def cleanup_temp():
    """Manual cleanup endpoint"""
    try:
        schedule_file_cleanup()
        return jsonify({'success': True, 'message': 'Scheduled cleanup wykonany'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/currency_test/<currency>')
def currency_test(currency):
    """Test API walut"""
    try:
        if currency not in SUPPORTED_CURRENCIES:
            return jsonify({'error': f'Nieobsługiwana waluta: {currency}'}), 400
        
        rate = get_exchange_rate(currency)
        
        if rate:
            return jsonify({
                'currency': currency,
                'rate': rate,
                'date': datetime.now().strftime('%Y-%m-%d'),
                'success': True
            })
        else:
            return jsonify({
                'currency': currency,
                'error': 'Nie udało się pobrać kursu',
                'success': False
            }), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== MANAGEMENT ENDPOINTS ====================

@app.route('/add_lokal', methods=['POST'])
def add_lokal():
    """Dodaje nowy lokal"""
    try:
        data = request.json
        lokal = data.get('lokal', '').strip()
        
        if not lokal:
            return jsonify({'success': False, 'error': 'Brak nazwy lokalu'}), 400
        
        # Walidacja długości
        if len(lokal) > 100:
            return jsonify({'success': False, 'error': 'Nazwa lokalu za długa (max 100 znaków)'}), 400
        
        # Użyj SystemMemory zamiast manipulacji settings.py
        memory = get_system_memory()
        if memory.add_lokal(lokal):
            # Odśwież globalną listę
            global LOKALE
            LOKALE = memory.get_lokale()
            
            # Odśwież także w settings.py
            from config.settings import reload_business_data
            reload_business_data()
            
            return jsonify({
                'success': True, 
                'message': f'Dodano lokal: {lokal}',
                'total_lokale': len(LOKALE),
                'lokale': LOKALE  # Zwróć aktualną listę
            })
        else:
            return jsonify({'success': False, 'error': 'Lokal już istnieje'}), 400
            
    except Exception as e:
        logger.error(f'❌ Błąd dodawania lokalu: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/add_kategoria', methods=['POST'])
def add_kategoria():
    """Dodaje nową kategorię"""
    try:
        data = request.json
        kategoria = data.get('kategoria', '').strip()
        
        if not kategoria:
            return jsonify({'success': False, 'error': 'Brak nazwy kategorii'}), 400
        
        # Walidacja długości
        if len(kategoria) > 50:
            return jsonify({'success': False, 'error': 'Nazwa kategorii za długa (max 50 znaków)'}), 400
        
        # Użyj SystemMemory zamiast manipulacji settings.py
        memory = get_system_memory()
        if memory.add_kategoria(kategoria):
            # Odśwież globalną listę
            global KATEGORIE
            KATEGORIE = memory.get_kategorie()
            
            # Odśwież także w settings.py
            from config.settings import reload_business_data
            reload_business_data()
            
            return jsonify({
                'success': True, 
                'message': f'Dodano kategorię: {kategoria}',
                'total_kategorie': len(KATEGORIE),
                'kategorie': KATEGORIE  # Zwróć aktualną listę
            })
        else:
            return jsonify({'success': False, 'error': 'Kategoria już istnieje'}), 400
            
    except Exception as e:
        logger.error(f'❌ Błąd dodawania kategorii: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/remove_lokal', methods=['POST'])
def remove_lokal():
    """Usuwa lokal"""
    try:
        data = request.json
        lokal = data.get('lokal', '').strip()
        
        if not lokal:
            return jsonify({'success': False, 'error': 'Brak nazwy lokalu'}), 400
        
        # Zabezpieczenie - nie usuwaj CENTRALA
        if lokal == 'CENTRALA':
            return jsonify({'success': False, 'error': 'Nie można usunąć CENTRALA'}), 400
        
        # Użyj SystemMemory
        memory = get_system_memory()
        if memory.remove_lokal(lokal):
            # Odśwież globalną listę
            global LOKALE
            LOKALE = memory.get_lokale()
            
            # Odśwież także w settings.py
            from config.settings import reload_business_data
            reload_business_data()
            
            return jsonify({
                'success': True, 
                'message': f'Usunięto lokal: {lokal}',
                'total_lokale': len(LOKALE),
                'lokale': LOKALE
            })
        else:
            return jsonify({'success': False, 'error': 'Lokal nie istnieje'}), 400
            
    except Exception as e:
        logger.error(f'❌ Błąd usuwania lokalu: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/remove_kategoria', methods=['POST'])
def remove_kategoria():
    """Usuwa kategorię"""
    try:
        data = request.json
        kategoria = data.get('kategoria', '').strip()
        
        if not kategoria:
            return jsonify({'success': False, 'error': 'Brak nazwy kategorii'}), 400
        
        # Użyj SystemMemory
        memory = get_system_memory()
        if memory.remove_kategoria(kategoria):
            # Odśwież globalną listę
            global KATEGORIE
            KATEGORIE = memory.get_kategorie()
            
            # Odśwież także w settings.py
            from config.settings import reload_business_data
            reload_business_data()
            
            return jsonify({
                'success': True, 
                'message': f'Usunięto kategorię: {kategoria}',
                'total_kategorie': len(KATEGORIE),
                'kategorie': KATEGORIE
            })
        else:
            return jsonify({'success': False, 'error': 'Kategoria nie istnieje'}), 400
            
    except Exception as e:
        logger.error(f'❌ Błąd usuwania kategorii: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/config_status')
def config_status():
    """Status aktualnej konfiguracji"""
    try:
        return jsonify({
            'success': True,
            'lokale_count': len(LOKALE),
            'kategorie_count': len(KATEGORIE),
            'lokale': LOKALE,
            'kategorie': KATEGORIE,
            'last_modified': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== BAZA KONTRAHENTÓW ENDPOINTS 🆕 ====================

@app.route('/kontrahenci_list')
def kontrahenci_list():
    """🆕 API listy wszystkich kontrahentów z bazy uczenia się"""
    try:
        from utils.text_utils import get_all_kontrahenci
        
        kontrahenci = get_all_kontrahenci()
        
        return jsonify({
            'success': True,
            'kontrahenci': kontrahenci,
            'total': len(kontrahenci),
            'message': f'Pobrano {len(kontrahenci)} kontrahentów'
        })
        
    except Exception as e:
        logger.error(f'❌ Błąd kontrahenci_list: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/kontrahent_delete', methods=['POST'])
def kontrahent_delete():
    """🆕 Usuwa kontrahenta z bazy"""
    try:
        data = request.json
        kontrahent_key = data.get('key', '').strip()
        
        if not kontrahent_key:
            return jsonify({'success': False, 'error': 'Brak klucza kontrahenta'}), 400
        
        from utils.text_utils import delete_kontrahent_by_key
        
        success = delete_kontrahent_by_key(kontrahent_key)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Usunięto kontrahenta (klucz: {kontrahent_key})'
            })
        else:
            return jsonify({'success': False, 'error': 'Kontrahent nie istnieje lub błąd usuwania'}), 400
            
    except Exception as e:
        logger.error(f'❌ Błąd usuwania kontrahenta: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/kontrahent_edit', methods=['POST'])
def kontrahent_edit():
    """🆕 Edytuje dane kontrahenta w bazie"""
    try:
        data = request.json
        kontrahent_key = data.get('key', '').strip()
        new_lokal = data.get('lokal', '').strip()
        new_kategoria = data.get('kategoria', '').strip() 
        new_status = data.get('status_platnosci', '').strip()
        
        if not kontrahent_key:
            return jsonify({'success': False, 'error': 'Brak klucza kontrahenta'}), 400
            
        if not new_lokal or not new_kategoria or not new_status:
            return jsonify({'success': False, 'error': 'Wszystkie pola są wymagane'}), 400
        
        # Walidacja wartości
        if new_lokal not in LOKALE:
            return jsonify({'success': False, 'error': f'Nieprawidłowy lokal: {new_lokal}'}), 400
            
        if new_kategoria not in KATEGORIE:
            return jsonify({'success': False, 'error': f'Nieprawidłowa kategoria: {new_kategoria}'}), 400
            
        if new_status not in STATUS_PLATNOSCI_OPTIONS:
            return jsonify({'success': False, 'error': f'Nieprawidłowy status: {new_status}'}), 400
        
        from utils.text_utils import edit_kontrahent_data
        
        success = edit_kontrahent_data(kontrahent_key, new_lokal, new_kategoria, new_status)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Zaktualizowano kontrahenta',
                'data': {
                    'lokal': new_lokal,
                    'kategoria': new_kategoria,
                    'status_platnosci': new_status
                }
            })
        else:
            return jsonify({'success': False, 'error': 'Kontrahent nie istnieje lub błąd edycji'}), 400
            
    except Exception as e:
        logger.error(f'❌ Błąd edycji kontrahenta: {e}')
        return jsonify({'success': False, 'error': str(e)}), 500

# @app.route('/test_synology')
# def test_synology():
#     """🧪 Test Synology File Station API - WYŁĄCZONE"""
#     try:
#         from services.synology_storage import test_synology_connection
#         from config.settings import SYNOLOGY_FOLDER, SYNOLOGY_USERNAME
#         
#         # Test połączenia
#         success, message = test_synology_connection()
#         
#         return jsonify({
#             'success': success,
#             'message': message,
#             'username': SYNOLOGY_USERNAME,
#             'folder': SYNOLOGY_FOLDER,
#             'api_url': 'http://192.168.1.11:5000/webapi',
#             'version': 'v1.07 - File Station API'
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/test_google_drive')
def test_google_drive():
    """🧪 Test Google Drive v1.06 - nowy folder"""
    try:
        from services.google_drive import test_google_drive_connection, get_drive_folder_stats
        from config.settings import GOOGLE_DRIVE_FOLDER_ID  # 🔧 FIX: Import zmiennej
        
        # Test połączenia
        success, message = test_google_drive_connection()
        
        # Statystyki folderu
        stats = get_drive_folder_stats()
        
        return jsonify({
            'success': success,
            'message': message,
            'folder_id': GOOGLE_DRIVE_FOLDER_ID,
            'folder_name': 'Faktury przetworzone',
            'stats': stats,
            'version': 'v1.06'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== MACHINE LEARNING ENDPOINTS v1.4 ====================

@app.route('/api/learn', methods=['POST'])
def api_learn():
    """🎓 Endpoint uczenia parsera z poprawek użytkownika"""
    try:
        data = request.json
        
        # Wymagane pola
        original_data = data.get('original_data')
        corrected_data = data.get('corrected_data')
        document_text = data.get('document_text', '')
        filename = data.get('filename', '')
        
        if not original_data or not corrected_data:
            return jsonify({
                'success': False, 
                'error': 'Brak wymaganych danych (original_data, corrected_data)'
            }), 400
        
        # Import funkcji uczenia
        from services.universal_parser import learn_from_correction, get_learning_stats
        
        # Ucz się z poprawek
        learn_from_correction(
            original_data=original_data,
            corrected_data=corrected_data,
            document_text=document_text,
            filename=filename
        )
        
        # Pobierz statystyki uczenia
        stats = get_learning_stats()
        
        logger.info(f"🎓 Parser nauczył się z poprawek dla {filename}")
        
        return jsonify({
            'success': True,
            'message': 'Parser nauczył się z poprawek',
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd uczenia parsera: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/learning_stats')
def api_learning_stats():
    """📊 Statystyki uczenia parsera"""
    try:
        from services.universal_parser import get_learning_stats
        
        stats = get_learning_stats()
        
        return jsonify({
            'success': True,
            'stats': stats,
            'message': f"Parser nauczył się od {stats['total_suppliers_learned']} kontrahentów"
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania statystyk uczenia: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== URUCHOMIENIE ====================

if __name__ == '__main__':
    print("\n" + "="*80)
    print("🚀 SYSTEM ANALIZY FAKTUR v1.10 - Unified System Memory 🧠")
    print("="*80)
    print("📊 v1.10 UNIFIED SYSTEM MEMORY:")
    print("   📁 12 modułów (włączając SystemMemory)")
    print("   🧠 JEDEN plik pamięci: system_memory.json")
    print("   ✅ Persystentne kategorie i lokale")
    print("   🤖 Inteligentna pamięć kontrahentów")
    print("   💾 Scalone: kontrahenci + bank + parser memory")
    print("   🔄 Automatyczne ładowanie z pamięci")
    print("="*80)
    print("🌐 http://134.122.80.166")
    print("✅ SCALENIE PAMIĘCI ZAKOŃCZONE!")
    print("\n")
    
    app.run(debug=False, host='0.0.0.0', port=5000)
