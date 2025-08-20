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

// ==================== MULTIPAGE SUPPORT GLOBALS ====================
// Global function for multipage manager to continue upload
window.continueNormalUpload = function(file) {
    console.log('🔄 Continuing normal upload after multipage decision:', file.name);
    processFileWithProgress(file);
};

// Store current file for multipage manager
window.currentUploadFile = null;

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

// FUNKCJA AKTUALIZACJI ZOOM
function updatePreviewZoom() {
    const zoomLevelDisplay = document.getElementById('zoomLevel');
    const previewContent = document.getElementById('previewContent');
    const element = previewContent ? previewContent.querySelector('iframe, img') : null;
    
    if (zoomLevelDisplay) {
        zoomLevelDisplay.textContent = Math.round(previewZoomLevel * 100) + '%';
    }
    
    if (element) {
        element.style.transform = `scale(${previewZoomLevel})`;
        element.style.width = (100 * previewZoomLevel) + '%';
    }
}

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
    // Check if we're on an upload page (has upload elements)
    const isUploadPage = !!(uploadArea || singleUploadBtn);
    console.log('🔍 Page type detected:', isUploadPage ? 'Upload page' : 'Editor page');
    
    // Upload area events - tylko jeśli nie kliknięto przycisku
    if (uploadArea) {
        console.log('✅ Adding event listeners to uploadArea');
        uploadArea.addEventListener('click', handleUploadAreaClick);
        uploadArea.addEventListener('dragover', handleDragOver);
        uploadArea.addEventListener('dragleave', handleDragLeave);
        uploadArea.addEventListener('drop', handleDrop);
        console.log('✅ Drag&drop event listeners added successfully');
    } else if (isUploadPage) {
        console.warn('⚠️ uploadArea element not found on upload page!');
    }
    
    // Upload button events - z zatrzymaniem propagacji
    if (singleUploadBtn && singleFileInput) {
        console.log('✅ Adding click to singleUploadBtn');
        singleUploadBtn.addEventListener('click', (e) => {
            console.log('🔘 Single upload button clicked');
            e.stopPropagation(); // ✅ NAPRAWKA: Zatrzymaj propagację
            singleFileInput.click();
        });
    } else if (isUploadPage) {
        console.warn('⚠️ singleUploadBtn or singleFileInput is null on upload page!', !!singleUploadBtn, !!singleFileInput);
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
    
    if (invoiceForm) {
        invoiceForm.addEventListener('submit', handleInvoiceFormSubmit);
        
        // 🔧 OSTATECZNA OCHRONA: Przechwyt walidacji HTML5 dla ukrytych pól
        invoiceForm.addEventListener('invalid', function(e) {
            const target = e.target;
            if (target && target.name === 'numer_konta') {
                console.log('🔧 INVALID EVENT: numer_konta validation failed, checking if hidden...');
                
                const fieldGroup = target.closest('.form-group');
                if (fieldGroup) {
                    const style = fieldGroup.style;
                    const computedStyle = window.getComputedStyle(fieldGroup);
                    
                    const isHidden = (
                        style.display === 'none' ||
                        style.visibility === 'hidden' ||
                        style.opacity === '0' ||
                        computedStyle.display === 'none' ||
                        computedStyle.visibility === 'hidden' ||
                        computedStyle.opacity === '0'
                    );
                    
                    if (isHidden) {
                        console.log('🔧 EMERGENCY FIX: Removing required from hidden numer_konta during validation!');
                        target.removeAttribute('required');
                        target.setAttribute('data-was-hidden', 'true');
                        e.preventDefault();
                        
                        // Retry form submission
                        setTimeout(() => {
                            console.log('🔧 Retrying form submission after emergency fix...');
                            invoiceForm.dispatchEvent(new Event('submit', { cancelable: true }));
                        }, 10);
                    }
                }
            }
        }, true);
    }
    if (payrollForm) payrollForm.addEventListener('submit', handlePayrollFormSubmit);
    if (resetBtn) resetBtn.addEventListener('click', resetToUpload);
    
    // Payroll events
    if (payrollResetBtn) payrollResetBtn.addEventListener('click', resetToUploadFromPayroll);
    if (payrollNextBtn) payrollNextBtn.addEventListener('click', nextPayrollPerson);
    
    // Modal events
    const ignoreDuplicateBtn = document.getElementById('ignoreDuplicate');
    const cancelDuplicateBtn = document.getElementById('cancelDuplicate');
    const replaceProformaBtn = document.getElementById('replaceProformaBtn');
    const confirmPayrollBtn = document.getElementById('confirmPayrollBtn');
    
    if (ignoreDuplicateBtn) ignoreDuplicateBtn.addEventListener('click', () => closeDuplicatesModal(true));
    if (cancelDuplicateBtn) cancelDuplicateBtn.addEventListener('click', () => closeDuplicatesModal(false));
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
    
    // Preview panel is disabled by default
    const previewPanel = document.getElementById('previewPanel');
    const container = document.querySelector('.container');
    if (previewPanel && container) {
        previewPanel.classList.add('hidden');
        container.classList.remove('preview-active');
        localStorage.setItem('previewPanelVisible', 'false');
        const toggleIcon = document.getElementById('toggleIcon');
        if (toggleIcon) toggleIcon.textContent = '👁️';
        console.log('🔍 Preview panel disabled by default');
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


// ==================== MULTIPAGE CHECK FUNCTION ====================
async function checkMultipageBeforeUpload(file) {
    // Check if multipage manager is available and this is a PDF
    if (window.multipageManager && file.type === 'application/pdf' && file.size > 1000) {
        try {
            console.log('🔍 Checking multipage for:', file.name);
            const needsMultipageUI = await window.multipageManager.checkMultipage(file);
            if (needsMultipageUI) {
                console.log('🔍 Multipage interface shown, waiting for user decision');
                return true; // Stop processing, let user decide
            }
        } catch (error) {
            console.warn('⚠️ Multipage check failed, continuing with normal upload:', error);
        }
    }
    return false; // Continue with normal processing
}

async function checkAndProcessSingleFile(file) {
    console.log('📄 Processing single file with multipage check:', file.name);
    
    // Store file for multipage manager
    window.currentUploadFile = file;
    
    // First check if this needs multipage handling
    const needsMultipageUI = await checkMultipageBeforeUpload(file);
    
    if (needsMultipageUI) {
        // Multipage interface is shown, don't continue with upload
        // The multipage manager will handle the rest
        return;
    }
    
    // Continue with normal single file processing
    processFileWithProgress(file);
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
        checkAndProcessSingleFile(files[0]);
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
    console.log('📊 Using progress bar upload', file.name, file.size);
    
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
                        console.log('📊 Progress value:', data.progress, 'Stage:', data.stage);
                        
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
        console.log('📦 DEBUG - result FULL:', result);
        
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
            console.log('🔴 result.duplicates:', result.duplicates);
            console.log('🔴 result.has_duplicates:', result.has_duplicates);
            
            currentInvoiceData = result.data || {};
            currentInvoiceData.file_path = result.file_path;
            currentInvoiceData.temp_files = result.temp_files;
            currentDuplicates = result.duplicates || [];
            currentProformaMatch = result.proforma_match;
            
            // Ustaw plik do podglądu - priorytet: preview_file, potem temp_files
            if (result.preview_file) {
                currentPreviewFile = result.preview_file;
                console.log('📄 Ustawiono currentPreviewFile z preview_file:', currentPreviewFile);
                console.log("FULL RESULT:", result);
            } else if (result.temp_files && result.temp_files.length > 0) {
                // Użyj tylko nazwy pliku, nie pełnej ścieżki
                let tempFile = result.temp_files[0];
                currentPreviewFile = tempFile.split('/').pop();
                console.log('📄 Ustawiono currentPreviewFile z temp_files (nazwa):', currentPreviewFile);
                console.log("FULL RESULT:", result);
            } else {
                currentPreviewFile = null;
            }
            
            // 🆕 SERENA SMART DUPLICATE HANDLING - Show form first, then smart bar
            populateForm(currentInvoiceData);
            showForm();
            
            // Show success message
            if (result.is_paragon) {
                showSuccess('🆕 Rozpoznano paragon (fakturę uproszczoną)');
            } else {
                showSuccess('Faktura przeanalizowana pomyślnie!');
            }
            
            // 🎯 SMART DUPLICATE BAR instead of blocking modal
            if (result.has_duplicates) {
                console.log('🎯 SERENA: Showing smart duplicate bar - result:', result);
                console.log('🎯 SERENA: Smart duplicates available:', result.smart_duplicates);
                
                // Use new smart_duplicates system if available, fallback to legacy
                if (result.smart_duplicates && result.duplicate_type) {
                    showSmartDuplicateBar(result, currentDuplicates);
                } else if (currentDuplicates.length > 0) {
                    console.log('🎯 SERENA: Using fallback to traditional modal');
                    showDuplicatesModal(currentDuplicates);
                }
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
                
                // Ustaw plik do podglądu - priorytet: preview_file, potem temp_files
            if (result.preview_file) {
                currentPreviewFile = result.preview_file;
                console.log('📄 Ustawiono currentPreviewFile z preview_file:', currentPreviewFile);
                console.log("FULL RESULT:", result);
            } else if (result.temp_files && result.temp_files.length > 0) {
                // Użyj tylko nazwy pliku, nie pełnej ścieżki
                let tempFile = result.temp_files[0];
                currentPreviewFile = tempFile.split('/').pop();
                console.log('📄 Ustawiono currentPreviewFile z temp_files (nazwa):', currentPreviewFile);
                console.log("FULL RESULT:", result);
            } else {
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
    
    const proformaAlert = document.getElementById('proformaAlert');
    if (proformaAlert) proformaAlert.innerHTML = alertHtml;
}

function showDuplicatesModal(duplicates, currentInvoiceData = null) {
    console.log('🚨 showDuplicatesModal wywołana z', duplicates.length, 'duplikatów');
    
    // 🔧 SERENA FIX: Try both possible modal body IDs
    let modalBody = document.getElementById('duplicatesModalBody');
    if (!modalBody) {
        modalBody = document.getElementById('duplicatesContent');
    }
    
    console.log('🚨 modalBody znaleziony:', !!modalBody);
    console.log('🔍 Używam ID:', modalBody ? modalBody.id : 'NONE');
    
    if (!modalBody) {
        console.error('❌ Element duplicatesModalBody ani duplicatesContent nie znaleziony!');
        console.error('🔍 Dostępne elementy:', Array.from(document.querySelectorAll('[id*="duplicate"]')).map(el => el.id));
        return;
    }
    
    // 🎨 REF PATTERN: Get current invoice data from form for comparison
    if (!currentInvoiceData) {
        currentInvoiceData = {
            kontrahent: document.getElementById('kontrahent')?.value || 'Nieznany',
            numer_faktury: document.getElementById('numer_faktury')?.value || 'Brak',
            kwota_brutto: parseFloat(document.getElementById('brutto')?.value || '0'),
            kwota_netto: parseFloat(document.getElementById('kwota_netto')?.value || '0'),
            nip: document.getElementById('nip')?.value || 'Brak'
        };
    }
    
    // Sprawdź czy jesteśmy w batch workflow
    const batchProgress = (batchResults.length > 0) ? 
        `<div class="batch-progress-info" style="background: #e3f2fd; padding: 10px; margin-bottom: 15px; border-radius: 5px; text-align: center;">
            <strong>📄 Faktura ${currentBatchIndex + 1} z ${batchResults.length}</strong>
        </div>` : '';
    
    // 🎨 REF PATTERN: Enhanced duplicate modal with side-by-side comparison
    modalBody.innerHTML = `
        ${batchProgress}
        <div class="alert alert-warning mb-4">
            <strong>⚠️ Znaleziono ${duplicates.length} podobnych faktur:</strong>
            <p>Ta faktura może już istnieć w systemie. Porównaj szczegóły poniżej.</p>
        </div>
        
        <!-- 🎨 REF: Current invoice display -->
        <div class="card border-primary mb-4">
            <div class="card-header bg-primary text-white">
                <h6 class="mb-0">📝 Aktualnie dodawana faktura</h6>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <strong>Kontrahent:</strong><br>
                        <span class="text-primary">${currentInvoiceData.kontrahent}</span>
                    </div>
                    <div class="col-md-6">
                        <strong>Numer faktury:</strong><br>
                        <span class="text-primary">${currentInvoiceData.numer_faktury}</span>
                    </div>
                </div>
                <div class="row mt-2">
                    <div class="col-md-4">
                        <strong>Kwota brutto:</strong><br>
                        <span class="text-success font-weight-bold">${currentInvoiceData.kwota_brutto.toFixed(2)} PLN</span>
                    </div>
                    <div class="col-md-4">
                        <strong>Kwota netto:</strong><br>
                        <span class="text-info">${currentInvoiceData.kwota_netto.toFixed(2)} PLN</span>
                    </div>
                    <div class="col-md-4">
                        <strong>NIP:</strong><br>
                        <span class="text-muted">${currentInvoiceData.nip}</span>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- 🎨 REF: Existing duplicates comparison -->
        <div class="duplicate-comparison">
            ${duplicates.map(dup => `
                <div class="card border-warning mb-3">
                    <div class="card-header bg-warning text-dark">
                        <h6 class="mb-0">⚠️ Istniejąca faktura: LP ${dup.lp}</h6>
                        <small>Typ dopasowania: ${dup.match_type || 'podobieństwo'} | Pewność: ${((dup.confidence || 0) * 100).toFixed(0)}%</small>
                    </div>
                    <div class="card-body">
                        <div class="row">
                            <div class="col-md-6">
                                <strong>Kontrahent:</strong><br>
                                <span class="${currentInvoiceData.kontrahent === dup.kontrahent ? 'text-danger font-weight-bold' : 'text-dark'}">${dup.kontrahent}</span>
                                ${currentInvoiceData.kontrahent === dup.kontrahent ? '<span class="badge badge-danger ml-1">IDENTYCZNY</span>' : ''}
                            </div>
                            <div class="col-md-6">
                                <strong>Numer faktury:</strong><br>
                                <span class="${currentInvoiceData.numer_faktury === dup.numer_faktury ? 'text-danger font-weight-bold' : 'text-dark'}">${dup.numer_faktury || 'Brak'}</span>
                                ${currentInvoiceData.numer_faktury === dup.numer_faktury ? '<span class="badge badge-danger ml-1">IDENTYCZNY</span>' : ''}
                            </div>
                        </div>
                        <div class="row mt-2">
                            <div class="col-md-4">
                                <strong>Kwota brutto:</strong><br>
                                <span class="${Math.abs(currentInvoiceData.kwota_brutto - (dup.kwota_brutto || 0)) < 0.01 ? 'text-danger font-weight-bold' : 'text-success'}">${(dup.kwota_brutto || 0).toFixed(2)} PLN</span>
                                ${Math.abs(currentInvoiceData.kwota_brutto - (dup.kwota_brutto || 0)) < 0.01 ? '<span class="badge badge-danger ml-1">IDENTYCZNA</span>' : ''}
                            </div>
                            <div class="col-md-4">
                                <strong>Kwota netto:</strong><br>
                                <span class="${Math.abs(currentInvoiceData.kwota_netto - (dup.kwota_netto || 0)) < 0.01 ? 'text-danger font-weight-bold' : 'text-info'}">${(dup.kwota_netto || 0).toFixed(2)} PLN</span>
                                ${Math.abs(currentInvoiceData.kwota_netto - (dup.kwota_netto || 0)) < 0.01 ? '<span class="badge badge-danger ml-1">IDENTYCZNA</span>' : ''}
                            </div>
                            <div class="col-md-4">
                                <strong>Data wystawienia:</strong><br>
                                <span class="text-muted">${dup.data_wystawienia || 'Brak'}</span>
                            </div>
                        </div>
                        ${dup.matched_fields && dup.matched_fields.length > 0 ? `
                        <div class="mt-2">
                            <small class="text-muted">
                                <strong>Dopasowane pola:</strong> ${dup.matched_fields.join(', ')}
                            </small>
                        </div>
                        ` : ''}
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
    const headerElement = document.querySelector('#duplicatesModal h3');
    if (headerElement) {
        headerElement.textContent = headerText;
    }
    
    // 🔧 SERENA FIX: Better modal display with debugging
    const modal = document.getElementById('duplicatesModal');
    if (modal) {
        console.log('🔍 SERENA: Modal found, attempting to show...');
        console.log('🔍 SERENA: Current display:', modal.style.display);
        console.log('🔍 SERENA: Current visibility:', window.getComputedStyle(modal).visibility);
        console.log('🔍 SERENA: Current z-index:', window.getComputedStyle(modal).zIndex);
        
        // Force show modal with multiple methods
        modal.style.display = 'flex';
        modal.style.visibility = 'visible';
        modal.style.opacity = '1';
        modal.style.zIndex = '99999';  // Very high z-index
        
        // Also ensure the modal content is visible
        const modalInner = modal.querySelector('.modal');
        if (modalInner) {
            modalInner.style.display = 'block';
            modalInner.style.visibility = 'visible';
            modalInner.style.opacity = '1';
            modalInner.style.zIndex = '100000';
            console.log('✅ SERENA: Inner modal styled');
        } else {
            console.error('❌ SERENA: Inner .modal element not found!');
        }
        
        console.log('✅ SERENA: Modal display set to flex');
        console.log('🔍 SERENA: New display:', modal.style.display);
        console.log('🔍 SERENA: Modal offsetHeight:', modal.offsetHeight);
        console.log('🔍 SERENA: Modal offsetWidth:', modal.offsetWidth);
        
        // Check if modal is actually visible
        setTimeout(() => {
            const rect = modal.getBoundingClientRect();
            console.log('🔍 SERENA: Modal position after 100ms:', {
                top: rect.top,
                left: rect.left,
                width: rect.width,
                height: rect.height,
                visible: rect.width > 0 && rect.height > 0
            });
            
            if (rect.width === 0 || rect.height === 0) {
                console.error('❌ SERENA: Modal has zero dimensions!');
                // Try alternative method - add active class
                modal.classList.add('active');
                modal.classList.add('show');
                console.log('🔧 SERENA: Added active and show classes');
            }
        }, 100);
    } else {
        console.error('❌ SERENA: Modal element #duplicatesModal not found in DOM!');
        console.log('🔍 SERENA: Available elements with "modal":', 
            Array.from(document.querySelectorAll('[id*="modal"]')).map(el => el.id)
        );
        
        // Try to create modal if it doesn't exist
        createDuplicatesModalFallback(duplicates);
    }
}

function createDuplicatesModalFallback(duplicates) {
    console.log('🔧 SERENA: Creating fallback modal...');
    
    // Create modal HTML dynamically
    const modalHtml = `
        <div id="duplicatesModalFallback" style="
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.7);
            display: flex;
            justify-content: center;
            align-items: center;
            z-index: 99999;
        ">
            <div style="
                background: white;
                border-radius: 15px;
                max-width: 800px;
                width: 90%;
                max-height: 80vh;
                overflow-y: auto;
                padding: 30px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            ">
                <h2 style="color: #dc3545; margin-bottom: 20px;">⚠️ Wykryto duplikaty!</h2>
                <div style="margin-bottom: 20px;">
                    <p>Znaleziono ${duplicates.length} podobnych faktur. Ta faktura może już istnieć w systemie.</p>
                </div>
                <div style="margin: 20px 0;">
                    ${duplicates.map(dup => `
                        <div style="
                            border: 1px solid #dee2e6;
                            border-radius: 8px;
                            padding: 15px;
                            margin-bottom: 10px;
                            background: #f8f9fa;
                        ">
                            <strong>${dup.lp}</strong> - ${dup.kontrahent || 'Nieznany'}<br>
                            <small>Numer: ${dup.numer_faktury || 'Brak'} | Kwota: ${dup.kwota_brutto || 0} PLN</small>
                        </div>
                    `).join('')}
                </div>
                <div style="
                    display: flex;
                    gap: 10px;
                    justify-content: flex-end;
                    margin-top: 20px;
                ">
                    <button onclick="closeFallbackModal()" style="
                        padding: 10px 20px;
                        background: #6c757d;
                        color: white;
                        border: none;
                        border-radius: 5px;
                        cursor: pointer;
                        font-size: 14px;
                    ">❌ Anuluj</button>
                    <button onclick="closeFallbackModal(true)" style="
                        padding: 10px 20px;
                        background: #28a745;
                        color: white;
                        border: none;
                        border-radius: 5px;
                        cursor: pointer;
                        font-size: 14px;
                    ">✓ Dodaj mimo to</button>
                </div>
            </div>
        </div>
    `;
    
    // Add to body
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    console.log('✅ SERENA: Fallback modal created and displayed');
}

function closeFallbackModal(forceSave = false) {
    const fallbackModal = document.getElementById('duplicatesModalFallback');
    if (fallbackModal) {
        fallbackModal.remove();
    }
    
    if (forceSave) {
        saveInvoiceIgnoringDuplicates();
    } else {
        // Reset form or handle cancel
        if (batchResults.length > 0 && currentBatchIndex < batchResults.length) {
            showSuccess(`⏭️ Duplikat pominięty - przechodzimy do faktury ${currentBatchIndex + 2} z ${batchResults.length}`);
            setTimeout(() => {
                nextBatchInvoice();
            }, 1500);
        } else {
            resetToUpload();
        }
    }
}

function closeDuplicatesModal(forceSave = false) {
    // 🔧 CONTEXT7: Enhanced modal closing - fix dimmed screen issue
    const modal = document.getElementById('duplicatesModal');
    if (modal) {
        // Remove all possible display and visibility styles
        modal.style.display = 'none';
        modal.style.visibility = 'hidden';
        modal.style.opacity = '0';
        modal.style.zIndex = '-1';
        
        // Remove Bootstrap classes and any remaining overlay classes
        modal.classList.remove('show', 'fade', 'modal-overlay', 'active');
        
        // Force complete cleanup of modal backdrop
        const backdrops = document.querySelectorAll('.modal-backdrop, .modal-overlay');
        backdrops.forEach(backdrop => {
            if (backdrop && backdrop.parentNode) {
                backdrop.parentNode.removeChild(backdrop);
            }
        });
        
        // Reset body scroll if it was disabled
        document.body.style.overflow = '';
        document.body.classList.remove('modal-open');
        
        console.log('✅ CONTEXT7: Modal completely closed and screen restored');
    }
    
    // Also check for fallback modal
    const fallbackModal = document.getElementById('duplicatesModalFallback');
    if (fallbackModal) {
        fallbackModal.remove();
    }
    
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
    document.getElementById('ignoreDuplicate').textContent = 'Ignoruj i zapisz';
    // 🔧 SERENA FIX: NIE kasuj event listenera - pozwól działać addEventListener z linii 137
    // document.getElementById('ignoreDuplicate').onclick = null; // USUNIĘTE - powodowało zablokowanie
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
    document.getElementById('ignoreDuplicate').textContent = 'Kontynuuj mimo duplikatów';
    
    // 🔧 SERENA FIX: Użyj addEventListener zamiast onclick żeby nie nadpisywać innych handlerów
    const ignoreBtn = document.getElementById('ignoreDuplicate');
    
    // Usuń poprzednie event listenery payroll (jeśli istnieją)
    const newIgnoreBtn = ignoreBtn.cloneNode(true);
    ignoreBtn.parentNode.replaceChild(newIgnoreBtn, ignoreBtn);
    
    // Dodaj nowy event listener
    newIgnoreBtn.addEventListener('click', function() {
        closeDuplicatesModal();
        if (onContinueCallback) {
            onContinueCallback();
        }
    });
    
    document.getElementById('duplicatesModal').style.display = 'flex';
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
    
    if (uploadSection) uploadSection.style.display = 'none';
    if (payrollFormSection) payrollFormSection.classList.remove('active');
    
    // Show both splitContainer and formSection
    const splitContainer = document.getElementById('splitContainer');
    if (splitContainer) splitContainer.classList.add('active');
    if (formSection) formSection.classList.add('active');
    
    // Show header status for batch workflow
    const headerStatus = document.getElementById('headerStatus');
    const headerPreviewBtn = document.getElementById('headerPreviewBtn');
    if (headerStatus) headerStatus.style.display = 'block';
    if (headerPreviewBtn) headerPreviewBtn.classList.remove('hidden');
    console.log('🔍 showBatchForm - header elements setup');
    
    loadCurrentBatchInvoice();
    console.log(`📊 Batch form: ${currentBatchIndex + 1}/${batchResults.length}`);
}

function loadCurrentBatchInvoice() {
    console.log('🚀 loadCurrentBatchInvoice STARTED - currentBatchIndex:', currentBatchIndex, 'batchResults.length:', batchResults.length);
    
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
    
    // Ustaw plik do podglądu - priorytet: preview_file, potem temp_files
            if (result.preview_file) {
                currentPreviewFile = result.preview_file;
                console.log('📄 Ustawiono currentPreviewFile z preview_file:', currentPreviewFile);
                console.log("FULL RESULT:", result);
            } else if (result.temp_files && result.temp_files.length > 0) {
                // Użyj tylko nazwy pliku, nie pełnej ścieżki
                let tempFile = result.temp_files[0];
                currentPreviewFile = tempFile.split('/').pop();
                console.log('📄 Ustawiono currentPreviewFile z temp_files (nazwa):', currentPreviewFile);
                console.log("FULL RESULT:", result);
            } else {
                currentPreviewFile = null;
    }
    
    // Wypełnij formularz
    populateForm(currentBatchEntry.data);
    
    
    // Show header preview button and batch status
    console.log('🔍 loadCurrentBatchInvoice - updating header info');
    const headerPreviewBtn = document.getElementById('headerPreviewBtn');
    const headerStatus = document.getElementById('headerStatus');
    const headerLpInfo = document.getElementById('headerLpInfo');
    const headerBatchInfo = document.getElementById('headerBatchInfo');
    
    console.log('🔍 Elements found:', {
        headerPreviewBtn: !!headerPreviewBtn,
        headerStatus: !!headerStatus,
        headerLpInfo: !!headerLpInfo,
        headerBatchInfo: !!headerBatchInfo
    });
    
    if (headerPreviewBtn) {
        headerPreviewBtn.classList.remove('hidden');
        console.log('✅ Preview button shown in loadCurrentBatchInvoice');
    } else {
        console.log('❌ headerPreviewBtn element not found in loadCurrentBatchInvoice!');
    }
    if (headerStatus) {
        headerStatus.style.display = 'block';
        console.log('✅ Header status shown for batch');
    } else {
        console.log('❌ headerStatus element not found!');
    }
    
    // Skip headerBatchInfo - using headerLpInfo for batch progress
    
    // Update LP info in header - show batch progress instead
    if (headerLpInfo) {
        headerLpInfo.textContent = `Faktura ${currentBatchIndex + 1} z ${batchResults.length}`;
        console.log('✅ Batch progress updated:', headerLpInfo.textContent);
    } else {
        console.log('❌ headerLpInfo element not found!');
    }
    
    // Zmodyfikuj przycisk zapisz
    const saveBtn = document.getElementById('saveBtn');
    if (saveBtn) {
        if (currentBatchIndex < batchResults.length - 1) {
            saveBtn.innerHTML = '<span>💾</span> Zapisz i przejdź do następnej';
        } else {
            saveBtn.innerHTML = '<span>💾</span> Zapisz ostatnią fakturę';
        }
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
    
    // Hide batch info from header
    const headerBatchInfo = document.getElementById('headerBatchInfo');
    if (headerBatchInfo) {
        headerBatchInfo.style.display = 'none';
    }
    
    // Przywróć oryginalny przycisk
    const saveBtn = document.getElementById('saveBtn');
    saveBtn.innerHTML = '<span>💾</span> Zapisz do Google Sheets + Drive';
}

// ==================== FORM FUNCTIONS ====================
function populateForm(data) {
    // v1.4: Zapisz oryginalne wartości do uczenia
    originalFormData = {};
    confidenceLevels = (data && data.confidence) || {};
    
    // SERENA SAFETY CHECK
    if (!data || typeof data !== 'object') {
        console.error('🚨 populateForm called with invalid data:', data);
        return;
    }
    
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
            const exchangeRateInfo = document.getElementById('exchange_rate_info');
            const exchangeRateField = document.getElementById('exchange_rate');
            const exchangeRateText = document.getElementById('exchange_rate_text');
            
            if (exchangeRateInfo) exchangeRateInfo.style.display = 'block';
            if (exchangeRateField) exchangeRateField.value = data.exchange_rate;
            
            if (exchangeRateText) {
                const flagEmoji = data.currency === 'USD' ? '🇺🇸' : '🇪🇺';
                exchangeRateText.innerHTML = 
                    `${flagEmoji} 1 ${data.currency} = ${data.exchange_rate} PLN<br><small>Wykryto automatycznie</small>`;
            }
        } else {
            const exchangeRateInfo = document.getElementById('exchange_rate_info');
            const exchangeRateField = document.getElementById('exchange_rate');
            
            if (exchangeRateInfo) exchangeRateInfo.style.display = 'none';
            if (exchangeRateField) exchangeRateField.value = '1.0';
        }
    } else {
        const walutaField = document.getElementById('waluta');
        const currencyField = document.getElementById('currency');
        const exchangeRateInfo = document.getElementById('exchange_rate_info');
        const exchangeRateField = document.getElementById('exchange_rate');
        
        if (walutaField) walutaField.value = 'PLN';
        if (currencyField) currencyField.value = 'PLN';
        if (exchangeRateInfo) exchangeRateInfo.style.display = 'none';
        if (exchangeRateField) exchangeRateField.value = '1.0';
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
    
    // Obsługa paragonów - check both type field and explicit is_paragon flag
    const isParagon = (data.typ === 'Faktura uproszczona') || window.currentInvoiceData?.is_paragon || false;
    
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
    
    // Update LP display (only for single invoices, not batch)
    if (data.lp && !batchResults.length) {
        const headerLpInfo = document.getElementById('headerLpInfo');
        if (headerLpInfo) {
            headerLpInfo.textContent = `LP: ${data.lp}`;
        }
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
        
        if (numer_konta && !numer_konta.getAttribute('data-was-hidden')) {
            numer_konta.setAttribute('required', 'required');
            console.log('🔧 Dodano required do numer_konta (nie był wcześniej ukryty)');
        } else if (numer_konta && numer_konta.getAttribute('data-was-hidden')) {
            console.log('🔧 OCHRONA: Nie dodaję required do numer_konta - był ukryty wcześniej');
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
    
    // Update bottom info (status bar removed)
    const driveFileNameBottom = document.getElementById('driveFileNameBottom');
    if (driveFileNameBottom) driveFileNameBottom.textContent = filename;
}

function showForm() {
    console.log('🎯 showForm STARTED - currentPreviewFile:', currentPreviewFile);
    console.log('🎯 showForm - currentInvoiceData:', currentInvoiceData);
    
    if (uploadSection) uploadSection.style.display = 'none';
    
    // Show both splitContainer and formSection
    const splitContainer = document.getElementById('splitContainer');
    if (splitContainer) splitContainer.classList.add('active');
    if (formSection) formSection.classList.add('active');
    
    // Show header preview button and status
    const headerPreviewBtn = document.getElementById('headerPreviewBtn');
    const headerStatus = document.getElementById('headerStatus');
    const headerLpInfo = document.getElementById('headerLpInfo');
    const headerBatchInfo = document.getElementById('headerBatchInfo');
    
    if (headerPreviewBtn) headerPreviewBtn.classList.remove('hidden');
    if (headerStatus) headerStatus.style.display = 'block';
    
    // Update LP info in header (single invoice)
    if (headerLpInfo && currentInvoiceData && currentInvoiceData.lp) {
        headerLpInfo.textContent = `LP: ${currentInvoiceData.lp}`;
    }
    
    // Hide batch info for single invoices
    if (headerBatchInfo) {
        headerBatchInfo.style.display = 'none';
    }
    
    // Domyślnie podgląd wyłączony dla batch workflow (zawsze zaczynamy od nowa)
    const previewVisible = false; // Wyłączony podgląd domyślnie
    console.log('🎯 Preview disabled by default for consistent behavior');
    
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
    
    // Hide both splitContainer and formSection
    const splitContainer = document.getElementById('splitContainer');
    if (splitContainer) splitContainer.classList.remove('active');
    formSection.classList.remove('active');
    
    // Hide header preview button and status
    const headerPreviewBtn = document.getElementById('headerPreviewBtn');
    const headerStatus = document.getElementById('headerStatus');
    if (headerPreviewBtn) headerPreviewBtn.classList.add('hidden');
    if (headerStatus) headerStatus.style.display = 'none';
    
    // Reset preview state
    localStorage.setItem('previewPanelVisible', 'false');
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
    
    // Reset drive filename display
    const driveFileNameBottom = document.getElementById('driveFileNameBottom');
    if (driveFileNameBottom) driveFileNameBottom.textContent = 'NOWY_KONTRAHENT_KWOTAzl.pdf';
    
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
    if (errorMessage) {
        errorMessage.innerHTML = `<div class="error-message">${message}</div>`;
    }
}

function showSuccess(message) {
    if (successMessage) {
        successMessage.innerHTML = `<div class="success-message">${message}</div>`;
        setTimeout(() => {
            if (successMessage) successMessage.innerHTML = '';
        }, 5000);
    }
}

function showOperationSummary(result) {
    console.log('🔍 showOperationSummary called with result:', result);
    // Utwórz modal z podsumowaniem operacji
    const modal = document.createElement('div');
    modal.className = 'operation-summary-modal';
    modal.innerHTML = `
        <div class="operation-summary-content">
            <h3>✅ Operacja zakończona pomyślnie</h3>
            <div class="operation-status-list">
                <div class="status-item ${result.success ? 'success' : 'error'}">
                    <span class="status-icon">${result.success ? '✅' : '❌'}</span>
                    <span class="status-text">Google Sheets: ${result.success ? 'Zapisano' : 'Błąd zapisu'}</span>
                </div>
                
                <div class="status-item ${result.drive_uploaded ? 'success' : 'error'}">
                    <span class="status-icon">${result.drive_uploaded ? '✅' : '❌'}</span>
                    <span class="status-text">Google Drive: ${result.drive_uploaded ? 'Przesłano' : (result.drive_message || 'Nie przesłano')}</span>
                </div>
                
                <div class="status-item ${result.saldeo_sent ? 'success' : (result.saldeo_message === 'Nie wysyłano' ? 'neutral' : 'error')}">
                    <span class="status-icon">${result.saldeo_sent ? '✅' : (result.saldeo_message === 'Nie wysyłano' ? '⏭️' : '❌')}</span>
                    <span class="status-text">Saldeo: ${result.saldeo_sent ? 'Wysłano' : result.saldeo_message}</span>
                </div>
            </div>
            ${result.lp ? `<div class="lp-info">LP: <strong>${result.lp}</strong></div>` : ''}
            <div class="modal-actions">
                <button class="upload-next-btn" id="uploadNextBtn">📄 Upload kolejnej faktury</button>
                <div class="auto-close-info">Zamknięcie za <span id="countdown">4</span>s</div>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
    
    // Funkcja zamykania modala
    const closeModal = () => {
        modal.classList.remove('show');
        setTimeout(() => {
            if (modal.parentNode) {
                document.body.removeChild(modal);
            }
        }, 300);
    };
    
    // Obsługa przycisku "Upload kolejnej faktury"
    const uploadNextBtn = modal.querySelector('#uploadNextBtn');
    uploadNextBtn.addEventListener('click', () => {
        closeModal();
        resetToUpload(); // Przejdź do ekranu uploadu
    });
    
    // Countdown timer
    let timeLeft = 4;
    const countdownEl = modal.querySelector('#countdown');
    const countdownInterval = setInterval(() => {
        timeLeft--;
        if (countdownEl) {
            countdownEl.textContent = timeLeft;
        }
        if (timeLeft <= 0) {
            clearInterval(countdownInterval);
            closeModal();
        }
    }, 1000);
    
    // Animacja pojawiania się
    setTimeout(() => {
        modal.classList.add('show');
    }, 100);
    
    // Zatrzymaj countdown jeśli user kliknie przycisk
    uploadNextBtn.addEventListener('click', () => {
        clearInterval(countdownInterval);
    });
}

function clearMessages() {
    if (errorMessage) errorMessage.innerHTML = '';
    if (successMessage) successMessage.innerHTML = '';
    const proformaAlert = document.getElementById('proformaAlert');
    if (proformaAlert) proformaAlert.innerHTML = '';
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
    const brutto = document.getElementById('kwota_brutto').value;
    
    if ((netto && parseFloat(netto) > 0) || (brutto && parseFloat(brutto) > 0)) {
        showCurrencyConversionModal(currency, rate, netto || 0, brutto || 0);
    }
}

function showCurrencyConversionModal(currency, rate, netto, brutto) {
    const flagEmoji = currency === 'USD' ? '🇺🇸' : currency === 'EUR' ? '🇪🇺' : '💱';
    
    // Oblicz kwoty w PLN
    const nettoInPLN = (parseFloat(netto) * parseFloat(rate)).toFixed(2);
    const bruttoInPLN = (parseFloat(brutto) * parseFloat(rate)).toFixed(2);
    
    const modalHTML = `
        <div class="modal fade" id="currencyConversionModal" tabindex="-1" aria-hidden="true">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header" style="background: #143134; color: white; border-bottom: 2px solid #AFD117;">
                        <h5 class="modal-title" style="font-family: 'TransformaSans'; font-size: 16px; font-weight: 600;">
                            ${flagEmoji} Przelicznik walut - ${currency} → PLN
                        </h5>
                        <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body" style="font-family: 'TransformaSans';">
                        <div class="row mb-4">
                            <div class="col-12">
                                <div class="alert" style="background: linear-gradient(135deg, rgba(175, 209, 23, 0.1) 0%, rgba(175, 209, 23, 0.05) 100%); border-left: 4px solid #AFD117; border-radius: 8px;">
                                    <div style="font-size: 13px; color: #495057;">
                                        <strong>Kurs wymiany:</strong> 1 ${currency} = <strong style="color: #AFD117;">${rate} PLN</strong>
                                    </div>
                                </div>
                            </div>
                        </div>
                        
                        <div class="row">
                            <div class="col-md-6">
                                <div class="card" style="border-left: 4px solid #AFD117;">
                                    <div class="card-header" style="background: #f8f9fa; font-size: 14px; font-weight: 600;">
                                        Kwoty w ${currency}
                                    </div>
                                    <div class="card-body">
                                        <div class="mb-3">
                                            <label style="font-size: 12px; color: #666;">Netto:</label>
                                            <div style="font-size: 18px; font-weight: bold; color: #495057;">${parseFloat(netto).toFixed(2)} ${currency}</div>
                                        </div>
                                        <div>
                                            <label style="font-size: 12px; color: #666;">Brutto:</label>
                                            <div style="font-size: 18px; font-weight: bold; color: #495057;">${parseFloat(brutto).toFixed(2)} ${currency}</div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="col-md-6">
                                <div class="card" style="border-left: 4px solid #28a745;">
                                    <div class="card-header" style="background: linear-gradient(135deg, rgba(40, 167, 69, 0.1) 0%, rgba(40, 167, 69, 0.05) 100%); font-size: 14px; font-weight: 600;">
                                        Przeliczone na PLN <small class="text-muted">(edytowalne)</small>
                                    </div>
                                    <div class="card-body">
                                        <div class="mb-3">
                                            <label style="font-size: 12px; color: #666;">Netto:</label>
                                            <div class="input-group">
                                                <input type="number" id="modalConvertedNetto" class="form-control" step="0.01" value="${nettoInPLN}" style="font-size: 14px; font-weight: bold; color: #28a745;">
                                                <span class="input-group-text">PLN</span>
                                            </div>
                                        </div>
                                        <div class="mb-3">
                                            <label style="font-size: 12px; color: #666;">VAT:</label>
                                            <div class="input-group">
                                                <input type="number" id="modalConvertedVat" class="form-control" step="0.01" value="${(parseFloat(brutto) - parseFloat(netto)) * parseFloat(rate)}" style="font-size: 14px; font-weight: bold; color: #28a745;">
                                                <span class="input-group-text">PLN</span>
                                            </div>
                                        </div>
                                        <div>
                                            <label style="font-size: 12px; color: #666;">Brutto:</label>
                                            <div class="input-group">
                                                <input type="number" id="modalConvertedBrutto" class="form-control" step="0.01" value="${bruttoInPLN}" style="font-size: 14px; font-weight: bold; color: #28a745;">
                                                <span class="input-group-text">PLN</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        
                        <div class="row mt-4">
                            <div class="col-12">
                                <div class="alert alert-info" style="background: linear-gradient(135deg, rgba(0, 123, 255, 0.1) 0%, rgba(0, 123, 255, 0.05) 100%); border-left: 4px solid #007bff; border-radius: 8px; font-size: 13px;">
                                    <i class="fas fa-info-circle" style="color: #007bff;"></i>
                                    <strong>Informacja:</strong> Możesz edytować kwoty w PLN przed zastosowaniem. Waluta zostanie zmieniona na PLN po zastosowaniu.
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer" style="border-top: 1px solid #dee2e6;">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal" style="font-size: 13px;" onclick="cancelCurrencyConversion()">
                            <i class="fas fa-times"></i> Anuluj
                        </button>
                        <button type="button" class="btn btn-primary" style="background: #AFD117; border-color: #AFD117; font-size: 13px;" onclick="applyCurrencyConversion()">
                            <i class="fas fa-check"></i> Zastosuj przeliczenie
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Usuń poprzedni modal jeśli istnieje
    const existingModal = document.getElementById('currencyConversionModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Dodaj modal do body
    document.body.insertAdjacentHTML('beforeend', modalHTML);
    
    // Pokaż modal
    const modal = new bootstrap.Modal(document.getElementById('currencyConversionModal'));
    modal.show();
    
    // Usuń modal po zamknięciu
    document.getElementById('currencyConversionModal').addEventListener('hidden.bs.modal', function () {
        this.remove();
    });
}

function proceedWithConversion() {
    // Dodatkowa logika jeśli potrzebna w przyszłości
    console.log('💱 User acknowledged currency conversion');
}

function applyCurrencyConversion() {
    // Get converted values from modal
    const convertedBrutto = parseFloat(document.getElementById('modalConvertedBrutto').value) || 0;
    const convertedNetto = parseFloat(document.getElementById('modalConvertedNetto').value) || 0;
    const convertedVat = parseFloat(document.getElementById('modalConvertedVat').value) || 0;
    
    // Update form fields with PLN amounts
    document.getElementById('brutto').value = convertedBrutto.toFixed(2);
    document.getElementById('kwota_netto').value = convertedNetto.toFixed(2);
    document.getElementById('vat').value = convertedVat.toFixed(2);
    
    // Set currency back to PLN
    document.getElementById('waluta').value = 'PLN';
    
    // Hide modal
    const modal = bootstrap.Modal.getInstance(document.getElementById('currencyConversionModal'));
    modal.hide();
    
    console.log('💱 Currency conversion applied successfully');
}

function cancelCurrencyConversion() {
    // Reset currency to PLN without applying conversion
    document.getElementById('waluta').value = 'PLN';
    
    // Hide modal
    const modal = bootstrap.Modal.getInstance(document.getElementById('currencyConversionModal'));
    modal.hide();
    
    console.log('💱 Currency conversion cancelled');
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
    
    // 🔧 NAPRAWKA: Usuń required z ukrytych pól przed walidacją (wszystkie metody ukrywania)
    const hiddenRequiredFields = e.target.querySelectorAll('input[required]');
    hiddenRequiredFields.forEach(field => {
        const fieldGroup = field.closest('.form-group');
        if (fieldGroup) {
            const style = fieldGroup.style;
            const computedStyle = window.getComputedStyle(fieldGroup);
            
            // Sprawdź wszystkie sposoby ukrywania pól
            const isHidden = (
                style.display === 'none' ||
                style.visibility === 'hidden' ||
                style.opacity === '0' ||
                computedStyle.display === 'none' ||
                computedStyle.visibility === 'hidden' ||
                computedStyle.opacity === '0'
            );
            
            if (isHidden) {
                console.log('🔧 COMPREHENSIVE FIX: Usuwam required z ukrytego pola:', field.name, {
                    display: style.display || computedStyle.display,
                    visibility: style.visibility || computedStyle.visibility,
                    opacity: style.opacity || computedStyle.opacity
                });
                field.removeAttribute('required');
                // Dodaj marker żeby nie można było z powrotem dodać required
                field.setAttribute('data-was-hidden', 'true');
            }
        }
    });
    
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
    
    // Walidacja: kwota netto musi być mniejsza lub równa kwocie brutto
    if (data.kwota_netto && data.brutto) {
        if (data.kwota_netto > data.brutto) {
            showError('❌ Kwota netto nie może być większa od kwoty brutto');
            pendingRequests.delete(requestId);
            return;
        }
    }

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

    // 📊 Context7: Show progress modal and start streaming save
    showSaveProgressModal();
    
    const saveBtn = document.getElementById('saveBtn');
    saveBtn.disabled = true;
    saveBtn.innerHTML = '<span>⏳</span> Zapisywanie...';

    try {
        // 📊 Context7: Use fetch with streaming response
        const response = await fetch('/save_v105_progress', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
            const { done, value } = await reader.read();
            
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (let line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const jsonData = line.substring(6); // Remove 'data: '
                        const progressData = JSON.parse(jsonData);
                        
                        updateSaveProgress(progressData);
                        
                        if (progressData.progress === 100 || progressData.step === 'completed') {
                            handleSaveCompleted(progressData);
                            return;
                        }
                        
                        if (progressData.error) {
                            handleSaveError(progressData);
                            return;
                        }
                        
                        if (progressData.show_duplicates_modal) {
                            hideSaveProgressModal();
                            showDuplicatesModal(progressData.duplicates);
                            return;
                        }
                        
                    } catch (parseError) {
                        console.error('Progress parse error:', parseError);
                    }
                }
            }
        }
        
        // Legacy fallback - remove this section after testing
        return; // Don't execute the old code below
        
        const legacyResponse = await fetch('/save_v105', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        const result = await legacyResponse.json();
        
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

// 🧮 SERENA: Make calculator globally available
window.handleAmountCalculation = handleAmountCalculation;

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
        if (exchangeRateInfo) exchangeRateInfo.style.display = 'none';
        if (exchangeRateInput) exchangeRateInput.value = '1.0';
    } else {
        if (exchangeRateInfo) exchangeRateInfo.style.display = 'block';
        if (exchangeRateText) exchangeRateText.textContent = 'Pobieranie kursu...';
        
        try {
            const dataWystawienia = document.getElementById('data_wystawienia').value;
            const url = `/get_exchange_rate/${selectedCurrency}${dataWystawienia ? `?date=${dataWystawienia}` : ''}`;
            
            const response = await fetch(url);
            const result = await response.json();
            
            if (result.success) {
                const rate = result.rate;
                if (exchangeRateInput) exchangeRateInput.value = rate;
                
                if (exchangeRateText) {
                    const flagEmoji = selectedCurrency === 'USD' ? '🇺🇸' : '🇪🇺';
                    exchangeRateText.innerHTML = `${flagEmoji} 1 ${selectedCurrency} = ${rate} PLN<br><small>Data: ${result.date}</small>`;
                }
                
                updateCurrencyAmounts(selectedCurrency, rate);
                
            } else {
                if (exchangeRateText) exchangeRateText.textContent = `❌ Błąd pobierania kursu: ${result.error}`;
                if (exchangeRateInput) exchangeRateInput.value = '1.0';
            }
        } catch (error) {
            if (exchangeRateText) exchangeRateText.textContent = '❌ Błąd połączenia z API';
            if (exchangeRateInput) exchangeRateInput.value = '1.0';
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
    
    if (!panel) {
        console.warn('⚠️ previewPanel not found');
        return;
    }
    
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
    const headerToggleIcon = document.getElementById('headerToggleIcon');
    const previewContent = document.getElementById('previewContent');
    const container = document.querySelector('.container');
    
    panel.classList.add('hidden');
    container.classList.remove('preview-active');
    if (headerToggleIcon) headerToggleIcon.textContent = '👁️';
    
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
    
    console.log('📄 Oryginalna ścieżka:', previewPath);
    
    // Dla plików tymczasowych w /var/folders/, użyj pełnej ścieżki bez /
    if (previewPath.startsWith('/var/folders/')) {
        // Usuń pierwsza / żeby backend mógł to rozpoznać jako pełną ścieżkę
        previewPath = previewPath.substring(1);
        console.log('📄 macOS temp file path (bez /):', previewPath);
    }
    // Dla innych ścieżek, wyciągnij tylko nazwę pliku
    else if (previewPath.includes('/')) {
        const parts = previewPath.split('/');
        previewPath = parts[parts.length - 1];
        console.log('📄 Nazwa pliku do preview:', previewPath);
    }
    
    console.log('📄 Finalna ścieżka do preview:', previewPath);
    
    if (fileExt === 'pdf') {
        // PDF - użyj iframe
        console.log('📄 Tworzę iframe dla PDF');
        const iframe = document.createElement('iframe');
        // Use the full path for preview
        const previewUrl = `/preview/${encodeURIComponent(previewPath)}`;
        iframe.src = previewUrl;
        iframe.className = 'preview-pdf';
        iframe.style.width = '100%';
        iframe.style.height = 'calc(100vh - 200px)';
        iframe.style.minHeight = '800px';
        iframe.style.border = 'none';
        previewContent.appendChild(iframe);
        console.log('📄 Iframe utworzony z src:', iframe.src);
        
        // Debug: check if iframe loads
        iframe.onload = function() {
            console.log('✅ Iframe loaded successfully');
        };
        iframe.onerror = function() {
            console.error('❌ Iframe loading error');
        };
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
    // lpDisplay element removed - using headerLpInfo now
    // driveFileName element removed - using driveFileNameBottom now
    // mainHeader element removed - no longer used in current template
    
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
    if (numer_konta && !numer_konta.getAttribute('data-was-hidden')) {
        numer_konta.setAttribute('required', 'required');
        console.log('🔧 Inicjalizacja: Dodano required do numer_konta');
    } else if (numer_konta && numer_konta.getAttribute('data-was-hidden')) {
        console.log('🔧 OCHRONA: Nie dodaję required do numer_konta podczas inicjalizacji - był ukryty');
    }
    
    // Preview controls
    const zoomInBtn = document.getElementById('zoomInBtn');
    const zoomOutBtn = document.getElementById('zoomOutBtn');
    const fitBtn = document.getElementById('fitBtn');
    const closePreviewBtn = document.getElementById('closePreviewBtn');
    const zoomLevelDisplay = document.getElementById('zoomLevel');
    const headerPreviewBtn = document.getElementById('headerPreviewBtn');
    
    if (zoomInBtn) {
        zoomInBtn.addEventListener('click', () => {
            previewZoomLevel = Math.min(previewZoomLevel + 0.25, 3);
            updatePreviewZoom();
        });
    }
    
    if (zoomOutBtn) {
        zoomOutBtn.addEventListener('click', () => {
            previewZoomLevel = Math.max(previewZoomLevel - 0.25, 0.25);
            updatePreviewZoom();
        });
    }
    
    if (fitBtn) {
        fitBtn.addEventListener('click', () => {
            previewZoomLevel = 1;
            updatePreviewZoom();
            // Reset position
            const previewContent = document.getElementById('previewContent');
            const element = previewContent.querySelector('iframe, img');
            if (element) {
                element.style.transform = `scale(${previewZoomLevel})`;
            }
        });
    }
    
    if (closePreviewBtn) {
        closePreviewBtn.addEventListener('click', () => {
            const previewPanel = document.getElementById('previewPanel');
            const headerToggleIcon = document.getElementById('headerToggleIcon');
            if (previewPanel) {
                previewPanel.classList.add('hidden');
                if (headerToggleIcon) headerToggleIcon.textContent = '👁️';
                localStorage.setItem('previewPanelVisible', 'false');
            }
        });
    }
    
    if (headerPreviewBtn) {
        headerPreviewBtn.addEventListener('click', () => {
            const previewPanel = document.getElementById('previewPanel');
            const headerToggleIcon = document.getElementById('headerToggleIcon');
            const container = document.querySelector('.container');
            
            if (previewPanel) {
                if (previewPanel.classList.contains('hidden')) {
                    previewPanel.classList.remove('hidden');
                    if (headerToggleIcon) headerToggleIcon.textContent = '🚫';
                    if (container) container.classList.add('preview-active');
                    localStorage.setItem('previewPanelVisible', 'true');
                    loadPreview();
                } else {
                    previewPanel.classList.add('hidden');
                    if (headerToggleIcon) headerToggleIcon.textContent = '👁️';
                    if (container) container.classList.remove('preview-active');
                    localStorage.setItem('previewPanelVisible', 'false');
                }
            }
        });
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
    
    // Walidacja: kwota netto musi być mniejsza lub równa kwocie brutto
    if (data.kwota_netto && data.brutto) {
        if (data.kwota_netto > data.brutto) {
            showError('❌ Kwota netto nie może być większa od kwoty brutto');
            return;
        }
    }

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
            // Pokaż podsumowanie operacji w modalu
            console.log('✅ Showing operation summary modal');
            showOperationSummary(result);
            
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

// ==================== SMART DUPLICATE UI - SERENA + REF + CONTEXT7 ====================

function showSmartDuplicateBar(duplicateResults, legacyDuplicates = []) {
    // 🆕 SERENA + REF + CONTEXT7 SMART DUPLICATE BAR
    // Zamiast blokującego modala - dyskretny bar u góry
    console.log('🎯 SERENA: showSmartDuplicateBar called with:', duplicateResults);
    
    // Extract smart duplicates from results
    const smartDuplicates = duplicateResults.smart_duplicates || {};
    const duplicateType = duplicateResults.duplicate_type;
    const recommendedAction = duplicateResults.recommended_action || 'manual_review';
    
    // Create or get duplicate bar container
    let duplicateBar = document.getElementById('smartDuplicateBar');
    if (!duplicateBar) {
        duplicateBar = document.createElement('div');
        duplicateBar.id = 'smartDuplicateBar';
        duplicateBar.className = 'smart-duplicate-bar';
        
        // Insert after progress bar but before form
        const container = document.querySelector('.container') || document.body;
        const progressBar = document.getElementById('progressBar');
        if (progressBar && progressBar.nextSibling) {
            container.insertBefore(duplicateBar, progressBar.nextSibling);
        } else {
            container.insertBefore(duplicateBar, container.firstChild);
        }
    }
    
    // Generate content based on duplicate type
    let barContent = '';
    let confidenceColor = '#ffc107'; // Yellow default
    let actionButtons = '';
    
    if (duplicateType === 'exact_duplicate') {
        // 🔴 EXACT DUPLICATE: 100% match
        barContent = `
            <div class="duplicate-alert-exact">
                <span class="duplicate-icon">🔴</span>
                <div class="duplicate-info">
                    <strong>Już istnieje!</strong> 100% identyczna faktura
                    <small>NIP, kwota i numer faktury są identyczne</small>
                </div>
                <div class="duplicate-confidence">
                    <span class="confidence-badge" style="background-color: #dc3545;">100%</span>
                </div>
            </div>
        `;
        confidenceColor = '#dc3545';
        actionButtons = `
            <button type="button" class="btn btn-secondary" onclick="viewExistingInvoice()">
                Zobacz istniejącą
            </button>
            <button type="button" class="btn btn-danger" onclick="closeDuplicatesModal()">
                Anuluj upload
            </button>
        `;
        
    } else if (duplicateType === 'monthly_recurring') {
        // 🟡 MONTHLY RECURRING: Same NIP+amount, different number
        barContent = `
            <div class="duplicate-alert-recurring">
                <span class="duplicate-icon">🟡</span>
                <div class="duplicate-info">
                    <strong>Comiesięczna płatność</strong> 
                    <small>Ten sam kontrahent i kwota, inny numer faktury</small>
                </div>
                <div class="duplicate-confidence">
                    <span class="confidence-badge" style="background-color: #ffc107;">90%+</span>
                </div>
            </div>
        `;
        confidenceColor = '#ffc107';
        actionButtons = `
            <button type="button" class="btn btn-success" onclick="acceptAsNewInvoice()">
                To nowa faktura
            </button>
            <button type="button" class="btn btn-info" onclick="viewExistingInvoice()">
                Porównaj
            </button>
        `;
        
    } else {
        // 🟠 SIMILAR CONTRACTOR: 70-89% match
        const maxConfidence = Math.max(
            duplicateResults.confidence_score || 0,
            ...Object.values(smartDuplicates).flat().map(d => d.confidence || 0)
        );
        const confidencePercent = Math.round(maxConfidence * 100);
        
        barContent = `
            <div class="duplicate-alert-similar">
                <span class="duplicate-icon">🟠</span>
                <div class="duplicate-info">
                    <strong>Podobny kontrahent</strong> 
                    <small>Znaleziono faktury od podobnego dostawcy</small>
                </div>
                <div class="duplicate-confidence">
                    <span class="confidence-badge" style="background-color: #fd7e14;">${confidencePercent}%</span>
                </div>
            </div>
        `;
        confidenceColor = '#fd7e14';
        actionButtons = `
            <button type="button" class="btn btn-success" onclick="acceptAsNewInvoice()">
                To nowa faktura
            </button>
            <button type="button" class="btn btn-info" onclick="showDetailedComparison()">
                Porównaj szczegółowo
            </button>
        `;
    }
    
    // Build full bar HTML
    duplicateBar.innerHTML = `
        <div class="smart-duplicate-content" style="border-left: 4px solid ${confidenceColor};">
            ${barContent}
            <div class="duplicate-actions">
                ${actionButtons}
                <button type="button" class="btn btn-link btn-sm" onclick="hideDuplicateBar()">
                    ✕
                </button>
            </div>
        </div>
    `;
    
    // Show the bar
    duplicateBar.style.display = 'block';
    
    // Store duplicate data globally for action functions
    window.currentDuplicateData = {
        results: duplicateResults,
        type: duplicateType,
        action: recommendedAction,
        legacy: legacyDuplicates
    };
    
    console.log('🎯 SERENA: Smart duplicate bar shown with type:', duplicateType);
}

function acceptAsNewInvoice() {
    console.log('✅ SERENA: acceptAsNewInvoice - user confirms this is a new invoice');
    hideDuplicateBar();
    showSuccess('✅ Faktura zostanie dodana jako nowa');
}

function viewExistingInvoice() {
    console.log('👁️ SERENA: viewExistingInvoice - show existing invoice details');
    
    if (!window.currentDuplicateData) {
        console.error('❌ No duplicate data available');
        return;
    }
    
    // Show the traditional modal with existing duplicates for comparison
    const legacyDuplicates = window.currentDuplicateData.legacy || [];
    if (legacyDuplicates.length > 0) {
        showDuplicatesModal(legacyDuplicates);
    } else {
        console.log('ℹ️ No legacy duplicates to show, using new format');
        // Could show a new comparison modal here
    }
}

function showDetailedComparison() {
    console.log('🔍 SERENA: showDetailedComparison - detailed analysis of similar invoices');
    viewExistingInvoice(); // For now, delegate to existing view
}

function hideDuplicateBar() {
    const duplicateBar = document.getElementById('smartDuplicateBar');
    if (duplicateBar) {
        duplicateBar.style.display = 'none';
        duplicateBar.innerHTML = '';
    }
    
    // Clear global data
    if (window.currentDuplicateData) {
        delete window.currentDuplicateData;
    }
    
    console.log('🚫 SERENA: Smart duplicate bar hidden');
}

// 📊 Context7: Progress Modal Functions for Save Operation
function showSaveProgressModal() {
    const modalHtml = `
        <div class="modal fade" id="saveProgressModal" tabindex="-1" role="dialog" data-backdrop="static" data-keyboard="false">
            <div class="modal-dialog modal-lg" role="document">
                <div class="modal-content">
                    <div class="modal-header bg-primary text-white">
                        <h5 class="modal-title">
                            <i class="fas fa-save"></i> Zapisywanie faktury...
                        </h5>
                    </div>
                    <div class="modal-body">
                        <!-- Progress Bar -->
                        <div class="progress mb-4" style="height: 25px;">
                            <div id="saveProgressBar" class="progress-bar bg-success progress-bar-striped progress-bar-animated" 
                                 role="progressbar" style="width: 0%" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100">
                                0%
                            </div>
                        </div>
                        
                        <!-- Current Stage -->
                        <div class="alert alert-info mb-4">
                            <h6 class="mb-2">
                                <i class="fas fa-info-circle"></i> Aktualny krok:
                            </h6>
                            <div id="saveProgressStage" class="font-weight-bold">
                                📝 Przygotowywanie...
                            </div>
                        </div>
                        
                        <!-- Steps List -->
                        <div class="row">
                            <div class="col-md-6">
                                <h6><i class="fas fa-list"></i> Kroki procesu:</h6>
                                <ul class="list-group list-group-flush">
                                    <li class="list-group-item d-flex align-items-center" id="step-validation">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Przygotowywanie danych</span>
                                    </li>
                                    <li class="list-group-item d-flex align-items-center" id="step-duplicates">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Sprawdzanie duplikatów</span>
                                    </li>
                                    <li class="list-group-item d-flex align-items-center" id="step-lp_generation">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Generowanie LP</span>
                                    </li>
                                    <li class="list-group-item d-flex align-items-center" id="step-google_sheets">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Zapis do Google Sheets</span>
                                    </li>
                                </ul>
                            </div>
                            <div class="col-md-6">
                                <h6>&nbsp;</h6>
                                <ul class="list-group list-group-flush">
                                    <li class="list-group-item d-flex align-items-center" id="step-google_drive">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Upload do Google Drive</span>
                                    </li>
                                    <li class="list-group-item d-flex align-items-center" id="step-drive_link_update">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Aktualizacja linku Drive</span>
                                    </li>
                                    <li class="list-group-item d-flex align-items-center" id="step-learning">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Uczenie systemu</span>
                                    </li>
                                    <li class="list-group-item d-flex align-items-center" id="step-saldeo_email">
                                        <span class="step-icon mr-2">⏳</span>
                                        <span>Wysyłanie email Saldeo</span>
                                    </li>
                                </ul>
                            </div>
                        </div>
                        
                        <!-- Time Estimate -->
                        <div class="mt-4">
                            <small class="text-muted">
                                <i class="fas fa-clock"></i> 
                                Szacowany czas: 12-18 sekund (zależnie od rozmiaru pliku)
                            </small>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove existing modal
    const existingModal = document.getElementById('saveProgressModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Add to body
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    
    // Show modal
    $('#saveProgressModal').modal('show');
}

function updateSaveProgress(data) {
    const progressBar = document.getElementById('saveProgressBar');
    const stageText = document.getElementById('saveProgressStage');
    
    if (progressBar) {
        const progress = data.progress || 0;
        progressBar.style.width = progress + '%';
        progressBar.setAttribute('aria-valuenow', progress);
        progressBar.textContent = Math.round(progress) + '%';
        
        // Change color based on progress
        if (progress >= 100) {
            progressBar.className = 'progress-bar bg-success';
        } else if (progress >= 80) {
            progressBar.className = 'progress-bar bg-info progress-bar-striped progress-bar-animated';
        } else {
            progressBar.className = 'progress-bar bg-primary progress-bar-striped progress-bar-animated';
        }
    }
    
    if (stageText && data.stage) {
        stageText.textContent = data.stage;
    }
    
    // Update step icons
    if (data.step) {
        // Mark current step as active
        const currentStepElement = document.getElementById(`step-${data.step}`);
        if (currentStepElement) {
            const icon = currentStepElement.querySelector('.step-icon');
            if (icon) {
                icon.textContent = '🔄';
                currentStepElement.style.backgroundColor = '#e3f2fd';
            }
        }
        
        // Mark previous steps as completed
        const steps = ['validation', 'duplicates', 'lp_generation', 'google_sheets', 'google_drive', 'drive_link_update', 'learning', 'saldeo_email'];
        const currentStepIndex = steps.indexOf(data.step);
        
        steps.slice(0, currentStepIndex).forEach(stepName => {
            const stepElement = document.getElementById(`step-${stepName}`);
            if (stepElement) {
                const icon = stepElement.querySelector('.step-icon');
                if (icon && icon.textContent !== '✅') {
                    icon.textContent = '✅';
                    stepElement.style.backgroundColor = '#d4edda';
                }
            }
        });
    }
}

function hideSaveProgressModal() {
    const modal = document.getElementById('saveProgressModal');
    if (modal) {
        $('#saveProgressModal').modal('hide');
        setTimeout(() => {
            modal.remove();
        }, 300);
    }
}

function handleSaveCompleted(data) {
    // Mark all steps as completed
    const steps = ['validation', 'duplicates', 'lp_generation', 'google_sheets', 'google_drive', 'drive_link_update', 'learning', 'saldeo_email'];
    steps.forEach(stepName => {
        const stepElement = document.getElementById(`step-${stepName}`);
        if (stepElement) {
            const icon = stepElement.querySelector('.step-icon');
            if (icon) {
                icon.textContent = '✅';
                stepElement.style.backgroundColor = '#d4edda';
            }
        }
    });
    
    // Wait a bit to show completion, then hide modal
    setTimeout(() => {
        hideSaveProgressModal();
        
        if (data.success) {
            let message = '✅ ' + (data.message || 'Faktura zapisana pomyślnie');
            
            // Add status details
            let statusDetails = [];
            
            if (data.drive_uploaded) {
                statusDetails.push('📁 Dodano na dysk Google Drive');
            }
            
            if (data.saldeo_sent) {
                statusDetails.push('📧 Wysłano email do Saldeo');
            } else if (data.saldeo_message && data.saldeo_message !== 'Nie wysyłano') {
                statusDetails.push(`⚠️ Email Saldeo: ${data.saldeo_message}`);
            }
            
            if (statusDetails.length > 0) {
                message += '\n\n' + statusDetails.join('\n');
            }
            
            // Show success alert with LP info if available
            if (data.lp) {
                showSuccessModal(`${message}\n\n📋 Numer LP: ${data.lp}`);
            } else {
                showSuccess(message);
            }
            
            // Reset form
            resetToUpload();
        } else {
            showError(`❌ ${data.message || 'Wystąpił błąd podczas zapisu'}`);
        }
        
        // Re-enable save button
        const saveBtn = document.getElementById('saveBtn');
        if (saveBtn) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<span>💾</span> Zapisz fakturę';
        }
        
        // Clear pending requests
        pendingRequests.clear();
    }, 2000);
}

function handleSaveError(data) {
    hideSaveProgressModal();
    
    showError(`❌ ${data.error || 'Wystąpił błąd podczas zapisu'}`);
    
    // Re-enable save button
    const saveBtn = document.getElementById('saveBtn');
    if (saveBtn) {
        saveBtn.disabled = false;
        saveBtn.innerHTML = '<span>💾</span> Zapisz fakturę';
    }
    
    // Clear pending requests
    pendingRequests.clear();
}

// 🔍 SERENA: Preview navigation with cursors - restored from backup
function applyZoom() {
    const previewContent = document.getElementById('previewContent');
    const img = previewContent?.querySelector('.preview-image');
    const iframe = previewContent?.querySelector('.preview-pdf');
    
    if (!previewContent) return;
    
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
    } else if (iframe) {
        iframe.style.transform = `scale(${previewZoomLevel}) translate(${currentTranslateX}px, ${currentTranslateY}px)`;
        iframe.style.transformOrigin = 'center center';
    }
}

// 🔍 SERENA: Setup preview panning - restored from backup
function setupPanning() {
    const previewContent = document.getElementById('previewContent');
    if (!previewContent || previewContent._panningSetup) return;
    
    // Wyłącz domyślne gesty przeglądarki
    previewContent.style.touchAction = 'none';
    previewContent.style.userSelect = 'none';
    
    let isDragging = false;
    let dragStartX = 0;
    let dragStartY = 0;
    
    // Mouse events
    previewContent.addEventListener('mousedown', function(e) {
        if (previewZoomLevel <= 1) return;
        isDragging = true;
        dragStartX = e.clientX - currentTranslateX;
        dragStartY = e.clientY - currentTranslateY;
        previewContent.style.cursor = 'grabbing';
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
        previewContent.style.cursor = previewZoomLevel > 1 ? 'grab' : 'default';
    });
    
    previewContent.addEventListener('mouseleave', function() {
        isDragging = false;
        previewContent.style.cursor = previewZoomLevel > 1 ? 'grab' : 'default';
    });
    
    // Double click to reset
    previewContent.addEventListener('dblclick', function() {
        currentTranslateX = 0;
        currentTranslateY = 0;
        applyZoom();
    });
    
    previewContent._panningSetup = true;
}