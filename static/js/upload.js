/**
 * Fakturnik 2.0 - Upload Interface JavaScript
 * Clean, modern upload functionality with drag & drop
 * Version: 2.0
 */

class UploadManager {
    constructor() {
        this.initializeElements();
        this.attachEventListeners();
        this.currentFile = null;
        console.log('✅ UploadManager ready');
    }

    initializeElements() {
        // Upload zones
        this.singleUploadZone = document.getElementById('singleUploadZone');
        this.multipleUploadZone = document.getElementById('multipleUploadZone');
        
        // File inputs are now created dynamically, no need to reference them
        
        // Progress elements
        this.progressSection = document.getElementById('progressSection');
        this.progressBar = document.getElementById('progressBar');
        this.progressText = document.getElementById('progressText');
        
        // Layout elements
        this.uploadSection = document.getElementById('uploadSection');
        // formPreviewRow nie istnieje w tym template - użyjemy formContainer
        this.formContainer = document.querySelector('.form-container');
        this.formSection = document.getElementById('formSection');
        this.previewSection = document.getElementById('previewSection');
        
        // Form elements
        this.invoiceForm = document.getElementById('invoiceForm');
        this.clearFormBtn = document.getElementById('clearForm');
        this.newUploadBtn = document.getElementById('newUploadBtn');
        
        // Preview elements
        this.previewContent = document.getElementById('previewContent');
        this.previewFrame = document.getElementById('previewFrame');
        this.previewImage = document.getElementById('previewImage');
        this.previewPlaceholder = document.getElementById('previewPlaceholder');
    }

    attachEventListeners() {
        // Single file upload - dynamic approach
        this.singleUploadZone.addEventListener('click', (e) => {
            console.log('🖱️ Click on single upload zone');
            
            // Create a temporary file input
            const tempInput = document.createElement('input');
            tempInput.type = 'file';
            tempInput.accept = '.pdf,.png,.jpg,.jpeg,.heic';
            
            // Handle file selection
            tempInput.addEventListener('change', (event) => {
                console.log('📁 File selected from temp input');
                if (event.target.files.length > 0) {
                    this.handleSingleFileSelect(event);
                }
            });
            
            // Trigger click on the temporary input
            tempInput.click();
        });
        
        // Multiple file upload - dynamic approach
        this.multipleUploadZone.addEventListener('click', (e) => {
            console.log('🖱️ Click on multiple upload zone');
            
            // Create a temporary file input for multiple files
            const tempInput = document.createElement('input');
            tempInput.type = 'file';
            tempInput.multiple = true;
            tempInput.accept = '.pdf,.png,.jpg,.jpeg,.heic';
            
            // Handle file selection
            tempInput.addEventListener('change', (event) => {
                console.log('📁 Multiple files selected from temp input');
                if (event.target.files.length > 0) {
                    this.handleMultipleFileSelect(event);
                }
            });
            
            // Trigger click on the temporary input
            tempInput.click();
        });
        
        // Drag & drop for single
        this.setupDragAndDrop(this.singleUploadZone, (files) => this.handleSingleFile(files[0]));
        
        // Drag & drop for multiple
        this.setupDragAndDrop(this.multipleUploadZone, (files) => this.handleMultipleFiles(files));
        
        // Form submission
        this.invoiceForm.addEventListener('submit', (e) => this.handleFormSubmit(e));
        this.clearFormBtn.addEventListener('click', () => this.clearForm());
        // New upload button (may not exist initially)
        if (this.newUploadBtn) {
            this.newUploadBtn.addEventListener('click', () => this.resetToUpload());
        }
    }

    setupDragAndDrop(zone, callback) {
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('dragover');
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('dragover');
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('dragover');
            
            const files = Array.from(e.dataTransfer.files);
            callback(files);
        });
    }

    handleSingleFileSelect(e) {
        const file = e.target.files[0];
        if (file) {
            console.log('📄 Processing:', file.name);
            this.handleSingleFile(file);
        }
    }

    handleMultipleFileSelect(e) {
        const files = Array.from(e.target.files);
        if (files.length > 0) {
            this.handleMultipleFiles(files);
        }
    }

    async handleSingleFile(file) {
        console.log('🚀 handleSingleFile called with:', file.name);
        if (!this.validateFile(file)) {
            console.log('❌ File validation failed');
            return;
        }

        this.currentFile = file;
        
        // 🆕 Check for multipage documents before upload
        if (window.multipageManager) {
            try {
                const needsMultipageUI = await window.multipageManager.checkMultipage(file);
                if (needsMultipageUI) {
                    console.log('🔍 Multipage interface shown, waiting for user decision');
                    return; // Stop here, let user decide in multipage interface
                }
            } catch (error) {
                console.warn('⚠️ Multipage check failed, continuing with normal upload:', error);
            }
        }
        
        this.continueUpload();
    }

    async continueUpload() {
        const file = this.currentFile;
        if (!file) {
            console.error('❌ No current file to upload');
            return;
        }
        
        console.log('📊 Using progress bar upload');
        this.showProgress('Przesyłanie pliku...');
        
        try {
            const result = await this.uploadSingleFile(file);
            
            if (result.success) {
                console.log('📊 Result structure:', result);
                this.hideProgress();
                // result zawiera dane bezpośrednio, nie w result.data
                this.populateForm(result);
                this.showFormAndPreview();
                
                // Load preview - fix for preview
                if (result.preview_file) {
                    this.currentPreviewFile = result.preview_file;
                    this.loadPreview(this.currentPreviewFile);
                } else if (result.temp_files && result.temp_files.length > 0) {
                    this.currentPreviewFile = result.temp_files[0];
                    this.loadPreview(this.currentPreviewFile);
                }
                
                console.log('✅ File uploaded successfully:', result);
            } else {
                this.hideProgress();
                this.showError(this.singleUploadZone, result.error || 'Błąd podczas przesyłania');
            }
        } catch (error) {
            this.hideProgress();
            this.showError(this.singleUploadZone, `Błąd: ${error.message}`);
        }
    }

    async handleMultipleFiles(files) {
        const validFiles = files.filter(file => this.validateFile(file));
        
        if (validFiles.length === 0) return;

        this.showProgress(`Przesyłanie ${validFiles.length} plików...`);
        
        try {
            const result = await this.uploadMultipleFiles(validFiles);
            this.hideProgress();
            
            if (result.results) {
                const successful = result.results.filter(r => r.success).length;
                this.showSuccess(this.multipleUploadZone, 
                    `Pomyślnie przesłano ${successful} z ${validFiles.length} plików`);
            }
        } catch (error) {
            this.hideProgress();
            this.showError(this.multipleUploadZone, `Błąd: ${error.message}`);
        }
    }

    validateFile(file) {
        const allowedTypes = ['application/pdf', 'image/png', 'image/jpeg', 'image/jpg', 'image/heic'];
        const maxSize = 50 * 1024 * 1024; // 50MB

        if (!allowedTypes.includes(file.type)) {
            this.showError(this.singleUploadZone, 'Nieprawidłowy typ pliku. Dozwolone: PDF, PNG, JPG, JPEG, HEIC');
            return false;
        }

        if (file.size > maxSize) {
            this.showError(this.singleUploadZone, 'Plik jest za duży. Maksymalny rozmiar: 50MB');
            return false;
        }

        return true;
    }

    async uploadSingleFile(file) {
        // Use Server-Sent Events for progress
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch('/upload_progress', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        // Read stream response (Server-Sent Events)
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let finalResult = null;

        while (true) {
            const { done, value } = await reader.read();
            
            if (done) break;
            
            buffer += decoder.decode(value, { stream: true });
            
            // Split by lines and process each
            const lines = buffer.split('\n');
            buffer = lines.pop() || ''; // Keep incomplete line
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.substring(6));
                        console.log('📊 Progress update:', data);
                        
                        // Update progress bar
                        this.updateProgress(data.progress, data.stage);
                        
                        // If error
                        if (data.error) {
                            console.error('❌ Error:', data.error);
                            throw new Error(data.error);
                        }
                        
                        // If done
                        if (data.progress === 100 && data.result) {
                            console.log('✅ Upload complete!', data.result);
                            finalResult = data.result;
                        }
                    } catch (e) {
                        console.error('Parse error:', e);
                    }
                }
            }
        }
        
        // Return the final result
        if (finalResult) {
            return finalResult;
        } else {
            throw new Error('No result received from server');
        }
    }

    async uploadMultipleFiles(files) {
        const formData = new FormData();
        files.forEach(file => formData.append('files', file));

        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        return await response.json();
    }

    populateForm(data) {
        // Populate form fields with AI-extracted data (updated IDs)
        document.getElementById('kontrahent').value = data.kontrahent || '';
        document.getElementById('numer_faktury').value = data.numer_faktury || '';
        document.getElementById('data_wystawienia').value = data.data_faktury || '';
        document.getElementById('brutto').value = data.kwota_brutto || '';
        document.getElementById('kwota_netto').value = data.kwota_netto || '';
        document.getElementById('vat').value = data.vat || '';
        document.getElementById('nip').value = data.nip || '';
        document.getElementById('lokal').value = data.lokal || '';
        document.getElementById('kategoria').value = data.kategoria || '';
        document.getElementById('przedmiot').value = data.opis || '';
        document.getElementById('potwierdzenie').value = data.potwierdzenie || '';
        
        // Set default values if not provided
        if (data.typ_dokumentu) {
            document.getElementById('typ_dokumentu').value = data.typ_dokumentu;
        }
        if (data.status_platnosci) {
            document.getElementById('status_platnosci').value = data.status_platnosci;
        }
        if (data.waluta) {
            document.getElementById('waluta').value = data.waluta;
        }
    }

    async handleFormSubmit(e) {
        e.preventDefault();

        const formData = {
            typ_dokumentu: document.getElementById('typ_dokumentu').value,
            kontrahent: document.getElementById('kontrahent').value,
            numer_faktury: document.getElementById('numer_faktury').value,
            data_wystawienia: document.getElementById('data_wystawienia').value,
            termin_platnosci: document.getElementById('termin_platnosci').value,
            przedmiot: document.getElementById('przedmiot').value,
            kwota_netto: parseFloat(document.getElementById('kwota_netto').value) || 0,
            vat: parseFloat(document.getElementById('vat').value) || 0,
            kwota_brutto: parseFloat(document.getElementById('brutto').value) || 0,
            waluta: document.getElementById('waluta').value,
            nip: document.getElementById('nip').value,
            lokal: document.getElementById('lokal').value,
            kategoria: document.getElementById('kategoria').value,
            typ_kosztu: document.getElementById('typ_kosztu').value,
            status_platnosci: document.getElementById('status_platnosci').value,
            potwierdzenie: document.getElementById('potwierdzenie').value,
            numer_konta: document.getElementById('numer_konta').value,
            exchange_rate: document.getElementById('exchange_rate').value,
            filename: this.currentFile?.name
        };

        await this.saveInvoice(formData);
    }

    async saveInvoice(formData, ignoreDuplicates = false) {
        if (ignoreDuplicates) {
            formData.ignore_duplicates = true;
        }

        try {
            this.setFormLoading(true);
            
            const response = await fetch('/save_v105', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(formData)
            });

            const result = await response.json();
            
            if (result.success) {
                this.showNotification('success', `Faktura zapisana pomyślnie! LP: ${result.lp_number}`);
                // Keep form visible for potential new upload
                // User can click "Nowy upload" button to reset
            } else if (result.show_duplicates_modal && result.duplicates) {
                // Show duplicates modal
                this.showDuplicatesModal(result.duplicates, formData);
            } else {
                this.showNotification('error', result.error || 'Błąd podczas zapisu');
            }
        } catch (error) {
            this.showNotification('error', `Błąd: ${error.message}`);
        } finally {
            this.setFormLoading(false);
        }
    }

    showDuplicatesModal(duplicates, formData) {
        // Create modal if it doesn't exist
        let modal = document.getElementById('duplicatesModal');
        if (!modal) {
            modal = this.createDuplicatesModal();
        }

        // Populate duplicates list
        const duplicatesList = modal.querySelector('#duplicatesList');
        duplicatesList.innerHTML = '';
        
        duplicates.forEach(dup => {
            const item = document.createElement('div');
            item.className = 'duplicate-item mb-2 p-2 border rounded';
            item.innerHTML = `
                <strong>LP ${dup.lp_number}</strong> - ${dup.kontrahent}<br>
                <small>Numer: ${dup.numer_faktury} | Data: ${dup.data_wystawienia} | Kwota: ${dup.kwota_brutto} zł</small>
            `;
            duplicatesList.appendChild(item);
        });

        // Store form data for later use
        this.pendingFormData = formData;

        // Show modal
        modal.style.display = 'block';
    }

    createDuplicatesModal() {
        const modal = document.createElement('div');
        modal.id = 'duplicatesModal';
        modal.className = 'modal';
        modal.style.cssText = 'display: none; position: fixed; z-index: 1050; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.5);';
        
        modal.innerHTML = `
            <div class="modal-dialog modal-lg" style="margin: 5% auto; max-width: 600px;">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">⚠️ Wykryto podobne faktury</h5>
                    </div>
                    <div class="modal-body">
                        <div class="alert alert-warning">
                            <strong>Uwaga!</strong> Znaleziono faktury, które mogą być duplikatami:
                        </div>
                        <div id="duplicatesList"></div>
                        <div class="alert alert-info mt-3">
                            <strong>Co chcesz zrobić?</strong><br>
                            • <strong>Anuluj</strong> - wróć do edycji faktury<br>
                            • <strong>Ignoruj i zapisz</strong> - zapisz pomimo duplikatów
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" onclick="window.uploadManager.closeDuplicatesModal(false)">
                            <i class="fas fa-times me-1"></i>Anuluj
                        </button>
                        <button type="button" class="btn btn-warning" onclick="window.uploadManager.closeDuplicatesModal(true)">
                            <i class="fas fa-exclamation-triangle me-1"></i>Ignoruj i zapisz
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        return modal;
    }

    closeDuplicatesModal(forceSave) {
        const modal = document.getElementById('duplicatesModal');
        if (modal) {
            modal.style.display = 'none';
        }
        
        if (forceSave && this.pendingFormData) {
            console.log('💾 Ignoruj duplikaty i zapisz - kontynuuję zapis');
            this.saveInvoice(this.pendingFormData, true);
        }
        
        this.pendingFormData = null;
    }

    showProgress(text) {
        this.progressSection.classList.remove('d-none');
        this.progressText.textContent = text;
        this.progressBar.style.width = '0%';
        
        // Real progress will be updated by updateProgress
    }
    
    updateProgress(progress, stage) {
        if (this.progressBar) {
            this.progressBar.style.width = `${progress}%`;
        }
        if (this.progressText && stage) {
            this.progressText.textContent = stage;
        }
    }

    hideProgress() {
        this.progressBar.style.width = '100%';
        setTimeout(() => {
            this.progressSection.classList.add('d-none');
            this.progressBar.style.width = '0%';
        }, 500);
    }

    showFormAndPreview() {
        console.log('🎯 showFormAndPreview called');
        console.log('📋 Elements:', {
            uploadSection: this.uploadSection,
            formContainer: this.formContainer
        });
        
        if (!this.uploadSection || !this.formContainer) {
            console.error('❌ Missing required elements!');
            return;
        }
        
        // Hide upload section
        this.uploadSection.style.display = 'none';
        
        // Show form container
        this.formContainer.style.display = 'block';
        this.formContainer.classList.add('slide-in');
    }

    hideFormAndPreview() {
        if (this.formContainer) {
            this.formContainer.style.display = 'none';
        }
        this.uploadSection.style.display = 'block';
    }
    
    resetToUpload() {
        this.hideFormAndPreview();
        this.clearForm();
        this.resetUploadZones();
        this.clearPreview();
    }

    clearForm() {
        this.invoiceForm.reset();
        this.currentFile = null;
        // Reset payment status visibility
        if (typeof handleStatusPlatnosciChange === 'function') {
            handleStatusPlatnosciChange();
        }
    }

    setFormLoading(loading) {
        const submitBtn = this.invoiceForm.querySelector('button[type="submit"]');
        if (loading) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Zapisywanie...';
        } else {
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i class="fas fa-save me-1"></i>Zapisz fakturę';
        }
    }

    showSuccess(zone, message) {
        this.showZoneMessage(zone, message, 'success');
    }

    showError(zone, message) {
        this.showZoneMessage(zone, message, 'error');
    }

    showZoneMessage(zone, message, type) {
        zone.classList.remove('success', 'error');
        zone.classList.add(type);
        
        const content = zone.querySelector('.upload-content');
        const originalContent = content.innerHTML;
        
        const icon = type === 'success' ? 'fas fa-check-circle' : 'fas fa-exclamation-triangle';
        content.innerHTML = `
            <i class="${icon} fa-3x text-${type === 'success' ? 'success' : 'danger'} mb-3"></i>
            <p class="text-${type === 'success' ? 'success' : 'danger'}">${message}</p>
        `;
        
        setTimeout(() => {
            zone.classList.remove('success', 'error');
            content.innerHTML = originalContent;
        }, 3000);
    }

    resetUploadZones() {
        this.singleUploadZone.classList.remove('success', 'error');
        this.multipleUploadZone.classList.remove('success', 'error');
        // No need to reset input values as they are created dynamically
    }

    showNotification(type, message) {
        // Create toast notification
        const toast = document.createElement('div');
        toast.className = `alert alert-${type === 'success' ? 'success' : 'danger'} position-fixed`;
        toast.style.cssText = 'top: 20px; right: 20px; z-index: 1050; min-width: 300px;';
        toast.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check' : 'exclamation-triangle'} me-2"></i>
            ${message}
            <button type="button" class="btn-close" aria-label="Close"></button>
        `;
        
        document.body.appendChild(toast);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 5000);
        
        // Manual close
        toast.querySelector('.btn-close').addEventListener('click', () => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        });
    }
    
    loadPreview(filename) {
        if (!filename) return;
        
        console.log('🖼️ Loading preview for:', filename);
        
        // Hide placeholder
        this.previewPlaceholder.style.display = 'none';
        
        // Determine file type
        const extension = filename.split('.').pop().toLowerCase();
        
        if (extension === 'pdf') {
            // Show PDF in iframe
            this.previewFrame.src = `/uploads/${filename}`;
            this.previewFrame.style.display = 'block';
            this.previewImage.style.display = 'none';
        } else if (['jpg', 'jpeg', 'png', 'heic'].includes(extension)) {
            // Show image
            this.previewImage.src = `/uploads/${filename}`;
            this.previewImage.style.display = 'block';
            this.previewFrame.style.display = 'none';
        }
    }
    
    clearPreview() {
        this.previewFrame.style.display = 'none';
        this.previewImage.style.display = 'none';
        this.previewPlaceholder.style.display = 'block';
        this.previewFrame.src = '';
        this.previewImage.src = '';
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.uploadManager = new UploadManager();
});