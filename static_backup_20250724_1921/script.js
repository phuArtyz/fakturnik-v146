// System Analizy Faktur v1.05 - Główny JavaScript
console.log('🚀 Script.js loading started!');

// ==================== ZMIENNE GLOBALNE ====================
let currentInvoiceData = null;
let currentPayrollData = null;
let currentDuplicates = [];
let currentProformaMatch = null;

// NOWE ZMIENNE v1.4 - MACHINE LEARNING
let originalFormData = {};
let documentText = '';
let confidenceLevels = {};

// NOWE ZMIENNE PAYROLL WORKFLOW
let payrollEntries = [];
let currentPayrollIndex = 0;
let currentPayrollEntry = null;

// NOWE ZMIENNE BATCH WORKFLOW
let batchResults = [];
let currentBatchIndex = 0;
let currentBatchEntry = null;

// ZMIENNE PODGLĄDU DOKUMENTU
let currentPreviewFile = null;
let previewZoomLevel = 1;
let magnifierActive = false;
let isDragging = false;
let dragStartX = 0;
let dragStartY = 0;
let currentTranslateX = 0;
let currentTranslateY = 0;

// ZMIENNE PROGRESS BAR
let useProgressBar = false; // Tymczasowo wyłączony dla wielostronicowych PDF

// ==================== ELEMENTY DOM ====================
let uploadArea, singleUploadBtn, multipleUploadBtn, zipUploadBtn;
let singleFileInput, multipleFileInput, zipFileInput;
let loadingOverlay, loadingText, uploadSection, formSection;
let errorMessage, successMessage, lpDisplay, driveFileName, mainHeader;

// ELEMENTY DOM PAYROLL
let payrollFormSection, payrollLpDisplay, payrollPersonIndex, payrollPersonTotal;
let payrollSuccessMessage, payrollErrorMessage, payrollNextBtn, payrollSaveBtn, payrollResetBtn;

// ==================== EVENT LISTENERS INICJALIZACJA ====================
function initializeEventListeners() {
    // Upload area events - tylko jeśli nie kliknięto przycisku
    if (uploadArea) {
        console.log('✅ Adding event listeners to uploadArea');
        uploadArea.addEventListener('click', handleUploadAreaClick);
        uploadArea.addEventListener('dragover', handleDragOver);
        uploadArea.addEventListener('dragleave', handleDragLeave);
        uploadArea.addEventListener('drop', handleDrop);
        console.log('✅ Drag&drop event listeners added successfully');
    } else {
        console.error('❌ uploadArea element not found! Cannot add drag&drop listeners');
    }
    
    // Upload button events - z zatrzymaniem propagacji
    if (singleUploadBtn && singleFileInput) {
        console.log('✅ Adding click to singleUploadBtn');
        singleUploadBtn.addEventListener('click', (e) => {
            console.log('🔘 Single upload button clicked');
            e.stopPropagation(); // ✅ NAPRAWKA: Zatrzymaj propagację
            singleFileInput.click();
        });
    } else {
        console.error('❌ singleUploadBtn or singleFileInput is null!', !!singleUploadBtn, !!singleFileInput);
    }
    if (multipleUploadBtn && multipleFileInput) {
        multipleUploadBtn.addEventListener('click', (e) => {
            e.stopPropagation(); // ✅ NAPRAWKA: Zatrzymaj propagację
            multipleFileInput.click();
        });
    }
    if (zipUploadBtn && zipFileInput) {
        zipUploadBtn.addEventListener('click', (e) => {
            e.stopPropagation(); // ✅ NAPRAWKA: Zatrzymaj propagację
            zipFileInput.click();
        });
    }
    
    // File input events
    if (singleFileInput) singleFileInput.addEventListener('change', (e) => handleFileSelect(e, 'single'));
    if (multipleFileInput) multipleFileInput.addEventListener('change', (e) => handleFileSelect(e, 'multiple'));
    if (zipFileInput) zipFileInput.addEventListener('change', (e) => handleFileSelect(e, 'zip'));

    // Form events
    const invoiceForm = document.getElementById('invoiceForm');
    const payrollForm = document.getElementById('payrollForm');
    const resetBtn = document.getElementById('resetBtn');
    
    if (invoiceForm) invoiceForm.addEventListener('submit', handleInvoiceFormSubmit);
    if (payrollForm) payrollForm.addEventListener('submit', handlePayrollFormSubmit);
    if (resetBtn) resetBtn.addEventListener('click', resetToUpload);
    
    // Payroll events
    if (payrollResetBtn) payrollResetBtn.addEventListener('click', resetToUploadFromPayroll);
    if (payrollNextBtn) payrollNextBtn.addEventListener('click', nextPayrollPerson);
    
    // Modal events
    const ignoreDuplicatesBtn = document.getElementById('ignoreDuplicatesBtn');
    const replaceProformaBtn = document.getElementById('replaceProformaBtn');
    const confirmPayrollBtn = document.getElementById('confirmPayrollBtn');
    
    if (ignoreDuplicatesBtn) ignoreDuplicatesBtn.addEventListener('click', () => closeDuplicatesModal(true));
    if (replaceProformaBtn) replaceProformaBtn.addEventListener('click', handleReplaceProforma);
    if (confirmPayrollBtn) confirmPayrollBtn.addEventListener('click', handleConfirmPayroll);
    
    // Auto-calculate events
    ['kwota_netto', 'vat', 'brutto'].forEach(fieldId => {
        const field = document.getElementById(fieldId);
        if (field) {
            field.addEventListener('input', handleAmountCalculation);
            // 🔧 FIX: Zablokuj Enter w polach kwot
            field.addEventListener('keydown', function(e) {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    // Przenieś focus do następnego pola zamiast submitować
                    const allFields = ['kwota_netto', 'vat', 'brutto'];
                    const currentIndex = allFields.indexOf(fieldId);
                    const nextIndex = (currentIndex + 1) % allFields.length;
                    const nextField = document.getElementById(allFields[nextIndex]);
                    if (nextField) nextField.focus();
                }
            });
        }
    });
    
    // Other events
    const kontrahent = document.getElementById('kontrahent');
    const typ = document.getElementById('typ');
    const waluta = document.getElementById('waluta');
    const dataWystawienia = document.getElementById('data_wystawienia');
    const statusPlatnosci = document.getElementById('status_platnosci');
    
    if (kontrahent) kontrahent.addEventListener('input', updateDriveFileName);
    if (typ) typ.addEventListener('change', handleDocumentTypeChange);
    if (waluta) waluta.addEventListener('change', handleCurrencyChange);
    if (dataWystawienia) dataWystawienia.addEventListener('change', handleDateChange);
    
    // 🆕 NOWY: Status płatności change event dla ukrywania terminu
    if (statusPlatnosci) statusPlatnosci.addEventListener('change', handleStatusPlatnosciChange);
    
    // Payroll events
    const payrollKwotaNetto = document.getElementById('payroll_kwota_netto');
    const payrollDataWystawienia = document.getElementById('payroll_data_wystawienia');
    
    if (payrollKwotaNetto) payrollKwotaNetto.addEventListener('input', handlePayrollAmountChange);
    if (payrollDataWystawienia) payrollDataWystawienia.addEventListener('change', handlePayrollDateChange);
    
    ['payroll_imie', 'payroll_nazwisko'].forEach(fieldId => {
        const field = document.getElementById(fieldId);
        if (field) field.addEventListener('input', handlePayrollNameChange);
    });
    
    // Preview events - sprawdź czy elementy istnieją
    const togglePreviewBtn = document.getElementById('togglePreviewBtn');
    const closePreviewBtn = document.getElementById('closePreviewBtn');
    const zoomInBtn = document.getElementById('zoomInBtn');
    const zoomOutBtn = document.getElementById('zoomOutBtn');
    
    if (togglePreviewBtn) togglePreviewBtn.addEventListener('click', togglePreview);
    if (closePreviewBtn) closePreviewBtn.addEventListener('click', closePreview);
    if (zoomInBtn) zoomInBtn.addEventListener('click', zoomIn);
    if (zoomOutBtn) zoomOutBtn.addEventListener('click', zoomOut);
    
    
    // Progress bar jest zawsze włączony
    
    // Przywróć stan podglądu z localStorage
    const previewPanelVisible = localStorage.getItem('previewPanelVisible');
    if (previewPanelVisible === 'true') {
        const previewPanel = document.getElementById('previewPanel');
        const container = document.querySelector('.container');
        if (previewPanel && container) {
            previewPanel.classList.remove('hidden');
            container.classList.add('preview-active');
            const toggleIcon = document.getElementById('toggleIcon');
            if (toggleIcon) toggleIcon.textContent = '🚫';
            console.log('🔍 Przywrócono stan podglądu z localStorage');
        }
    }
    
    // Sprawdź początkowy stan terminu płatności
    handleStatusPlatnosciChange();
}


// ==================== UPLOAD AREA FUNCTIONS ====================
function handleUploadAreaClick(e) {
    console.log('🖱️ handleUploadAreaClick called', e.target);
    
    // ✅ NAPRAWKA: Nie uruchamiaj jeśli kliknięto przycisk
    if (e.target.closest('.upload-options')) {
        console.log('🚫 Kliknięto przycisk - pomijam upload area handler');
        return;
    }
    
    // ✅ NAPRAWKA: Nie uruchamiaj jeśli kliknięto toggle async
    if (e.target.closest('.async-toggle')) {
        console.log('🚫 Kliknięto async toggle - pomijam upload area handler');
        return;
    }
    
    console.log('📄 Upload area clicked - otwieranie single file dialog');
    if (singleFileInput) {
        singleFileInput.click();
    } else {
        console.error('❌ singleFileInput is null!');
    }
}

// ==================== DRAG & DROP FUNCTIONS ====================
function handleDragOver(e) {
    console.log('🔄 handleDragOver triggered');
    e.preventDefault();
    if (uploadArea) {
        uploadArea.classList.add('dragover');
        console.log('✅ Added dragover class');
    } else {
        console.error('❌ uploadArea is null!');
    }
}

function handleDragLeave(e) {
    console.log('👋 handleDragLeave triggered');
    e.preventDefault();
    if (uploadArea) {
        uploadArea.classList.remove('dragover');
    }
}

function handleDrop(e) {
    console.log('📂 handleDrop triggered');
    e.preventDefault();
    if (uploadArea) {
        uploadArea.classList.remove('dragover');
    }
    
    const files = Array.from(e.dataTransfer.files);
    console.log('📁 Dropped files:', files.length, files);
    
    if (files.length === 1) {
        console.log('📄 Processing single file');
        processFiles(files, 'single');
    } else {
        console.log('📁 Processing multiple files');
        processFiles(files, 'multiple');
    }
}

function handleFileSelect(e, type) {
    const files = Array.from(e.target.files);
    if (files.length > 0) {
        console.log('📁 Plik wybrany:', files[0].name);
        processFiles(files, type);
    }
}

// ==================== PRZETWARZANIE PLIKÓW ====================
async function processFiles(files, type) {
    console.log('🔄 processFiles called with:', files.length, 'files, type:', type);
    if (files.length === 0) {
        console.log('❌ No files to process');
        return;
    }

    const maxSize = type === 'single' ? 50 * 1024 * 1024 : 100 * 1024 * 1024;
    const totalSize = files.reduce((sum, file) => sum + file.size, 0);
    console.log('📊 File size check - Total:', totalSize, 'Max:', maxSize);
    
    if (totalSize > maxSize) {
        showError(`Pliki za duże (max ${maxSize / 1024 / 1024}MB)`);
        return;
    }

    // Użyj progress bar dla WSZYSTKICH pojedynczych plików (żeby mieć wielostronicowe PDF)
    if (files.length === 1) {
        processFileWithProgress(files[0]);
    } else {
        processFilesSync(files, type);
    }
}

// ==================== HELPER FUNCTIONS FOR PROGRESS BAR ====================
function handleBatchResults(result) {
    console.log('📊 Handling batch results from progress bar');
    
    // Extract successful results
    const successfulResults = result.results.filter(r => r.success);
    
    if (successfulResults.length > 0) {
        batchResults = successfulResults;
        currentBatchIndex = 0;
        showSuccess(`✅ Przetworzono ${result.total_documents} dokumentów - ${successfulResults.length} faktur do edycji`);
        setTimeout(() => showBatchForm(), 1500);
    } else {
        showError('Nie udało się przetworzyć żadnej faktury');
    }
}

function handleSingleResult(result) {
    console.log('📊 Handling single result from progress bar');
    
    if (result.success) {
        // Handle like a regular single file upload
        if (result.type === 'payroll') {
            showPayrollForm(result);
        } else {
            currentInvoiceData = result;
            showInvoiceForm();
        }
    } else {
        showError(result.error || 'Błąd przetwarzania');
    }
}

// ==================== PROGRESS BAR PROCESSING ====================
async function processFileWithProgress(file) {
    console.log('📊 Using progress bar upload');
    
    // WAŻNE: Wyłącz stary loading overlay
    showLoading(false);
    
    // Pokaż progress bar overlay
    const progressOverlay = createProgressOverlay();
    document.body.appendChild(progressOverlay);
    clearMessages();

    const formData = new FormData();
    formData.append('file', file);

    try {
        // Wyślij plik do upload_progress endpoint
        const response = await fetch('/upload_progress', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Błąd uploadu');
        }

        // Check if this is a JSON response (batch) or SSE stream (single)
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            // Handle direct JSON response (batch processing)
            const result = await response.json();
            
            // Update progress to 100% and show completion
            updateProgressOverlay(progressOverlay, 100, 'Przetwarzanie zakończone');
            
            // Handle the result
            if (result.success && result.batch) {
                // Remove progress overlay
                setTimeout(() => {
                    document.body.removeChild(progressOverlay);
                    // Handle batch results
                    handleBatchResults(result);
                }, 1000);
            } else if (result.success) {
                // Single document result
                setTimeout(() => {
                    document.body.removeChild(progressOverlay);
                    handleSingleResult(result);
                }, 1000);
            } else {
                // Error
                showError(result.error || 'Błąd przetwarzania');
                document.body.removeChild(progressOverlay);
            }
            return;
        }

        // Czytaj stream odpowiedzi (Server-Sent Events)
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            
            // Podziel na linie i przetwórz każdą
            const lines = buffer.split('\n');
            buffer = lines.pop() || ''; // Zachowaj niekompletną linię
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.substring(6));
                        console.log('📊 Progress update:', data);
                        
                        // Aktualizuj progress bar
                        updateProgressOverlay(progressOverlay, data.progress, data.stage);
                        
                        // Jeśli błąd
                        if (data.error) {
                            console.error('❌ Error:', data.error);
                            showError(data.error);
                            progressOverlay.remove();
                            return;
                        }
                        
                        // Jeśli gotowe
                        if (data.progress === 100 && data.result) {
                            console.log('✅ Upload complete!');
                            console.log('📥 DATA:', data);
                            console.log('📥 Otrzymany result:', data.result);
                            console.log('📥 temp_files:', data.result ? data.result.temp_files : 'NO RESULT');
                            console.log('📥 preview_file:', data.result ? data.result.preview_file : 'NO RESULT');
                            
                            // Schowaj progress z animacją
                            setTimeout(() => {
                                progressOverlay.classList.add('fade-out');
                                setTimeout(() => progressOverlay.remove(), 500);
                            }, 500);
                            
                            // Przetwórz wynik jak w sync
                            handleUploadResult(data.result);
                            return;
                        }
                    } catch (e) {
                        console.error('Parse error:', e);
                    }
                }
            }
        }
    } catch (error) {
        console.error('Upload error:', error);
        showError(error.message);
        progressOverlay.remove();
    }
}

function createProgressOverlay() {
    const overlay = document.createElement('div');
    overlay.className = 'progress-overlay';
    overlay.innerHTML = `
        <div class="progress-card">
            <h3>📄 Przetwarzam fakturę</h3>
            <div class="progress-bar-container">
                <div class="progress-bar-fill" style="width: 0%"></div>
            </div>
            <div class="progress-stage">Rozpoczynam...</div>
            <div class="progress-details">
                <div class="stage-item" data-stage="upload">
                    <span class="stage-icon">📤</span>
                    <span class="stage-name">Upload</span>
                    <span class="stage-status">⏳</span>
                </div>
                <div class="stage-item" data-stage="ocr">
                    <span class="stage-icon">🔍</span>
                    <span class="stage-name">OCR</span>
                    <span class="stage-status">⏳</span>
                </div>
                <div class="stage-item" data-stage="ai">
                    <span class="stage-icon">🤖</span>
                    <span class="stage-name">Analiza AI</span>
                    <span class="stage-status">⏳</span>
                </div>
                <div class="stage-item" data-stage="duplicates">
                    <span class="stage-icon">🔎</span>
                    <span class="stage-name">Duplikaty</span>
                    <span class="stage-status">⏳</span>
                </div>
            </div>
        </div>
    `;
    return overlay;
}

function updateProgressOverlay(overlay, progress, stage) {
    // Zabezpieczenie przed undefined
    if (!overlay || progress === undefined) return;
    
    const fill = overlay.querySelector('.progress-bar-fill');
    const stageText = overlay.querySelector('.progress-stage');
    const stageItems = overlay.querySelectorAll('.stage-item');
    
    // Update progress bar
    if (fill) {
        fill.style.width = `${progress}%`;
    }
    
    // Update stage text
    if (stageText && stage) {
        stageText.textContent = stage;
    }
    
    // Update stage icons tylko jeśli stage jest zdefiniowany
    if (stage && stageItems) {
        stageItems.forEach(item => {
            item.classList.remove('active', 'completed');
            const icon = item.querySelector('.stage-status');
            if (!icon) return;
            
            if (stage.includes('Upload') && item.dataset.stage === 'upload') {
                item.classList.add('active');
                icon.textContent = '⚡';
            } else if (stage.includes('OCR') && item.dataset.stage === 'ocr') {
                item.classList.add('active');
                icon.textContent = '⚡';
                const uploadIcon = overlay.querySelector('[data-stage="upload"] .stage-status');
                if (uploadIcon) uploadIcon.textContent = '✅';
            } else if (stage.includes('Analiza AI') && item.dataset.stage === 'ai') {
                item.classList.add('active');
                icon.textContent = '⚡';
                const uploadIcon = overlay.querySelector('[data-stage="upload"] .stage-status');
                const ocrIcon = overlay.querySelector('[data-stage="ocr"] .stage-status');
                if (uploadIcon) uploadIcon.textContent = '✅';
                if (ocrIcon) ocrIcon.textContent = '✅';
            } else if (stage.includes('duplikaty') && item.dataset.stage === 'duplicates') {
                item.classList.add('active');
                icon.textContent = '⚡';
                const uploadIcon = overlay.querySelector('[data-stage="upload"] .stage-status');
                const ocrIcon = overlay.querySelector('[data-stage="ocr"] .stage-status');
                const aiIcon = overlay.querySelector('[data-stage="ai"] .stage-status');
                if (uploadIcon) uploadIcon.textContent = '✅';
                if (ocrIcon) ocrIcon.textContent = '✅';
                if (aiIcon) aiIcon.textContent = '✅';
            } else if (progress === 100) {
                // Wszystkie zakończone
                stageItems.forEach(i => {
                    const statusIcon = i.querySelector('.stage-status');
                    if (statusIcon) statusIcon.textContent = '✅';
                });
            }
        });
    }
}

function handleUploadResult(result) {
    // Ta funkcja przetwarza wynik tak jak w sync
    console.log('📦 handleUploadResult - odpowiedź z serwera:', result);
    window.lastUploadResponse = result; // DEBUG - zapisz ostatnią odpowiedź
    
    if (result.success) {
        console.log('📦 DEBUG - result.batch:', result.batch);
        console.log('📦 DEBUG - result.results:', result.results);
        console.log('📦 DEBUG - result.total_documents:', result.total_documents);
        
        if (result.batch) {
            console.log('🎯 BATCH MODE DETECTED!');
            // Batch processing...
            const successfulResults = result.results.filter(r => r.success && r.type === 'invoice');
            if (successfulResults.length === 0) {
                showError(`❌ Brak faktur do przetworzenia`);
                return;
            }
            batchResults = successfulResults;
            currentBatchIndex = 0;
            showSuccess(`✅ Przetworzono ${result.total_documents} dokumentów`);
            setTimeout(() => showBatchForm(), 1500);
        } else if (result.payroll) {
            // Payroll processing...
            currentPayrollData = result;
            payrollEntries = result.entries || [];
            currentPayrollIndex = 0;
            if (result.has_duplicates && result.duplicates.length > 0) {
                showPayrollDuplicatesModal(result.duplicates, showPayrollForm);
            } else {
                showPayrollForm();
            }
        } else {
            // Standard invoice
            console.log('🔴 STANDARD INVOICE - result:', result);
            console.log('🔴 result.temp_files:', result.temp_files);
            console.log('🔴 result.preview_file:', result.preview_file);
            
            currentInvoiceData = result.data;
            currentInvoiceData.file_path = result.file_path;
            currentInvoiceData.temp_files = result.temp_files;
            currentDuplicates = result.duplicates || [];
            currentProformaMatch = result.proforma_match;
            
            // Ustaw plik do podglądu - priorytet: temp_files, potem preview_file
            if (result.temp_files && result.temp_files.length > 0) {
                currentPreviewFile = result.temp_files[0];
                console.log('📄 Ustawiono currentPreviewFile z temp_files:', currentPreviewFile);
            } else if (result.preview_file) {
                currentPreviewFile = result.preview_file;
                console.log('📄 Ustawiono currentPreviewFile z preview_file:', currentPreviewFile);
            } else {
                console.log('⚠️ Brak pliku do podglądu w odpowiedzi');
                currentPreviewFile = null;
            }
            
            populateForm(result.data);
            showForm();
            
            if (result.is_paragon) {
                showSuccess('🆕 Rozpoznano paragon (fakturę uproszczoną)');
            } else {
                showSuccess('Faktura przeanalizowana pomyślnie!');
            }
            
            if (currentDuplicates.length > 0) {
                showDuplicatesModal(currentDuplicates);
            }
            if (currentProformaMatch) {
                showProformaAlert(currentProformaMatch);
            }
        }
    } else {
        showError(result.error || 'Błąd przetwarzania');
    }
}

// ==================== SYNC PROCESSING (dla multi-file) ====================
async function processFilesSync(files, type) {
    console.log('🔄 Using standard processing');
    showLoading(true, `Przetwarzam ${files.length} ${files.length === 1 ? 'dokument' : 'dokumentów'}...`);
    clearMessages();

    const formData = new FormData();
    
    if (type === 'single') {
        formData.append('file', files[0]);
    } else {
        files.forEach(file => {
            formData.append('files', file);
        });
    }

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();
        console.log('📊 Upload result:', result);
        
        // v1.4: Zapisz tekst dokumentu do uczenia
        if (result.document_text) {
            documentText = result.document_text;
        }
        
        if (result.success) {
            if (result.batch) {
                // Filtruj tylko udane rezultaty
                const successfulResults = result.results.filter(r => r.success && r.type === 'invoice');
                
                if (successfulResults.length === 0) {
                    showError(`❌ Brak faktur do przetworzenia (${result.failed} błędów, ${result.results.filter(r => r.type === 'payroll').length} rachunków kadrowych)`);
                    return;
                }
                
                batchResults = successfulResults;
                currentBatchIndex = 0;
                
                showSuccess(`✅ Przetworzono ${result.total_documents} dokumentów - ${successfulResults.length} faktur do edycji`);
                console.log('Batch results:', successfulResults);
                
                setTimeout(() => {
                    showBatchForm();
                }, 1500);
            } else if (result.payroll) {
                currentPayrollData = result;
                payrollEntries = result.entries || [];
                currentPayrollIndex = 0;
                
                console.log('💰 Payroll data:', {
                    has_duplicates: result.has_duplicates,
                    duplicates_count: (result.duplicates || []).length,
                    duplicates: result.duplicates
                });
                
                if (result.has_duplicates && result.duplicates.length > 0) {
                    console.log('⚠️ Showing payroll duplicates modal');
                    showPayrollDuplicatesModal(result.duplicates, () => {
                        showPayrollForm();
                    });
                } else {
                    console.log('✅ No duplicates, showing form directly');
                    showPayrollForm();
                }
            } else if (result.type === 'proforma_paid') {
                // 🆕 NOWY TYP: Proforma została dodana jako opłacona
                console.log('💰 Proforma dodana jako opłacona:', result);
                
                const messageHtml = `
                    <div class="success-message proforma-paid-message">
                        <div class="success-icon">✅</div>
                        <div class="success-content">
                            <h3>Proforma dodana jako opłacona</h3>
                            <p><strong>LP ${result.lp}:</strong> ${result.message}</p>
                            <div class="proforma-details">
                                <p><strong>Powiązana faktura:</strong> LP${result.existing_invoice.lp} (${result.existing_invoice.kontrahent})</p>
                                <p><strong>Status:</strong> Opłacona | <strong>Kwoty:</strong> 0.00 PLN (wszystkie)</p>
                            </div>
                            <p class="explanation">
                                💡 Proforma została automatycznie dodana z zerową kwotą i statusem "Opłacona", 
                                ponieważ znaleziono powiązaną fakturę w systemie.
                            </p>
                        </div>
                    </div>
                `;
                
                document.body.insertAdjacentHTML('beforeend', `
                    <div class="modal-overlay proforma-success-overlay" onclick="closeProformaSuccessModal()">
                        <div class="modal proforma-success-modal" onclick="event.stopPropagation();">
                            ${messageHtml}
                            <div class="modal-buttons">
                                <button class="btn btn-primary" onclick="closeProformaSuccessModal()">
                                    OK - Kontynuuj
                                </button>
                            </div>
                        </div>
                    </div>
                `);
                
                // Auto-zamknij po 10 sekundach
                setTimeout(closeProformaSuccessModal, 10000);
            } else {
                currentInvoiceData = result.data;
                currentInvoiceData.file_path = result.file_path;
                currentInvoiceData.temp_files = result.temp_files;
                currentDuplicates = result.duplicates || [];
                currentProformaMatch = result.proforma_match;
                
                // Ustaw plik do podglądu - priorytet: temp_files, potem preview_file
                if (result.temp_files && result.temp_files.length > 0) {
                    currentPreviewFile = result.temp_files[0];
                    console.log('📄 Plik do podglądu z temp_files:', currentPreviewFile);
                } else if (result.preview_file) {
                    currentPreviewFile = result.preview_file;
                    console.log('📄 Plik do podglądu z preview_file:', currentPreviewFile);
                } else {
                    console.log('⚠️ Brak pliku do podglądu');
                    currentPreviewFile = null;
                }
                
                populateForm(result.data);
                showForm();
                
                if (result.is_paragon) {
                    showSuccess('🆕 Rozpoznano paragon (fakturę uproszczoną)');
                } else {
                    showSuccess('Faktura przeanalizowana pomyślnie!');
                }
                
                if (currentDuplicates.length > 0) {
                    showDuplicatesModal(currentDuplicates);
                }
                
                if (currentProformaMatch) {
                    showProformaAlert(currentProformaMatch);
                }
            }
        } else {
            showError(result.error || 'Błąd przetwarzania');
        }
    } catch (error) {
        console.error('Error:', error);
        showError('Błąd połączenia z serwerem');
    } finally {
        showLoading(false);
        resetFileInputs();
    }
}

// ==================== MODAL FUNCTIONS ====================
function showProformaAlert(proformaMatch) {
    const alertHtml = `
        <div class="alert alert-info">
            <strong>🔄 Znaleziono powiązaną proformę:</strong>
            <div style="margin-top: 10px;">
                <strong>LP:</strong> ${proformaMatch.lp} | 
                <strong>Kontrahent:</strong> ${proformaMatch.kontrahent} | 
                <strong>Kwota:</strong> ${proformaMatch.kwota} PLN
            </div>
            <div style="margin-top: 10px; padding: 10px; background: rgba(255,255,255,0.8); border-radius: 6px; font-size: 0.9em;">
                📝 Po zapisaniu faktury zostaniesz zapytany czy chcesz zastąpić proformę (wyzerować kwoty + status "Zastąpiona")
            </div>
        </div>
    `;
    
    document.getElementById('proformaAlert').innerHTML = alertHtml;
}

function showDuplicatesModal(duplicates) {
    const modalBody = document.getElementById('duplicatesModalBody');
    
    // Sprawdź czy jesteśmy w batch workflow
    const batchProgress = (batchResults.length > 0) ? 
        `<div class="batch-progress-info" style="background: #e3f2fd; padding: 10px; margin-bottom: 15px; border-radius: 5px; text-align: center;">
            <strong>📄 Faktura ${currentBatchIndex + 1} z ${batchResults.length}</strong>
        </div>` : '';
    
    modalBody.innerHTML = `
        ${batchProgress}
        <div class="alert alert-warning">
            <strong>⚠️ Znaleziono ${duplicates.length} podobnych faktur:</strong>
            <p>Ta faktura już istnieje w systemie. Sprawdź czy nie dodajesz jej ponownie.</p>
        </div>
        
        <div>
            ${duplicates.map(dup => `
                <div class="duplicate-item">
                    <div class="duplicate-info">
                        <strong>LP ${dup.lp}</strong> - ${dup.kontrahent}<br>
                        <small>📄 Nr: ${dup.numer_faktury || 'Brak'} | 💰 ${dup.kwota} PLN | 📅 ${dup.data}</small>
                    </div>
                </div>
            `).join('')}
        </div>
        
        <div class="alert alert-info">
            <strong>💡 Co możesz zrobić:</strong>
            <ul>
                <li><strong>❌ Pomiń tę fakturę</strong> - przejdź do następnej bez zapisywania</li>
                <li><strong>✓ Dodaj mimo to</strong> - jeśli to rzeczywiście nowa faktura</li>
            </ul>
        </div>
    `;
    
    // Ustaw nagłówek z postępem batch
    const headerText = (batchResults.length > 0) ? 
        `⚠️ DUPLIKAT - Faktura ${currentBatchIndex + 1} z ${batchResults.length}` : 
        '⚠️ Wykryto duplikat';
    document.querySelector('#duplicatesModal .modal-header h2').textContent = headerText;
    
    document.getElementById('duplicatesModal').classList.add('active');
}

function closeDuplicatesModal(forceSave = false) {
    document.getElementById('duplicatesModal').classList.remove('active');
    
    if (forceSave) {
        // 🔧 FIX: "Ignoruj i zapisz" - kontynuuj zapis z flagą ignorowania duplikatów
        console.log('💾 Ignoruj duplikaty i zapisz - kontynuuję zapis');
        saveInvoiceIgnoringDuplicates();
    } else {
        // ✅ NAPRAWKA: Sprawdź czy jesteśmy w batch workflow
        console.log('🔍 DEBUG - closeDuplicatesModal:', {
            batchResults: batchResults,
            batchResultsLength: batchResults.length,
            currentBatchIndex: currentBatchIndex,
            isInBatch: batchResults.length > 0
        });
        
        if (batchResults.length > 0 && currentBatchIndex < batchResults.length) {
            console.log('🗙️ Anulowano duplikat - przechodzimy do kolejnej faktury z pliku zbiorczego');
            console.log('🔍 DEBUG nextBatch state:', {
                currentBatchIndex: currentBatchIndex,
                batchResultsLength: batchResults.length,
                nextIndex: currentBatchIndex + 1
            });
            
            showSuccess(`⏭️ Duplikat pominięty - przechodzimy do faktury ${currentBatchIndex + 2} z ${batchResults.length}`);
            
            // Przejdź do następnej faktury
            setTimeout(() => {
                console.log('🔄 Wywołuję nextBatchInvoice...');
                nextBatchInvoice();
            }, 1500);
        } else {
            // Pojedyncza faktura - wróć do upload screen
            console.log('🗙️ Anulowano duplikaty - resetowanie do upload screen');
            resetToUpload();
        }
    }
    
    document.querySelector('#duplicatesModal .modal-header h2').textContent = '⚠️ Wykryto podobne faktury';
    document.getElementById('ignoreDuplicatesBtn').textContent = 'Ignoruj i zapisz';
    document.getElementById('ignoreDuplicatesBtn').onclick = null;
}

function showPayrollDuplicatesModal(duplicates, onContinueCallback) {
    const modalBody = document.getElementById('duplicatesModalBody');
    modalBody.innerHTML = `
        <div class="alert alert-warning">
            <strong>⚠️ Znaleziono ${duplicates.length} podobnych rachunków kadrowych:</strong>
            <p>Sprawdź czy nie dodajesz wynagrodzenia ponownie. Duplikaty są wykrywane po identycznej nazwie osoby, podobnej kwocie i dacie (±10 dni).</p>
        </div>
        
        <div>
            ${duplicates.map(dup => `
                <div class="duplicate-item">
                    <div class="duplicate-info">
                        <strong>${dup.lp}</strong> - ${dup.kontrahent}<br>
                        <small>💰 ${dup.typ || 'Rachunek kadrowy'} | Data: ${dup.data}</small>
                    </div>
                    <div class="duplicate-amount">${dup.kwota} PLN</div>
                </div>
            `).join('')}
        </div>
        
        <div class="alert alert-info">
            <strong>💡 Co możesz zrobić:</strong>
            <ul>
                <li><strong>Anuluj</strong> - jeśli to rzeczywiście duplikaty</li>
                <li><strong>Kontynuuj</strong> - jeśli to nowe rachunki (np. korekty, dopłaty)</li>
            </ul>
        </div>
    `;
    
    document.querySelector('#duplicatesModal .modal-header h2').textContent = '⚠️ Wykryto podobne rachunki kadrowe';
    document.getElementById('ignoreDuplicatesBtn').textContent = 'Kontynuuj mimo duplikatów';
    
    const ignoreBtn = document.getElementById('ignoreDuplicatesBtn');
    ignoreBtn.onclick = function() {
        closeDuplicatesModal();
        if (onContinueCallback) {
            onContinueCallback();
        }
    };
    
    document.getElementById('duplicatesModal').classList.add('active');
}

function showProformaModal(proformaMatch) {
    const modalBody = document.getElementById('proformaModalBody');
    modalBody.innerHTML = `
        <div class="alert alert-info">
            <strong>🔄 Znaleziono proformę do zastąpienia:</strong>
            <p>System wykrył, że ta faktura prawdopodobnie zastępuje istniejącą proformę. Czy chcesz wyzerować kwoty proformy i zaznaczyć ją jako "Zastąpiona"?</p>
        </div>
        
        <div class="proforma-match">
            <h4>📋 Znaleziona proforma:</h4>
            <div class="proforma-details">
                <div>
                    <strong>LP:</strong> ${proformaMatch.lp}<br>
                    <strong>Kontrahent:</strong> ${proformaMatch.kontrahent}
                </div>
                <div>
                    <strong>Kwota:</strong> ${proformaMatch.kwota} PLN
                </div>
            </div>
        </div>
        
        <div class="alert alert-warning">
            <strong>Co się stanie po potwierdzeniu:</strong>
            <ul>
                <li>Proforma zostanie oznaczona jako "Zastąpiona"</li>
                <li>Kwoty proformy zostaną wyzerowane</li>
                <li>Nowa faktura zostanie dodana normalnie</li>
            </ul>
        </div>
    `;
    
    document.getElementById('proformaModal').classList.add('active');
}

function closeProformaModal() {
    document.getElementById('proformaModal').classList.remove('active');
    
    setTimeout(() => {
        resetToUpload();
    }, 1000);
}

// ==================== PAYROLL WORKFLOW FUNCTIONS ====================
function showPayrollForm() {
    if (payrollEntries.length === 0) {
        showError('Brak danych payroll do przetworzenia');
        return;
    }
    
    uploadSection.style.display = 'none';
    formSection.classList.remove('active');
    payrollFormSection.classList.add('active');
    mainHeader.classList.add('form-active');
    
    loadCurrentPayrollPerson();
    console.log(`💰 Payroll form: ${currentPayrollIndex + 1}/${payrollEntries.length}`);
}

function loadCurrentPayrollPerson() {
    if (currentPayrollIndex >= payrollEntries.length) {
        showPayrollSuccess('✅ Wszystkie osoby przetworzone!');
        setTimeout(() => {
            resetToUploadFromPayroll();
        }, 2000);
        return;
    }
    
    currentPayrollEntry = payrollEntries[currentPayrollIndex];
    
    payrollPersonIndex.textContent = currentPayrollIndex + 1;
    payrollPersonTotal.textContent = payrollEntries.length;
    
    const payrollData = preparePayrollDataForForm(currentPayrollEntry);
    populatePayrollForm(payrollData);
    
    if (currentPayrollIndex < payrollEntries.length - 1) {
        payrollNextBtn.style.display = 'inline-flex';
        payrollNextBtn.textContent = '➡️ Następna osoba';
    } else {
        payrollNextBtn.style.display = 'none';
    }
    
    clearPayrollMessages();
}

function populatePayrollForm(data) {
    payrollLpDisplay.textContent = `LP: ${data.lp}`;
    
    Object.keys(data).forEach(key => {
        const input = document.getElementById('payroll_' + key);
        if (input) {
            if (input.type === 'checkbox') {
                input.checked = data[key];
            } else {
                input.value = data[key] || '';
            }
        }
    });
    
    const fullName = data.kontrahent || '';
    const nameParts = fullName.split(' ');
    if (nameParts.length >= 2) {
        document.getElementById('payroll_imie').value = nameParts[0];
        document.getElementById('payroll_nazwisko').value = nameParts.slice(1).join(' ');
    } else {
        document.getElementById('payroll_imie').value = fullName;
        document.getElementById('payroll_nazwisko').value = '';
    }
    
    const nettoInput = document.getElementById('payroll_kwota_netto');
    const bruttoInput = document.getElementById('payroll_brutto');
    
    if (nettoInput.value) {
        bruttoInput.value = nettoInput.value;
    }
}

function preparePayrollDataForForm(entry) {
    const data = {
        lp: entry.lp || 'AUTO',
        typ: 'Rachunek',
        data_wystawienia: entry.data_wystawienia || new Date().toISOString().split('T')[0],
        numer_faktury: entry.numer_faktury || 'Rachunek nr 1',
        kontrahent: entry.kontrahent || '',
        przedmiot: entry.przedmiot || '',
        kwota_netto: entry.kwota_netto || 0,
        vat: 0,
        brutto: entry.kwota_netto || 0,
        status_platnosci: entry.status_platnosci || 'Nieopłacona',
        typ_kosztu: 'Stały',
        kategoria: 'Wynagrodzenia',
        lokal: 'CENTRALA',
        numer_konta: entry.numer_konta || '',
        currency: 'PLN',
        exchange_rate: 1.0,
        nip: ''
    };
    
    return data;
}

function nextPayrollPerson() {
    currentPayrollIndex++;
    
    if (currentPayrollIndex >= payrollEntries.length) {
        showPayrollSuccess('✅ Wszystkie osoby zapisane!');
        setTimeout(() => {
            resetToUploadFromPayroll();
        }, 2000);
    } else {
        loadCurrentPayrollPerson();
    }
}

function resetToUploadFromPayroll() {
    uploadSection.style.display = 'block';
    formSection.classList.remove('active');
    payrollFormSection.classList.remove('active');
    mainHeader.classList.remove('form-active');
    
    document.getElementById('payrollForm').reset();
    
    payrollEntries = [];
    currentPayrollIndex = 0;
    currentPayrollEntry = null;
    currentPayrollData = null;
    
    clearPayrollMessages();
    payrollLpDisplay.textContent = 'LP: AUTO';
}

// ==================== BATCH WORKFLOW FUNCTIONS ====================
function showBatchForm() {
    if (batchResults.length === 0) {
        showError('Brak faktur do przetworzenia');
        return;
    }
    
    uploadSection.style.display = 'none';
    payrollFormSection.classList.remove('active');
    formSection.classList.add('active');
    mainHeader.classList.add('form-active');
    
    loadCurrentBatchInvoice();
    console.log(`📊 Batch form: ${currentBatchIndex + 1}/${batchResults.length}`);
}

function loadCurrentBatchInvoice() {
    if (currentBatchIndex >= batchResults.length) {
        showSuccess('✅ Wszystkie faktury przetworzone!');
        setTimeout(() => {
            resetToUpload();
        }, 2000);
        return;
    }
    
    currentBatchEntry = batchResults[currentBatchIndex];
    
    // Ustaw dane faktury
    currentInvoiceData = currentBatchEntry.data;
    currentInvoiceData.file_path = currentBatchEntry.file_path;
    currentInvoiceData.temp_files = currentBatchEntry.temp_files;
    currentDuplicates = currentBatchEntry.duplicates || [];
    currentProformaMatch = currentBatchEntry.proforma_match;
    
    // DEBUG: Sprawdź co jest w currentBatchEntry
    console.log('🔍 DEBUG currentBatchEntry:', currentBatchEntry);
    console.log('🔍 DEBUG temp_files:', currentBatchEntry.temp_files);
    console.log('🔍 DEBUG preview_file:', currentBatchEntry.preview_file);
    
    // Ustaw plik do podglądu - priorytet: temp_files, potem preview_file
    if (currentBatchEntry.temp_files && currentBatchEntry.temp_files.length > 0) {
        currentPreviewFile = currentBatchEntry.temp_files[0];
        console.log('📄 Batch - plik do podglądu z temp_files:', currentPreviewFile);
    } else if (currentBatchEntry.preview_file) {
        currentPreviewFile = currentBatchEntry.preview_file;
        console.log('📄 Batch - plik do podglądu z preview_file:', currentPreviewFile);
    } else {
        console.log('⚠️ Batch - brak pliku do podglądu');
        console.log('⚠️ currentBatchEntry keys:', Object.keys(currentBatchEntry));
        currentPreviewFile = null;
    }
    
    // Wypełnij formularz
    populateForm(currentBatchEntry.data);
    
    // Aktualizuj nagłówek
    const batchInfo = document.createElement('div');
    batchInfo.className = 'batch-info';
    batchInfo.innerHTML = `
        <div class="progress-bar">
            <div class="progress-fill" style="width: ${((currentBatchIndex + 1) / batchResults.length) * 100}%"></div>
        </div>
        <p>📄 Faktura <strong>${currentBatchIndex + 1}</strong> z <strong>${batchResults.length}</strong></p>
        <p class="filename">📁 ${currentBatchEntry.filename}</p>
    `;
    
    // Usuń stary batch info jeśli istnieje
    const existingBatchInfo = document.querySelector('.batch-info');
    if (existingBatchInfo) {
        existingBatchInfo.remove();
    }
    
    // Dodaj nowy na początek formularza (po form-header)
    const formSection = document.getElementById('formSection');
    const formHeader = formSection.querySelector('.form-header');
    
    if (formHeader && formHeader.nextSibling) {
        formSection.insertBefore(batchInfo, formHeader.nextSibling);
    } else {
        // Fallback - dodaj na koniec form-header
        formHeader.appendChild(batchInfo);
    }
    
    // Zmodyfikuj przycisk zapisz
    const saveBtn = document.getElementById('saveBtn');
    if (currentBatchIndex < batchResults.length - 1) {
        saveBtn.innerHTML = '<span>💾</span> Zapisz i przejdź do następnej';
    } else {
        saveBtn.innerHTML = '<span>💾</span> Zapisz ostatnią fakturę';
    }
    
    // Obsłuż duplikaty
    if (currentDuplicates.length > 0) {
        showDuplicatesModal(currentDuplicates);
    }
    
    // Obsłuż proformy
    if (currentProformaMatch) {
        showProformaAlert(currentProformaMatch);
    }
    
    clearMessages();
    if (currentBatchEntry.is_paragon) {
        showSuccess('🆕 Rozpoznano paragon (fakturę uproszczoną)');
    } else {
        showSuccess('📄 Faktura przeanalizowana pomyślnie!');
    }
}

function nextBatchInvoice() {
    console.log('📄 nextBatchInvoice wywołany - aktualny indeks:', currentBatchIndex);
    currentBatchIndex++;
    console.log('📄 nextBatchInvoice - nowy indeks:', currentBatchIndex, 'z', batchResults.length);
    
    if (currentBatchIndex >= batchResults.length) {
        console.log('✅ Wszystkie faktury przetworzone - resetuję');
        showSuccess('✅ Wszystkie faktury zapisane!');
        setTimeout(() => {
            resetToUpload();
        }, 2000);
    } else {
        console.log('📄 Ładuję kolejną fakturę - indeks:', currentBatchIndex);
        loadCurrentBatchInvoice();
    }
}

function resetBatchWorkflow() {
    batchResults = [];
    currentBatchIndex = 0;
    currentBatchEntry = null;
    
    // Usuń batch info
    const batchInfo = document.querySelector('.batch-info');
    if (batchInfo) {
        batchInfo.remove();
    }
    
    // Przywróć oryginalny przycisk
    const saveBtn = document.getElementById('saveBtn');
    saveBtn.innerHTML = '<span>💾</span> Zapisz do Google Sheets + Drive';
}

// ==================== FORM FUNCTIONS ====================
function populateForm(data) {
    // v1.4: Zapisz oryginalne wartości do uczenia
    originalFormData = {};
    confidenceLevels = data.confidence || {};
    
    Object.keys(data).forEach(key => {
        const input = document.getElementById(key);
        if (input) {
            if (input.type === 'checkbox') {
                input.checked = data[key];
                originalFormData[key] = data[key];
            } else {
                input.value = data[key] || '';
                originalFormData[key] = data[key] || '';
            }
            
            // v1.4: Pokaż ikonkę pewności
            if (confidenceLevels[key] !== undefined) {
                showConfidenceIcon(key, confidenceLevels[key]);
            }
        }
    });
    
    // 🆕 UCZENIE: Zapisz oryginalne dane do hidden fields
    const fieldsToSave = [
        'kontrahent', 'nip', 'kwota_netto', 'vat', 'brutto',
        'numer_faktury', 'data_wystawienia', 'termin_platnosci',
        'typ', 'kategoria', 'lokal'
    ];
    
    fieldsToSave.forEach(field => {
        const hiddenField = document.getElementById('original_' + field);
        if (hiddenField) {
            hiddenField.value = data[field] || '';
            console.log(`💾 Saved original ${field}: ${data[field] || 'empty'}`);
        }
    });
    
    // 🆕 UCZENIE: Zapisz tekst dokumentu jeśli dostępny
    const docTextField = document.getElementById('original_document_text');
    if (docTextField && documentText) {
        docTextField.value = documentText;
        console.log('📄 Saved document text for learning');
    }
    
    // 🔧 FIX: Ustaw ścieżkę pliku tymczasowego do archiwizacji
    if (data.temp_file_path) {
        document.getElementById('temp_file_path').value = data.temp_file_path;
        console.log('📁 Ustawiono temp_file_path:', data.temp_file_path);
        
        // 🆕 NAPRAWKA PODGLĄDU: Ustaw currentPreviewFile z temp_file_path
        currentPreviewFile = data.temp_file_path;
        console.log('📄 NAPRAWKA: currentPreviewFile ustawiony na:', currentPreviewFile);
    }
    if (data.original_filename) {
        document.getElementById('original_filename').value = data.original_filename;
        console.log('📁 Ustawiono original_filename:', data.original_filename);
    }
    
    // Obsługa waluty
    if (data.currency) {
        document.getElementById('waluta').value = data.currency;
        document.getElementById('currency').value = data.currency;
        
        if (data.currency !== 'PLN' && data.exchange_rate) {
            document.getElementById('exchange_rate_info').style.display = 'block';
            document.getElementById('exchange_rate').value = data.exchange_rate;
            
            const flagEmoji = data.currency === 'USD' ? '🇺🇸' : '🇪🇺';
            document.getElementById('exchange_rate_text').innerHTML = 
                `${flagEmoji} 1 ${data.currency} = ${data.exchange_rate} PLN<br><small>Wykryto automatycznie</small>`;
        } else {
            document.getElementById('exchange_rate_info').style.display = 'none';
            document.getElementById('exchange_rate').value = '1.0';
        }
    } else {
        document.getElementById('waluta').value = 'PLN';
        document.getElementById('currency').value = 'PLN';
        document.getElementById('exchange_rate_info').style.display = 'none';
        document.getElementById('exchange_rate').value = '1.0';
    }
    
    // Set defaults
    if (!data.status_platnosci) {
        document.getElementById('status_platnosci').value = 'Nieopłacona';
    }
    if (!data.typ_kosztu) {
        document.getElementById('typ_kosztu').value = 'Zmienny';
    }
    if (!data.typ) {
        document.getElementById('typ').value = 'Faktura';
    }
    
    // Obsługa paragonów
    const isParagon = (data.typ === 'Faktura uproszczona');
    
    // NAPRAWKA: Delay żeby elementy się wyrenderowały
    setTimeout(() => {
        console.log('🔧 Wywołuję handleParagonMode z delay - isParagon:', isParagon);
        handleParagonMode(isParagon);
    }, 100);
    
    // 🆕 NOWY: Sprawdź status płatności i ukryj/pokaż termin
    handleStatusPlatnosciChange();
    
    // Pokaż komunikaty o przeliczeniach kwot
    if (data.amount_corrections && data.amount_corrections.length > 0) {
        showAmountCorrections(data.amount_corrections);
    }
    
    // 🤖 NOWY: Aplikuj sugestie AI jeśli istnieją
    if (data.ai_suggestions && data.ai_suggestions.applied) {
        console.log('🤖 Aplikuję sugestie AI:', data.ai_suggestions);
        
        if (data.ai_suggestions.lokal) {
            document.getElementById('lokal').value = data.ai_suggestions.lokal;
            console.log('📍 Auto-lokal:', data.ai_suggestions.lokal);
        }
        if (data.ai_suggestions.kategoria) {
            document.getElementById('kategoria').value = data.ai_suggestions.kategoria;
            console.log('📁 Auto-kategoria:', data.ai_suggestions.kategoria);
        }
        if (data.ai_suggestions.status_platnosci) {
            document.getElementById('status_platnosci').value = data.ai_suggestions.status_platnosci;
            console.log('💳 Auto-status:', data.ai_suggestions.status_platnosci);
            // Jeśli status = Opłacona, uruchom handler żeby ukryć termin płatności
            if (data.ai_suggestions.status_platnosci === 'Opłacona') {
                handleStatusPlatnosciChange();
            }
        }
        
        showSuccess('🤖 System uczący się: Zastosowano automatyczne przypisania na podstawie historii kontrahenta');
    }
    
    // 🧠 PAMIĘĆ KONTRAHENTÓW: Aplikuj sugestie z Universal Parser
    if (data.sugestie && data.sugestie.suggested) {
        console.log('💾 Znaleziono sugestie z pamięci:', data.sugestie);
        
        // Aplikuj sugestie jeśli pola są puste
        if (data.sugestie.kategoria && !document.getElementById('kategoria').value) {
            document.getElementById('kategoria').value = data.sugestie.kategoria;
            console.log('📁 Auto-kategoria z pamięci:', data.sugestie.kategoria);
        }
        if (data.sugestie.lokal && !document.getElementById('lokal').value) {
            document.getElementById('lokal').value = data.sugestie.lokal;
            console.log('📍 Auto-lokal z pamięci:', data.sugestie.lokal);
        }
        if (data.sugestie.typ_kosztu && !document.getElementById('typ_kosztu').value) {
            document.getElementById('typ_kosztu').value = data.sugestie.typ_kosztu;
            console.log('💸 Auto-typ kosztu z pamięci:', data.sugestie.typ_kosztu);
        }
        
        // Pokaż komunikat tylko jeśli faktycznie coś zastosowano
        const appliedFields = [];
        if (data.sugestie.kategoria) appliedFields.push('kategoria');
        if (data.sugestie.lokal) appliedFields.push('lokal');
        if (data.sugestie.typ_kosztu) appliedFields.push('typ kosztu');
        
        if (appliedFields.length > 0) {
            showSuccess(`🧠 Pamięć kontrahentów: Zastosowano domyślne ustawienia dla ${data.kontrahent || 'kontrahenta'} (${appliedFields.join(', ')}). Poprzednio widziany ${data.sugestie.historia_count || 0} razy.`);
        }
    }
    
    // Update LP display
    if (data.lp) {
        lpDisplay.textContent = `LP: ${data.lp}`;
    }
    
    updateDriveFileName();
}

function handleParagonMode(isParagon) {
    const numer_konta = document.getElementById('numer_konta');
    const numer_konta_group = numer_konta?.closest('.form-group');
    const status_platnosci = document.getElementById('status_platnosci');
    const kategoria = document.getElementById('kategoria');
    const lokal = document.getElementById('lokal');
    const typ_kosztu = document.getElementById('typ_kosztu');
    
    console.log('🔍 handleParagonMode - isParagon:', isParagon);
    console.log('🔍 numer_konta element:', !!numer_konta);
    console.log('🔍 numer_konta_group element:', !!numer_konta_group);
    
    if (isParagon) {
        if (numer_konta_group) {
            numer_konta_group.style.display = 'none';
            numer_konta_group.style.visibility = 'hidden';
            numer_konta_group.style.opacity = '0';
            console.log('🏦 UKRYTO numer konta - CSS:', numer_konta_group.style.cssText);
        } else {
            console.error('❌ Nie znaleziono numer_konta_group!');
        }
        
        if (numer_konta) {
            numer_konta.removeAttribute('required');
            numer_konta.value = '';
        }
        
        status_platnosci.value = 'Opłacona';
        kategoria.value = 'Koszty centrala';
        lokal.value = 'CENTRALA';
        typ_kosztu.value = 'Zmienny';
        
        // NOWE: Ukryj termin płatności bo status = Opłacona
        handleStatusPlatnosciChange();
        
        console.log('🆕 Tryb paragonu aktywny: ukryto numer konta i termin płatności, ustawiono domyślne wartości');
    } else {
        if (numer_konta_group) {
            numer_konta_group.style.display = 'block';
            numer_konta_group.style.visibility = 'visible';
            numer_konta_group.style.opacity = '1';
            console.log('🏦 POKAZANO numer konta');
        }
        
        if (numer_konta) {
            numer_konta.setAttribute('required', 'required');
        }
        
        // NOWE: Sprawdź czy pokazać termin płatności
        handleStatusPlatnosciChange();
        
        console.log('📝 Tryb standardowej faktury: pokazano numer konta');
    }
}

function showAmountCorrections(corrections) {
    const alertHtml = `
        <div class="alert alert-info">
            <strong>🔧 Automatyczne przeliczenia kwot:</strong>
            <ul style="margin-top: 10px; margin-bottom: 0;">
                ${corrections.map(msg => `<li>${msg}</li>`).join('')}
            </ul>
        </div>
    `;
    
    successMessage.innerHTML = alertHtml;
    console.log('🔧 Pokazano komunikaty przeliczeń:', corrections);
}

function updateDriveFileName() {
    const lp = document.getElementById('lp')?.value || currentInvoiceData?.lp || 'NOWY';
    const kontrahent = document.getElementById('kontrahent')?.value || 'KONTRAHENT';
    const kwota = document.getElementById('kwota_netto')?.value || 'KWOTA';
    
    const cleanKontrahent = kontrahent.replace(/[^\w\s-]/g, '').substring(0, 20);
    const filename = `${lp}_${cleanKontrahent}_${kwota}zl.pdf`;
    
    driveFileName.textContent = filename;
}

function showForm() {
    console.log('🎯 showForm wywołane - currentPreviewFile:', currentPreviewFile);
    
    uploadSection.style.display = 'none';
    formSection.classList.add('active');
    mainHeader.classList.add('form-active');
    
    // Przywróć stan panelu podglądu z localStorage
    const previewVisible = localStorage.getItem('previewPanelVisible') === 'true';
    console.log('🎯 Preview visible from localStorage:', previewVisible);
    
    if (previewVisible && currentPreviewFile) {
        const panel = document.getElementById('previewPanel');
        const toggleIcon = document.getElementById('toggleIcon');
        panel.classList.remove('hidden');
        toggleIcon.textContent = '🚫';
        loadPreview();
    }
}

function resetToUpload() {
    uploadSection.style.display = 'block';
    formSection.classList.remove('active');
    mainHeader.classList.remove('form-active');
    document.getElementById('invoiceForm').reset();
    
    document.getElementById('waluta').value = 'PLN';
    document.getElementById('currency').value = 'PLN';
    document.getElementById('exchange_rate_info').style.display = 'none';
    document.getElementById('exchange_rate').value = '1.0';
    
    clearMessages();
    currentInvoiceData = null;
    currentDuplicates = [];
    currentProformaMatch = null;
    currentPreviewFile = null;
    lpDisplay.textContent = 'LP: AUTO';
    driveFileName.textContent = 'NOWY_KONTRAHENT_KWOTAzl.pdf';
    
    // Ukryj panel podglądu i resetuj kontener
    const previewPanel = document.getElementById('previewPanel');
    const container = document.querySelector('.container');
    if (previewPanel) {
        previewPanel.classList.add('hidden');
        container.classList.remove('preview-active');
        
        // Usuń keyboard listener
        const previewContent = document.getElementById('previewContent');
        if (previewContent && previewContent._keyHandler) {
            document.removeEventListener('keydown', previewContent._keyHandler);
            previewContent._keyHandler = null;
        }
    }
    
    // Reset batch workflow
    resetBatchWorkflow();
}

function resetFileInputs() {
    singleFileInput.value = '';
    multipleFileInput.value = '';
    zipFileInput.value = '';
}

// ==================== UTILITY FUNCTIONS ====================
function showLoading(show, text = 'Analizuję dokumenty...') {
    loadingOverlay.classList.toggle('active', show);
    if (text) loadingText.textContent = text;
    [singleUploadBtn, multipleUploadBtn, zipUploadBtn].forEach(btn => {
        btn.disabled = show;
    });
}

function showError(message) {
    errorMessage.innerHTML = `<div class="error-message">${message}</div>`;
}

function showSuccess(message) {
    successMessage.innerHTML = `<div class="success-message">${message}</div>`;
    setTimeout(() => {
        successMessage.innerHTML = '';
    }, 5000);
}

function clearMessages() {
    errorMessage.innerHTML = '';
    successMessage.innerHTML = '';
    document.getElementById('proformaAlert').innerHTML = '';
}

function showPayrollSuccess(message) {
    payrollSuccessMessage.innerHTML = `<div class="success-message">${message}</div>`;
    setTimeout(() => {
        payrollSuccessMessage.innerHTML = '';
    }, 5000);
}

function showPayrollError(message) {
    payrollErrorMessage.innerHTML = `<div class="error-message">${message}</div>`;
}

function clearPayrollMessages() {
    payrollSuccessMessage.innerHTML = '';
    payrollErrorMessage.innerHTML = '';
}

function updateCurrencyAmounts(currency, rate) {
    if (currency === 'PLN') return;
    
    const netto = document.getElementById('kwota_netto').value;
    if (netto && parseFloat(netto) > 0) {
        showSuccess(`💱 Uwaga: Kwoty zostaną automatycznie przeliczone na PLN przy zapisie (kurs: ${rate})`);
    }
}

// ==================== EVENT HANDLERS ====================
async function handleReplaceProforma() {
    if (!currentProformaMatch) return;

    try {
        const response = await fetch('/update_proforma', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                proforma_lp: currentProformaMatch.lp,
                zero_amounts: true
            })
        });

        const result = await response.json();
        
        if (result.success) {
            showSuccess(`✅ Proforma ${currentProformaMatch.lp} została zastąpiona`);
            closeProformaModal();
        } else {
            showError(`❌ ${result.error}`);
        }
    } catch (error) {
        showError('❌ Błąd połączenia');
    }
}

async function handleConfirmPayroll() {
    if (!currentPayrollData) return;

    const bankAccounts = {};
    const paymentStatuses = {};
    
    if (currentPayrollData.missing_accounts) {
        currentPayrollData.missing_accounts.forEach((name, index) => {
            const accountInput = document.getElementById(`account_${index}`);
            if (accountInput && accountInput.value.trim()) {
                bankAccounts[name] = accountInput.value.trim();
            }
        });
    }
    
    currentPayrollData.entries.forEach((entry, index) => {
        const statusSelect = document.getElementById(`status_${index}`);
        if (statusSelect) {
            paymentStatuses[entry.kontrahent] = statusSelect.value;
        }
    });

    try {
        const response = await fetch('/save_payroll', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                entries: currentPayrollData.entries,
                bank_accounts: bankAccounts,
                payment_statuses: paymentStatuses,
                temp_files: currentPayrollData.temp_files
            })
        });

        const result = await response.json();
        
        if (result.success) {
            showSuccess(`✅ Zapisano ${result.saved_count} wynagrodzeń`);
            closePayrollModal();
            resetToUpload();
        } else {
            showError(`❌ ${result.error}`);
        }
    } catch (error) {
        showError('❌ Błąd połączenia');
    }
}

// Track ongoing requests to prevent duplicates
let pendingRequests = new Set();

async function handleInvoiceFormSubmit(e) {
    e.preventDefault();
    
    // Generate unique request ID to prevent duplicates
    const requestId = Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    
    // Check if similar request is already pending
    if (pendingRequests.size > 0) {
        showError('⚠️ Operacja już trwa. Proszę poczekać...');
        return;
    }
    
    pendingRequests.add(requestId);
    
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData.entries());
    data._request_id = requestId;  // Add request ID to data
    
    ['kwota_netto', 'vat', 'brutto'].forEach(field => {
        if (data[field]) {
            data[field] = parseFloat(data[field]);
        }
    });

    if (currentInvoiceData) {
        data.lp = currentInvoiceData.lp;
        data.data_dodania = currentInvoiceData.data_dodania;
        data.file_path = currentInvoiceData.file_path;
        data.temp_files = currentInvoiceData.temp_files;
    }

    if (!data.exchange_rate) {
        data.exchange_rate = 1.0;
    } else {
        data.exchange_rate = parseFloat(data.exchange_rate);
    }
    
    // 🎓 UCZENIE: Oryginalne dane są w hidden fields - backend porowna i nauczy się sam
    
    // Dodaj status checkbox Saldeo
    const sendToSaldeo = document.getElementById('sendToSaldeo').checked;
    data.send_to_saldeo = sendToSaldeo;

    const saveBtn = document.getElementById('saveBtn');
    saveBtn.disabled = true;
    saveBtn.innerHTML = '<span>⏳</span> Zapisywanie + Upload...';

    try {
        const response = await fetch('/save_v105', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        const result = await response.json();
        
        if (result.success) {
            let message = '✅ ' + result.message;
            
            // Szczegółowe statusy operacji
            let statusDetails = [];
            
            if (result.drive_uploaded) {
                statusDetails.push('📁 Dodano na dysk Google Drive');
            }
            
            if (result.saldeo_sent) {
                statusDetails.push('📧 Wysłano email do Saldeo');
            } else if (result.saldeo_message && result.saldeo_message !== 'Nie wysyłano') {
                statusDetails.push(`⚠️ Email Saldeo: ${result.saldeo_message}`);
            }
            
            if (result.currency && result.currency !== 'PLN') {
                statusDetails.push(`💱 Kurs: ${result.currency} = ${result.exchange_rate} PLN`);
            }
            
            if (statusDetails.length > 0) {
                message += '\n\n' + statusDetails.join('\n');
            }
            
            showSuccess(message);
            
            if (currentProformaMatch) {
                setTimeout(() => {
                    showProformaModal(currentProformaMatch);
                }, 1000);
            } else if (batchResults.length > 0) {
                // Batch workflow - przejdź do następnej faktury
                console.log('🔍 DEBUG handleInvoiceFormSubmit - batch state:', {
                    batchResultsLength: batchResults.length,
                    currentBatchIndex: currentBatchIndex,
                    shouldContinue: batchResults.length > 0
                });
                setTimeout(() => {
                    console.log('📄 handleInvoiceFormSubmit - wywołuję nextBatchInvoice');
                    nextBatchInvoice();
                }, 1500);
            } else {
                setTimeout(() => {
                    resetToUpload();
                }, 2000);
            }
        } else {
            // Sprawdź czy to duplikat z pre-save check
            if (result.show_duplicates_modal && result.duplicates) {
                console.log('⚠️ Pre-save duplicate detection - showing modal');
                showDuplicatesModal(result.duplicates);
            } else {
                showError('❌ ' + (result.error || 'Błąd zapisu'));
            }
        }
    } catch (error) {
        showError('❌ Błąd połączenia');
    } finally {
        // Clean up request tracking
        pendingRequests.delete(requestId);
        saveBtn.disabled = false;
        saveBtn.innerHTML = '<span>💾</span> Zapisz do Google Sheets + Drive';
    }
}

async function handlePayrollFormSubmit(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData.entries());
    
    const imie = data.imie || '';
    const nazwisko = data.nazwisko || '';
    data.kontrahent = `${imie} ${nazwisko}`.trim();
    
    ['kwota_netto', 'vat', 'brutto'].forEach(field => {
        if (data[field]) {
            data[field] = parseFloat(data[field]);
        }
    });
    
    if (currentPayrollEntry) {
        data.lp = currentPayrollEntry.lp || 'AUTO';
        data.data_dodania = new Date().toISOString().split('T')[0];
    }
    
    if (currentPayrollData && currentPayrollData.temp_files) {
        data.temp_files = currentPayrollData.temp_files;
    }
    
    if (!data.exchange_rate) {
        data.exchange_rate = 1.0;
    } else {
        data.exchange_rate = parseFloat(data.exchange_rate);
    }
    
    payrollSaveBtn.disabled = true;
    payrollSaveBtn.innerHTML = '<span>⏳</span> Zapisywanie...';
    
    try {
        const response = await fetch('/save_v105', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showPayrollSuccess(`✅ Zapisano: ${data.kontrahent}`);
            
            currentPayrollEntry.saved = true;
            
            if (currentPayrollIndex >= payrollEntries.length - 1) {
                setTimeout(() => {
                    showPayrollSuccess('🎉 Wszystkie rachunki zapisane!');
                    setTimeout(() => {
                        resetToUploadFromPayroll();
                    }, 1500);
                }, 1500);
            } else {
                setTimeout(() => {
                    nextPayrollPerson();
                }, 1500);
            }
        } else {
            showPayrollError('❌ ' + (result.error || 'Błąd zapisu'));
        }
    } catch (error) {
        showPayrollError('❌ Błąd połączenia');
    } finally {
        payrollSaveBtn.disabled = false;
        payrollSaveBtn.innerHTML = '<span>💾</span> Zapisz rachunek';
    }
}

function handleAmountCalculation(event) {
    // 🔧 FIX: Dodaj śledzenie, które pole jest edytowane
    const editedField = event?.target?.id || '';
    const netto = parseFloat(document.getElementById('kwota_netto').value) || 0;
    const vat = parseFloat(document.getElementById('vat').value) || 0;
    const brutto = parseFloat(document.getElementById('brutto').value) || 0;

    // Oblicz na podstawie tego, które pole użytkownik aktualnie edytuje
    if (editedField === 'brutto') {
        // Użytkownik edytuje brutto - przelicz netto jeśli VAT jest ustawiony
        if (vat >= 0 && brutto > 0) {
            document.getElementById('kwota_netto').value = (brutto - vat).toFixed(2);
        }
    } else if (editedField === 'kwota_netto') {
        // Użytkownik edytuje netto - przelicz brutto
        if (netto > 0) {
            document.getElementById('brutto').value = (netto + vat).toFixed(2);
        }
    } else if (editedField === 'vat') {
        // Użytkownik edytuje VAT - przelicz brutto na podstawie netto
        if (netto > 0) {
            document.getElementById('brutto').value = (netto + vat).toFixed(2);
        } else if (brutto > 0) {
            // Lub przelicz netto na podstawie brutto
            document.getElementById('kwota_netto').value = (brutto - vat).toFixed(2);
        }
    }
    // Jeśli nie ma editedField (stary kod), użyj poprzedniej logiki
    else if (!editedField) {
        if (netto > 0 && vat > 0 && brutto === 0) {
            document.getElementById('brutto').value = (netto + vat).toFixed(2);
        } else if (brutto > 0 && vat > 0 && netto === 0) {
            document.getElementById('kwota_netto').value = (brutto - vat).toFixed(2);
        } else if (brutto > 0 && netto > 0 && vat === 0) {
            document.getElementById('vat').value = (brutto - netto).toFixed(2);
        }
    }
    
    updateDriveFileName();
}

function handleDocumentTypeChange() {
    const selectedType = document.getElementById('typ').value;
    const isParagon = (selectedType === 'Faktura uproszczona');
    handleParagonMode(isParagon);
    
    if (isParagon) {
        showSuccess('🆕 Przełączono na tryb paragonu - ukryto numer konta, ustawiono domyślne wartości');
    }
}

async function handleCurrencyChange() {
    const selectedCurrency = document.getElementById('waluta').value;
    const exchangeRateInfo = document.getElementById('exchange_rate_info');
    const exchangeRateText = document.getElementById('exchange_rate_text');
    const exchangeRateInput = document.getElementById('exchange_rate');
    
    document.getElementById('currency').value = selectedCurrency;
    
    if (selectedCurrency === 'PLN') {
        exchangeRateInfo.style.display = 'none';
        exchangeRateInput.value = '1.0';
    } else {
        exchangeRateInfo.style.display = 'block';
        exchangeRateText.textContent = 'Pobieranie kursu...';
        
        try {
            const dataWystawienia = document.getElementById('data_wystawienia').value;
            const url = `/get_exchange_rate/${selectedCurrency}${dataWystawienia ? `?date=${dataWystawienia}` : ''}`;
            
            const response = await fetch(url);
            const result = await response.json();
            
            if (result.success) {
                const rate = result.rate;
                exchangeRateInput.value = rate;
                
                const flagEmoji = selectedCurrency === 'USD' ? '🇺🇸' : '🇪🇺';
                exchangeRateText.innerHTML = `${flagEmoji} 1 ${selectedCurrency} = ${rate} PLN<br><small>Data: ${result.date}</small>`;
                
                updateCurrencyAmounts(selectedCurrency, rate);
                
            } else {
                exchangeRateText.textContent = `❌ Błąd pobierania kursu: ${result.error}`;
                exchangeRateInput.value = '1.0';
            }
        } catch (error) {
            exchangeRateText.textContent = '❌ Błąd połączenia z API';
            exchangeRateInput.value = '1.0';
        }
    }
}

function handleDateChange() {
    const waluta = document.getElementById('waluta').value;
    if (waluta !== 'PLN') {
        document.getElementById('waluta').dispatchEvent(new Event('change'));
    }
}

function handlePayrollAmountChange() {
    const netto = parseFloat(document.getElementById('payroll_kwota_netto').value) || 0;
    document.getElementById('payroll_brutto').value = netto.toFixed(2);
}

function handlePayrollDateChange() {
    const dataWystawienia = document.getElementById('payroll_data_wystawienia').value;
    if (dataWystawienia) {
        const date = new Date(dataWystawienia);
        date.setDate(date.getDate() + 7);
        const terminPlatnosci = date.toISOString().split('T')[0];
        document.getElementById('payroll_termin_platnosci').value = terminPlatnosci;
    }
}

function handlePayrollNameChange() {
    const imie = document.getElementById('payroll_imie').value || '';
    const nazwisko = document.getElementById('payroll_nazwisko').value || '';
    const fullName = `${imie} ${nazwisko}`.trim();
    
    console.log('👤 Pełna nazwa:', fullName);
}

function handleStatusPlatnosciChange() {
    // 🆕 NOWY: Ukrywa/pokazuje pole terminu płatności w zależności od statusu
    const statusSelect = document.getElementById('status_platnosci');
    const terminGroup = document.getElementById('terminPlatnosciGroup');
    const terminInput = document.getElementById('termin_platnosci');
    
    console.log('🔍 handleStatusPlatnosciChange - status:', statusSelect?.value);
    console.log('🔍 terminGroup found:', !!terminGroup);
    
    if (statusSelect && terminGroup) {
        if (statusSelect.value === 'Opłacona') {
            // Ukryj pole terminu i wyczyść wartość
            terminGroup.style.display = 'none';
            terminGroup.style.visibility = 'hidden';
            terminGroup.style.opacity = '0';
            if (terminInput) terminInput.value = '';
            console.log('💰 Status=Opłacona → ukryto pole terminu płatności');
            console.log('🔍 Sprawdzenie CSS:', terminGroup.style.cssText);
        } else {
            // Pokaż pole terminu płatności
            terminGroup.style.display = 'block';
            terminGroup.style.visibility = 'visible';
            terminGroup.style.opacity = '1';
            console.log('👀 Status≠Opłacona → pokazano pole terminu płatności, status:', statusSelect.value);
        }
    } else {
        console.error('❌ Nie znaleziono elementów - statusSelect:', !!statusSelect, 'terminGroup:', !!terminGroup);
    }
}

// ==================== MACHINE LEARNING FUNCTIONS v1.4 ====================

function showConfidenceIcon(fieldId, confidence) {
    const input = document.getElementById(fieldId);
    if (!input) return;
    
    const formGroup = input.closest('.form-group');
    if (!formGroup) return;
    
    // Usuń starą ikonkę jeśli istnieje
    const oldIcon = formGroup.querySelector('.confidence-icon');
    if (oldIcon) {
        oldIcon.remove();
    }
    
    // Dodaj nową ikonkę
    const icon = document.createElement('span');
    icon.className = 'confidence-icon';
    
    if (confidence >= 0.9) {
        icon.innerHTML = '✓';
        icon.style.color = '#4CAF50';
        icon.title = `Pewność: ${(confidence * 100).toFixed(0)}%`;
    } else if (confidence >= 0.7) {
        icon.innerHTML = '~';
        icon.style.color = '#FF9800';
        icon.title = `Pewność: ${(confidence * 100).toFixed(0)}% - może wymagać sprawdzenia`;
    } else {
        icon.innerHTML = '?';
        icon.style.color = '#f44336';
        icon.title = `Niska pewność: ${(confidence * 100).toFixed(0)}% - sprawdź ręcznie`;
    }
    
    icon.style.marginLeft = '8px';
    icon.style.fontSize = '18px';
    icon.style.cursor = 'help';
    
    // Dodaj po etykiecie
    const label = formGroup.querySelector('label');
    if (label) {
        label.appendChild(icon);
    }
}

function detectUserCorrections(currentData) {
    const corrections = {
        hasCorrections: false,
        original: {},
        corrected: {}
    };
    
    // Porównaj każde pole
    const fieldsToCheck = [
        'kontrahent', 'nip', 'kwota_netto', 'vat', 'brutto',
        'termin_platnosci', 'numer_faktury', 'przedmiot'
    ];
    
    fieldsToCheck.forEach(field => {
        const originalValue = originalFormData[field];
        const currentValue = currentData[field];
        
        // Sprawdź czy wartość się zmieniła
        if (originalValue !== undefined && currentValue !== undefined) {
            const origStr = String(originalValue).trim();
            const currStr = String(currentValue).trim();
            
            if (origStr !== currStr && currStr !== '') {
                corrections.hasCorrections = true;
                corrections.original[field] = originalValue;
                corrections.corrected[field] = currentValue;
                console.log(`🔄 Poprawka ${field}: '${origStr}' → '${currStr}'`);
            }
        }
    });
    
    return corrections;
}

async function sendLearningData(originalData, correctedData) {
    try {
        const response = await fetch('/api/learn', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                original_data: originalData,
                corrected_data: correctedData,
                document_text: documentText,
                filename: currentInvoiceData?.filename || ''
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            console.log('🎓 Parser nauczył się!', result.stats);
            // Można pokazać subtelny komunikat
            const learningMsg = document.createElement('div');
            learningMsg.className = 'learning-notification';
            learningMsg.innerHTML = `🎓 System uczenia: zapisano poprawki dla przyszłych dokumentów`;
            document.body.appendChild(learningMsg);
            
            setTimeout(() => {
                learningMsg.remove();
            }, 3000);
        }
    } catch (error) {
        console.error('Błąd uczenia:', error);
    }
}

function showLearningStats() {
    fetch('/api/learning_stats')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                console.log('📊 Statystyki uczenia:', data.stats);
            }
        })
        .catch(error => console.error('Błąd pobierania statystyk:', error));
}

// ==================== PREVIEW FUNCTIONS ====================
function togglePreview() {
    const panel = document.getElementById('previewPanel');
    const toggleBtn = document.getElementById('togglePreviewBtn');
    const toggleIcon = document.getElementById('toggleIcon');
    const container = document.querySelector('.container');
    
    console.log('🔍 togglePreview - currentPreviewFile:', currentPreviewFile);
    
    if (panel.classList.contains('hidden')) {
        panel.classList.remove('hidden');
        container.classList.add('preview-active');
        toggleIcon.textContent = '🚫';
        localStorage.setItem('previewPanelVisible', 'true');
        loadPreview();
    } else {
        panel.classList.add('hidden');
        container.classList.remove('preview-active');
        toggleIcon.textContent = '👁️';
        localStorage.setItem('previewPanelVisible', 'false');
    }
}

function closePreview() {
    const panel = document.getElementById('previewPanel');
    const toggleIcon = document.getElementById('toggleIcon');
    const previewContent = document.getElementById('previewContent');
    const container = document.querySelector('.container');
    
    panel.classList.add('hidden');
    container.classList.remove('preview-active');
    toggleIcon.textContent = '👁️';
    
    // Usuń keyboard listener
    if (previewContent._keyHandler) {
        document.removeEventListener('keydown', previewContent._keyHandler);
        previewContent._keyHandler = null;
    }
}

function loadPreview() {
    console.log('📄 loadPreview wywołane - currentPreviewFile:', currentPreviewFile);
    
    if (!currentPreviewFile) {
        console.log('⚠️ Brak pliku do podglądu');
        return;
    }
    
    const previewContent = document.getElementById('previewContent');
    const fileExt = currentPreviewFile.toLowerCase().split('.').pop();
    
    console.log('📄 Rozszerzenie pliku:', fileExt);
    console.log('📄 Pełna ścieżka currentPreviewFile:', currentPreviewFile);
    
    // Wyczyść poprzednią zawartość
    previewContent.innerHTML = '';
    
    // Reset panning setup
    previewContent._panningSetup = false;
    
    // Przygotuj ścieżkę do preview
    let previewPath = currentPreviewFile;
    
    // Obsługa różnych typów ścieżek
    if (previewPath.startsWith('/tmp/')) {
        // Standardowa ścieżka /tmp/ - wyciągnij tylko nazwę pliku
        const parts = previewPath.split('/');
        previewPath = parts[parts.length - 1];
    } else if (previewPath.startsWith('/var/folders/') || previewPath.includes('/TemporaryItems/')) {
        // macOS tymczasowe pliki - wyciągnij tylko nazwę pliku
        const parts = previewPath.split('/');
        previewPath = parts[parts.length - 1];
        // Usuń backslash escapes z nazwy pliku
        previewPath = previewPath.replace(/\\ /g, ' ');
        console.log('📄 macOS temp file detected, using filename:', previewPath);
    } else if (previewPath.startsWith('/')) {
        // Inne pełne ścieżki - wyciągnij tylko nazwę pliku
        const parts = previewPath.split('/');
        previewPath = parts[parts.length - 1];
        // Usuń backslash escapes z nazwy pliku
        previewPath = previewPath.replace(/\\ /g, ' ');
    }
    
    console.log('📄 Ścieżka do preview:', previewPath);
    
    if (fileExt === 'pdf') {
        // PDF - użyj iframe
        console.log('📄 Tworzę iframe dla PDF');
        const iframe = document.createElement('iframe');
        iframe.src = `/preview/${previewPath}`;
        iframe.className = 'preview-pdf';
        previewContent.appendChild(iframe);
        console.log('📄 Iframe utworzony z src:', iframe.src);
    } else if (['jpg', 'jpeg', 'png'].includes(fileExt)) {
        // Obraz
        console.log('📄 Tworzę img dla obrazu');
        const img = document.createElement('img');
        img.src = `/preview/${previewPath}`;
        img.className = 'preview-image';
        img.onload = function() {
            console.log('📄 Obraz załadowany');
            setupMagnifier(img);
        };
        img.onerror = function() {
            console.error('❌ Błąd ładowania obrazu');
        };
        previewContent.appendChild(img);
        console.log('📄 Img utworzony z src:', img.src);
    } else {
        console.log('⚠️ Nieobsługiwane rozszerzenie:', fileExt);
    }
    
    // Reset zoom i pozycji
    previewZoomLevel = 1;
    currentTranslateX = 0;
    currentTranslateY = 0;
    applyZoom();
    
    // Setup panning
    setupPanning();
}

function setupMagnifier(img) {
    const magnifier = document.getElementById('magnifier');
    
    img.addEventListener('mouseenter', () => {
        magnifierActive = true;
        magnifier.classList.add('active');
    });
    
    img.addEventListener('mouseleave', () => {
        magnifierActive = false;
        magnifier.classList.remove('active');
    });
    
    img.addEventListener('mousemove', (e) => {
        if (!magnifierActive || isDragging || previewZoomLevel > 1) return;
        
        const rect = img.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        
        // Pozycja lupki
        magnifier.style.left = (e.clientX - 100) + 'px';
        magnifier.style.top = (e.clientY - 100) + 'px';
        
        // Powiększony obraz w lupce
        const zoom = 2.5;
        magnifier.style.backgroundImage = `url(${img.src})`;
        magnifier.style.backgroundSize = `${img.width * zoom}px ${img.height * zoom}px`;
        magnifier.style.backgroundPosition = `-${x * zoom - 100}px -${y * zoom - 100}px`;
    });
}

function zoomIn() {
    previewZoomLevel = Math.min(previewZoomLevel + 0.25, 3);
    console.log('🔍 Zoom In:', previewZoomLevel.toFixed(1));
    applyZoom();
}

function zoomOut() {
    previewZoomLevel = Math.max(previewZoomLevel - 0.25, 0.5);
    console.log('🔍 Zoom Out:', previewZoomLevel.toFixed(1));
    
    // Reset pozycji gdy zoom <= 1
    if (previewZoomLevel <= 1) {
        currentTranslateX = 0;
        currentTranslateY = 0;
        console.log('🔄 Reset pozycji przy zoom <= 1');
    }
    
    applyZoom();
}

function applyZoom() {
    const previewContent = document.getElementById('previewContent');
    const img = previewContent.querySelector('.preview-image');
    const iframe = previewContent.querySelector('.preview-pdf');
    
    // Ustaw touch-action na podstawie zoom level
    if (previewZoomLevel > 1) {
        previewContent.style.touchAction = 'none';
        previewContent.style.cursor = 'grab';
    } else {
        previewContent.style.touchAction = 'auto';
        previewContent.style.cursor = 'default';
    }
    
    if (img) {
        img.style.transform = `scale(${previewZoomLevel}) translate(${currentTranslateX}px, ${currentTranslateY}px)`;
        img.style.transformOrigin = 'center center';
        
        // Dodaj scrollbary gdy zoom > 1
        if (previewZoomLevel > 1) {
            // Tworzy kontener ze scrollbarami
            if (!img.parentElement.classList.contains('scroll-container')) {
                const scrollContainer = document.createElement('div');
                scrollContainer.className = 'scroll-container';
                scrollContainer.style.cssText = `
                    width: 100%;
                    height: 100%;
                    overflow: auto;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                `;
                img.parentElement.insertBefore(scrollContainer, img);
                scrollContainer.appendChild(img);
            }
        }
    } else if (iframe) {
        iframe.style.transform = `scale(${previewZoomLevel}) translate(${currentTranslateX}px, ${currentTranslateY}px)`;
        iframe.style.transformOrigin = 'center center';
    }
}

function setupPanning() {
    const previewContent = document.getElementById('previewContent');
    if (!previewContent || previewContent._panningSetup) return;
    
    // Wyłącz domyślne gesty przeglądarki
    previewContent.style.touchAction = 'none';
    previewContent.style.userSelect = 'none';
    
    // Mouse events
    previewContent.addEventListener('mousedown', function(e) {
        if (previewZoomLevel <= 1) return;
        isDragging = true;
        dragStartX = e.clientX - currentTranslateX;
        dragStartY = e.clientY - currentTranslateY;
        previewContent.classList.add('dragging');
        e.preventDefault();
    });
    
    previewContent.addEventListener('mousemove', function(e) {
        if (!isDragging) return;
        currentTranslateX = e.clientX - dragStartX;
        currentTranslateY = e.clientY - dragStartY;
        applyZoom();
    });
    
    previewContent.addEventListener('mouseup', function() {
        isDragging = false;
        previewContent.classList.remove('dragging');
    });
    
    previewContent.addEventListener('mouseleave', function() {
        isDragging = false;
        previewContent.classList.remove('dragging');
    });
    
    previewContent.addEventListener('dblclick', function() {
        currentTranslateX = 0;
        currentTranslateY = 0;
        applyZoom();
    });
    
    // Wheel event
    previewContent.addEventListener('wheel', function(e) {
        if (previewZoomLevel > 1) {
            if (e.ctrlKey || e.metaKey) {
                e.preventDefault();
                return;
            }
            e.preventDefault();
            currentTranslateX -= e.deltaX * 0.5;
            currentTranslateY -= e.deltaY * 0.5;
            applyZoom();
        }
    });
    
    // Keyboard navigation
    document.addEventListener('keydown', function(e) {
        if (previewZoomLevel <= 1) return;
        const step = 20;
        let moved = false;
        
        if (e.key === 'ArrowLeft' || e.key === 'a' || e.key === 'A') {
            currentTranslateX += step;
            moved = true;
        } else if (e.key === 'ArrowRight' || e.key === 'd' || e.key === 'D') {
            currentTranslateX -= step;
            moved = true;
        } else if (e.key === 'ArrowUp' || e.key === 'w' || e.key === 'W') {
            currentTranslateY += step;
            moved = true;
        } else if (e.key === 'ArrowDown' || e.key === 's' || e.key === 'S') {
            currentTranslateY -= step;
            moved = true;
        } else if (e.key === 'Home' || e.key === 'r' || e.key === 'R') {
            currentTranslateX = 0;
            currentTranslateY = 0;
            moved = true;
        }
        
        if (moved) {
            e.preventDefault();
            applyZoom();
        }
    });
    
    previewContent._panningSetup = true;
    console.log('📱 setupPanning: Event listenery dodane');
}

// ==================== INICJALIZACJA ====================
window.addEventListener('load', function() {
    console.log('🚀 Window loaded - starting initialization');
    // Inicjalizacja elementów DOM
    uploadArea = document.getElementById('uploadArea');
    console.log('🔍 DOM Initialization - uploadArea:', !!uploadArea);
    singleUploadBtn = document.getElementById('singleUploadBtn');
    multipleUploadBtn = document.getElementById('multipleUploadBtn');
    zipUploadBtn = document.getElementById('zipUploadBtn');
    singleFileInput = document.getElementById('singleFileInput');
    multipleFileInput = document.getElementById('multipleFileInput');
    zipFileInput = document.getElementById('zipFileInput');
    loadingOverlay = document.getElementById('loadingOverlay');
    loadingText = document.getElementById('loadingText');
    uploadSection = document.getElementById('uploadSection');
    formSection = document.getElementById('formSection');
    errorMessage = document.getElementById('errorMessage');
    successMessage = document.getElementById('successMessage');
    lpDisplay = document.getElementById('lpDisplay');
    driveFileName = document.getElementById('driveFileName');
    mainHeader = document.getElementById('mainHeader');
    
    // Elementy DOM payroll
    payrollFormSection = document.getElementById('payrollFormSection');
    payrollLpDisplay = document.getElementById('payrollLpDisplay');
    payrollPersonIndex = document.getElementById('payrollPersonIndex');
    payrollPersonTotal = document.getElementById('payrollPersonTotal');
    payrollSuccessMessage = document.getElementById('payrollSuccessMessage');
    payrollErrorMessage = document.getElementById('payrollErrorMessage');
    payrollNextBtn = document.getElementById('payrollNextBtn');
    payrollSaveBtn = document.getElementById('payrollSaveBtn');
    payrollResetBtn = document.getElementById('payrollResetBtn');
    
    // Dodaj animację CSS dla progress overlay
    const style = document.createElement('style');
    style.textContent = `
        @keyframes fade-out {
            0% { opacity: 1; }
            100% { opacity: 0; }
        }
        .fade-out {
            animation: fade-out 0.5s ease forwards;
        }
    `;
    document.head.appendChild(style);
    
    initializeEventListeners();
    
    // Domyślnie Faktura standardowa - pole konta wymagane
    const numer_konta = document.getElementById('numer_konta');
    if (numer_konta) {
        numer_konta.setAttribute('required', 'required');
    }
    
    // v1.4: Pokaż statystyki uczenia w konsoli
    showLearningStats();
});

function closeProformaSuccessModal() {
    const modal = document.querySelector('.proforma-success-overlay');
    if (modal) {
        modal.remove();
    }
    // Powrót do ekranu uploadu
    resetToUpload();
}

async function saveInvoiceIgnoringDuplicates() {
    // 🔧 FIX: Zapisz fakturę ignorując duplikaty
    const invoiceForm = document.getElementById('invoiceForm');
    if (!invoiceForm) {
        showError('❌ Nie znaleziono formularza');
        return;
    }
    
    const formData = new FormData(invoiceForm);
    const data = Object.fromEntries(formData.entries());
    
    // Dodaj flagę ignorowania duplikatów
    data.ignore_duplicates = true;
    data._request_id = Date.now() + '_ignore_' + Math.random().toString(36).substr(2, 9);
    
    // Skopiuj logikę z handleInvoiceFormSubmit
    ['kwota_netto', 'vat', 'brutto'].forEach(field => {
        if (data[field]) {
            data[field] = parseFloat(data[field]);
        }
    });

    if (currentInvoiceData) {
        data.lp = currentInvoiceData.lp;
        data.data_dodania = currentInvoiceData.data_dodania;
        data.file_path = currentInvoiceData.file_path;
        data.temp_files = currentInvoiceData.temp_files;
    }

    if (!data.exchange_rate) {
        data.exchange_rate = 1.0;
    } else {
        data.exchange_rate = parseFloat(data.exchange_rate);
    }
    
    const sendToSaldeo = document.getElementById('sendToSaldeo').checked;
    data.send_to_saldeo = sendToSaldeo;

    const saveBtn = document.getElementById('saveBtn');
    saveBtn.disabled = true;
    saveBtn.innerHTML = '<span>⏳</span> Zapisywanie (ignoruję duplikaty)...';

    try {
        const response = await fetch('/save_v105', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showSuccess(`✅ Zapisano pomyślnie! LP: ${result.lp || 'brak'}`);
            
            // Dodaj informacje o statusach
            let statusMessage = '';
            if (result.drive_uploaded) {
                statusMessage += `📁 ${result.drive_message}`;
            }
            if (result.saldeo_sent) {
                statusMessage += ` | 📧 ${result.saldeo_message}`;
            }
            if (statusMessage) {
                showSuccess(statusMessage);
            }
            
            // ✅ NAPRAWKA: Sprawdź czy jesteśmy w batch workflow
            setTimeout(() => {
                console.log('🔍 DEBUG after save - batch state:', {
                    batchResultsLength: batchResults.length,
                    currentBatchIndex: currentBatchIndex,
                    maxIndex: batchResults.length - 1,
                    condition1: batchResults.length > 0,
                    condition2: currentBatchIndex < batchResults.length - 1,
                    shouldContinue: batchResults.length > 0 && currentBatchIndex < batchResults.length - 1
                });
                
                if (batchResults.length > 0 && currentBatchIndex < batchResults.length - 1) {
                    console.log('📄 Sukces zapisu - przechodzimy do następnej faktury w batch');
                    nextBatchInvoice();
                } else {
                    console.log('📄 Sukces zapisu - resetowanie (koniec batch lub pojedyncza faktura)');
                    resetToUpload();
                }
            }, 1500);
        } else {
            showError(`❌ ${result.error || 'Błąd zapisu'}`);
        }
    } catch (error) {
        console.error('❌ Błąd zapisu:', error);
        showError('❌ Błąd połączenia z serwerem');
    } finally {
        saveBtn.disabled = false;
        saveBtn.innerHTML = '<span>💾</span> Zapisz do Google Sheets + Drive';
    }
}