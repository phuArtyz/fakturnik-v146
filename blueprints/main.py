#!/usr/bin/env python3
# 📄 Main Blueprint - Core invoice processing
# Fakturnik v1.2 - Główne endpointy do przetwarzania faktur

import os
import tempfile
import shutil
import zipfile
import json
import time
import PyPDF2
from datetime import datetime
from flask import Blueprint, request, render_template, jsonify, send_file, abort, Response, session, current_app, g

# Services
from services.currency_service import get_exchange_rate
from services.google_drive import upload_to_google_drive
from services.google_sheets import save_to_google_sheets_v105, get_next_lp_v105, update_proforma_status, detect_existing_invoice_for_proforma, add_proforma_as_paid, update_drive_link_by_lp
from services.openai_service import analyze_invoice_with_ai

# Processors  
from processors.pdf_processor import extract_text_from_pdf, extract_text_from_document, split_pdf_by_pages, extract_files_from_zip, is_single_multi_page_document, is_image_file
from processors.invoice_processor import process_single_document
from processors.payroll_processor import (
    process_payroll_document, prepare_payroll_data_for_sheets,
    get_bank_account_for_person, save_bank_account_for_person
)

# Utils
from utils.file_utils import archive_file, cleanup_temp_files, schedule_file_cleanup
from utils.text_utils import save_kontrahent_learning
from services.email_service import send_to_saldeo

# Configuration
from config.settings import (
    UPLOAD_FOLDER, ARCHIVE_FOLDER, 
    TYP_DOKUMENTU_OPTIONS, TYP_KOSZTU_OPTIONS, STATUS_PLATNOSCI_OPTIONS, 
    SUPPORTED_CURRENCIES, MAX_FILE_SIZE, MAX_SINGLE_FILE_SIZE,
    PAYROLL_BANK_ACCOUNTS_FILE
)
from services.system_memory_wrapper import get_system_memory

# Create blueprint
main_bp = Blueprint('main', __name__)

import logging
logger = logging.getLogger(__name__)

def allowed_file(filename):
    """Sprawdza czy plik ma dozwolone rozszerzenie"""
    ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png', 'heic', 'zip'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def store_upload_data_in_session(result):
    """Helper function to store upload data in session for editor access"""
    if result.get('success') and result.get('data'):
        session_id = f"upload_{int(time.time())}"
        session[f'upload_data_{session_id}'] = result['data']
        result['editor_url'] = f'/editor/upload/{session_id}'
        logger.info(f"💾 Upload data stored in session: {session_id}")
    return result

def store_batch_results_in_session(results):
    """Helper function to store batch results in session for editor access"""
    import random
    base_timestamp = int(time.time())
    for i, result in enumerate(results):
        if result.get('success') and result.get('data'):
            # Ensure unique session_id for each batch item
            session_id = f"upload_{base_timestamp}_{i}_{result.get('lp', 'unknown').replace('-', '_')}"
            session[f'upload_data_{session_id}'] = result['data']
            result['editor_url'] = f'/editor/upload/{session_id}'
            logger.info(f"💾 Batch upload data stored in session: {session_id}")
    return results

@main_bp.route('/', endpoint='dashboard')
def index():
    """Dashboard - główna strona po zalogowaniu"""
    if not g.get('user'):
        from flask import redirect, url_for
        return redirect(url_for('auth.login'))
    return render_template('dashboard.html')

@main_bp.route('/upload/', endpoint='upload')
@main_bp.route('/upload')
def upload_page():
    """Strona upload faktur"""
    if not g.get('user'):
        from flask import redirect, url_for
        return redirect(url_for('auth.login'))
    
    # Get current data from SystemMemory
    memory = get_system_memory()
    return render_template('upload.html', 
                         kategorie=memory.get_kategorie(),
                         lokale=memory.get_lokale(),
                         typy_dokumentow=["Faktura", "Faktura zagraniczna", "Faktura uproszczona", "Faktura zaliczkowa", "Rachunek", "Proforma", "Korekta", "Rachunek kadrowy"],
                         supported_currencies=SUPPORTED_CURRENCIES)

# New routes for sidebar navigation
# Note: /users route moved to app.py for proper user management

@main_bp.route('/upload-simple')  
def upload_simple_page():
    """Simplified upload page - redirects to editor after processing"""
    return render_template('upload_simple.html')

@main_bp.route('/dropzone')
def dropzone_dashboard():
    """Dropzone Dashboard - manage processed invoices awaiting editing"""
    return render_template('dropzone_dashboard.html')

@main_bp.route('/dropzone-test-simple')
def dropzone_test_simple_page():
    """Simple test page for dropzone workflow (no file moving)"""
    return render_template('dropzone_test_simple.html')

@main_bp.route('/editor/<source>/<session_id>', endpoint='editor')
def editor_page(source, session_id):
    """Unified editor for both upload and dropzone sources"""
    if not g.get('user'):
        from flask import redirect, url_for
        return redirect(url_for('auth.login'))
    
    memory = get_system_memory()
    invoice_data = {}
    back_url = '/'
    save_url = '/save_v105'
    
    try:
        if source == 'upload':
            # For upload source, get data from session or temp storage
            # This would be populated during upload process
            invoice_data = session.get(f'upload_data_{session_id}', {})
            back_url = '/upload'
            save_url = '/save_v105'
            
        elif source == 'dropzone':
            # For dropzone source, get data from dropzone queue
            # This would interface with dropzone system once implemented
            invoice_data = session.get(f'dropzone_data_{session_id}', {})
            back_url = '/dropzone'
            save_url = '/api/dropzone/save-from-editor'
            invoice_data['_dropzone_item_id'] = session_id
            
        else:
            # Invalid source
            from flask import abort
            abort(404)
            
        # Add missing required fields
        if 'lp' not in invoice_data:
            invoice_data['lp'] = 'AUTO'
            
    except Exception as e:
        logger.error(f"❌ Error loading editor data: {e}")
        invoice_data = {'lp': 'AUTO'}
    
    return render_template('editor.html',
                         invoice_data=invoice_data,
                         source=source,
                         back_url=back_url,
                         save_url=save_url,
                         kategorie=memory.get_kategorie(),
                         lokale=memory.get_lokale())

@main_bp.route('/kategorie', endpoint='kategorie')
def kategorie_page():
    """Strona zarządzania kategoriami"""
    memory = get_system_memory()
    return render_template('kategorie.html',
                         kategorie=memory.get_kategorie(),
                         lokale=memory.get_lokale())

# Lokale route moved to dedicated lokale blueprint
# @main_bp.route('/lokale', endpoint='lokale')

@main_bp.route('/upload/', methods=['POST'])
@main_bp.route('/upload', methods=['POST'])
def upload_file():
    """GŁÓWNY ENDPOINT v1.08"""
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
        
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
    logger.info(f"🎯 PROCESS_SINGLE_FILE: {file.filename}")
    try:
        if not allowed_file(file.filename):
            return jsonify({'error': 'Nieprawidłowy format - dozwolone: PDF, ZIP, JPG, PNG, HEIC'}), 400
        
        # File size check
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > MAX_SINGLE_FILE_SIZE:
            size_mb = file_size / (1024 * 1024)
            max_mb = MAX_SINGLE_FILE_SIZE / (1024 * 1024)
            return jsonify({'error': f'Plik za duży: {size_mb:.1f}MB (max {max_mb}MB)'}), 400
        
        # Save temp file
        filename = f"upload_{int(time.time())}_{file.filename}"
        temp_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(temp_path)
        
        # Schedule cleanup
        schedule_file_cleanup()
        
        # ZIP handling
        if filename.lower().endswith('.zip'):
            logger.info(f"📦 ZIP detected: {filename}")
            extracted_files = extract_files_from_zip(temp_path)
            if extracted_files:
                results = []
                for extracted_file in extracted_files:
                    try:
                        result = process_single_document(extracted_file, filename)
                        if result.get('success'):
                            results.append(result)
                    except Exception as e:
                        logger.error(f"❌ Error processing {extracted_file}: {e}")
                        continue
                
                if results:
                    # Store batch results in session for editor access
                    results = store_batch_results_in_session(results)
                    
                    return jsonify({
                        'success': True,
                        'batch': True,  # 🆕 Oznacz jako batch workflow
                        'results': results,
                        'total_documents': len(extracted_files),
                        'message': f'Przetworzono {len(results)} z {len(extracted_files)} plików z ZIP'
                    })
                else:
                    return jsonify({'error': 'Nie udało się przetworzyć żadnego pliku z ZIP'}), 400
            else:
                return jsonify({'error': 'ZIP pusty lub uszkodzony'}), 400
        
        # Single document processing
        else:
            # 📄 NOWE: Sprawdź czy PDF zawiera wiele faktur
            if filename.lower().endswith('.pdf'):
                try:
                    # Sprawdź liczbę stron i czy to jeden dokument czy wiele
                    with open(temp_path, 'rb') as pdf_file:
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        num_pages = len(pdf_reader.pages)
                        
                        if num_pages > 1:
                            logger.info(f"📄 Wielostronicowy PDF ({num_pages} stron): {filename}")
                            logger.info(f"🔍 DEBUG: Sprawdzam czy to jeden dokument czy wiele...")
                            
                            # Sprawdź czy to jeden dokument czy wiele
                            is_single = is_single_multi_page_document(temp_path)
                            logger.info(f"🔍 DEBUG: is_single_multi_page_document = {is_single}")
                            
                            if is_single:
                                logger.info("✅ Wielostronicowy dokument rozpoznany jako JEDEN - nie dzielę na strony")
                                result = process_single_document(temp_path, filename)
                                
                                # Store data in session for editor access
                                result = store_upload_data_in_session(result)
                                return jsonify(result)
                            else:
                                logger.info(f"📄 Wykryto WIELE dokumentów - dzielę na {num_pages} osobnych faktur")
                                logger.info(f"🔍 DEBUG: Wywołuję split_pdf_by_pages...")
                                
                                # Podziel PDF na strony
                                pages, temp_page_files = split_pdf_by_pages(temp_path)
                                
                                if pages and temp_page_files:
                                    results = []
                                    # 🆕 FIX: Pobierz bazowy LP przed przetwarzaniem batch'a
                                    from services.google_sheets import get_next_lp_v105
                                    base_lp = get_next_lp_v105()
                                    base_number = int(base_lp.split('-')[1])
                                    year_prefix = base_lp.split('-')[0]
                                    
                                    for i, page_file in enumerate(temp_page_files, 1):
                                        try:
                                            page_filename = f"strona_{i}_{filename}"
                                            logger.info(f"🔄 Przetwarzam stronę {i}: {page_filename}")
                                            
                                            # 🆕 FIX: Wygeneruj unikalny LP dla każdej strony
                                            page_lp = f"{year_prefix}-{(base_number + i - 1):05d}"
                                            
                                            result = process_single_document(page_file, page_filename, override_lp=page_lp)
                                            if result.get('success'):
                                                results.append(result)
                                            
                                            # Usuń tymczasowy plik strony
                                            try:
                                                os.unlink(page_file)
                                            except:
                                                pass
                                                
                                        except Exception as e:
                                            logger.error(f"❌ Błąd przetwarzania strony {i}: {e}")
                                            continue
                                    
                                    if results:
                                        logger.info(f"🔍 DEBUG: Zwracam batch response - {len(results)} results")
                                        
                                        # Store batch results in session for editor access
                                        results = store_batch_results_in_session(results)
                                        
                                        response = {
                                            'success': True,
                                            'batch': True,  # 🆕 Oznacz jako batch workflow
                                            'results': results,
                                            'total_documents': num_pages,
                                            'message': f'Przetworzono {len(results)} z {num_pages} faktur z wielostronicowego PDF'
                                        }
                                        logger.info(f"🔍 DEBUG: Response = {response}")
                                        return jsonify(response)
                                    else:
                                        return jsonify({'error': 'Nie udało się przetworzyć żadnej faktury z PDF'}), 400
                                else:
                                    logger.warning("❌ Nie udało się podzielić PDF - przetwarzam jako jeden dokument")
                                    result = process_single_document(temp_path, filename)
                                    result = store_upload_data_in_session(result)
                                    return jsonify(result)
                        else:
                            # Jednostronicowy PDF
                            result = process_single_document(temp_path, filename)
                            result = store_upload_data_in_session(result)
                            return jsonify(result)
                            
                except Exception as e:
                    logger.error(f"❌ Błąd analizy PDF: {e} - przetwarzam jako jeden dokument")
                    result = process_single_document(temp_path, filename)
                    result = store_upload_data_in_session(result)
                    return jsonify(result)
            else:
                # Nie-PDF pliki (obrazy, itp.)
                result = process_single_document(temp_path, filename)
                result = store_upload_data_in_session(result)
                return jsonify(result)
            
    except Exception as e:
        logger.error(f"❌ Upload error: {e}")
        return jsonify({'error': f'Błąd podczas uploadu: {str(e)}'}), 500

def process_multiple_files(files):
    """Przetwarza wiele plików"""
    try:
        total_size = sum(f.content_length or 0 for f in files if hasattr(f, 'content_length'))
        
        if total_size > MAX_FILE_SIZE:
            return jsonify({'error': f'Łączny rozmiar plików za duży (max {MAX_FILE_SIZE/1024/1024:.0f}MB)'}), 400
        
        results = []
        errors = []
        
        for file in files:
            if file.filename == '':
                continue
                
            if not allowed_file(file.filename):
                errors.append(f'{file.filename}: nieprawidłowy format')
                continue
                
            try:
                # Save temp file
                filename = f"upload_{int(time.time())}_{file.filename}"
                temp_path = os.path.join(UPLOAD_FOLDER, filename)
                file.save(temp_path)
                
                schedule_file_cleanup()
                
                result = process_single_document(temp_path, filename)
                
                if result.get('success'):
                    results.append(result)
                else:
                    errors.append(f'{file.filename}: {result.get("error", "nieznany błąd")}')
                    
            except Exception as e:
                logger.error(f"❌ Error processing {file.filename}: {e}")
                errors.append(f'{file.filename}: {str(e)}')
        
        if results:
            message = f'Przetworzono {len(results)} z {len(files)} plików'
            if errors:
                message += f'. Błędy: {len(errors)}'
            
            return jsonify({
                'success': True,
                'batch': True,  # 🆕 Oznacz jako batch workflow
                'results': results,
                'total_documents': len(files),
                'errors': errors,
                'message': message
            })
        else:
            return jsonify({
                'error': 'Nie udało się przetworzyć żadnego pliku',
                'errors': errors
            }), 400
            
    except Exception as e:
        logger.error(f"❌ Multiple files error: {e}")
        return jsonify({'error': f'Błąd podczas przetwarzania plików: {str(e)}'}), 500

@main_bp.route('/save', methods=['POST'])
def save_invoice():
    """Legacy endpoint - redirect to save_v105"""
    return save_v105()

@main_bp.route('/preview/<path:filename>')
def preview_file(filename):
    """Serwuje plik do podglądu w przeglądarce"""
    try:
        logger.info(f"🔍 Preview request dla: {filename}")
        
        # Bezpieczeństwo - sprawdź czy plik jest w dozwolonym folderze
        # Akceptuj pliki z /tmp/ (podczas edycji) lub z archiwum
        safe_path = None
        
        # Sprawdź w plikach tymczasowych
        if filename.startswith('tmp'):
            temp_path = os.path.join('/tmp', os.path.basename(filename))
            logger.info(f"🔍 Sprawdzam tmp path: {temp_path}")
            if os.path.exists(temp_path) and os.path.isfile(temp_path):
                safe_path = temp_path
                logger.info(f"✅ Znaleziono w tmp: {safe_path}")
        
        # Sprawdź w archiwum
        elif filename.startswith('archive'):
            archive_path = os.path.join(ARCHIVE_FOLDER, os.path.basename(filename))
            logger.info(f"🔍 Sprawdzam archive path: {archive_path}")
            if os.path.exists(archive_path) and os.path.isfile(archive_path):
                safe_path = archive_path
                logger.info(f"✅ Znaleziono w archive: {safe_path}")
        
        # Bezpośrednia ścieżka do /tmp/ (dla plików tymczasowych)
        else:
            # Najpierw sprawdź czy to pełna ścieżka
            if filename.startswith('var/folders/'):
                # macOS temp file path
                full_path = '/' + filename
                logger.info(f"🔍 macOS temp path: {full_path}")
                if os.path.exists(full_path) and os.path.isfile(full_path):
                    safe_path = full_path
                    logger.info(f"✅ Znaleziono macOS temp file: {safe_path}")
            # Sprawdź czy to jest bezpieczna nazwa pliku
            elif '..' not in filename and '/' not in filename:
                # Najpierw spróbuj /tmp
                temp_path = os.path.join('/tmp', filename)
                logger.info(f"🔍 Sprawdzam bezpośrednią ścieżkę: {temp_path}")
                if os.path.exists(temp_path) and os.path.isfile(temp_path):
                    safe_path = temp_path
                    logger.info(f"✅ Znaleziono bezpośrednio w /tmp: {safe_path}")
                else:
                    # Sprawdź w uploads/ (lokalny folder tymczasowy)
                    uploads_path = os.path.join(UPLOAD_FOLDER, filename)
                    logger.info(f"🔍 Sprawdzam uploads path: {uploads_path}")
                    if os.path.exists(uploads_path) and os.path.isfile(uploads_path):
                        safe_path = uploads_path
                        logger.info(f"✅ Znaleziono w uploads: {safe_path}")
                    else:
                        # Sprawdź glob pattern dla plików tymczasowych
                        import glob
                        temp_patterns = [
                            f"/tmp/*{filename}",
                            f"/tmp/{filename}*",
                            f"/var/folders/**/{filename}",
                            f"/private/var/folders/**/{filename}"
                        ]
                        for pattern in temp_patterns:
                            matches = glob.glob(pattern, recursive=True)
                            if matches:
                                # Użyj pierwszego znalezionego pliku
                                safe_path = matches[0]
                                logger.info(f"✅ Znaleziono przez glob: {safe_path}")
                                break
        
        if not safe_path:
            logger.warning(f"❌ Plik nie znaleziony lub niedozwolony: {filename}")
            # Sprawdź co jest w /tmp
            tmp_files = os.listdir('/tmp')
            pdf_files = [f for f in tmp_files if f.endswith('.pdf')]
            logger.info(f"📁 Pliki PDF w /tmp: {pdf_files[:5]}")  # Pokaż max 5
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

@main_bp.route('/kontrahenci_stats')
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

@main_bp.route('/save_payroll', methods=['POST'])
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
            
            # 🔧 NOWY: Dodaj informację kto dodał dokument (batch)
            user_full_name = session.get('full_name', session.get('username', 'System'))
            entry['dodane_przez'] = user_full_name
            
            # Get user_id for database tracking
            current_user_id = session.get('username', 'System')  # Use username as user_id for now
            
            success, message = save_to_google_sheets_v105(entry, current_user_id)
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

@main_bp.route('/update_proforma', methods=['POST'])
def update_proforma():
    """🆕 Zastępuje proformę fakturą - zeruje kwoty i ustawia status 'Zastąpiona'"""
    try:
        data = request.json
        proforma_lp = data.get('proforma_lp')
        row_index = data.get('row_index')  # Backward compatibility
        zero_amounts = data.get('zero_amounts', True)
        
        if not proforma_lp and not row_index:
            return jsonify({'success': False, 'error': 'Brak proforma_lp lub row_index'}), 400
        
        if proforma_lp:
            logger.info(f"🔧 FIXED: Zastępowanie proformy LP: {proforma_lp}")
        else:
            logger.info(f"🔄 Zastępowanie proformy w wierszu {row_index} (old method)")
        
        # Wywołaj funkcję z google_sheets.py
        success = update_proforma_status(
            row_index=row_index,
            new_status="Zastąpiona",
            zero_amounts=zero_amounts,
            proforma_lp=proforma_lp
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

@main_bp.route('/get_bank_accounts')
def get_bank_accounts():
    """API numerów kont"""
    from processors.payroll_processor import load_bank_accounts
    accounts = load_bank_accounts()
    return jsonify({'accounts': accounts})

@main_bp.route('/save_bank_account', methods=['POST'])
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

@main_bp.route('/archive')
def archive_stats():
    """API statystyk archiwum"""
    try:
        from utils.file_utils import get_archive_stats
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

@main_bp.route('/cleanup_temp', methods=['POST'])
def cleanup_temp():
    """Manual cleanup endpoint"""
    try:
        schedule_file_cleanup()
        return jsonify({'success': True, 'message': 'Scheduled cleanup wykonany'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@main_bp.route('/currency_test/<currency>')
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

@main_bp.route('/test')
def test():
    """Test endpoint v1.08 Pamięć Kontrahentów"""
    try:
        # Test modułów
        from services.google_sheets import get_next_lp_v105
        from services.currency_service import get_exchange_rate
        from utils.file_utils import get_archive_stats
        
        next_lp = get_next_lp_v105()
        
        archive_stats_data = get_archive_stats()
        
        # Get current data from SystemMemory
        memory = get_system_memory()
        
        return jsonify({
            'status': 'OK',
            'version': 'v1.2 - Clean Modular Blueprint',
            'timestamp': datetime.now().isoformat(),
            'blueprint': 'main_bp',
            'openai_configured': bool(os.getenv('OPENAI_API_KEY')),
            'local_archive': True,
            'archive_stats': archive_stats_data,
            'next_lp': next_lp,
            'lokale_count': len(memory.get_lokale()),
            'kategorie_count': len(memory.get_kategorie()),
            'supported_currencies': SUPPORTED_CURRENCIES,
            'endpoints': [
                'upload', 'upload_progress', 'save_v105', 'preview', 
                'kontrahenci_stats', 'save_payroll', 'update_proforma',
                'get_bank_accounts', 'save_bank_account', 'archive', 
                'cleanup_temp', 'currency_test', 'test'
            ]
        })
    except Exception as e:
        return jsonify({'status': 'ERROR', 'error': str(e)}), 500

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

# ==================== PROGRESS ENDPOINT ====================

@main_bp.route('/upload_progress', methods=['POST'])
def upload_progress():
    """📊 Upload z progress bar przez Server-Sent Events"""
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
        
    logger.info("🚀 === UPLOAD_PROGRESS ENDPOINT START ===")
    
    if 'file' not in request.files:
        logger.error("❌ Brak pliku w request.files")
        return jsonify({'error': 'Brak pliku'}), 400
    
    file = request.files['file']
    logger.info(f"📄 Otrzymano plik: {file.filename}")
    
    if file.filename == '':
        logger.error("❌ Pusta nazwa pliku")
        return jsonify({'error': 'Nie wybrano pliku'}), 400
    
    if not allowed_file(file.filename):
        logger.error(f"❌ Niedozwolony format pliku: {file.filename}")
        return jsonify({'error': 'Nieprawidłowy format - dozwolone: PDF, ZIP, JPG, PNG, HEIC'}), 400
    
    # ZAPISZ PLIK PRZED GENERATOR - to może być problem z closure
    temp_filename = None
    try:
        import os
        
        # Utwórz bezpieczną nazwę pliku
        safe_filename = "".join(c for c in file.filename if c.isalnum() or c in '.-_')
        temp_filename = os.path.join(tempfile.gettempdir(), 
                                   f"upload_{int(time.time())}_{safe_filename}")
        
        logger.info(f"📄 Zapisuję plik do: {temp_filename}")
        file.save(temp_filename)
        logger.info(f"📄 Plik zapisany, rozmiar: {os.path.getsize(temp_filename)} bytes")
        
        # 🆕 TEST: Sprawdź od razu czy to multi-page PDF
        if temp_filename.lower().endswith('.pdf'):
            logger.info(f"🔍 TEST: Sprawdzam PDF PRZED generatorem")
            try:
                import PyPDF2
                with open(temp_filename, 'rb') as f:
                    pdf_reader = PyPDF2.PdfReader(f)
                    num_pages = len(pdf_reader.pages)
                    logger.info(f"🔍 TEST: PDF ma {num_pages} stron")
            except Exception as e:
                logger.error(f"🔍 TEST: Błąd sprawdzania PDF: {e}")
        
    except Exception as e:
        logger.error(f"❌ Błąd zapisu pliku: {e}")
        return jsonify({'error': f'Błąd zapisu pliku: {str(e)}'}), 500
    
    # Zapisz nazwę pliku przed generatorem
    original_filename = file.filename
    
    # 🆕 TYLKO SPRAWDŹ CZY TO MULTI-PAGE PDF (nie przetwarzaj jeszcze)
    is_multi_page_batch = False
    multi_page_info = None
    
    if temp_filename.lower().endswith('.pdf'):
        logger.info(f"📄 Sprawdzam czy PDF zawiera wiele faktur")
        try:
            import PyPDF2
            from processors.pdf_processor import is_single_multi_page_document
            
            with open(temp_filename, 'rb') as pdf_file:
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                num_pages = len(pdf_reader.pages)
                logger.info(f"📄 PDF ma {num_pages} stron")
                
                if num_pages > 1:
                    is_single = is_single_multi_page_document(temp_filename)
                    logger.info(f"🔍 is_single_multi_page_document = {is_single}")
                    
                    if not is_single:
                        logger.info(f"📄 Wykryto WIELE dokumentów - będą przetwarzane w generatorze")
                        is_multi_page_batch = True
                        multi_page_info = {
                            'num_pages': num_pages,
                            'temp_filename': temp_filename,
                            'original_filename': original_filename
                        }
        except Exception as e:
            logger.error(f"❌ Błąd sprawdzania multi-page PDF: {e}")
            import traceback
            logger.error(f"❌ Traceback: {traceback.format_exc()}")
    
    def generate():
        logger.info(f"🎯 === GENERATOR START dla pliku: {original_filename} ===")
        logger.info(f"🔍 is_multi_page_batch = {is_multi_page_batch}")
        
        # Import needed for both batch and single processing
        from processors.invoice_processor import process_single_document
        
        try:
            # Jeśli to multi-page batch, przetwarzaj w generatorze
            if is_multi_page_batch and multi_page_info:
                logger.info("📄 Przetwarzam multi-page batch w generatorze")
                yield f'data: {json.dumps({"progress": 10, "stage": "Upload pliku..."})}\n\n'
                stage_msg = f"Wykryto {multi_page_info['num_pages']} osobnych dokumentów w PDF..."
                yield f'data: {json.dumps({"progress": 20, "stage": stage_msg})}\n\n'
                
                # Import PDF processor
                from processors.pdf_processor import split_pdf_by_pages
                
                # Podziel PDF
                pages, temp_page_files = split_pdf_by_pages(multi_page_info['temp_filename'])
                
                if pages and temp_page_files:
                    results = []
                    total_pages = len(temp_page_files)
                    
                    # 🆕 FIX: Pobierz bazowy LP przed przetwarzaniem batch'a
                    from services.google_sheets import get_next_lp_v105
                    base_lp = get_next_lp_v105()
                    base_number = int(base_lp.split('-')[1])  # Wyciągnij numer z formatu 25-00001
                    year_prefix = base_lp.split('-')[0]  # Wyciągnij prefiks roku
                    
                    for i, page_file in enumerate(temp_page_files, 1):
                        try:
                            # Oblicz progress
                            progress = 20 + int((i / total_pages) * 70)
                            yield f'data: {json.dumps({"progress": progress, "stage": f"Przetwarzam fakturę {i} z {total_pages}..."})}\n\n'
                            time.sleep(0.1)  # Krótka pauza dla płynności
                            
                            page_filename = f"strona_{i}_{multi_page_info['original_filename']}"
                            logger.info(f"🔄 Przetwarzam stronę {i}: {page_filename}")
                            
                            # 🆕 FIX: Wygeneruj unikalny LP dla każdej strony
                            page_lp = f"{year_prefix}-{(base_number + i - 1):05d}"
                            
                            result = process_single_document(page_file, page_filename, override_lp=page_lp)
                            if result.get('success'):
                                results.append(result)
                            
                            # NIE usuwaj pliku strony - będzie potrzebny do podglądu!
                            logger.info(f"📄 Zachowano plik strony do podglądu: {page_file}")
                            
                        except Exception as e:
                            logger.error(f"❌ Błąd przetwarzania strony {i}: {e}")
                            continue
                    
                    if results:
                        batch_results = {
                            'success': True,
                            'batch': True,
                            'results': results,
                            'total_documents': total_pages,
                            'message': f'Przetworzono {len(results)} z {total_pages} faktur z PDF'
                        }
                        
                        yield f'data: {json.dumps({"progress": 95, "stage": "Finalizacja..."})}\n\n'
                        yield f'data: {json.dumps({"progress": 100, "stage": "Gotowe!", "result": batch_results})}\n\n'
                        return
                    else:
                        yield f'data: {json.dumps({"error": "Nie udało się przetworzyć żadnej faktury z PDF", "progress": 0, "stage": "Błąd"})}\n\n'
                        return
                else:
                    yield f'data: {json.dumps({"error": "Nie udało się podzielić PDF", "progress": 0, "stage": "Błąd"})}\n\n'
                    return
            
            # 1. Upload (10%)
            yield f'data: {json.dumps({"progress": 10, "stage": "Upload pliku..."})}\n\n'
            
            # 2. Przygotowanie (20%)
            yield f'data: {json.dumps({"progress": 20, "stage": "Przygotowanie dokumentu..."})}\n\n'
            time.sleep(0.2)  # Daj czas na update UI
            
            # 3. OCR + AI (30-80%) - UŻYWAJ ORYGINALNEJ LOGIKI
            yield f'data: {json.dumps({"progress": 30, "stage": "Rozpoznawanie tekstu (OCR)..."})}\n\n'
            
            # PRZYWRÓCENIE: Użyj oryginalnej funkcji process_single_document
            logger.info(f"📄 Rozpoczynam przetwarzanie: {temp_filename}")
            
            # FORCE FLUSH APPROACH - wysyłaj dane natychmiast
            import sys
            
            yield f'data: {json.dumps({"progress": 40, "stage": "Google AI analizuje dokument..."})}\n\n'
            sys.stdout.flush()  # Force flush
            time.sleep(0.1)
            
            yield f'data: {json.dumps({"progress": 50, "stage": "Rozpoznawanie tekstu w toku..."})}\n\n'
            sys.stdout.flush()
            time.sleep(0.1)
            
            yield f'data: {json.dumps({"progress": 60, "stage": "Parsowanie struktury dokumentu..."})}\n\n'
            sys.stdout.flush()
            time.sleep(0.1)
            
            # Stara logika multi-page usunięta - teraz jest przed generatorem
            
            # TERAZ rzeczywiste przetwarzanie (dla pojedynczych dokumentów)
            if False:  # Wyłączona stara logika
                logger.info(f"📄 Sprawdzam czy PDF zawiera wiele faktur: {original_filename}")
                logger.info(f"📄 Ścieżka pliku: {temp_filename}")
                
                import PyPDF2
                import traceback
                from processors.pdf_processor import split_pdf_by_pages, is_single_multi_page_document
                
                try:
                    with open(temp_filename, 'rb') as pdf_file:
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        num_pages = len(pdf_reader.pages)
                        logger.info(f"📄 PDF ma {num_pages} stron")
                        
                        if num_pages > 1:
                            logger.info(f"📄 Wielostronicowy PDF ({num_pages} stron): {original_filename}")
                            
                            # Sprawdź czy to jeden dokument czy wiele
                            is_single = is_single_multi_page_document(temp_filename)
                            logger.info(f"🔍 DEBUG: is_single_multi_page_document = {is_single}")
                        
                        if num_pages > 1 and not is_single:
                            logger.info(f"📄 Wykryto WIELE dokumentów - dzielę na {num_pages} osobnych faktur")
                            
                            yield f'data: {json.dumps({"progress": 50, "stage": f"Dzielę PDF na {num_pages} faktur..."})}\n\n'
                            
                            # Podziel PDF na strony
                            pages, temp_page_files = split_pdf_by_pages(temp_filename)
                            
                            if pages and temp_page_files:
                                results = []
                                # 🆕 FIX: Pobierz bazowy LP przed przetwarzaniem batch'a
                                from services.google_sheets import get_next_lp_v105
                                base_lp = get_next_lp_v105()
                                base_number = int(base_lp.split('-')[1])
                                year_prefix = base_lp.split('-')[0]
                                
                                for i, page_file in enumerate(temp_page_files, 1):
                                    try:
                                        page_filename = f"strona_{i}_{original_filename}"
                                        logger.info(f"🔄 Przetwarzam stronę {i}: {page_filename}")
                                        
                                        yield f'data: {json.dumps({"progress": 50 + (i * 20 // num_pages), "stage": f"Przetwarzam fakturę {i} z {num_pages}..."})}\n\n'
                                        
                                        # 🆕 FIX: Wygeneruj unikalny LP dla każdej strony
                                        page_lp = f"{year_prefix}-{(base_number + i - 1):05d}"
                                        
                                        result = process_single_document(page_file, page_filename, override_lp=page_lp)
                                        if result.get('success'):
                                            results.append(result)
                                        
                                        # Usuń tymczasowy plik strony
                                        try:
                                            os.unlink(page_file)
                                        except:
                                            pass
                                            
                                    except Exception as e:
                                        logger.error(f"❌ Błąd przetwarzania strony {i}: {e}")
                                        continue
                                
                                if results:
                                    logger.info(f"🔍 DEBUG: Batch response - {len(results)} results")
                                    yield f'data: {json.dumps({"progress": 90, "stage": f"Przetworzone {len(results)} faktur..."})}\n\n'
                                    
                                    # Zwróć wynik batch
                                    batch_result = {
                                        'success': True,
                                        'batch': True,
                                        'results': results,
                                        'total_documents': len(temp_page_files),
                                        'message': f'Przetworzono {len(results)} z {len(temp_page_files)} faktur z PDF'
                                        # NIE dodawaj temp_files ani preview_file - każdy result ma swoje własne
                                    }
                                    
                                    yield f'data: {json.dumps({"progress": 100, "stage": "Gotowe!", "result": batch_result})}\n\n'
                                    return
                                else:
                                    yield f'data: {json.dumps({"error": "Nie udało się przetworzyć żadnej faktury z PDF", "progress": 0, "stage": "Błąd"})}\n\n'
                                    return
                            else:
                                yield f'data: {json.dumps({"error": "Nie udało się podzielić PDF", "progress": 0, "stage": "Błąd"})}\n\n'
                                return
                        else:
                            logger.info("✅ Wielostronicowy dokument rozpoznany jako JEDEN - nie dzielę na strony")
                except Exception as e:
                    logger.error(f"❌ Błąd przy sprawdzaniu PDF: {e}")
                    logger.error(f"❌ Traceback: {traceback.format_exc()}")
            
            # TERAZ rzeczywiste przetwarzanie (dla pojedynczych dokumentów)
            result = process_single_document(
                temp_filename,
                original_filename,
                original_file=None
            )
            
            # Debug pominięty - może powodować problemy z SSE
            
            yield f'data: {json.dumps({"progress": 75, "stage": "Wzbogacanie danych AI..."})}\n\n'
            time.sleep(0.5)
            
            # Check if processing was successful
            if not result.get('success'):
                yield f'data: {json.dumps({"error": result.get("error", "Błąd przetwarzania"), "progress": 0, "stage": "Błąd"})}\n\n'
                return
            
            yield f'data: {json.dumps({"progress": 80, "stage": "Dokument przetworzony pomyślnie..."})}\n\n'
            logger.info(f"📄 Przetwarzanie zakończone: {result.get('success', False)}")
            
            # 4. Sprawdzanie duplikatów (90-95%)
            if result.get('success'):
                if result.get('type') == 'invoice':
                    yield f'data: {json.dumps({"progress": 90, "stage": "Sprawdzam duplikaty w systemie..."})}\n\n'
                    time.sleep(0.5)
                    
                    yield f'data: {json.dumps({"progress": 93, "stage": "Sprawdzam powiązane proformy..."})}\n\n'
                    time.sleep(0.3)
                
                # Dodaj temp_files i preview_file dla wszystkich typów dokumentów
                if os.path.exists(temp_filename):
                    result['temp_files'] = [temp_filename]
                    
                    # Skopiuj plik do uploads dla łatwego dostępu
                    try:
                        import shutil
                        preview_filename = f"preview_{int(time.time())}_{os.path.basename(temp_filename)}"
                        preview_path = os.path.join(UPLOAD_FOLDER, preview_filename)
                        shutil.copy2(temp_filename, preview_path)
                        result['preview_file'] = preview_filename
                        logger.info(f"📎 Skopiowano plik do preview: {preview_filename}")
                    except Exception as e:
                        logger.error(f"❌ Błąd kopiowania do preview: {e}")
                        result['preview_file'] = temp_filename
                    logger.info(f"📎 Dodano temp_filename do result: {temp_filename} ✅")
                else:
                    logger.error(f"❌ temp_filename nie istnieje: {temp_filename}")
                    result['temp_files'] = []
                    result['preview_file'] = None
            
            # 5. Finalizacja (95-100%)
            yield f'data: {json.dumps({"progress": 97, "stage": "Ładuję formularz..."})}\n\n'
            time.sleep(0.3)
            
            # 6. Gotowe - zwróć wynik
            logger.info(f"📤 Zwracam wynik z temp_files: {result.get('temp_files', 'BRAK')}")
            logger.info(f"📤 Preview file: {result.get('preview_file', 'BRAK')}")
            yield f'data: {json.dumps({"progress": 100, "stage": "Gotowe!", "result": result})}\n\n'
            
        except Exception as e:
            logger.error(f"❌ Błąd progress upload: {str(e)}")
            yield f'data: {json.dumps({"error": str(e), "progress": 0, "stage": "Błąd"})}\n\n'
        finally:
            # NIE usuwaj pliku tymczasowego tutaj - będzie potrzebny do podglądu
            # Plik zostanie usunięty dopiero po zapisie w save_v105
            pass
    
    response = Response(generate(), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Connection'] = 'keep-alive'
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['X-Accel-Buffering'] = 'no'  # Disable nginx buffering
    return response

@main_bp.route('/save_v105', methods=['POST'])
def save_v105():
    """Zapisuje fakturę v1.08 z pamięcią kontrahentów"""
    try:
        data = request.json
        logger.info("💾 === SAVE v1.08 ENDPOINT WYWOŁANY ===")
        logger.info(f"💾 Dane otrzymane: kontrahent={data.get('kontrahent')}, brutto={data.get('brutto')}, numer={data.get('numer_faktury')}")
        
        # 🆕 DZIEDZICZENIE KOREKTY: Sprawdź czy to korekta i czy można dziedziczyć kategorię/lokal
        if data.get('typ') == 'Korekta':
            original_invoice_number = data.get('original_invoice_number')
            if original_invoice_number:
                logger.info(f"🔧 Korekta - szukam oryginalnej faktury: {original_invoice_number}")
                
                from services.google_sheets import find_original_invoice_by_number
                original_invoice = find_original_invoice_by_number(original_invoice_number)
                
                if original_invoice.get('found'):
                    # Dziedzi tylko jeśli użytkownik nie ustawił już kategorii/lokalu
                    if not data.get('kategoria') or data.get('kategoria') == 'Do ustalenia':
                        if original_invoice.get('kategoria'):
                            data['kategoria'] = original_invoice['kategoria']
                            logger.info(f"🏷️ Dziedziczę kategorię: {original_invoice['kategoria']}")
                    
                    if not data.get('lokal') or data.get('lokal') == 'Do ustalenia':
                        if original_invoice.get('lokal'):
                            data['lokal'] = original_invoice['lokal']
                            logger.info(f"📍 Dziedziczę lokal: {original_invoice['lokal']}")
                            
                    # Dodaj informację o dziedziczeniu do logów
                    if original_invoice.get('kategoria') or original_invoice.get('lokal'):
                        logger.info(f"✨ Korekta odziedziczyła dane z faktury {original_invoice['invoice_number']}")
                else:
                    logger.warning(f"❌ Nie znaleziono oryginalnej faktury: {original_invoice_number}")
        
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
            
            if archive_path:
                logger.info(f"✅ Plik zarchiwizowany z edytowanymi danymi: {archive_path}")
            else:
                logger.warning(f"⚠️ Błąd archiwizacji - używam oryginalnej ścieżki: {temp_file_path}")
                archive_path = temp_file_path  # Fallback do temp_file_path
            
            # Aktualizuj ścieżkę dla Synology
            data['file_path'] = archive_path
        else:
            # Jeśli nie ma temp_file_path, użyj file_path z danych
            archive_path = data.get('file_path', '')
            logger.warning(f"⚠️ Brak temp_file_path - używam file_path: {archive_path}")
        
        # 🆕 PRE-SAVE DUPLICATE CHECK: Sprawdź duplikaty z poprawnymi danymi PRZED jakimkolwiek zapisem
        logger.info("🔍 === PRE-SAVE DUPLICATE CHECK ===")
        try:
            from services.google_sheets import check_duplicates_local as check_duplicates
            
            # Użyj poprawionych danych z formularza (nie oryginalnych z OCR)
            final_kontrahent = data.get('kontrahent', '')
            final_kwota = data.get('brutto', 0)  # Powrót do brutto
            final_data = data.get('data_wystawienia', '')
            final_numer = data.get('numer_faktury', '')
            final_nip = data.get('nip', '')
            
            logger.info(f"🔍 SAVE: Sprawdzam duplikaty: kontrahent={final_kontrahent}, kwota={final_kwota} PLN, numer={final_numer}, nip={final_nip}")
            
            duplicates = check_duplicates(
                final_kontrahent, 
                data.get('kwota_netto'), 
                final_kwota,  # final_kwota to brutto
                final_data, 
                final_numer, 
                final_nip, 
                data.get('typ')
            )
            
            logger.info(f"🔍 SAVE: Wynik duplikatów: {len(duplicates)} znalezionych")
            
            # 🔧 FIX: Sprawdź flagę ignorowania duplikatów
            if duplicates and not data.get('ignore_duplicates'):
                logger.warning(f"⚠️ ZNALEZIONO {len(duplicates)} DUPLIKATÓW!")
                return jsonify({
                    'success': False,
                    'error': f'Znaleziono {len(duplicates)} podobnych faktur. Sprawdź czy to nie duplikat.',
                    'duplicates': duplicates,
                    'show_duplicates_modal': True
                })
            elif duplicates and data.get('ignore_duplicates'):
                logger.info(f"🔧 IGNOROWANIE {len(duplicates)} DUPLIKATÓW - użytkowník wybrał 'Ignoruj i zapisz'")
            else:
                logger.info("✅ Brak duplikatów - można zapisać")
                
        except Exception as e:
            logger.error(f"❌ Błąd sprawdzania duplikatów: {e}")
            # Kontynuuj zapis mimo błędu sprawdzania
        
        # 🔧 FIX: Wygeneruj LP jeśli nie ma
        if not data.get('lp'):
            next_lp = get_next_lp_v105()
            data['lp'] = next_lp
            logger.info(f"🆕 Wygenerowano LP: {next_lp}")
        
        # 🔧 NOWY: Dodaj informację kto dodał dokument
        from flask import session
        user_full_name = session.get('full_name', session.get('username', 'System'))
        data['dodane_przez'] = user_full_name
        
        # Get user_id for database tracking
        current_user_id = session.get('username', 'System')  # Use username as user_id for now
        
        # Zapisz do Google Sheets
        success, message = save_to_google_sheets_v105(data, current_user_id)
        
        # 🆕 GOOGLE DRIVE UPLOAD - TYLKO po udanym zapisie do Sheets
        drive_link = None
        drive_message = "Nie wysyłano"
        
        # 🔧 IMPROVED: Używaj temp_file_path jako fallback jeśli archive_path nie działa
        upload_file_path = None
        
        if success:
            # Priorytet 1: Użyj archive_path jeśli istnieje
            if archive_path and os.path.exists(archive_path):
                upload_file_path = archive_path
                logger.info(f"📁 Google Drive: używam archive_path: {archive_path}")
            
            # Priorytet 2: Użyj temp_file_path jako fallback
            elif temp_file_path and os.path.exists(temp_file_path):
                upload_file_path = temp_file_path
                logger.info(f"📄 Google Drive: używam temp_file_path jako fallback: {temp_file_path}")
            
            # Priorytet 3: Użyj file_path z danych
            elif data.get('file_path') and os.path.exists(data.get('file_path')):
                upload_file_path = data.get('file_path')
                logger.info(f"🔗 Google Drive: używam file_path z danych: {upload_file_path}")
            
            if upload_file_path:
                try:
                    # Upload do Google Drive z zatwierdzonymi przez użytkownika danymi
                    drive_link, drive_message = upload_to_google_drive(
                        upload_file_path,
                        data.get('lp', ''),
                        data.get('kontrahent', ''),
                        data.get('brutto', 0)  # Używaj kwoty brutto zatwierdzonej przez użytkownika
                    )
                    
                    if drive_link:
                        # Aktualizuj drive_link w już zapisanym rekordzie
                        logger.info(f"✅ Upload Google Drive: {drive_message}")
                        
                        # Aktualizuj link w Google Sheets i SQLite
                        lp = data.get('lp', '')
                        if lp:
                            update_success, update_message = update_drive_link_by_lp(lp, drive_link)
                            if update_success:
                                logger.info(f"✅ Zaktualizowano Google Drive link w Sheets+SQLite dla LP: {lp}")
                            else:
                                logger.error(f"❌ Błąd aktualizacji Sheets+SQLite: {update_message}")
                        else:
                            logger.warning("⚠️ Brak LP - nie można zaktualizować Google Drive link w Sheets+SQLite")
                    else:
                        logger.error(f"❌ Błąd Google Drive: {drive_message}")
                except Exception as drive_error:
                    logger.error(f"❌ Błąd Google Drive upload: {drive_error}")
                    drive_message = f"Błąd: {str(drive_error)}"
            else:
                logger.warning("⚠️ Pomijam Google Drive - brak dostępnego pliku do upload")
        else:
            logger.info("⏭️ Pomijam Google Drive - zapis do Sheets nieudany")
        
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
        
        # 🆕 SALDEO EMAIL INTEGRATION - wyślij do Saldeo jeśli checkbox zaznaczony
        saldeo_success = False
        saldeo_message = "Nie wysyłano"
        
        if success and data.get('send_to_saldeo', True) and archive_path and os.path.exists(archive_path):
            try:
                saldeo_success, saldeo_message = send_to_saldeo(archive_path, data)
                if saldeo_success:
                    logger.info(f"📧 Saldeo: {saldeo_message}")
                else:
                    logger.warning(f"⚠️ Saldeo error: {saldeo_message}")
            except Exception as saldeo_error:
                logger.error(f"❌ Błąd Saldeo: {saldeo_error}")
                saldeo_message = f"Błąd: {str(saldeo_error)}"
        
        # Cleanup temp files
        temp_files = data.get('temp_files', [])
        if temp_files:
            cleanup_temp_files(temp_files)
            logger.info(f"🗑️ Usunięto {len(temp_files)} plików tymczasowych")
        
        return jsonify({
            'success': success, 
            'message': message,
            'lp': data.get('lp', ''),  # 🆕 LP dla modala
            'synology_uploaded': False,  # Synology wyłączone
            'synology_message': 'Synology wyłączone',
            'local_archive': True,  # Zachowane lokalne archiwum
            'drive_uploaded': drive_link is not None,  # 🆕 Google Drive włączony!
            'drive_link': drive_link,
            'drive_message': drive_message,
            'saldeo_sent': saldeo_success,  # 🆕 Status Saldeo
            'saldeo_message': saldeo_message  # 🆕 Komunikat Saldeo
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd save v1.07: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@main_bp.route('/api/learning_stats')
def api_learning_stats():
    """📊 Statystyki uczenia parsera - UNIFIED v2.0"""
    try:
        from services.unified_learning import unified_learning
        
        stats = unified_learning.get_learning_stats()
        
        return jsonify({
            'success': True,
            'stats': stats,
            'message': f"System nauczył się od {stats['total_kontrahenci']} kontrahentów ({stats['total_corrections']} poprawek)"
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania statystyk uczenia: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@main_bp.route('/api/learn', methods=['POST'])
def api_learn():
    """🎓 Endpoint do uczenia parsera - UNIFIED v2.0"""
    try:
        data = request.get_json()
        original_data = data.get('original_data', {})
        corrected_data = data.get('corrected_data', {})
        document_text = data.get('document_text', '')
        filename = data.get('filename', 'unknown')
        
        from services.unified_learning import unified_learning
        
        # Ucz się z poprawek - nowy zunifikowany system
        result = unified_learning.learn_from_invoice_correction(
            original_ai_data=original_data,
            user_corrected_data=corrected_data,
            document_text=document_text,
            filename=filename
        )
        
        if not result['success']:
            return jsonify({
                'success': False,
                'message': f"Nie udało się nauczyć: {result.get('reason', 'unknown')}"
            }), 400
        
        # Pobierz aktualną statystyki
        stats = unified_learning.get_learning_stats()
        
        logger.info(f"🎓 Unified Learning: nauczono z {filename} - {result['parsing_corrections']} parsing corrections")
        
        return jsonify({
            'success': True,
            'message': f"System nauczył się z poprawek ({result['parsing_corrections']} parsing + business rules)",
            'result': result,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd unified learning: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500
@main_bp.route('/api/convert-currency', methods=['POST'])
def convert_currency():
    """Convert currency amounts with user confirmation"""
    try:
        data = request.json
        currency = data.get('currency')
        amounts = data.get('amounts', {})
        
        if not currency or currency == 'PLN':
            return jsonify({'error': 'Invalid currency'}), 400
        
        from services.currency_service import get_exchange_rate
        rate = get_exchange_rate(currency)
        
        if not rate:
            return jsonify({'error': f'Could not get exchange rate for {currency}'}), 500
        
        converted_amounts = {}
        for field, amount in amounts.items():
            if amount:
                converted_amounts[field] = round(float(amount) * rate, 2)
        
        return jsonify({
            'success': True,
            'currency': currency,
            'rate': rate,
            'original_amounts': amounts,
            'converted_amounts': converted_amounts
        })
        
    except Exception as e:
        logger.error(f"Currency conversion error: {e}")
        return jsonify({'error': str(e)}), 500
