"""
OpenAI OCR Test Blueprint for Fakturnik v1.45
Test endpoint to verify OpenAI Vision API integration
"""
from flask import Blueprint, request, jsonify, render_template_string
import logging
import os
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

openai_test_bp = Blueprint('openai_test', __name__, url_prefix='/test')

@openai_test_bp.route('/openai-ocr')
def openai_ocr_page():
    """Test page for OpenAI OCR"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>OpenAI OCR Test - Fakturnik v1.45</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            .container { max-width: 800px; margin-top: 50px; }
            .result-box { background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 8px; padding: 20px; margin-top: 20px; }
            .confidence-high { color: #28a745; font-weight: bold; }
            .confidence-medium { color: #ffc107; font-weight: bold; }
            .confidence-low { color: #dc3545; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🤖 OpenAI Vision API Test</h1>
            <p>Test OpenAI Vision API integration with v1.45 backend</p>
            
            <div class="card">
                <div class="card-header">
                    <h5>Upload Test Document</h5>
                </div>
                <div class="card-body">
                    <form id="uploadForm" enctype="multipart/form-data">
                        <div class="mb-3">
                            <label for="file" class="form-label">Select PDF, JPG, or PNG file:</label>
                            <input type="file" class="form-control" id="file" name="file" accept=".pdf,.jpg,.jpeg,.png" required>
                        </div>
                        <button type="submit" class="btn btn-primary">🚀 Test OpenAI OCR</button>
                    </form>
                </div>
            </div>
            
            <div id="loadingDiv" style="display: none;" class="text-center mt-3">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Processing...</span>
                </div>
                <p>Processing with OpenAI Vision API...</p>
            </div>
            
            <div id="resultDiv"></div>
        </div>
        
        <script>
        document.getElementById('uploadForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData();
            const fileInput = document.getElementById('file');
            
            if (!fileInput.files[0]) {
                alert('Please select a file');
                return;
            }
            
            formData.append('file', fileInput.files[0]);
            
            document.getElementById('loadingDiv').style.display = 'block';
            document.getElementById('resultDiv').innerHTML = '';
            
            try {
                const response = await fetch('/test/openai-ocr/process', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                
                let confidenceClass = 'confidence-low';
                if (result.confidence >= 90) confidenceClass = 'confidence-high';
                else if (result.confidence >= 70) confidenceClass = 'confidence-medium';
                
                let resultHtml = `
                    <div class="result-box">
                        <h5>OCR Results</h5>
                        <p><strong>Engine:</strong> ${result.engine || 'Unknown'}</p>
                        <p><strong>Confidence:</strong> <span class="${confidenceClass}">${result.confidence || 0}%</span></p>
                        <p><strong>Processing Time:</strong> ${result.processing_time || 0}s</p>
                        <p><strong>Text Length:</strong> ${result.text_length || 0} characters</p>
                        
                        <h6>Extracted Text:</h6>
                        <textarea class="form-control" rows="10" readonly>${result.text || 'No text extracted'}</textarea>
                        
                        ${result.structured_data ? `
                        <h6 class="mt-3">Structured Data:</h6>
                        <pre class="bg-light p-2 rounded">${JSON.stringify(result.structured_data, null, 2)}</pre>
                        ` : ''}
                        
                        ${result.error ? `
                        <div class="alert alert-danger mt-3">
                            <strong>Error:</strong> ${result.error}
                        </div>
                        ` : ''}
                    </div>
                `;
                
                document.getElementById('resultDiv').innerHTML = resultHtml;
                
            } catch (error) {
                document.getElementById('resultDiv').innerHTML = `
                    <div class="alert alert-danger">
                        <strong>Request failed:</strong> ${error.message}
                    </div>
                `;
            } finally {
                document.getElementById('loadingDiv').style.display = 'none';
            }
        });
        </script>
    </body>
    </html>
    """
    return render_template_string(html)

@openai_test_bp.route('/openai-ocr/process', methods=['POST'])
def process_openai_ocr():
    """Process file with OpenAI OCR"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Save temporary file
        suffix = Path(file.filename).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            file.save(temp_file.name)
            temp_path = temp_file.name
        
        try:
            # Use enhanced OCR service
            from services.ocr_service import OCRService
            
            ocr_service = OCRService()
            text = ocr_service.extract_text_from_pdf(temp_path)
            
            # Try to get more detailed results if using OpenAI
            result = {
                'success': True,
                'text': text or 'No text extracted',
                'text_length': len(text) if text else 0,
                'engine': 'enhanced_ocr_service',
                'confidence': 85,  # Default
                'processing_time': 1.0,  # Default
                'file_info': {
                    'filename': file.filename,
                    'size': len(file.read())
                }
            }
            
            # If we have OpenAI service, try to get detailed results
            if hasattr(ocr_service, 'openai_ocr') and ocr_service.openai_ocr:
                try:
                    detailed_result = ocr_service.openai_ocr.extract_text(temp_path)
                    if detailed_result:
                        result.update({
                            'engine': detailed_result.get('engine', 'openai-vision'),
                            'confidence': detailed_result.get('confidence', 85),
                            'processing_time': detailed_result.get('processing_time', 1.0),
                            'structured_data': detailed_result.get('structured_data', {})
                        })
                except Exception as e:
                    logger.warning(f"Failed to get detailed OpenAI results: {e}")
            
            return jsonify(result)
            
        finally:
            # Cleanup temp file
            try:
                os.unlink(temp_path)
            except Exception as e:
                logger.warning(f"Failed to cleanup temp file: {e}")
        
    except Exception as e:
        logger.error(f"OpenAI OCR test failed: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'text': '',
            'confidence': 0
        }), 500

@openai_test_bp.route('/openai-ocr/status')
def openai_status():
    """Check OpenAI integration status"""
    try:
        from services.ocr_service import OCRService
        
        ocr_service = OCRService()
        
        status = {
            'ocr_service_available': True,
            'openai_available': bool(ocr_service.openai_ocr),
            'api_key_configured': bool(os.getenv('OPENAI_API_KEY')),
            'available_engines': ocr_service.ocr_engines,
        }
        
        if ocr_service.openai_ocr:
            openai_status = ocr_service.openai_ocr.get_status()
            status.update(openai_status)
        
        return jsonify(status)
        
    except Exception as e:
        return jsonify({
            'error': str(e),
            'ocr_service_available': False
        }), 500