// System Analizy Faktur v1.05 - Główny JavaScript (FIXED)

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
let useProgressBar = true; // Zawsze włączony dla lepszego UX

// ==================== ELEMENTY DOM ====================
let uploadArea, singleUploadBtn, multipleUploadBtn, zipUploadBtn;
let singleFileInput, multipleFileInput, zipFileInput;
let loadingOverlay, loadingText, uploadSection, formSection;
let errorMessage, successMessage, lpDisplay, driveFileName, mainHeader;

// ELEMENTY DOM PAYROLL
let payrollFormSection, payrollLpDisplay, payrollPersonIndex, payrollPersonTotal;
let payrollSuccessMessage, payrollErrorMessage, payrollNextBtn, payrollSaveBtn, payrollResetBtn;

// ==================== PODSTAWOWE FUNKCJE ====================

// Upload area click handler
function handleUploadAreaClick(e) {
    console.log('🖱️ handleUploadAreaClick called', e.target);
    
    if (e.target.closest('.upload-options')) {
        console.log('🚫 Kliknięto przycisk - pomijam upload area handler');
        return;
    }
    
    console.log('📄 Upload area clicked - otwieranie single file dialog');
    if (singleFileInput) {
        singleFileInput.click();
    } else {
        console.error('❌ singleFileInput is null!');
    }
}

// Drag & drop handlers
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

// File select handler
function handleFileSelect(e, type) {
    const files = Array.from(e.target.files);
    if (files.length > 0) {
        console.log('📁 Plik wybrany:', files[0].name);
        processFiles(files, type);
    }
}

// Process files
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

    // Użyj progress bar dla pojedynczych plików
    if (type === 'single' && files.length === 1) {
        processFileWithProgress(files[0]);
    } else {
        processFilesSync(files, type);
    }
}

// Progress bar processing
async function processFileWithProgress(file) {
    console.log('📊 Using progress bar upload');
    
    showLoading(false);
    clearMessages();

    // Create progress overlay
    const progressOverlay = document.createElement('div');
    progressOverlay.className = 'progress-overlay';
    progressOverlay.innerHTML = `
        <div class="progress-card">
            <h3>Przetwarzanie dokumentu...</h3>
            <div class="progress-bar-container">
                <div class="progress-bar-fill" style="width: 0%"></div>
            </div>
            <div class="progress-stage">Rozpoczynam...</div>
        </div>
    `;
    document.body.appendChild(progressOverlay);

    const progressFill = progressOverlay.querySelector('.progress-bar-fill');
    const progressStage = progressOverlay.querySelector('.progress-stage');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/upload_progress', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Błąd uploadu');
        }

        // Read Server-Sent Events
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            
            // Split into lines and process each
            const lines = buffer.split('\n');
            buffer = lines.pop() || ''; // Keep incomplete line
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        console.log('📊 Progress update:', data);
                        
                        if (data.progress !== undefined) {
                            progressFill.style.width = data.progress + '%';
                            if (data.stage) {
                                progressStage.textContent = data.stage;
                            }
                        }
                        
                        // Check for completion with result
                        if (data.result && data.result.success !== undefined) {
                            console.log('✅ Processing complete:', data.result);
                            
                            // Remove progress overlay
                            progressOverlay.classList.add('fade-out');
                            setTimeout(() => progressOverlay.remove(), 500);
                            
                            if (data.result.success) {
                                showSuccess('Plik przetworzony pomyślnie!');
                                if (data.result.data) {
                                    populateForm(data.result.data);
                                }
                            } else {
                                console.error('❌ Server returned error:', data.result);
                                showError(data.result.error || 'Nieznany błąd');
                            }
                        }
                        
                        if (data.error) {
                            console.error('❌ SSE error:', data);
                            progressOverlay.classList.add('fade-out');
                            setTimeout(() => progressOverlay.remove(), 500);
                            showError(data.error);
                        }
                    } catch (e) {
                        console.error('Error parsing SSE data:', e);
                    }
                }
            }
        }
        
    } catch (error) {
        console.error('❌ Upload error:', error);
        progressOverlay.remove();
        showError('Błąd podczas przetwarzania: ' + error.message);
    }
}

// Sync processing for multiple files
async function processFilesSync(files, type) {
    showLoading(true);
    clearMessages();

    const formData = new FormData();
    
    if (type === 'multiple') {
        for (let i = 0; i < files.length; i++) {
            formData.append('files', files[i]);
        }
    } else {
        formData.append('file', files[0]);
    }

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const result = await response.json();
        console.log('📊 Upload result:', result);
        
        showLoading(false);
        
        if (result.success) {
            showSuccess('Pliki przetworzone pomyślnie!');
            // Tu normalnie byłoby obsłużenie wyniku
        } else {
            showError(result.error || 'Nieznany błąd');
        }
        
    } catch (error) {
        console.error('❌ Upload error:', error);
        showLoading(false);
        showError('Błąd podczas przetwarzania: ' + error.message);
    }
}

// Clear messages
function clearMessages() {
    if (errorMessage) errorMessage.style.display = 'none';
    if (successMessage) successMessage.style.display = 'none';
}

// UI helpers
function showLoading(show) {
    if (loadingOverlay) {
        if (show) {
            loadingOverlay.classList.add('active');
        } else {
            loadingOverlay.classList.remove('active');
        }
    }
}

function showError(message) {
    if (errorMessage) {
        errorMessage.innerHTML = `<div class="error-message">${message}</div>`;
        errorMessage.style.display = 'block';
        setTimeout(() => {
            errorMessage.style.display = 'none';
        }, 5000);
    }
    console.error('❌ Error:', message);
}

function showSuccess(message) {
    if (successMessage) {
        successMessage.innerHTML = `<div class="success-message">${message}</div>`;
        successMessage.style.display = 'block';
        setTimeout(() => {
            successMessage.style.display = 'none';
        }, 5000);
    }
    console.log('✅ Success:', message);
}

// Placeholder functions
function handleStatusPlatnosciChange() {
    console.log('Status płatności changed');
    const statusPlatnosci = document.getElementById('status_platnosci');
    const terminGroup = document.getElementById('terminPlatnosciGroup');
    
    if (statusPlatnosci && terminGroup) {
        if (statusPlatnosci.value === 'Opłacona') {
            // Ukryj termin płatności
            terminGroup.style.display = 'none';
            terminGroup.style.visibility = 'hidden';
            terminGroup.style.opacity = '0';
            console.log('💰 Faktura opłacona - ukryto termin płatności');
        } else {
            // Pokaż termin płatności
            terminGroup.style.display = 'block';
            terminGroup.style.visibility = 'visible';
            terminGroup.style.opacity = '1';
            console.log('⏰ Pokazano termin płatności');
        }
    }
}

function handleInvoiceFormSubmit(e) {
    e.preventDefault();
    console.log('Invoice form submitted');
}

function handlePayrollFormSubmit(e) {
    e.preventDefault();
    console.log('Payroll form submitted');
}

function resetToUpload() {
    console.log('Reset to upload');
}

function resetToUploadFromPayroll() {
    console.log('Reset to upload from payroll');
}

function nextPayrollPerson() {
    console.log('Next payroll person');
}

function closeDuplicatesModal() {
    console.log('Close duplicates modal');
}

function handleReplaceProforma() {
    console.log('Handle replace proforma');
}

function handleConfirmPayroll() {
    console.log('Handle confirm payroll');
}

function handleAmountCalculation() {
    console.log('Handle amount calculation');
}

function updateDriveFileName() {
    console.log('Update drive file name');
}

function handleDocumentTypeChange() {
    console.log('Handle document type change');
    const typ = document.getElementById('typ');
    
    if (typ && typ.value === 'Faktura uproszczona') {
        // Włącz tryb paragonu
        console.log('🆕 Włączam tryb faktury uproszczonej');
        
        // Użyj setTimeout aby DOM się zaktualizował
        setTimeout(() => {
            handleParagonMode(true);
        }, 100);
    } else {
        // Wyłącz tryb paragonu
        handleParagonMode(false);
    }
}

function handleParagonMode(isParagon) {
    const numer_konta = document.getElementById('numer_konta');
    const numer_konta_group = numer_konta?.closest('.form-group');
    const status_platnosci = document.getElementById('status_platnosci');
    const kategoria = document.getElementById('kategoria');
    const lokal = document.getElementById('lokal');
    const typ_kosztu = document.getElementById('typ_kosztu');
    
    console.log('🔍 handleParagonMode - isParagon:', isParagon);
    
    if (isParagon) {
        if (numer_konta_group) {
            numer_konta_group.style.display = 'none';
            numer_konta_group.style.visibility = 'hidden';
            numer_konta_group.style.opacity = '0';
            console.log('🏦 UKRYTO numer konta');
        }
        
        if (numer_konta) {
            numer_konta.removeAttribute('required');
            numer_konta.value = '';
        }
        
        if (status_platnosci) status_platnosci.value = 'Opłacona';
        if (kategoria) kategoria.value = 'Koszty centrala';
        if (lokal) lokal.value = 'CENTRALA';
        if (typ_kosztu) typ_kosztu.value = 'Zmienny';
        
        // Ukryj termin płatności bo status = Opłacona
        handleStatusPlatnosciChange();
        
        console.log('🆕 Tryb paragonu aktywny');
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
        
        // Sprawdź czy pokazać termin płatności
        handleStatusPlatnosciChange();
        
        console.log('📝 Tryb standardowej faktury');
    }
}

function handleCurrencyChange() {
    console.log('Handle currency change');
}

function handleDateChange() {
    console.log('Handle date change');
}

function handlePayrollAmountChange() {
    console.log('Handle payroll amount change');
}

function handlePayrollDateChange() {
    console.log('Handle payroll date change');
}

function handlePayrollNameChange() {
    console.log('Handle payroll name change');
}

function togglePreview() {
    console.log('Toggle preview');
}

function closePreview() {
    console.log('Close preview');
}

function zoomIn() {
    console.log('Zoom in');
}

function zoomOut() {
    console.log('Zoom out');
}

function showLearningStats() {
    console.log('Show learning stats');
}

// ==================== FORM POPULATION ====================
function populateForm(data) {
    console.log('📝 Populating form with data:', data);
    
    // Store current data
    currentInvoiceData = data;
    
    // Hide upload section, show form section
    if (uploadSection) uploadSection.style.display = 'none';
    if (formSection) formSection.classList.add('active');
    if (mainHeader) mainHeader.classList.add('form-active');
    
    // Clear previous messages
    clearMessages();
    
    // Populate basic fields
    const fields = [
        'kontrahent', 'nip', 'numer_faktury', 'data_wystawienia',
        'termin_platnosci', 'przedmiot', 'kwota_netto', 'vat', 'brutto',
        'typ', 'kategoria', 'lokal', 'typ_kosztu', 'status_platnosci',
        'waluta', 'numer_konta'
    ];
    
    fields.forEach(field => {
        const element = document.getElementById(field);
        if (element && data[field] !== undefined && data[field] !== null) {
            element.value = data[field];
        }
    });
    
    // Store original data for learning
    fields.forEach(field => {
        const hiddenField = document.getElementById('original_' + field);
        if (hiddenField && data[field] !== undefined) {
            hiddenField.value = data[field];
        }
    });
    
    // Store file paths
    const tempFilePath = document.getElementById('temp_file_path');
    const originalFilename = document.getElementById('original_filename');
    if (tempFilePath && data.temp_file_path) tempFilePath.value = data.temp_file_path;
    if (originalFilename && data.original_filename) originalFilename.value = data.original_filename;
    
    // Update LP display
    if (data.lp && lpDisplay) {
        lpDisplay.textContent = `LP: ${data.lp}`;
    }
    
    // Handle document type
    if (data.typ) {
        handleDocumentTypeChange();
    }
    
    // Handle payment status
    handleStatusPlatnosciChange();
    
    // Update drive filename
    updateDriveFileName();
    
    console.log('✅ Form populated successfully');
}

// ==================== EVENT LISTENERS INICJALIZACJA ====================
function initializeEventListeners() {
    // Upload area events
    if (uploadArea) {
        console.log('✅ Adding event listeners to uploadArea');
        uploadArea.addEventListener('click', handleUploadAreaClick);
        uploadArea.addEventListener('dragover', handleDragOver);
        uploadArea.addEventListener('dragleave', handleDragLeave);
        uploadArea.addEventListener('drop', handleDrop);
        console.log('✅ Drag&drop event listeners added successfully');
    } else {
        console.error('❌ uploadArea element not found!');
    }
    
    // Upload button events
    if (singleUploadBtn && singleFileInput) {
        console.log('✅ Adding click to singleUploadBtn');
        singleUploadBtn.addEventListener('click', (e) => {
            console.log('🔘 Single upload button clicked');
            e.stopPropagation();
            singleFileInput.click();
        });
    }
    
    if (multipleUploadBtn && multipleFileInput) {
        multipleUploadBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            multipleFileInput.click();
        });
    }
    
    if (zipUploadBtn && zipFileInput) {
        zipUploadBtn.addEventListener('click', (e) => {
            e.stopPropagation();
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
    
    // Other form events...
    console.log('✅ All event listeners initialized');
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
    
    // Inicjalizacja event listenerów
    initializeEventListeners();
    
    console.log('✅ Initialization complete');
});