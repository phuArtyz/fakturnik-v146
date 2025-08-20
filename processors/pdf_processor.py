# processors/pdf_processor.py - PDF and Image processing operations
import logging
import os
import tempfile
import zipfile
import PyPDF2
from io import BytesIO

from services.google_ai import extract_with_google_doc_ai, GOOGLE_DOC_AI_AVAILABLE
from processors.image_processor import process_image_for_ocr, ImageProcessor
from services.invoice_page_merger import process_multipage_invoice

logger = logging.getLogger(__name__)

# Initialize image processor
image_processor = ImageProcessor()

def detect_file_type_by_content(file_path):
    """
    Detekuje rzeczywisty typ pliku na podstawie zawartości (nagłówków), nie rozszerzenia
    """
    try:
        with open(file_path, 'rb') as f:
            header = f.read(16)  # Czytamy pierwsze 16 bajtów
        
        # PDF: zaczyna się od %PDF-
        if header.startswith(b'%PDF-'):
            return '.pdf'
        
        # JPEG: zaczyna się od FF D8 FF
        if header.startswith(b'\xff\xd8\xff'):
            return '.jpg'
        
        # PNG: zaczyna się od 89 50 4E 47 0D 0A 1A 0A
        if header.startswith(b'\x89PNG\r\n\x1a\n'):
            return '.png'
        
        # GIF: zaczyna się od GIF87a lub GIF89a
        if header.startswith(b'GIF87a') or header.startswith(b'GIF89a'):
            return '.gif'
        
        # HEIC: może mieć różne nagłówki, sprawdzamy ftyp i HEIC
        if b'ftyp' in header and (b'heic' in header.lower() or b'heix' in header.lower()):
            return '.heic'
        
        # Fallback: jeśli nie rozpoznano, zwróć oryginalne rozszerzenie
        return os.path.splitext(file_path)[1].lower()
        
    except Exception as e:
        logger.error(f"❌ Błąd detekcji typu pliku {file_path}: {e}")
        return os.path.splitext(file_path)[1].lower()

def is_image_file(filename):
    """Check if file is a supported image format - now using content-based detection"""
    # Jeśli filename to ścieżka do pliku, użyj detekcji na podstawie zawartości
    if os.path.exists(filename):
        actual_ext = detect_file_type_by_content(filename)
        original_ext = os.path.splitext(filename)[1].lower()
        
        # Loguj różnicę jeśli wykryto niepoprawne rozszerzenie
        if original_ext != actual_ext:
            logger.warning(f"🚨 WYKRYTO NIEPOPRAWNE ROZSZERZENIE! Plik: {filename}")
            logger.warning(f"   Rozszerzenie w nazwie: {original_ext}")
            logger.warning(f"   Rzeczywisty typ pliku: {actual_ext}")
        
        return actual_ext in {'.jpg', '.jpeg', '.png', '.heic'}
    else:
        # Fallback dla nazw plików bez ścieżki
        ext = os.path.splitext(filename)[1].lower()
        return ext in {'.jpg', '.jpeg', '.png', '.heic'}

def is_pdf_scanned(pdf_file):
    """Sprawdza czy PDF to skan czy tekstowy"""
    try:
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for page in pdf_reader.pages[:2]:
            text += page.extract_text()
        
        text_length = len(text.strip())
        logger.info(f"📄 PDF zawiera {text_length} znaków tekstu")
        
        return text_length < 100
            
    except Exception as e:
        logger.error(f"❌ Błąd sprawdzania PDF: {str(e)}")
        return True

def extract_text_from_document(file_obj, filename="document", fast_mode=False):
    """GŁÓWNY PIPELINE: Obsługuje PDF i obrazy (JPG, PNG, HEIC)"""
    try:
        # Handle both file paths (string) and file objects
        if isinstance(file_obj, str):
            # It's a file path - open and process
            # 🔧 SERENA FIX: If no filename provided, extract from path
            if filename == "document":
                filename = os.path.basename(file_obj)
            
            logger.info(f"🔍 SERENA: Processing file path {file_obj} as filename {filename}")
            logger.info(f"🔍 SERENA: is_image_file({filename}) = {is_image_file(filename)}")
            
            with open(file_obj, 'rb') as f:
                if is_image_file(filename):
                    logger.info(f"📸 SERENA: Processing as IMAGE: {filename}")
                    return extract_text_from_image(f, filename, fast_mode=fast_mode)
                else:
                    logger.info(f"📄 SERENA: Processing as PDF: {filename}")
                    return extract_text_from_pdf(f)
        else:
            # It's already a file object
            logger.info(f"🔍 SERENA: Processing file object as filename {filename}")
            if is_image_file(filename):
                logger.info(f"📸 SERENA: Processing file object as IMAGE: {filename}")
                return extract_text_from_image(file_obj, filename, fast_mode=fast_mode)
            return extract_text_from_pdf(file_obj)
        
    except Exception as e:
        logger.error(f"❌ Błąd przetwarzania dokumentu: {str(e)}")
        return None, None

def extract_text_from_image(image_file, filename, fast_mode=False):
    """Extract text from image using preprocessing + Google Doc AI"""
    try:
        logger.info(f"🖼️ SERENA: Starting image processing for {filename}")
        logger.info(f"🔍 SERENA: File type detected as image, filename extension: {os.path.splitext(filename)[1]}")
        
        # Save to temp file for processing
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1]) as temp_file:
            image_content = image_file.read()
            logger.info(f"📄 SERENA: Read {len(image_content)} bytes from image file")
            temp_file.write(image_content)
            temp_path = temp_file.name
            logger.info(f"💾 SERENA: Saved image to temp path: {temp_path}")
        
        processed_path = temp_path  # Initialize to avoid undefined variable error
        try:
            # ⚡ FAST MODE: Skip heavy image preprocessing for speed
            if fast_mode:
                logger.info(f"⚡ FAST MODE: Skipping image preprocessing for faster processing")
                processed_path = temp_path  # Use original file without preprocessing
            else:
                # Preprocess image for better OCR
                logger.info(f"🔄 SERENA: Starting image preprocessing...")
                processed_path = process_image_for_ocr(temp_path)
                logger.info(f"✅ SERENA: Image preprocessing completed, output: {processed_path}")
            
            # Estimate quality
            logger.info(f"🔍 SERENA: Estimating image quality...")
            quality = image_processor.estimate_quality(processed_path)
            logger.info(f"📊 SERENA: Image quality assessment: {quality}")
            if quality['overall'] == 'poor':
                logger.warning("⚠️ Niska jakość obrazu - wyniki OCR mogą być nieprecyzyjne")
            
            # Use Google Doc AI for OCR
            if GOOGLE_DOC_AI_AVAILABLE:
                logger.info(f"🔍 SERENA: Google Doc AI available, sending image: {processed_path}")
                # Sprawdź rozmiar pliku
                file_size = os.path.getsize(processed_path) / (1024 * 1024)  # MB
                logger.info(f"📄 SERENA: File size: {file_size:.2f} MB")
                
                with open(processed_path, 'rb') as processed_file:
                    # Określ mime_type na podstawie rozszerzenia
                    ext = os.path.splitext(processed_path)[1].lower()
                    mime_type_map = {
                        '.jpg': 'image/jpeg',
                        '.jpeg': 'image/jpeg',
                        '.png': 'image/png',
                        '.heic': 'image/heif'  # Google może nie obsługiwać, ale spróbujmy
                    }
                    mime_type = mime_type_map.get(ext, 'image/jpeg')  # default to JPEG
                    
                    logger.info(f"📸 SERENA: Using mime_type: {mime_type} for extension {ext}")
                    logger.info(f"🚀 SERENA: Calling Google Doc AI extract_with_google_doc_ai...")
                    text, structured_data = extract_with_google_doc_ai(processed_file, mime_type)
                    logger.info(f"📥 SERENA: Google Doc AI returned - text: {type(text)} ({len(text) if text else 0} chars), structured_data: {type(structured_data)}")
                    
                    # Sprawdź czy to błąd zamiast danych
                    if isinstance(structured_data, dict) and 'error' in structured_data:
                        logger.error(f"❌ SERENA: Google AI error detected: {structured_data['error']}")
                        # Zwróć błąd do użytkownika
                        return structured_data['error'], None
                    
                    if text:
                        logger.info(f"✅ SERENA: OCR successful - returned {len(text)} characters")
                        logger.info(f"🔍 SERENA: First 200 chars: {text[:200]}...")
                        if len(text.strip()) > 0:  # Zwróć jakikolwiek tekst dla obrazów
                            logger.info(f"🎉 SERENA: JPG OCR SUCCESS! Returning text and structured data")
                            return text, structured_data
                        else:
                            logger.warning(f"⚠️ SERENA: OCR returned insufficient text: {len(text.strip())} characters")
                            logger.warning(f"🔍 SERENA: Full OCR text: '{text}'")
                    else:
                        logger.error("❌ SERENA: Google Doc AI returned no text at all")
            else:
                logger.error("❌ Google Doc AI niedostępne")
            
            return None, None
            
        finally:
            # Cleanup temp files
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            if 'processed_path' in locals() and processed_path != temp_path and os.path.exists(processed_path):
                os.unlink(processed_path)
                
    except Exception as e:
        logger.error(f"❌ Błąd OCR obrazu: {str(e)}")
        return None, None

def extract_text_from_pdf(pdf_file):
    """GŁÓWNY PIPELINE: Page Merger → Google Doc AI → PyPDF2"""
    try:
        # 🆕 NOWY: Sprawdź czy to wielostronicowa faktura do mergowania
        logger.info("🔍 Sprawdzam czy dokument wymaga łączenia stron...")
        pdf_file.seek(0)
        is_multipage, merged_contexts, merge_error = process_multipage_invoice(pdf_file)
        
        if merge_error:
            logger.warning(f"⚠️ Błąd podczas analizy stron: {merge_error}")
        elif is_multipage:
            logger.info(f"✅ Wykryto wielostronicową fakturę - przetwarzam jako jedną: {len(merged_contexts[0])} znaków")
            # Zwróć pierwszą (i jedyną) zmergowaną fakturę
            return merged_contexts[0], {"multipage_merged": True, "original_pages": len(merged_contexts)}
        elif len(merged_contexts) > 1:
            logger.info(f"📄 Wykryto {len(merged_contexts)} osobnych dokumentów - przetwarzam pierwszy")
            # Dla wielu osobnych dokumentów, weź pierwszy
            return merged_contexts[0], {"separate_documents": len(merged_contexts)}
        
        # Kontynuuj standardowy pipeline jeśli merger nie zadziałał lub to pojedyncza strona
        pdf_file.seek(0)
        
        if GOOGLE_DOC_AI_AVAILABLE:
            text, structured_data = extract_with_google_doc_ai(pdf_file)
            
            # Sprawdź czy to błąd zamiast danych
            if isinstance(structured_data, dict) and 'error' in structured_data:
                logger.error(f"❌ {structured_data['error']}")
                # Próbuj fallback na PyPDF2
                logger.info("🔄 Próbuję PyPDF2 jako fallback...")
            elif text and len(text.strip()) > 0:  # Obniżony próg
                logger.info(f"✅ Google Doc AI: {len(text)} znaków z PDF")
                logger.info(f"🔍 DEBUG - Pierwsze 200 znaków: {text[:200]}...")
                return text, structured_data
            else:
                logger.warning(f"⚠️ Google Doc AI zwróciło za mało tekstu: {len(text.strip()) if text else 0} znaków")
        
        pdf_file.seek(0)
        
        if not is_pdf_scanned(pdf_file):
            pdf_file.seek(0)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text = ""
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                text += f"\n--- STRONA {page_num + 1} ---\n{page_text}\n"
            
            logger.info(f"✅ PyPDF2: {len(text)} znaków")
            return text, None
        
        logger.warning("⚠️ PDF to skan - OCR nie zaimplementowany")
        return None, None
            
    except Exception as e:
        logger.error(f"❌ Błąd wyciągania tekstu: {str(e)}")
        return None, None

def split_pdf_by_pages(pdf_file):
    """Dzieli multi-page PDF na pojedyncze dokumenty"""
    try:
        documents = []
        temp_files = []
        
        # Handle both file objects and file paths - CAŁOŚĆ W JEDNYM BLOKU
        if isinstance(pdf_file, str):
            with open(pdf_file, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                
                for page_num in range(len(pdf_reader.pages)):
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
                    temp_files.append(temp_file.name)
                    
                    pdf_writer = PyPDF2.PdfWriter()
                    pdf_writer.add_page(pdf_reader.pages[page_num])
                    
                    with open(temp_file.name, 'wb') as output_file:
                        pdf_writer.write(output_file)
                    
                    documents.append({
                        'filename': f"strona_{page_num + 1}.pdf",
                        'filepath': temp_file.name,
                        'page_number': page_num + 1
                    })
                    
                    temp_file.close()
        else:
            pdf_file.seek(0)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            for page_num in range(len(pdf_reader.pages)):
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
                temp_files.append(temp_file.name)
                
                pdf_writer = PyPDF2.PdfWriter()
                pdf_writer.add_page(pdf_reader.pages[page_num])
                
                with open(temp_file.name, 'wb') as output_file:
                    pdf_writer.write(output_file)
                
                documents.append({
                    'filename': f"strona_{page_num + 1}.pdf",
                    'filepath': temp_file.name,
                    'page_number': page_num + 1
                })
                
                temp_file.close()
        
        logger.info(f"📄 Podzielono PDF na {len(documents)} stron")
        return documents, temp_files
        
    except Exception as e:
        logger.error(f"❌ Błąd dzielenia PDF: {str(e)}")
        return [], []

def is_single_multi_page_document(pdf_file):
    """
    🔍 Sprawdza czy multi-page PDF to JEDEN dokument (np. 3-str. proforma)
    czy WIELE dokumentów (np. 3 różne faktury)
    
    Returns: True = JEDEN dokument (NIE dzielić)
             False = WIELE dokumentów (dzielić na strony)
    """
    logger.info(f"🔍 === is_single_multi_page_document START ===")
    try:
        # Przygotuj do analizy
        pages_text = []
        total_text_length = 0
        num_pages = 0
        
        # Handle both file objects and file paths
        if isinstance(pdf_file, str):
            with open(pdf_file, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                num_pages = len(pdf_reader.pages)
                
                if num_pages <= 1:
                    return True  # Single page = JEDEN dokument
                
                # Wyciągnij tekst z pierwszych 2-3 stron
                max_pages_to_check = min(3, num_pages)
                
                for i in range(max_pages_to_check):
                    page_text = pdf_reader.pages[i].extract_text()
                    pages_text.append(page_text)
                    total_text_length += len(page_text)
                    logger.info(f"📄 Strona {i+1}: {len(page_text)} znaków tekstu")
        else:
            pdf_file.seek(0)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            num_pages = len(pdf_reader.pages)
            
            if num_pages <= 1:
                return True  # Single page = JEDEN dokument
                
            # Wyciągnij tekst z pierwszych 2-3 stron
            max_pages_to_check = min(3, num_pages)
            
            for i in range(max_pages_to_check):
                page_text = pdf_reader.pages[i].extract_text()
                pages_text.append(page_text)
                total_text_length += len(page_text)
                logger.info(f"📄 Strona {i+1}: {len(page_text)} znaków tekstu")
        
        logger.info(f"🔍 Sprawdzam {max_pages_to_check} stron pod kątem jednego dokumentu")
        
        # SPECJALNA OBSŁUGA DLA SKANÓW (brak tekstu)
        if total_text_length < 50:  # Prawie brak tekstu
            logger.warning(f"⚠️ PDF bez tekstu (skany?) - zakładam WIELE dokumentów")
            return False  # Dziel na strony
        
        # KRYTERIA JEDNEGO DOKUMENTU:
        document_numbers = set()
        has_page_indicators = False
        
        for i, text in enumerate(pages_text):
            logger.info(f"📄 Sprawdzam stronę {i+1}, długość tekstu: {len(text)}")
            # Pokaż pierwsze 200 znaków tekstu
            logger.info(f"📄 Fragment strony {i+1}: {text[:200].replace(chr(10), ' ')}")
            
            # 1. Szukaj numerów dokumentów
            import re
            
            # Patterns dla numerów faktur/proform - BARDZIEJ PRECYZYJNE
            number_patterns = [
                # Faktura/Proforma z numerem - najbardziej specyficzne
                r'[Ff]aktura[\s\w]*[Nn][Rr][\s:]*([0-9]{5,}[0-9A-Za-z\-\/]*)',  # Faktura VAT nr 1120054017
                r'[Pp]roforma[\s\w]*[Nn][Rr][\s:]*([0-9]{5,}[0-9A-Za-z\-\/]*)',
                r'[Rr]achunek[\s\w]*[Nn][Rr][\s:]*([0-9]{5,}[0-9A-Za-z\-\/]*)',
                # Wzorce z NR: i przynajmniej 5 cyframi
                r'NR[\s:]+([0-9]{5,}[0-9A-Za-z\-\/]*)',  # NR: 1120054017
                # Samodzielne wzorce dokumentów
                r'FV[\s\-\/]*([0-9]{3,}[0-9A-Za-z\-\/]*)',
                r'PF[\s\-\/]*([0-9]{3,}[0-9A-Za-z\-\/]*)',
                # Wzorce typu 25-00081 (rok-numer)
                r'\b([0-9]{2}\-[0-9]{4,})\b'
            ]
            
            for pattern in number_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    document_numbers.add(match)
                    logger.info(f"📄 Strona {i+1}: znaleziono numer '{match}'")
            
            # 2. Szukaj wskaźników paginacji
            page_patterns = [
                r'Strona[\s:]*([0-9]+)\s*/\s*([0-9]+)',  # Strona: 1/3
                r'([0-9]+)\s*/\s*([0-9]+)',              # 1/3
                r'str[\s.]*([0-9]+)[\s/]*([0-9]+)'       # str. 1/3
            ]
            
            for pattern in page_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    has_page_indicators = True
                    for match in matches:
                        logger.info(f"📄 Strona {i+1}: paginacja '{match[0]}/{match[1]}'")
        
        # ANALIZA WYNIKÓW
        logger.info(f"🔍 Znaleziono {len(document_numbers)} unikalnych numerów: {document_numbers}")
        logger.info(f"🔍 Wskaźniki paginacji: {'TAK' if has_page_indicators else 'NIE'}")
        
        # Oczyszczanie numerów - usuń podobne (różniące się tylko przyrostkami)
        cleaned_numbers = set()
        for num in document_numbers:
            # Usuń typowe przyrostki
            base_num = num.rstrip('data').rstrip('DATA').rstrip()
            # Dodaj tylko jeśli jest wystarczająco długi
            if len(base_num) >= 5 and any(c.isdigit() for c in base_num):
                cleaned_numbers.add(base_num)
        
        logger.info(f"🔍 Po oczyszczeniu: {len(cleaned_numbers)} numerów: {cleaned_numbers}")
        
        # DECYZJA POPRAWIONA - bardziej liberalna dla dwustronnych faktur:
        if len(cleaned_numbers) <= 1:
            # Jeśli mamy co najwyżej jeden numer dokumentu (lub brak):
            if len(cleaned_numbers) == 1:
                logger.info(f"✅ JEDEN dokument (numer: {list(cleaned_numbers)[0]}) - NIE dzielić")
                return True
            elif has_page_indicators:
                logger.info(f"✅ JEDEN dokument (paginacja bez numerów) - NIE dzielić")
                return True
            elif num_pages == 2:
                # NOWE: Dla 2-stronicowych PDF - domyślnie zakładaj jeden dokument
                logger.info(f"✅ Dwustronicowy PDF bez wyraźnych numerów - zakładam JEDEN dokument")
                return True
            else:
                # Więcej niż 2 strony bez numerów - dziel
                logger.info(f"⚠️ {num_pages} stron bez numerów dokumentów - dzielę dla bezpieczeństwa")
                return False
        elif len(cleaned_numbers) > 1:
            logger.info(f"❌ WIELE dokumentów ({len(cleaned_numbers)}) - dzielić")
            return False
        else:
            # Fallback
            logger.info(f"⚠️ Niejednoznaczne - domyślnie dzielić")
            return False
            
    except Exception as e:
        logger.error(f"❌ Błąd sprawdzania jednego dokumentu: {e}")
        return False  # W razie błędu - dziel

def extract_files_from_zip(zip_file):
    """Wyciąga pliki PDF i obrazy z ZIP"""
    try:
        temp_dir = tempfile.mkdtemp()
        extracted_files = []
        supported_extensions = {'.pdf', '.jpg', '.jpeg', '.png', '.heic'}
        
        with zipfile.ZipFile(zip_file, 'r') as zip_ref:
            for file_info in zip_ref.filelist:
                ext = os.path.splitext(file_info.filename.lower())[1]
                if ext in supported_extensions:
                    zip_ref.extract(file_info, temp_dir)
                    extracted_path = os.path.join(temp_dir, file_info.filename)
                    
                    extracted_files.append({
                        'filename': os.path.basename(file_info.filename),
                        'filepath': extracted_path,
                        'original_name': file_info.filename
                    })
        
        logger.info(f"📦 Wyciągnięto {len(extracted_files)} plików z ZIP")
        return extracted_files, temp_dir
        
    except Exception as e:
        logger.error(f"❌ Błąd ZIP: {str(e)}")
        return [], None
