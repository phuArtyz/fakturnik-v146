/**
 * Table Edit Module
 * Obsługa edycji inline w tabeli
 * Version: 1.0.0
 */

// ===== EDIT FUNCTIONALITY =====

/**
 * Attach edit events to table cells
 */
function attachEditEvents() {
    console.log('📎 Attaching edit events...');
    
    // Click handler for editable cells
    document.querySelectorAll('.editable-cell').forEach(cell => {
        cell.addEventListener('click', handleCellEdit);
    });
    
    // Click handler for verification toggles
    document.querySelectorAll('.weryfikacja-toggle').forEach(toggle => {
        toggle.addEventListener('click', handleVerificationToggle);
    });
    
    console.log('✅ Edit events attached');
}

/**
 * Handle verification toggle click
 */
function handleVerificationToggle(e) {
    e.stopPropagation();
    
    const toggle = e.currentTarget;
    const cell = toggle.closest('td');
    const invoiceId = cell.dataset.invoiceId;
    
    if (!invoiceId) {
        console.error('❌ No invoice ID found for verification toggle');
        return;
    }
    
    // Get current state
    const currentState = toggle.dataset.checked === 'true';
    const newState = !currentState;
    
    console.log(`🔄 Toggling verification for invoice ${invoiceId}: ${currentState} → ${newState}`);
    
    // Update UI immediately
    toggle.dataset.checked = newState.toString();
    toggle.classList.toggle('checked', newState);
    toggle.classList.toggle('unchecked', !newState);
    toggle.textContent = newState ? '✓' : '';
    
    // Save to backend
    saveFieldChange(invoiceId, 'weryfikacja', newState).then(success => {
        if (success) {
            // 🔧 FIX: Update local data cache to maintain state
            updateLocalDataCache(invoiceId, 'weryfikacja', newState);
            
            // Trigger automatic sync to Google Sheets
            triggerAutoSync(invoiceId, 'weryfikacja');
            
            showNotification(`Weryfikacja: ${newState ? 'Tak ✓' : 'Nie ✗'}`, 'success');
        } else {
            // Revert on failure
            toggle.dataset.checked = currentState.toString();
            toggle.classList.toggle('checked', currentState);
            toggle.classList.toggle('unchecked', !currentState);
            toggle.textContent = currentState ? '✓' : '';
            showNotification('Błąd aktualizacji weryfikacji', 'error');
        }
    });
}

/**
 * Handle cell edit click
 */
function handleCellEdit(e) {
    const cell = e.currentTarget;
    const field = cell.dataset.field;
    const invoiceId = cell.dataset.invoiceId;
    
    if (!field || !invoiceId) {
        console.error('❌ Missing field or invoice ID');
        return;
    }
    
    // Don't edit if already editing
    if (cell.querySelector('input, select')) {
        return;
    }
    
    const currentValue = cell.textContent.trim();
    const fieldType = getFieldType(field);
    
    console.log(`🖊️ Editing ${field} for invoice ${invoiceId}`);
    
    if (fieldType === 'select' && window.TableUtils && window.TableUtils.FIELD_OPTIONS[field]) {
        createSelectEditor(cell, field, currentValue, invoiceId);
    } else if (fieldType === 'date') {
        createDateEditor(cell, field, currentValue, invoiceId);
    } else if (fieldType === 'number') {
        createNumberEditor(cell, field, currentValue, invoiceId);
    } else {
        createTextEditor(cell, field, currentValue, invoiceId);
    }
}

/**
 * Get field type for editing
 */
function getFieldType(field) {
    const selectFields = ['kategoria', 'lokal', 'typ_kosztu', 'status_platnosci', 'typ', 'currency'];
    const dateFields = ['data_wystawienia', 'termin_platnosci'];
    const numberFields = ['kwota_netto', 'vat', 'kwota_brutto', 'exchange_rate'];
    
    if (selectFields.includes(field)) return 'select';
    if (dateFields.includes(field)) return 'date';
    if (numberFields.includes(field)) return 'number';
    return 'text';
}

/**
 * Create date input editor
 */
function createDateEditor(cell, field, currentValue, invoiceId) {
    const input = document.createElement('input');
    input.type = 'date';
    
    // Convert current value to YYYY-MM-DD format if needed
    if (currentValue && currentValue.includes('-')) {
        input.value = currentValue.split('T')[0]; // Remove time part if present
    }
    
    input.className = 'inline-editor';
    input.style.cssText = 'width: 100%; padding: 4px; border: 1px solid #007bff; border-radius: 4px;';
    
    cell.innerHTML = '';
    cell.appendChild(input);
    input.focus();
    
    setupEditorEvents(input, cell, field, invoiceId, currentValue);
}

/**
 * Create number input editor
 */
function createNumberEditor(cell, field, currentValue, invoiceId) {
    const input = document.createElement('input');
    input.type = 'number';
    input.step = '0.01';
    input.value = parseFloat(currentValue) || '';
    input.className = 'inline-editor';
    input.style.cssText = 'width: 100%; padding: 4px; border: 1px solid #007bff; border-radius: 4px;';
    
    cell.innerHTML = '';
    cell.appendChild(input);
    input.focus();
    input.select();
    
    setupEditorEvents(input, cell, field, invoiceId, currentValue);
}

/**
 * Create text input editor
 */
function createTextEditor(cell, field, currentValue, invoiceId) {
    const input = document.createElement('input');
    input.type = 'text';
    input.value = currentValue;
    input.className = 'inline-editor';
    input.style.cssText = 'width: 100%; padding: 4px; border: 1px solid #007bff; border-radius: 4px;';
    
    cell.innerHTML = '';
    cell.appendChild(input);
    input.focus();
    input.select();
    
    setupEditorEvents(input, cell, field, invoiceId, currentValue);
}

/**
 * Setup common editor events
 */
function setupEditorEvents(input, cell, field, invoiceId, currentValue) {
    // Save on Enter, cancel on Escape
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            saveEdit(cell, field, input.value, currentValue, invoiceId);
        } else if (e.key === 'Escape') {
            cancelEdit(cell, currentValue);
        }
    });
    
    // Save on blur
    input.addEventListener('blur', () => {
        saveEdit(cell, field, input.value, currentValue, invoiceId);
    });
}

/**
 * Create select dropdown editor
 */
function createSelectEditor(cell, field, currentValue, invoiceId) {
    const select = document.createElement('select');
    select.className = 'inline-editor';
    select.style.cssText = 'width: 100%; padding: 4px; border: 1px solid #007bff; border-radius: 4px;';
    
    // Add options
    const options = window.TableUtils.FIELD_OPTIONS[field] || [];
    options.forEach(opt => {
        const option = document.createElement('option');
        option.value = opt.value || opt;
        option.textContent = opt.label || opt;
        if (option.value === currentValue) {
            option.selected = true;
        }
        select.appendChild(option);
    });
    
    cell.innerHTML = '';
    cell.appendChild(select);
    select.focus();
    
    // Auto-open dropdown on focus
    setTimeout(() => {
        if (select.showPicker && typeof select.showPicker === 'function') {
            try {
                select.showPicker();
            } catch (e) {
                // Fallback for browsers that don't support showPicker()
                const event = new MouseEvent('mousedown', { bubbles: true });
                select.dispatchEvent(event);
            }
        } else {
            // Alternative method for older browsers
            const event = new MouseEvent('mousedown', { bubbles: true });
            select.dispatchEvent(event);
        }
    }, 100);
    
    // Save on change
    select.addEventListener('change', () => {
        saveEdit(cell, field, select.value, currentValue, invoiceId);
    });
    
    // Cancel on Escape
    select.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            cancelEdit(cell, currentValue);
        }
    });
    
    // Save on blur
    select.addEventListener('blur', () => {
        saveEdit(cell, field, select.value, currentValue, invoiceId);
    });
}

/**
 * Save edit to backend
 */
async function saveEdit(cell, field, newValue, oldValue, invoiceId) {
    // Don't save if value unchanged
    if (newValue === oldValue) {
        cancelEdit(cell, oldValue);
        return;
    }
    
    console.log(`💾 Saving ${field} = "${newValue}" for invoice ${invoiceId}`);
    
    try {
        const success = await saveFieldChange(invoiceId, field, newValue);
        
        if (success) {
            // Update cell with formatted value
            if (window.TableUtils && window.TableUtils.formatValue) {
                cell.innerHTML = window.TableUtils.formatValue(field, newValue, invoiceId);
            } else {
                cell.textContent = newValue;
            }
            
            // Update local data cache
            updateLocalDataCache(invoiceId, field, newValue);
            
            // Trigger automatic sync to Google Sheets
            triggerAutoSync(invoiceId, field);
            
            showNotification(`${field}: ${newValue}`, 'success');
        } else {
            cancelEdit(cell, oldValue);
            showNotification('Błąd zapisu', 'error');
        }
    } catch (error) {
        console.error('❌ Save error:', error);
        cancelEdit(cell, oldValue);
        showNotification('Błąd zapisu', 'error');
    }
}

/**
 * Cancel edit and restore original value
 */
function cancelEdit(cell, originalValue) {
    cell.textContent = originalValue;
}

/**
 * Save field change to API
 */
async function saveFieldChange(invoiceId, field, value) {
    try {
        const response = await fetch('/api/v2/invoices/field', {
            method: 'PUT',
            credentials: 'same-origin', // Include cookies for session auth
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                invoice_id: invoiceId,
                field: field,
                value: value
            })
        });
        
        const result = await response.json();
        return result.success;
        
    } catch (error) {
        console.error('❌ API error:', error);
        return false;
    }
}

/**
 * Show notification
 */
function showNotification(message, type = 'info') {
    // Simple notification - can be enhanced with a toast library
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        background: ${type === 'success' ? '#28a745' : '#dc3545'};
        color: white;
        border-radius: 4px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        z-index: 9999;
        animation: slideIn 0.3s ease-out;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// ===== CSS ANIMATIONS =====
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
    .weryfikacja-toggle {
        cursor: pointer;
        user-select: none;
        display: inline-block;
        width: 20px;
        height: 20px;
        text-align: center;
        line-height: 20px;
    }
    .weryfikacja-toggle.checked {
        color: #28a745;
    }
    .weryfikacja-toggle.unchecked {
        color: #ccc;
    }
    .weryfikacja-toggle:hover {
        opacity: 0.8;
    }
`;
document.head.appendChild(style);

/**
 * Update local data cache after successful edit
 */
function updateLocalDataCache(invoiceId, field, newValue) {
    console.log(`🔄 Updating local cache: Invoice ${invoiceId}, ${field} = ${newValue}`);
    
    // Update invoicesData
    if (window.invoicesData && Array.isArray(window.invoicesData)) {
        const invoice = window.invoicesData.find(inv => inv.id == invoiceId);
        if (invoice) {
            invoice[field] = newValue;
            console.log(`✅ Updated invoicesData for invoice ${invoiceId}`);
        }
    }
    
    // Update filteredData
    if (window.filteredData && Array.isArray(window.filteredData)) {
        const invoice = window.filteredData.find(inv => inv.id == invoiceId);
        if (invoice) {
            invoice[field] = newValue;
            console.log(`✅ Updated filteredData for invoice ${invoiceId}`);
        }
    }
    
    // Re-apply filters if field affects filtering
    const filteringFields = ['status_platnosci', 'typ', 'kategoria', 'lokal', 'weryfikacja', 'typ_kosztu'];
    if (filteringFields.includes(field)) {
        console.log(`🔄 Re-applying filters after ${field} change`);
        
        // Re-apply column filters to updated data (async)
        if (typeof window.applyAllColumnFilters === 'function') {
            window.applyAllColumnFilters();
        } else if (typeof window.renderTable === 'function') {
            // Fallback: just re-render with current filters
            window.renderTable();
        }
    }
    
    // Update summary if status or amount changed
    if (['status_platnosci', 'kwota_netto', 'kwota_brutto', 'vat'].includes(field)) {
        if (window.TableSummary && window.TableSummary.updateData) {
            window.TableSummary.updateData(window.filteredData || window.invoicesData);
            console.log(`✅ Updated table summary after ${field} change`);
        }
    }
}

/**
 * Trigger automatic sync to Google Sheets after edit
 */
async function triggerAutoSync(invoiceId, field) {
    // Only sync for important fields
    const syncFields = ['status_platnosci', 'weryfikacja', 'kwota_netto', 'kwota_brutto', 'vat'];
    
    if (!syncFields.includes(field)) {
        console.log(`⏭️ Skipping auto-sync for field: ${field}`);
        return;
    }
    
    console.log(`🔄 Auto-syncing to Google Sheets after ${field} change for invoice ${invoiceId}`);
    
    try {
        const response = await fetch('/api/v2/sync-to-sheets', {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            if (data.success) {
                console.log(`✅ Auto-sync completed: ${data.synced_success} records synced`);
            } else {
                console.log(`⚠️ Auto-sync warning: ${data.error}`);
            }
        }
    } catch (error) {
        console.error('❌ Auto-sync error:', error);
        // Don't show user notification for auto-sync errors to avoid spam
    }
}

// ===== EXPORTS =====
window.TableEdit = {
    attachEditEvents: attachEditEvents,
    handleCellEdit: handleCellEdit,
    handleVerificationToggle: handleVerificationToggle,
    saveFieldChange: saveFieldChange,
    updateLocalDataCache: updateLocalDataCache
};