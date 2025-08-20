/**
 * Table Utils Module
 * Pomocnicze funkcje, formatowanie, stałe dla zaawansowanej tabeli
 * Version: 1.0.0
 */

// ===== CONSTANTS =====
const EDITABLE_FIELDS = {
    lp: true,
    data_wystawienia: true,
    numer_faktury: true,
    kontrahent: true,
    przedmiot: true,
    kwota_netto: true,
    vat: true,
    kwota_brutto: true,
    termin_platnosci: true,
    kategoria: true,
    lokal: true,
    typ: true,
    typ_kosztu: true,
    status_platnosci: true,
    potwierdzenie: true,
    opis: true,
    weryfikacja: true,
    currency: true,
    exchange_rate: true,
    drive_link: true,
    numer_konta: true,
    nip: true
};

const FIELD_OPTIONS = {
    kategoria: [], // Will be loaded from API
    lokal: [], // Will be loaded from API
    typ: [
        { value: 'Faktura', label: 'Faktura' },
        { value: 'Faktura uproszczona', label: 'Faktura uproszczona' },
        { value: 'Faktura zaliczkowa', label: 'Faktura zaliczkowa' },
        { value: 'Rachunek', label: 'Rachunek' },
        { value: 'Proforma', label: 'Proforma' },
        { value: 'Korekta', label: 'Korekta' },
        { value: 'Rachunek kadrowy', label: 'Rachunek kadrowy' }
    ],
    typ_kosztu: [
        { value: 'Stały', label: 'Stały' },
        { value: 'Zmienny', label: 'Zmienny' }
    ],
    status_platnosci: [
        { value: 'Opłacona', label: 'Opłacona' },
        { value: 'Nieopłacona', label: 'Nieopłacona' },
        { value: 'Do opłacenia', label: 'Do opłacenia' },
        { value: 'Zastąpiona', label: 'Zastąpiona' }
    ],
    currency: [
        { value: 'PLN', label: 'PLN' },
        { value: 'EUR', label: 'EUR' },
        { value: 'USD', label: 'USD' },
        { value: 'GBP', label: 'GBP' },
        { value: 'CZK', label: 'CZK' },
        { value: 'NOK', label: 'NOK' },
        { value: 'SEK', label: 'SEK' },
        { value: 'DKK', label: 'DKK' }
    ]
};

// ===== UTILITY FUNCTIONS =====

/**
 * Format currency value
 */
function formatCurrency(value) {
    return `<span class="currency">${parseFloat(value || 0).toFixed(2)} zł</span>`;
}

/**
 * Format date value - extracts date part only (without time)
 */
function formatDate(value) {
    if (!value) return `<span class="date"></span>`;
    
    // Extract date part (YYYY-MM-DD) from datetime string
    const dateOnly = value.split('T')[0].split(' ')[0];
    return `<span class="date">${dateOnly}</span>`;
}

/**
 * Format status with icons and colors
 */
function formatStatus(value) {
    const statusClass = value === 'Opłacona' ? 'status-paid' : 
                      value === 'Nieopłacona' ? 'status-unpaid' : 
                      value === 'Do opłacenia' ? 'status-partial' :
                      value === 'Zastąpiona' ? 'status-replaced' : 'status-partial';
    
    // Add icons to status display
    let icon = '';
    if (value === 'Opłacona') {
        icon = '✅ ';
    } else if (value === 'Do opłacenia') {
        icon = '⚠️ ';
    } else if (value === 'Nieopłacona') {
        icon = '❌ ';
    } else if (value === 'Zastąpiona') {
        icon = '🔄 ';
    }
    
    return `<span class="${statusClass} status-indicator">${icon}${value}</span>`;
}

/**
 * Format verification checkbox
 */
function formatVerification(value, invoiceId = null) {
    if (invoiceId) {
        const checkedClass = value ? 'checked' : 'unchecked';
        const checkmark = value ? '✓' : '';
        return `<span class="weryfikacja-toggle ${checkedClass}" data-checked="${value ? 'true' : 'false'}" style="pointer-events: auto;">${checkmark}</span>`;
    } else {
        return value ? '✓ Tak' : '✗ Nie';
    }
}

/**
 * Format Google Drive link as hyperlink
 */
function formatDriveLink(value, invoiceId = null, rowData = null) {
    if (value && value.trim()) {
        // Extract file ID from Google Drive URL
        const fileIdMatch = value.match(/\/d\/([a-zA-Z0-9_-]+)/);
        const displayText = fileIdMatch ? `Drive (${fileIdMatch[1].slice(0, 8)}...)` : 'Google Drive';
        
        return `<a href="${value}" target="_blank" 
                   style="color: #1a73e8; text-decoration: none; font-weight: 500;" 
                   onmouseover="this.style.textDecoration='underline'" 
                   onmouseout="this.style.textDecoration='none'">${displayText}</a>`;
    } else {
        // Empty editable field
        return '';
    }
}

/**
 * Format actions column with delete button only
 */
function formatActions(invoiceId = null, rowData = null) {
    // Font Awesome trash icon in red
    let deleteButton = '';
    if (invoiceId && rowData) {
        deleteButton = `<button onclick="deleteInvoice(${invoiceId}, '${rowData.lp || 'N/A'}', '${(rowData.kontrahent || '').replace(/'/g, '\\\'')}')" 
                title="Usuń fakturę"
                style="background: none; border: none; color: #dc3545; cursor: pointer; font-size: 13px; padding: 0; opacity: 0.6; transition: opacity 0.2s; line-height: 1;"
                onmouseover="this.style.opacity='1'" 
                onmouseout="this.style.opacity='0.6'"><i class="fas fa-trash"></i></button>`;
    }
    
    return `<div style="text-align: center;">${deleteButton}</div>`;
}

/**
 * Format due date with overdue highlighting
 */
function formatDueDate(value, rowData = null) {
    if (value && value.trim()) {
        const dueDate = new Date(value);
        const today = new Date();
        today.setHours(0, 0, 0, 0); // Reset time for date-only comparison
        dueDate.setHours(0, 0, 0, 0);
        
        // Check if overdue (past due date and unpaid)
        const isOverdue = dueDate < today;
        const statusPlatnosci = rowData ? rowData.status_platnosci : null;
        const isUnpaid = statusPlatnosci === 'Nieopłacona';
        
        if (isOverdue && isUnpaid) {
            return `<span style="color: #dc3545; font-weight: bold;" title="Przeterminowana - ${value}">${value} ⚠️</span>`;
        } else {
            return value;
        }
    } else {
        return value || '';
    }
}

/**
 * Main value formatting function
 */
function formatValue(key, value, invoiceId = null, rowData = null) {
    const isEditable = EDITABLE_FIELDS[key];
    let formattedValue = value;
    
    // Format display value based on column type
    switch (key) {
        case 'status_platnosci':
            formattedValue = formatStatus(value);
            break;
        case 'kwota_netto':
        case 'kwota_brutto':
        case 'vat':
            formattedValue = formatCurrency(value);
            break;
        case 'data_wystawienia':
        case 'data_sprzedazy':
        case 'data_otrzymania':
        case 'data_dodania':
            formattedValue = formatDate(value);
            break;
        case 'lp':
            formattedValue = `<span class="lp">${value}</span>`;
            break;
        case 'weryfikacja':
            formattedValue = formatVerification(value, invoiceId);
            break;
        case 'drive_link':
            formattedValue = formatDriveLink(value, invoiceId, rowData);
            break;
        case 'actions':
            formattedValue = formatActions(invoiceId, rowData);
            break;
        case 'termin_platnosci':
            formattedValue = formatDueDate(value, rowData);
            break;
        case 'lokal':
            // Handle lokal objects - extract display name
            if (value && typeof value === 'object') {
                formattedValue = value.nazwa || value.name || 'Nieznany lokal';
            } else {
                formattedValue = value || '';
            }
            break;
        case 'kategoria':
            // Handle kategoria objects - extract display name
            if (value && typeof value === 'object') {
                formattedValue = value.name || value.nazwa || 'Nieznana kategoria';
            } else {
                formattedValue = value || '';
            }
            break;
        case 'numer_konta':
            // Format account number for better readability and copying
            if (value && value.trim()) {
                formattedValue = `<span class="account-number" title="Kliknij aby edytować/skopiować numer konta" style="font-family: monospace; letter-spacing: 0.5px; cursor: text; white-space: nowrap; user-select: all;">${value}</span>`;
            } else {
                formattedValue = '';
            }
            break;
        case 'nip':
            // Format NIP for better readability and copying
            if (value && value.trim()) {
                formattedValue = `<span class="nip-number" title="Kliknij aby edytować/skopiować NIP" style="font-family: monospace; letter-spacing: 0.5px; cursor: text; user-select: all;">${value}</span>`;
            } else {
                formattedValue = '';
            }
            break;
        default:
            formattedValue = value || '';
    }
    
    return formattedValue;
}

/**
 * Get user-specific localStorage key
 */
function getUserStorageKey(baseKey) {
    const username = window.currentUser ? window.currentUser.username : 'anonymous';
    return `${baseKey}_${username}`;
}

/**
 * Get current filter options for API calls
 */
function getCurrentFilterOptions() {
    const options = {};
    
    // Add column filters (if available)
    if (typeof columnFilters !== 'undefined') {
        Object.keys(columnFilters).forEach(column => {
            if (columnFilters[column] && columnFilters[column].length > 0) {
                options[column] = columnFilters[column];
            }
        });
    }
    
    // Add date filters
    const dateFrom = document.getElementById('dateFrom');
    const dateTo = document.getElementById('dateTo');
    if (dateFrom && dateFrom.value) {
        options.date_from = dateFrom.value;
    }
    if (dateTo && dateTo.value) {
        options.date_to = dateTo.value;
    }
    
    // Add search filter
    const searchInput = document.getElementById('globalSearch');
    if (searchInput && searchInput.value.trim()) {
        options.search = searchInput.value.trim();
    }
    
    // Add special filters from current preset
    if (typeof currentPreset !== 'undefined' && presets[currentPreset] && presets[currentPreset].filters) {
        const presetFilters = presets[currentPreset].filters;
        if (presetFilters._overdue === true) {
            options._overdue = true;
        }
        if (presetFilters._high_value === true) {
            options._high_value = true;
        }
    }
    
    return options;
}

/**
 * Debounce function for performance optimization
 */
function debounce(func, wait, immediate) {
    let timeout;
    return function executedFunction() {
        const context = this;
        const args = arguments;
        const later = function() {
            timeout = null;
            if (!immediate) func.apply(context, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(context, args);
    };
}

/**
 * Escape HTML special characters
 */
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, function(m) { return map[m]; });
}

/**
 * Parse and validate date
 */
function parseDate(dateString) {
    if (!dateString) return null;
    const date = new Date(dateString);
    return isNaN(date.getTime()) ? null : date;
}

/**
 * Format number with thousands separator
 */
function formatNumber(num) {
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}

// Export functions for use in other modules
window.TableUtils = {
    EDITABLE_FIELDS,
    FIELD_OPTIONS,
    formatValue,
    formatCurrency,
    formatDate,
    formatStatus,
    formatVerification,
    formatDriveLink,
    formatActions,
    formatDueDate,
    getUserStorageKey,
    getCurrentFilterOptions,
    debounce,
    escapeHtml,
    parseDate,
    formatNumber
};