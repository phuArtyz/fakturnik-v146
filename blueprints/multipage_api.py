#!/usr/bin/env python3
"""
Multipage API - Endpoint do zarządzania stronami faktur
"""

import os
import tempfile
import logging
from flask import Blueprint, request, jsonify, session
from werkzeug.utils import secure_filename
import base64

from services.invoice_page_merger import process_multipage_invoice, extract_pages_from_pdf
from processors.pdf_processor import extract_text_from_pdf

logger = logging.getLogger(__name__)

multipage_api = Blueprint('multipage_api', __name__)

ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@multipage_api.route('/api/multipage/analyze', methods=['POST'])
def analyze_multipage():
    """
    Analizuje PDF pod kątem stron do mergowania
    Returns: {
        "success": bool,
        "is_multipage": bool, 
        "pages": [{"page_num": 1, "invoice_number": "123", "preview": "base64"}],
        "groups": [{"pages": [1,2], "invoice_number": "123"}],
        "recommendation": "merge|separate"
    }
    """
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'Brak pliku'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Nie wybrano pliku'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'Dozwolone tylko pliki PDF'}), 400
        
        # Zapisz tymczasowo plik
        filename = secure_filename(file.filename)
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        file.save(temp_file.name)
        
        try:
            # Analizuj strony
            with open(temp_file.name, 'rb') as f:
                is_multipage, merged_contexts, error = process_multipage_invoice(f)
                pages_info = extract_pages_from_pdf(f)
            
            if error:
                return jsonify({'success': False, 'error': error}), 500
            
            if not pages_info:
                return jsonify({'success': False, 'error': 'Nie udało się przeanalizować stron'}), 500
            
            # Stwórz odpowiedź
            result = {
                'success': True,
                'filename': filename,
                'total_pages': len(pages_info),
                'is_multipage': is_multipage,
                'pages': [],
                'groups': [],
                'recommendation': 'merge' if is_multipage else 'separate'
            }
            
            # Przygotuj informacje o stronach
            for page in pages_info:
                page_info = {
                    'page_number': page['page_number'],
                    'invoice_number': page['invoice_number'],
                    'issue_date': page['issue_date'],
                    'company_name': page['company_name'],
                    'page_info': page['page_info'],
                    'has_financial_data': page['has_financial_data'],
                    'text_length': page['text_length'],
                    'text_preview': page['text'][:200] + '...' if len(page['text']) > 200 else page['text']
                }
                result['pages'].append(page_info)
            
            # Grupuj strony (simplified logic)
            groups = {}
            for page in pages_info:
                key = page['invoice_number'] or f"page_{page['page_number']}"
                if page['issue_date']:
                    key += f"_{page['issue_date']}"
                
                if key not in groups:
                    groups[key] = []
                groups[key].append(page['page_number'])
            
            for key, page_numbers in groups.items():
                if len(page_numbers) > 1:
                    # Znajdź reprezentatywną fakturę dla grupy
                    representative = next((p for p in pages_info if p['page_number'] in page_numbers), pages_info[0])
                    group_info = {
                        'pages': page_numbers,
                        'invoice_number': representative['invoice_number'],
                        'issue_date': representative['issue_date'],
                        'company_name': representative['company_name']
                    }
                    result['groups'].append(group_info)
            
            logger.info(f"✅ Analyzed {filename}: {len(pages_info)} pages, {len(result['groups'])} groups, multipage: {is_multipage}")
            return jsonify(result)
            
        finally:
            # Cleanup
            try:
                os.unlink(temp_file.name)
            except:
                pass
                
    except Exception as e:
        logger.error(f"❌ Error analyzing multipage: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@multipage_api.route('/api/multipage/process', methods=['POST'])
def process_with_options():
    """
    Przetwarza PDF z opcjami mergowania wybranymi przez użytkownika
    Body: {
        "groups": [{"pages": [1,2], "merge": true}],
        "file_data": "base64_pdf_content"
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'file_data' not in data:
            return jsonify({'success': False, 'error': 'Brak danych pliku'}), 400
        
        # Decode base64 file
        try:
            file_content = base64.b64decode(data['file_data'])
        except Exception as e:
            return jsonify({'success': False, 'error': 'Błędne dane pliku'}), 400
        
        # Save to temp file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        temp_file.write(file_content)
        temp_file.close()
        
        try:
            groups = data.get('groups', [])
            results = []
            
            # Process each group according to user preferences
            for group in groups:
                pages = group['pages']
                merge = group.get('merge', True)
                
                if merge and len(pages) > 1:
                    # Merge pages and process as one
                    with open(temp_file.name, 'rb') as f:
                        is_multipage, contexts, error = process_multipage_invoice(f)
                        if not error and contexts:
                            # This is simplified - in real implementation, you'd need to 
                            # extract specific pages and merge only those
                            result = {
                                'type': 'merged',
                                'pages': pages,
                                'context': contexts[0] if contexts else '',
                                'success': True
                            }
                            results.append(result)
                else:
                    # Process pages separately
                    for page_num in pages:
                        # This would need actual page extraction logic
                        result = {
                            'type': 'separate',
                            'page': page_num,
                            'success': True
                        }
                        results.append(result)
            
            return jsonify({
                'success': True,
                'processed': len(results),
                'results': results
            })
            
        finally:
            try:
                os.unlink(temp_file.name)
            except:
                pass
                
    except Exception as e:
        logger.error(f"❌ Error processing multipage: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500