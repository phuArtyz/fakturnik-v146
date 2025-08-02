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

def is_image_file(filename):
    """Check if file is a supported image format"""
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

def extract_text_from_document(file_obj, filename="document"):
    """GŁÓWNY PIPELINE: Obsługuje PDF i obrazy (JPG, PNG, HEIC)"""
    try:
        # Check if it's an image
        if is_image_file(filename):
            return extract_text_from_image(file_obj, filename)
        
        # Otherwise process as PDF
        return extract_text_from_pdf(file_obj)
        
    except Exception as e:
        logger.error(f"❌ Błąd przetwarzania dokumentu: {str(e)}")
        return None, None

def extract_text_from_image(image_file, filename):
    """Extract text from image using preprocessing + Google Doc AI"""
    try:
        logger.info(f"🖼️ Przetwarzanie obrazu: {filename}")
        
        # Save to temp file for processing
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(filename)[1]) as temp_file:
            temp_file.write(image_file.read())
            temp_path = temp_file.name
        
        try:
            # Preprocess image for better OCR
            processed_path = process_image_for_ocr(temp_path)
            
            # Estimate quality
            quality = image_processor.estimate_quality(processed_path)
            if quality['overall'] == 'poor':
                logger.warning("⚠️ Niska jakość obrazu - wyniki OCR mogą być nieprecyzyjne")
            
            # Use Google Doc AI for OCR
            if GOOGLE_DOC_AI_AVAILABLE:
                logger.info(f"🔍 Wysyłam obraz do Google Doc AI: {processed_path}")
                # Sprawdź rozmiar pliku
                file_size = os.path.getsize(processed_path) / (1024 * 1024)  # MB
                logger.info(f"📄 Rozmiar pliku: {file_size:.2f} MB")
                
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
                    
                    logger.info(f"📸 Używam mime_type: {mime_type} dla {ext}")
                    text, structured_data = extract_with_google_doc_ai(processed_file, mime_type)
                    
                    # Sprawdź czy to błąd zamiast danych
                    if isinstance(structured_data, dict) and 'error' in structured_data:
                        logger.error(f"❌ {structured_data['error']}")
                        # Zwróć błąd do użytkownika
                        return structured_data['error'], None
                    
                    if text:
                        logger.info(f"✅ OCR zwrócił: {len(text)} znaków")
                        logger.info(f"🔍 DEBUG - Pierwsze 500 znaków: {text[:500]}...")
                        if len(text.strip()) > 0:  # Zwróć jakikolwiek tekst dla obrazów
                            return text, structured_data
                        else:
                            logger.warning(f"⚠️ OCR zwrócił za mało tekstu: {len(text.strip())} znaków")
                            logger.warning(f"🔍 Pełny tekst OCR: '{text}'")
                    else:
                        logger.error("❌ Google Doc AI nie zwróciło żadnego tekstu")
            else:
                logger.error("❌ Google Doc AI niedostępne")
            
            return None, None
            
        finally:
            # Cleanup temp files
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            if processed_path != temp_path and os.path.exists(processed_path):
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
