/**
 * 🔧 SERENA + CONTEXT7 + REF: Complete Duplicate Modal Fix
 * Fixes: dimming, duplicate logic, user options
 */

// Global state for duplicate handling
window.duplicateModalState = {
    isOpen: false,
    currentDuplicates: [],
    currentInvoiceData: null,
    userDecision: null
};

/**
 * 🔧 SERENA FIX: Enhanced duplicate modal with user options
 */
function showDuplicatesModalEnhanced(duplicates, invoiceData, onDecision) {
    console.log('🔧 SERENA: Enhanced duplicate modal activated');
    
    // Store state
    window.duplicateModalState.isOpen = true;
    window.duplicateModalState.currentDuplicates = duplicates;
    window.duplicateModalState.currentInvoiceData = invoiceData;
    
    // Get or create modal
    let modal = document.getElementById('duplicatesModalEnhanced');
    if (!modal) {
        modal = createEnhancedDuplicateModal();
        document.body.appendChild(modal);
    }
    
    // Populate modal content
    populateDuplicateComparison(modal, duplicates, invoiceData);
    
    // Show modal with proper backdrop
    showModalWithBackdrop(modal, onDecision);
}

/**
 * Create enhanced duplicate modal structure
 */
function createEnhancedDuplicateModal() {
    const modal = document.createElement('div');
    modal.id = 'duplicatesModalEnhanced';
    modal.className = 'modal-duplicate-enhanced';
    modal.innerHTML = `
        <div class="modal-content-enhanced">
            <div class="modal-header-enhanced">
                <h3>⚠️ Możliwy duplikat wykryty</h3>
                <button class="close-btn" onclick="closeDuplicatesModalEnhanced('cancel')">×</button>
            </div>
            
            <div class="modal-body-enhanced" id="duplicateComparisonBody">
                <!-- Content will be populated dynamically -->
            </div>
            
            <div class="modal-footer-enhanced">
                <div class="decision-buttons">
                    <button class="btn btn-danger" onclick="closeDuplicatesModalEnhanced('ignore')">
                        🗑️ To duplikat - usuń
                    </button>
                    <button class="btn btn-success" onclick="closeDuplicatesModalEnhanced('save')">
                        ✅ To NIE duplikat - zapisz
                    </button>
                    <button class="btn btn-warning" onclick="closeDuplicatesModalEnhanced('edit')">
                        ✏️ Popraw dane
                    </button>
                    <button class="btn btn-secondary" onclick="closeDuplicatesModalEnhanced('cancel')">
                        ❌ Anuluj
                    </button>
                </div>
            </div>
        </div>
    `;
    
    // Add styles
    addEnhancedModalStyles();
    
    return modal;
}

/**
 * Populate duplicate comparison content
 */
function populateDuplicateComparison(modal, duplicates, invoiceData) {
    const body = modal.querySelector('#duplicateComparisonBody');
    
    // Find best match for comparison
    const bestMatch = duplicates[0];
    const isDifferentNumber = bestMatch.numer_faktury !== invoiceData.numer_faktury;
    
    // 🔧 SERENA: Smart duplicate classification
    let alertClass = 'alert-danger';
    let alertTitle = '🔴 Dokładny duplikat';
    let alertMessage = 'Ten sam NIP, numer faktury i kwota';
    
    if (isDifferentNumber) {
        // Different invoice number = NOT a duplicate (monthly recurring)
        alertClass = 'alert-warning';
        alertTitle = '🟡 Prawdopodobnie comiesięczna płatność';
        alertMessage = 'Ten sam kontrahent i kwota, ale INNY numer faktury - to prawdopodobnie nowa faktura';
    }
    
    body.innerHTML = `
        <div class="alert ${alertClass}">
            <h4>${alertTitle}</h4>
            <p>${alertMessage}</p>
        </div>
        
        <div class="comparison-grid">
            <div class="comparison-column">
                <h5>📄 Nowa faktura</h5>
                <table class="comparison-table">
                    <tr>
                        <td>Kontrahent:</td>
                        <td><strong>${invoiceData.kontrahent || '-'}</strong></td>
                    </tr>
                    <tr class="${invoiceData.numer_faktury !== bestMatch.numer_faktury ? 'highlight-diff' : ''}">
                        <td>Numer faktury:</td>
                        <td><strong>${invoiceData.numer_faktury || '-'}</strong></td>
                    </tr>
                    <tr>
                        <td>NIP:</td>
                        <td>${invoiceData.nip || '-'}</td>
                    </tr>
                    <tr>
                        <td>Kwota brutto:</td>
                        <td><strong>${invoiceData.kwota_brutto || 0} zł</strong></td>
                    </tr>
                    <tr>
                        <td>Data wystawienia:</td>
                        <td>${invoiceData.data_wystawienia || '-'}</td>
                    </tr>
                </table>
            </div>
            
            <div class="comparison-separator">vs</div>
            
            <div class="comparison-column">
                <h5>📂 Istniejąca faktura (LP: ${bestMatch.lp})</h5>
                <table class="comparison-table">
                    <tr>
                        <td>Kontrahent:</td>
                        <td><strong>${bestMatch.kontrahent || '-'}</strong></td>
                    </tr>
                    <tr class="${invoiceData.numer_faktury !== bestMatch.numer_faktury ? 'highlight-diff' : ''}">
                        <td>Numer faktury:</td>
                        <td><strong>${bestMatch.numer_faktury || '-'}</strong></td>
                    </tr>
                    <tr>
                        <td>NIP:</td>
                        <td>${bestMatch.nip || '-'}</td>
                    </tr>
                    <tr>
                        <td>Kwota brutto:</td>
                        <td><strong>${bestMatch.kwota_brutto || 0} zł</strong></td>
                    </tr>
                    <tr>
                        <td>Data wystawienia:</td>
                        <td>${bestMatch.data_wystawienia || '-'}</td>
                    </tr>
                </table>
            </div>
        </div>
        
        ${isDifferentNumber ? `
            <div class="alert alert-info mt-3">
                <strong>💡 Rekomendacja:</strong> Różne numery faktur sugerują, że to nowa faktura comiesięczna.
                Zalecamy kliknięcie <strong>"To NIE duplikat - zapisz"</strong>
            </div>
        ` : ''}
        
        <div class="duplicates-list mt-3">
            <h5>Wszystkie znalezione podobne faktury (${duplicates.length}):</h5>
            <ul>
                ${duplicates.slice(0, 5).map(dup => `
                    <li>
                        LP ${dup.lp}: ${dup.kontrahent} - ${dup.numer_faktury} 
                        (${dup.kwota_brutto} zł, ${dup.data_wystawienia})
                    </li>
                `).join('')}
            </ul>
        </div>
    `;
}

/**
 * Show modal with proper backdrop handling
 */
function showModalWithBackdrop(modal, onDecision) {
    // Create backdrop if not exists
    let backdrop = document.getElementById('modalBackdropEnhanced');
    if (!backdrop) {
        backdrop = document.createElement('div');
        backdrop.id = 'modalBackdropEnhanced';
        backdrop.className = 'modal-backdrop-enhanced';
        document.body.appendChild(backdrop);
    }
    
    // Store callback
    window.duplicateModalState.onDecision = onDecision;
    
    // Show backdrop and modal
    backdrop.style.display = 'block';
    modal.style.display = 'flex';
    
    // Prevent body scroll
    document.body.style.overflow = 'hidden';
    
    // Hide progress modal if visible
    const progressModal = document.getElementById('progressModal');
    if (progressModal) {
        progressModal.style.display = 'none';
    }
    
    // Clean any orphaned Bootstrap modals
    cleanOrphanedModals();
}

/**
 * 🔧 SERENA: Enhanced modal closing with complete cleanup
 */
function closeDuplicatesModalEnhanced(decision) {
    console.log('🔧 SERENA: Closing duplicate modal with decision:', decision);
    
    // Store decision
    window.duplicateModalState.userDecision = decision;
    
    // Get modal and backdrop
    const modal = document.getElementById('duplicatesModalEnhanced');
    const backdrop = document.getElementById('modalBackdropEnhanced');
    
    // Hide modal and backdrop
    if (modal) modal.style.display = 'none';
    if (backdrop) backdrop.style.display = 'none';
    
    // Restore body scroll
    document.body.style.overflow = '';
    document.body.classList.remove('modal-open');
    
    // Clean any orphaned elements
    cleanOrphanedModals();
    
    // Reset state
    window.duplicateModalState.isOpen = false;
    
    // Call decision callback
    if (window.duplicateModalState.onDecision) {
        window.duplicateModalState.onDecision(decision);
    }
    
    // Handle decision
    handleDuplicateDecision(decision);
}

/**
 * Handle user decision about duplicate
 */
function handleDuplicateDecision(decision) {
    console.log('🔧 SERENA: Processing decision:', decision);
    
    switch(decision) {
        case 'ignore':
            // Mark as duplicate and don't save
            console.log('🗑️ User confirmed: This is a duplicate - ignoring');
            showSuccessMessage('Faktura oznaczona jako duplikat...');
            
            // 🔧 SERENA FIX: For dropzone files, mark as duplicate via API
            const source = new URLSearchParams(window.location.search).get('source');
            if (source === 'dropzone') {
                const fileId = getDropzoneFileId();
                if (fileId) {
                    markDropzoneFileAsDuplicate(fileId);
                    return; // Don't redirect immediately, wait for API response
                }
            }
            
            // Reset form or redirect
            setTimeout(() => {
                window.location.href = '/tabela';
            }, 2000);
            break;
            
        case 'save':
            // User confirmed it's NOT a duplicate - continue with save
            console.log('✅ User confirmed: This is NOT a duplicate - saving');
            showSuccessMessage('Zapisywanie faktury...');
            // Continue with save by submitting form with flag
            continueWithSave();
            break;
            
        case 'edit':
            // Return to editor
            console.log('✏️ User wants to edit - returning to form');
            // Just close modal, user stays in editor
            break;
            
        case 'cancel':
            // User cancelled - do nothing
            console.log('❌ User cancelled duplicate check');
            break;
    }
}

/**
 * 🔧 SERENA: Get dropzone file ID from URL
 */
function getDropzoneFileId() {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    
    if (id && id.startsWith('dropzone_')) {
        // Extract file ID from dropzone_timestamp_fileId format
        const parts = id.split('_');
        if (parts.length >= 3) {
            return parts.slice(2).join('_'); // Get everything after dropzone_timestamp_
        }
    }
    
    return null;
}

/**
 * 🔧 SERENA: Mark dropzone file as duplicate via API
 */
async function markDropzoneFileAsDuplicate(fileId) {
    try {
        console.log('🗑️ SERENA: Marking dropzone file as duplicate:', fileId);
        
        const response = await fetch('/api/dropzone/mark-duplicate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                file_id: fileId
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            console.log('✅ SERENA: File marked as duplicate successfully');
            showSuccessMessage('✅ Faktura oznaczona jako duplikat i przeniesiona');
            
            // Redirect after successful marking
            setTimeout(() => {
                window.location.href = '/dropzone';
            }, 2000);
        } else {
            console.error('❌ SERENA: Failed to mark as duplicate:', result.error);
            showSuccessMessage('❌ Błąd oznaczania duplikatu: ' + result.error);
            
            // Still redirect but show error
            setTimeout(() => {
                window.location.href = '/dropzone';
            }, 3000);
        }
        
    } catch (error) {
        console.error('❌ SERENA: Error marking as duplicate:', error);
        showSuccessMessage('❌ Błąd sieci podczas oznaczania duplikatu');
        
        // Fallback redirect
        setTimeout(() => {
            window.location.href = '/dropzone';
        }, 3000);
    }
}

/**
 * Continue with save after user confirms it's not a duplicate
 */
function continueWithSave() {
    // Add flag to form to skip duplicate check
    const form = document.getElementById('invoiceForm');
    if (form) {
        // 🔧 NAPRAWKA: Usuń required z ukrytych pól żeby nie blokować submit (wszystkie metody ukrywania)
        const hiddenRequiredFields = form.querySelectorAll('input[required]');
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
                    console.log('🔧 duplicate-modal-fix COMPREHENSIVE: Usuwam required z ukrytego pola:', field.name, {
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
        
        // Add hidden field to skip duplicate check
        let skipField = document.getElementById('ignoreDuplicates');
        if (!skipField) {
            skipField = document.createElement('input');
            skipField.type = 'hidden';
            skipField.name = 'ignore_duplicates';
            skipField.id = 'ignoreDuplicates';
            skipField.value = 'true';
            form.appendChild(skipField);
        } else {
            skipField.value = 'true';
        }
        
        // Resubmit form
        form.dispatchEvent(new Event('submit', { cancelable: true }));
    }
}

/**
 * Clean orphaned modal elements
 */
function cleanOrphanedModals() {
    // Remove all Bootstrap modal backdrops
    document.querySelectorAll('.modal-backdrop').forEach(el => el.remove());
    
    // Remove modal-open class from body
    document.body.classList.remove('modal-open');
    
    // Reset any inline styles
    document.body.style.paddingRight = '';
    
    // Remove any aria-hidden attributes
    document.querySelectorAll('[aria-hidden="true"]').forEach(el => {
        el.removeAttribute('aria-hidden');
    });
}

/**
 * Show success message
 */
function showSuccessMessage(message) {
    // Remove any existing alerts
    document.querySelectorAll('.alert-floating').forEach(el => el.remove());
    
    const alert = document.createElement('div');
    alert.className = 'alert alert-success alert-floating';
    alert.innerHTML = `
        <strong>✅ ${message}</strong>
    `;
    
    document.body.appendChild(alert);
    
    setTimeout(() => {
        alert.remove();
    }, 3000);
}

/**
 * Add enhanced modal styles
 */
function addEnhancedModalStyles() {
    if (document.getElementById('enhancedModalStyles')) return;
    
    const styles = document.createElement('style');
    styles.id = 'enhancedModalStyles';
    styles.innerHTML = `
        .modal-duplicate-enhanced {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: 10000;
            align-items: center;
            justify-content: center;
        }
        
        .modal-backdrop-enhanced {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.5);
            z-index: 9999;
        }
        
        .modal-content-enhanced {
            background: white;
            border-radius: 8px;
            width: 90%;
            max-width: 900px;
            max-height: 90vh;
            overflow: auto;
            box-shadow: 0 5px 15px rgba(0,0,0,0.3);
        }
        
        .modal-header-enhanced {
            padding: 20px;
            border-bottom: 1px solid #dee2e6;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .modal-header-enhanced h3 {
            margin: 0;
            color: #143134;
        }
        
        .close-btn {
            background: none;
            border: none;
            font-size: 28px;
            cursor: pointer;
            color: #666;
        }
        
        .modal-body-enhanced {
            padding: 20px;
        }
        
        .comparison-grid {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            gap: 20px;
            margin: 20px 0;
        }
        
        .comparison-column {
            border: 1px solid #dee2e6;
            border-radius: 4px;
            padding: 15px;
            background: #f8f9fa;
        }
        
        .comparison-column h5 {
            margin-top: 0;
            color: #143134;
        }
        
        .comparison-table {
            width: 100%;
        }
        
        .comparison-table td {
            padding: 5px;
        }
        
        .comparison-table td:first-child {
            color: #666;
            width: 40%;
        }
        
        .highlight-diff {
            background-color: #ffeaa7;
            font-weight: bold;
        }
        
        .comparison-separator {
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
            color: #666;
        }
        
        .modal-footer-enhanced {
            padding: 20px;
            border-top: 1px solid #dee2e6;
        }
        
        .decision-buttons {
            display: flex;
            gap: 10px;
            justify-content: center;
        }
        
        .decision-buttons .btn {
            padding: 10px 20px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-weight: bold;
        }
        
        .btn-danger {
            background-color: #dc3545;
            color: white;
        }
        
        .btn-success {
            background-color: #28a745;
            color: white;
        }
        
        .btn-warning {
            background-color: #ffc107;
            color: #333;
        }
        
        .btn-secondary {
            background-color: #6c757d;
            color: white;
        }
        
        .alert-floating {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 20000;
            padding: 15px 20px;
            border-radius: 4px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            animation: slideIn 0.3s ease;
        }
        
        @keyframes slideIn {
            from {
                transform: translateX(100%);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        
        .duplicates-list {
            border-top: 1px solid #dee2e6;
            padding-top: 15px;
        }
        
        .duplicates-list ul {
            margin: 10px 0;
            padding-left: 20px;
        }
        
        .duplicates-list li {
            margin: 5px 0;
            color: #666;
        }
    `;
    
    document.head.appendChild(styles);
}

// Override existing showDuplicatesModal function
if (typeof showDuplicatesModal !== 'undefined') {
    window.originalShowDuplicatesModal = showDuplicatesModal;
    window.showDuplicatesModal = function(duplicates, invoiceData) {
        console.log('🔧 SERENA: Redirecting to enhanced modal');
        
        // Get current invoice data from form if not provided
        if (!invoiceData) {
            invoiceData = {
                kontrahent: document.getElementById('kontrahent')?.value || '',
                numer_faktury: document.getElementById('numer_faktury')?.value || '',
                nip: document.getElementById('nip')?.value || '',
                kwota_brutto: document.getElementById('brutto')?.value || 0,
                kwota_netto: document.getElementById('kwota_netto')?.value || 0,
                data_wystawienia: document.getElementById('data_wystawienia')?.value || ''
            };
        }
        
        showDuplicatesModalEnhanced(duplicates, invoiceData, function(decision) {
            console.log('User decision:', decision);
        });
    };
}

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('🔧 SERENA: Duplicate modal fix loaded');
});

// Export for use in other scripts
window.duplicateModalFix = {
    show: showDuplicatesModalEnhanced,
    close: closeDuplicatesModalEnhanced,
    cleanOrphaned: cleanOrphanedModals
};