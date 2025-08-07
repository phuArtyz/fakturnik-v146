/**
 * Multipage Manager - UI do zarządzania stronami faktur
 * Integruje się z upload.js
 */

class MultipageManager {
    constructor() {
        this.currentAnalysis = null;
        this.selectedGroups = [];
        this.init();
    }

    init() {
        this.createMultipageModal();
        console.log('✅ MultipageManager initialized');
        // Check if Bootstrap is available        if (typeof bootstrap === "undefined") {            console.error("❌ Bootstrap is not loaded!");        } else {            console.log("✅ Bootstrap is available");        }
    }

    createMultipageModal() {
        const modalHTML = `
        <div class="modal fade" id="multipageModal" tabindex="-1" aria-hidden="true" style="z-index: 1060;">
            <div class="modal-dialog modal-xl">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">
                            <i class="fas fa-copy me-2"></i>
                            Zarządzanie stronami dokumentu
                        </h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div id="multipageContent">
                            <div class="text-center">
                                <div class="spinner-border text-primary" role="status"></div>
                                <p class="mt-2">Analizowanie stron...</p>
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">
                            Anuluj
                        </button>
                        <button type="button" class="btn btn-primary" id="processMultipageBtn" disabled>
                            <i class="fas fa-check me-2"></i>
                            Przetwórz dokumenty
                        </button>
                    </div>
                </div>
            </div>
        </div>`;

        // Add modal to body if it doesn't exist
        if (!document.getElementById('multipageModal')) {
            document.body.insertAdjacentHTML('beforeend', modalHTML);
        }

        // Attach event listeners
        document.getElementById('processMultipageBtn').addEventListener('click', () => {
            this.processWithSelectedOptions();
        });
    }

    async analyzeFile(file) {
        try {
            const formData = new FormData();
            formData.append('file', file);

            const response = await fetch('/api/multipage/analyze', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();
            
            if (!result.success) {
                throw new Error(result.error || 'Błąd analizy pliku');
            }

            this.currentAnalysis = result;
            return result;

        } catch (error) {
            console.error('❌ Error analyzing file:', error);
            throw error;
        }
    }

        showMultipageInterface(analysis) {
        console.log("🔍 showMultipageInterface called with:", analysis);
        
        // Safe modal creation with fallback
        let modal;
        
        try {
            if (typeof bootstrap !== "undefined") {
                modal = new bootstrap.Modal(document.getElementById("multipageModal"));
                console.log("✅ Bootstrap modal created successfully");
            } else {
                console.error("❌ Bootstrap not available, using fallback");
                // Fallback: continue with normal upload
                if (window.currentUploadFile) {
                    window.continueNormalUpload(window.currentUploadFile);
                }
                return;
            }
        } catch (e) {
            console.error("❌ Failed to create Bootstrap modal:", e);
            // Fallback: continue with normal upload
            if (window.currentUploadFile) {
                window.continueNormalUpload(window.currentUploadFile);
            }
            return;
        }
        
        const content = document.getElementById('multipageContent');
        console.log("📋 Modal element found:", document.getElementById("multipageModal"));

        // Generate interface based on analysis
        content.innerHTML = this.generateMultipageUI(analysis);
        
        // Attach page-specific event listeners
        this.attachPageEventListeners();
        
        // Show modal only if it was successfully created
        if (modal) {
            modal.show();
        }
    }


    generateMultipageUI(analysis) {
        const { pages, groups, is_multipage, recommendation } = analysis;

        let html = `
        <div class="multipage-analysis">
            <div class="alert ${is_multipage ? 'alert-info' : 'alert-warning'}" role="alert">
                <h6><i class="fas ${is_multipage ? 'fa-link' : 'fa-unlink'} me-2"></i>
                Analiza dokumentu</h6>
                <p class="mb-1">
                    Wykryto: <strong>${pages.length} ${pages.length === 1 ? 'stronę' : pages.length < 5 ? 'strony' : 'stron'}</strong>
                </p>
                <p class="mb-0">
                    ${is_multipage ? 
                        `✅ Strony należą do <strong>jednej faktury</strong> - zalecane łączenie` : 
                        `⚠️ Wykryto <strong>osobne dokumenty</strong> - zalecane przetwarzanie oddzielnie`
                    }
                </p>
            </div>

            <div class="row">
                <div class="col-md-6">
                    <h6><i class="fas fa-file-alt me-2"></i>Strony dokumentu</h6>
                    <div class="pages-list">
                        ${pages.map(page => this.generatePageCard(page)).join('')}
                    </div>
                </div>
                
                <div class="col-md-6">
                    <h6><i class="fas fa-object-group me-2"></i>Grupowanie</h6>
                    <div class="groups-section">
                        ${this.generateGroupsSection(groups, pages)}
                    </div>
                </div>
            </div>

            <div class="mt-4">
                <h6><i class="fas fa-cogs me-2"></i>Opcje przetwarzania</h6>
                <div class="processing-options">
                    ${this.generateProcessingOptions(is_multipage, recommendation)}
                </div>
            </div>
        </div>`;

        return html;
    }

    generatePageCard(page) {
        const hasData = page.has_financial_data;
        const invoiceNum = page.invoice_number || 'Brak numeru';
        const date = page.issue_date || 'Brak daty';

        return `
        <div class="page-card mb-2 p-3 border rounded ${hasData ? 'border-success' : 'border-secondary'}" 
             data-page="${page.page_number}">
            <div class="d-flex justify-content-between align-items-start">
                <div>
                    <strong>Strona ${page.page_number}</strong>
                    ${hasData ? '<span class="badge bg-success ms-2">Dane finansowe</span>' : ''}
                    ${page.page_info ? `<span class="badge bg-info ms-1">${page.page_info}</span>` : ''}
                </div>
                <div class="form-check">
                    <input class="form-check-input page-select" type="checkbox" 
                           id="page${page.page_number}" data-page="${page.page_number}">
                </div>
            </div>
            
            <div class="mt-2 text-muted small">
                <div><strong>Faktura:</strong> ${invoiceNum}</div>
                <div><strong>Data:</strong> ${date}</div>
                ${page.company_name ? `<div><strong>Firma:</strong> ${page.company_name}</div>` : ''}
            </div>
            
            <div class="mt-2">
                <button class="btn btn-sm btn-outline-primary preview-page" 
                        data-page="${page.page_number}">
                    <i class="fas fa-eye me-1"></i>Podgląd
                </button>
            </div>
            
            <div class="collapse mt-2" id="preview${page.page_number}">
                <div class="card card-body bg-light">
                    <small class="text-muted">${page.text_preview}</small>
                </div>
            </div>
        </div>`;
    }

    generateGroupsSection(groups, pages) {
        if (groups.length === 0) {
            return '<p class="text-muted">Brak wykrytych grup - każda strona będzie przetwarzana osobno.</p>';
        }

        return groups.map((group, index) => `
        <div class="group-card mb-3 p-3 border border-primary rounded">
            <div class="d-flex justify-content-between align-items-center">
                <h6 class="mb-0">
                    <i class="fas fa-layer-group me-2"></i>
                    Grupa ${index + 1}: Strony ${group.pages.join(', ')}
                </h6>
                <div class="form-check form-switch">
                    <input class="form-check-input group-merge" type="checkbox" 
                           id="merge${index}" data-group="${index}" checked>
                    <label class="form-check-label" for="merge${index}">
                        Połącz
                    </label>
                </div>
            </div>
            
            <div class="mt-2 text-muted small">
                <div><strong>Faktura:</strong> ${group.invoice_number || 'Brak numeru'}</div>
                <div><strong>Data:</strong> ${group.issue_date || 'Brak daty'}</div>
                ${group.company_name ? `<div><strong>Firma:</strong> ${group.company_name}</div>` : ''}
            </div>
        </div>`).join('');
    }

    generateProcessingOptions(is_multipage, recommendation) {
        return `
        <div class="row">
            <div class="col-md-6">
                <div class="form-check">
                    <input class="form-check-input" type="radio" name="processingMode" 
                           id="autoMode" value="auto" ${recommendation === 'merge' ? 'checked' : ''}>
                    <label class="form-check-label" for="autoMode">
                        <strong>🤖 Automatyczne</strong><br>
                        <small class="text-muted">Użyj zalecanych ustawień systemu</small>
                    </label>
                </div>
            </div>
            <div class="col-md-6">
                <div class="form-check">
                    <input class="form-check-input" type="radio" name="processingMode" 
                           id="manualMode" value="manual" ${recommendation !== 'merge' ? 'checked' : ''}>
                    <label class="form-check-label" for="manualMode">
                        <strong>✋ Ręczne</strong><br>
                        <small class="text-muted">Dostosuj grupowanie powyżej</small>
                    </label>
                </div>
            </div>
        </div>

        <div class="mt-3 processing-summary p-3 bg-light rounded">
            <h6>📋 Podsumowanie przetwarzania:</h6>
            <div id="processingSummary" class="text-muted">
                Wybierz opcje powyżej aby zobaczyć podsumowanie
            </div>
        </div>`;
    }

    attachPageEventListeners() {
        // Preview buttons
        document.querySelectorAll('.preview-page').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const pageNum = e.target.dataset.page;
                this.togglePagePreview(pageNum);
            });
        });

        // Group merge switches
        document.querySelectorAll('.group-merge').forEach(toggle => {
            toggle.addEventListener('change', () => {
                this.updateProcessingSummary();
                this.updateProcessButton();
            });
        });

        // Processing mode radios
        document.querySelectorAll('input[name="processingMode"]').forEach(radio => {
            radio.addEventListener('change', () => {
                this.updateProcessingSummary();
                this.updateProcessButton();
            });
        });

        // Initialize summary
        this.updateProcessingSummary();
        this.updateProcessButton();
    }

    togglePagePreview(pageNum) {
        const preview = document.getElementById(`preview${pageNum}`);
        const btn = document.querySelector(`[data-page="${pageNum}"].preview-page`);
        
        if (preview.classList.contains('show')) {
            preview.classList.remove('show');
            btn.innerHTML = '<i class="fas fa-eye me-1"></i>Podgląd';
        } else {
            preview.classList.add('show');
            btn.innerHTML = '<i class="fas fa-eye-slash me-1"></i>Ukryj';
        }
    }

    updateProcessingSummary() {
        const summaryDiv = document.getElementById('processingSummary');
        const mode = document.querySelector('input[name="processingMode"]:checked')?.value;
        
        if (mode === 'auto') {
            const recommendation = this.currentAnalysis.recommendation;
            summaryDiv.innerHTML = recommendation === 'merge' ? 
                '🔗 Wszystkie strony zostaną połączone w jeden dokument' :
                '📄 Każda strona zostanie przetworzona jako osobny dokument';
        } else {
            // Manual mode - count selected groups
            const mergeToggles = document.querySelectorAll('.group-merge:checked');
            const separateCount = this.currentAnalysis.pages.length - mergeToggles.length;
            
            summaryDiv.innerHTML = `
                🔗 Połączone grupy: ${mergeToggles.length}<br>
                📄 Osobne dokumenty: ${separateCount}
            `;
        }
    }

    updateProcessButton() {
        const btn = document.getElementById('processMultipageBtn');
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-check me-2"></i>Przetwórz dokumenty';
    }

    async processWithSelectedOptions() {
        try {
            const btn = document.getElementById('processMultipageBtn');
            btn.disabled = true;
            btn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Przetwarzanie...';

            const mode = document.querySelector('input[name="processingMode"]:checked')?.value;
            
            if (mode === 'auto') {
                // Use automatic recommendation
                this.processAutomatic();
            } else {
                // Use manual settings
                this.processManual();
            }

        } catch (error) {
            console.error('❌ Error processing:', error);
            this.showError('Błąd podczas przetwarzania: ' + error.message);
        }
    }

    processAutomatic() {
        // Close modal and continue with normal upload process
        bootstrap.Modal.getInstance(document.getElementById('multipageModal')).hide();
        
        // Trigger normal upload flow
        if (window.currentUploadFile) {
            window.continueNormalUpload(window.currentUploadFile);
        }
    }

    processManual() {
        // This would implement custom processing based on user selections
        // For now, fall back to automatic
        this.processAutomatic();
    }

    showError(message) {
        const content = document.getElementById('multipageContent');
        content.innerHTML = `
        <div class="alert alert-danger" role="alert">
            <h6><i class="fas fa-exclamation-triangle me-2"></i>Błąd</h6>
            <p class="mb-0">${message}</p>
        </div>`;
    }

    // Public method to check if file needs multipage analysis
    async checkMultipage(file) {
        if (!file.type.includes('pdf') || file.size < 1000) {
            return false; // Skip analysis for non-PDF or very small files
        }

        try {
            const analysis = await this.analyzeFile(file);
            
            // Show multipage interface if there are multiple pages OR multiple documents detected
            if (analysis.total_pages > 1) {
                this.showMultipageInterface(analysis);
                return true; // Indicates that multipage interface was shown
            }
            
            return false; // Single page, continue normal flow
            
        } catch (error) {
            console.error('❌ Multipage check failed:', error);
            return false; // Continue normal flow on error
        }
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.multipageManager = new MultipageManager();
});