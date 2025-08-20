/**
 * 🚀 ELEGANT SAVE MODAL - Professional invoice saving with progress tracking
 * Replaces browser confirm() dialogs with elegant modal matching dropzone design
 */

class ElegantSaveModal {
    constructor() {
        this.modal = null;
        this.isVisible = false;
        this.currentStep = 0;
        this.totalSteps = 4;
        this.steps = [
            { name: 'local_db', label: 'Zapisywanie do bazy lokalnej', icon: '💾' },
            { name: 'google_sheets', label: 'Zapisywanie do Google Sheets', icon: '📊' },
            { name: 'google_drive', label: 'Przesyłanie do Google Drive', icon: '☁️' },
            { name: 'saldeo', label: 'Wysyłanie do Saldeo', icon: '📤', optional: true }
        ];
        this.init();
    }

    init() {
        this.createModal();
        this.attachStyles();
    }

    createModal() {
        // Remove existing modal if it exists
        const existingModal = document.getElementById('elegantSaveModal');
        if (existingModal) {
            existingModal.remove();
        }

        // Create modal structure
        const modalHTML = `
            <div id="elegantSaveModal" class="elegant-save-modal" style="display: none;">
                <div class="elegant-save-backdrop"></div>
                <div class="elegant-save-container">
                    <div class="elegant-save-header">
                        <div class="save-title">
                            <span class="save-icon">💾</span>
                            <span class="save-text">Zapisywanie faktury</span>
                        </div>
                        <div class="save-subtitle">Proszę czekać, przetwarzam Twoją fakturę...</div>
                    </div>

                    <div class="elegant-save-content">
                        <!-- Progress Bar -->
                        <div class="progress-container">
                            <div class="progress-bar">
                                <div class="progress-fill" id="progressFill"></div>
                            </div>
                            <div class="progress-text">
                                <span id="progressPercent">0%</span>
                                <span id="progressStatus">Przygotowywanie...</span>
                            </div>
                        </div>

                        <!-- Steps Indicator -->
                        <div class="steps-container" id="stepsContainer">
                            ${this.steps.map((step, index) => `
                                <div class="step-item" id="step_${step.name}" data-step="${index}">
                                    <div class="step-icon">${step.icon}</div>
                                    <div class="step-label">${step.label}</div>
                                    <div class="step-status">
                                        <div class="step-spinner"></div>
                                        <div class="step-check">✓</div>
                                        <div class="step-error">✗</div>
                                    </div>
                                </div>
                            `).join('')}
                        </div>

                        <!-- Result Section -->
                        <div class="result-section" id="resultSection" style="display: none;">
                            <div class="result-icon" id="resultIcon">✅</div>
                            <div class="result-message" id="resultMessage">Faktura zapisana pomyślnie!</div>
                            <div class="result-details" id="resultDetails"></div>
                        </div>

                        <!-- Action Buttons -->
                        <div class="action-buttons" id="actionButtons" style="display: none;">
                            <button class="action-btn primary" id="viewTableBtn">
                                <span class="btn-icon">📊</span>
                                Zobacz tabelę
                            </button>
                            <button class="action-btn secondary" id="viewDropzoneBtn">
                                <span class="btn-icon">📁</span>
                                Zobacz dropzone
                            </button>
                        </div>

                        <!-- Error Section -->
                        <div class="error-section" id="errorSection" style="display: none;">
                            <div class="error-icon">❌</div>
                            <div class="error-message" id="errorMessage">Wystąpił błąd podczas zapisywania</div>
                            <div class="error-details" id="errorDetails"></div>
                            <button class="action-btn retry" id="retryBtn">
                                <span class="btn-icon">🔄</span>
                                Spróbuj ponownie
                            </button>
                        </div>

                        <!-- 🎯 USER SPEC: Duplicate Section with proper buttons -->
                        <div class="duplicate-section" id="duplicateSection" style="display: none;">
                            <div class="duplicate-icon">⚠️</div>
                            <div class="duplicate-message" id="duplicateMessage">Znaleziono podobne faktury</div>
                            <div class="duplicate-details" id="duplicateDetails"></div>
                            <div class="duplicate-comparison" id="duplicateComparison"></div>
                            <div class="duplicate-buttons">
                                <button class="action-btn continue-edit" id="continueEditBtn">
                                    <span class="btn-icon">✏️</span>
                                    Kontynuuj edycję
                                </button>
                                <button class="action-btn confirm-duplicate" id="confirmDuplicateBtn">
                                    <span class="btn-icon">🚫</span>
                                    To duplikat - nie zapisuj
                                </button>
                                <button class="action-btn save-anyway" id="saveAnywayBtn">
                                    <span class="btn-icon">💾</span>
                                    Zapisz mimo duplikatu
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', modalHTML);
        this.modal = document.getElementById('elegantSaveModal');
        this.attachEventListeners();
    }

    attachStyles() {
        const styleId = 'elegantSaveModalStyles';
        if (document.getElementById(styleId)) return;

        const styles = `
            <style id="${styleId}">
                .elegant-save-modal {
                    position: fixed;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    z-index: 10000;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    opacity: 0;
                    visibility: hidden;
                    transition: all 0.3s ease;
                }

                .elegant-save-modal.visible {
                    opacity: 1;
                    visibility: visible;
                }

                .elegant-save-backdrop {
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background: rgba(0, 0, 0, 0.6);
                    backdrop-filter: blur(4px);
                }

                .elegant-save-container {
                    position: relative;
                    background: white;
                    border-radius: 16px;
                    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
                    max-width: 600px;
                    width: 90%;
                    max-height: 90vh;
                    overflow: hidden;
                    display: flex;
                    flex-direction: column;
                    transform: translateY(20px);
                    transition: transform 0.3s ease;
                }

                .elegant-save-modal.visible .elegant-save-container {
                    transform: translateY(0);
                }

                .elegant-save-header {
                    background: linear-gradient(135deg, #AFD117 0%, #A9C81E 100%);
                    color: white;
                    padding: 18px 20px;
                    text-align: center;
                    border-radius: 8px 8px 0 0;
                }

                .save-title {
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 8px;
                    font-size: 16px;
                    font-weight: 600;
                    margin-bottom: 4px;
                    font-family: 'TransformaSans', -apple-system, BlinkMacSystemFont, sans-serif;
                }

                .save-icon {
                    font-size: 18px;
                }

                .save-subtitle {
                    font-size: 12px;
                    opacity: 0.9;
                    font-weight: 400;
                    font-family: 'TransformaSans', -apple-system, BlinkMacSystemFont, sans-serif;
                }

                .elegant-save-content {
                    padding: 20px;
                    flex: 1;
                    overflow-y: auto;
                    max-height: calc(90vh - 100px);
                }

                .progress-container {
                    margin-bottom: 32px;
                }

                .progress-bar {
                    background: #f0f0f0;
                    border-radius: 8px;
                    height: 8px;
                    overflow: hidden;
                    margin-bottom: 12px;
                }

                .progress-fill {
                    background: linear-gradient(90deg, #AFD117 0%, #8BC34A 100%);
                    height: 100%;
                    width: 0%;
                    transition: width 0.6s ease;
                    border-radius: 8px;
                }

                .progress-text {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    font-size: 12px;
                    font-family: 'TransformaSans', -apple-system, BlinkMacSystemFont, sans-serif;
                }

                #progressPercent {
                    font-weight: 600;
                    color: #AFD117;
                }

                #progressStatus {
                    color: #666;
                }

                .steps-container {
                    display: flex;
                    flex-direction: column;
                    gap: 16px;
                    margin-bottom: 32px;
                }

                .step-item {
                    display: flex;
                    align-items: center;
                    gap: 16px;
                    padding: 12px 16px;
                    background: #f8f9fa;
                    border-radius: 8px;
                    transition: all 0.3s ease;
                }

                .step-item.active {
                    background: #e8f5e8;
                    border: 1px solid #AFD117;
                }

                .step-item.completed {
                    background: #d4edda;
                }

                .step-item.error {
                    background: #f8d7da;
                    border: 1px solid #dc3545;
                }

                .step-icon {
                    font-size: 20px;
                    width: 24px;
                    text-align: center;
                }

                .step-label {
                    flex: 1;
                    font-weight: 500;
                    color: #333;
                }

                .step-status {
                    position: relative;
                    width: 24px;
                    height: 24px;
                }

                .step-spinner,
                .step-check,
                .step-error {
                    position: absolute;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    opacity: 0;
                    transition: opacity 0.3s ease;
                }

                .step-spinner {
                    border: 2px solid #f3f3f3;
                    border-top: 2px solid #AFD117;
                    border-radius: 50%;
                    animation: spin 1s linear infinite;
                }

                .step-item.active .step-spinner {
                    opacity: 1;
                }

                .step-check {
                    color: #28a745;
                    font-weight: bold;
                    font-size: 16px;
                }

                .step-item.completed .step-check {
                    opacity: 1;
                }

                .step-error {
                    color: #dc3545;
                    font-weight: bold;
                    font-size: 16px;
                }

                .step-item.error .step-error {
                    opacity: 1;
                }

                @keyframes spin {
                    0% { transform: rotate(0deg); }
                    100% { transform: rotate(360deg); }
                }

                .result-section {
                    text-align: center;
                    padding: 24px 0;
                }

                .result-icon {
                    font-size: 48px;
                    margin-bottom: 16px;
                }

                .result-message {
                    font-size: 18px;
                    font-weight: 600;
                    color: #333;
                    margin-bottom: 12px;
                }

                .result-details {
                    font-size: 14px;
                    color: #666;
                    line-height: 1.5;
                }

                .action-buttons {
                    display: flex;
                    gap: 12px;
                    justify-content: center;
                    margin-top: 24px;
                }

                .action-btn {
                    display: flex;
                    align-items: center;
                    gap: 8px;
                    padding: 12px 20px;
                    border: none;
                    border-radius: 8px;
                    font-weight: 500;
                    cursor: pointer;
                    transition: all 0.3s ease;
                    text-decoration: none;
                }

                .action-btn.primary {
                    background: #AFD117;
                    color: white;
                }

                .action-btn.primary:hover {
                    background: #9bc115;
                    transform: translateY(-1px);
                }

                .action-btn.secondary {
                    background: #6c757d;
                    color: white;
                }

                .action-btn.secondary:hover {
                    background: #5a6268;
                    transform: translateY(-1px);
                }

                .action-btn.retry {
                    background: #007bff;
                    color: white;
                }

                .action-btn.retry:hover {
                    background: #0056b3;
                    transform: translateY(-1px);
                }

                .error-section {
                    text-align: center;
                    padding: 24px 0;
                }

                .error-icon {
                    font-size: 48px;
                    margin-bottom: 16px;
                }

                .error-message {
                    font-size: 18px;
                    font-weight: 600;
                    color: #dc3545;
                    margin-bottom: 12px;
                }

                .error-details {
                    font-size: 14px;
                    color: #666;
                    line-height: 1.5;
                    margin-bottom: 20px;
                }

                /* 🎯 USER SPEC: Duplicate Section Styles */
                .duplicate-section {
                    text-align: center;
                    padding: 24px 0;
                }

                .duplicate-icon {
                    font-size: 48px;
                    margin-bottom: 16px;
                }

                .duplicate-message {
                    font-size: 18px;
                    font-weight: 600;
                    color: #ff6b35;
                    margin-bottom: 12px;
                }

                .duplicate-details {
                    font-size: 14px;
                    color: #666;
                    line-height: 1.5;
                    margin-bottom: 16px;
                }

                .duplicate-comparison {
                    background: #f8f9fa;
                    border-radius: 8px;
                    padding: 16px;
                    margin: 16px 0;
                    text-align: left;
                    font-size: 13px;
                    border: 1px solid #dee2e6;
                }

                .duplicate-buttons {
                    display: flex;
                    gap: 8px;
                    justify-content: center;
                    margin-top: 20px;
                    flex-wrap: wrap;
                }

                /* 🎯 USER SPEC: Compact brand color buttons */
                .action-btn.continue-edit {
                    background: #AFD117;  /* User's green brand color */
                    color: white;
                    border: 1px solid #AFD117;
                    padding: 10px 16px;
                    font-size: 14px;
                    min-width: 140px;
                    flex: 1;
                    max-width: 180px;
                }

                .action-btn.continue-edit:hover {
                    background: #9bc115;
                    border-color: #9bc115;
                    transform: translateY(-1px);
                }

                .action-btn.confirm-duplicate {
                    background: #F4C1E9;  /* User's pink brand color */
                    color: #143134;        /* Dark text on pink */
                    border: 1px solid #F4C1E9;
                    padding: 10px 16px;
                    font-size: 14px;
                    min-width: 140px;
                    flex: 1;
                    max-width: 180px;
                }

                .action-btn.confirm-duplicate:hover {
                    background: #f0a8db;
                    border-color: #f0a8db;
                    transform: translateY(-1px);
                }
                .action-btn.save-anyway {
                    background: #17a2b8;  /* Bootstrap info color */
                    color: white;
                    border: 1px solid #17a2b8;
                    padding: 10px 16px;
                    font-size: 14px;
                    min-width: 140px;
                    flex: 1;
                    max-width: 180px;
                }
                .action-btn.save-anyway:hover {
                    background: #138496;
                    border-color: #138496;
                    transform: translateY(-1px);
                }
            </style>
        `;

        document.head.insertAdjacentHTML('beforeend', styles);
    }

    attachEventListeners() {
        // Action buttons
        document.getElementById('viewTableBtn').addEventListener('click', () => {
            window.location.href = '/tabela/';
        });

        document.getElementById('viewDropzoneBtn').addEventListener('click', () => {
            window.location.href = '/dropzone';
        });

        document.getElementById('retryBtn').addEventListener('click', () => {
            this.hide();
            // Trigger save retry - this would need to be connected to the specific save function
        });

        // 🎯 USER SPEC: Duplicate modal buttons
        document.getElementById('continueEditBtn').addEventListener('click', () => {
            this.hide();
            // Return to editor for continued editing
        });

        document.getElementById('confirmDuplicateBtn').addEventListener('click', () => {
            // Save anyway, ignoring duplicate
            this.confirmDuplicate();
        });

        // 🎯 USER SPEC: "Save anyway" button event listener
        document.getElementById('saveAnywayBtn').addEventListener('click', () => {
            this.saveAnywayDespiteDuplicate();
        });

        // Close on backdrop click
        this.modal.querySelector('.elegant-save-backdrop').addEventListener('click', () => {
            if (this.currentStep === this.totalSteps) {
                this.hide();
            }
        });
    }

    show() {
        this.isVisible = true;
        this.currentStep = 0;
        this.modal.style.display = 'flex';
        this.resetProgress();
        
        // Trigger animation
        setTimeout(() => {
            this.modal.classList.add('visible');
        }, 10);
    }

    hide() {
        this.isVisible = false;
        this.modal.classList.remove('visible');
        
        setTimeout(() => {
            this.modal.style.display = 'none';
        }, 300);
    }

    resetProgress() {
        // Reset progress bar
        document.getElementById('progressFill').style.width = '0%';
        document.getElementById('progressPercent').textContent = '0%';
        document.getElementById('progressStatus').textContent = 'Przygotowywanie...';

        // Reset steps
        this.steps.forEach((step, index) => {
            const stepElement = document.getElementById(`step_${step.name}`);
            stepElement.classList.remove('active', 'completed', 'error');
        });

        // Hide sections
        document.getElementById('resultSection').style.display = 'none';
        document.getElementById('actionButtons').style.display = 'none';
        document.getElementById('errorSection').style.display = 'none';
        document.getElementById('duplicateSection').style.display = 'none';
        document.getElementById('stepsContainer').style.display = 'block';
    }

    updateProgress(stepName, status, message = '') {
        const stepIndex = this.steps.findIndex(step => step.name === stepName);
        if (stepIndex === -1) return;

        const stepElement = document.getElementById(`step_${stepName}`);
        
        // Remove all status classes
        stepElement.classList.remove('active', 'completed', 'error');
        
        // Add new status
        if (status === 'active') {
            stepElement.classList.add('active');
            this.currentStep = stepIndex;
        } else if (status === 'completed') {
            stepElement.classList.add('completed');
            this.currentStep = stepIndex + 1;
        } else if (status === 'error') {
            stepElement.classList.add('error');
        }

        // Update progress bar
        const progress = Math.min((this.currentStep / this.totalSteps) * 100, 100);
        document.getElementById('progressFill').style.width = `${progress}%`;
        document.getElementById('progressPercent').textContent = `${Math.round(progress)}%`;

        // Update status message
        if (message) {
            document.getElementById('progressStatus').textContent = message;
        }
    }

    showSuccess(result) {
        // Hide steps container
        document.getElementById('stepsContainer').style.display = 'none';
        
        // Show result section
        const resultSection = document.getElementById('resultSection');
        const resultMessage = document.getElementById('resultMessage');
        const resultDetails = document.getElementById('resultDetails');
        
        resultSection.style.display = 'block';
        resultMessage.textContent = result.message || 'Faktura zapisana pomyślnie!';
        
        // Build details
        let details = [];
        if (result.lp) details.push(`LP: ${result.lp}`);
        if (result.invoice_number) details.push(`Numer: ${result.invoice_number}`);
        if (result.processing_time) details.push(`Czas: ${result.processing_time}`);
        
        resultDetails.innerHTML = details.join(' • ');
        
        // Show action buttons
        document.getElementById('actionButtons').style.display = 'flex';
        
        // Update progress to 100%
        document.getElementById('progressFill').style.width = '100%';
        document.getElementById('progressPercent').textContent = '100%';
        document.getElementById('progressStatus').textContent = 'Zakończono!';
    }

    showError(error) {
        // Hide steps container
        document.getElementById('stepsContainer').style.display = 'none';
        
        // Show error section
        const errorSection = document.getElementById('errorSection');
        const errorMessage = document.getElementById('errorMessage');
        const errorDetails = document.getElementById('errorDetails');
        
        errorSection.style.display = 'block';
        errorMessage.textContent = error.message || 'Wystąpił błąd podczas zapisywania';
        
        if (error.details) {
            errorDetails.textContent = error.details;
        }
    }

    showDuplicate(duplicateData) {
        // Hide steps container
        document.getElementById('stepsContainer').style.display = 'none';
        
        // Show duplicate section
        const duplicateSection = document.getElementById('duplicateSection');
        const duplicateMessage = document.getElementById('duplicateMessage');
        const duplicateDetails = document.getElementById('duplicateDetails');
        const duplicateComparison = document.getElementById('duplicateComparison');
        
        duplicateSection.style.display = 'block';
        duplicateMessage.textContent = `Znaleziono ${duplicateData.duplicates?.length || 0} podobnych faktur`;
        
        // Build details
        let details = 'Porównaj dane poniżej i zdecyduj:';
        duplicateDetails.textContent = details;
        
        // Build comparison data with BOTH current and found invoices
        if (duplicateData.duplicates && duplicateData.duplicates.length > 0) {
            let comparisonHTML = '<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 12px 0; font-size: 13px;">';
            
            // Current invoice (left side)
            comparisonHTML += '<div style="background: #e8f5e8; padding: 10px; border-radius: 6px; border: 2px solid #AFD117;">';
            comparisonHTML += '<strong style="color: #AFD117; font-size: 12px;">📝 BIEŻĄCA FAKTURA:</strong><br>';
            comparisonHTML += `<small style="color: #666;">Ta, którą próbujesz zapisać</small><br><br>`;
            
            // Get current invoice data from duplicateData
            const current = duplicateData.currentInvoice || {};
            comparisonHTML += `<strong>Kontrahent:</strong><br>${current.kontrahent || 'N/A'}<br><br>`;
            comparisonHTML += `<strong>Numer:</strong> ${current.numer_faktury || 'N/A'}<br>`;
            comparisonHTML += `<strong>Kwota:</strong> ${current.kwota_brutto || '0'} zł<br>`;
            comparisonHTML += `<strong>Typ:</strong> ${current.typ || 'Faktura'}<br>`;
            comparisonHTML += '</div>';
            
            // Found duplicate (right side)
            const dup = duplicateData.duplicates[0];
            comparisonHTML += '<div style="background: #ffeaa7; padding: 10px; border-radius: 6px; border: 2px solid #ff6b35;">';
            comparisonHTML += '<strong style="color: #ff6b35; font-size: 12px;">⚠️ ZNALEZIONA W BAZIE:</strong><br>';
            comparisonHTML += `<small style="color: #666;">LP: ${dup.lp}</small><br><br>`;
            comparisonHTML += `<strong>Kontrahent:</strong><br>${dup.kontrahent || 'N/A'}<br><br>`;
            comparisonHTML += `<strong>Numer:</strong> ${dup.numer_faktury || 'N/A'}<br>`;
            comparisonHTML += `<strong>Kwota:</strong> ${dup.kwota_brutto || '0'} zł<br>`;
            comparisonHTML += `<strong>Typ:</strong> ${dup.typ || 'Faktura'}<br>`;
            comparisonHTML += '</div>';
            
            comparisonHTML += '</div>';
            duplicateComparison.innerHTML = comparisonHTML;
        }
        
        // Store duplicate data for confirmation
        this.duplicateData = duplicateData;
    }

    confirmDuplicate() {
        // 🎯 USER LOGIC: "Potwierdź duplikat" workflow depends on source
        const urlParams = new URLSearchParams(window.location.search);
        const source = urlParams.get('source');
        const fileId = urlParams.get('id');
        
        if (source === 'dropzone' && fileId) {
            // DROPZONE: Move file from processing → processed
            console.log('🎯 Dropzone duplicate confirmed - moving file to processed folder');
            
            fetch('/api/confirm-duplicate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    source: 'dropzone',
                    file_id: fileId.replace('dropzone_', ''),
                    action: 'move_to_processed'
                })
            })
            .then(response => response.json())
            .then(data => {
                this.hide();
                setTimeout(() => {
                    if (data.success) {
                        showAlert('Duplikat potwierdzony - plik przeniesiony do archiwum', 'info');
                        // Redirect to dropzone
                        window.location.href = '/dropzone';
                    } else {
                        showAlert('Błąd przenoszenia pliku: ' + (data.error || 'Unknown error'), 'error');
                    }
                }, 300);
            })
            .catch(error => {
                console.error('Error confirming duplicate:', error);
                this.hide();
                setTimeout(() => {
                    showAlert('Błąd połączenia z serwerem', 'error');
                }, 300);
            });
        } else {
            // REGULAR UPLOAD: Just don't save
            this.hide();
            setTimeout(() => {
                showAlert('Faktura nie została zapisana - potwierdzono duplikat', 'warning');
            }, 300);
        }
        
        console.log('🎯 User confirmed this is a duplicate');
    }

    saveAnywayDespiteDuplicate() {
        // 🎯 USER SPEC: "Save anyway" - proceed with save despite duplicate warning
        const urlParams = new URLSearchParams(window.location.search);
        const source = urlParams.get('source');
        const fileId = urlParams.get('id');
        
        if (source === 'dropzone' && fileId) {
            // DROPZONE: Force save the invoice to table
            console.log('🎯 Saving dropzone invoice despite duplicate warning');
            
            // Hide modal and proceed with normal save workflow
            this.hide();
            
            // Trigger the save process by calling the parent save function
            setTimeout(() => {
                // Check if there's a saveInvoice function in the parent scope
                if (typeof window.saveInvoice === 'function') {
                    window.saveInvoice(true); // true = force save despite duplicates
                } else if (typeof parent.saveInvoice === 'function') {
                    parent.saveInvoice(true);
                } else {
                    showAlert('Zapisuję mimo duplikatu...', 'info');
                    // Fallback: reload the page to continue editing
                    setTimeout(() => {
                        window.location.reload();
                    }, 1500);
                }
            }, 300);
        } else {
            // REGULAR UPLOAD: Force save
            this.hide();
            setTimeout(() => {
                showAlert('Zapisuję mimo duplikatu...', 'info');
                // Trigger save process
                if (typeof window.saveInvoice === 'function') {
                    window.saveInvoice(true);
                } else {
                    // Fallback: continue with form submission
                    const form = document.querySelector('form');
                    if (form) {
                        form.submit();
                    }
                }
            }, 300);
        }
        
        console.log('🎯 User chose to save anyway despite duplicate');
    }

    // Simulate save process (for demonstration)
    async simulateSave() {
        this.show();
        
        // Step 1: Local DB
        this.updateProgress('local_db', 'active', 'Zapisywanie do bazy lokalnej...');
        await this.delay(1000);
        this.updateProgress('local_db', 'completed', 'Zapisano do bazy lokalnej');
        
        // Step 2: Google Sheets
        this.updateProgress('google_sheets', 'active', 'Zapisywanie do Google Sheets...');
        await this.delay(1500);
        this.updateProgress('google_sheets', 'completed', 'Zapisano do Google Sheets');
        
        // Step 3: Google Drive
        this.updateProgress('google_drive', 'active', 'Przesyłanie do Google Drive...');
        await this.delay(2000);
        this.updateProgress('google_drive', 'completed', 'Przesłano do Google Drive');
        
        // Step 4: Saldeo (optional)
        this.updateProgress('saldeo', 'active', 'Wysyłanie do Saldeo...');
        await this.delay(1000);
        this.updateProgress('saldeo', 'completed', 'Wysłano do Saldeo');
        
        // Show success
        await this.delay(500);
        this.showSuccess({
            message: 'Faktura zapisana pomyślnie!',
            lp: '2025/001',
            invoice_number: 'FV/2025/001',
            processing_time: '4.2s'
        });
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// Initialize the modal system
window.elegantSaveModal = new ElegantSaveModal();

// Replace the existing confirm dialogs with elegant modal
window.showElegantSaveModal = function() {
    return window.elegantSaveModal.simulateSave();
};

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ElegantSaveModal;
}