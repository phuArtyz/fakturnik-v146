/**
 * Tabela Zaawansowana - Main Controller
 * Clean version compatible with modular architecture
 * Version: 2.0
 */

// ===== GLOBAL VARIABLES =====
let invoicesData = [];
let filteredData = [];
let fieldOptions = {
    kategoria: [],
    lokal: [],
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
    weryfikacja: [
        { value: 'Tak', label: 'Tak' },
        { value: 'Nie', label: 'Nie' }
    ]
};

// Column configuration for different views
const columnConfigs = {
    compact: {
        name: '🔥 Kompaktowy',
        columns: ['lp', 'typ', 'data_wystawienia', 'kontrahent', 'kwota_brutto', 'status_platnosci', 'kategoria', 'drive_link', 'actions'],
        columnNames: {
            lp: 'LP', typ: 'Typ', data_wystawienia: 'Data', kontrahent: 'Kontrahent', 
            kwota_brutto: 'Kwota', status_platnosci: 'Status', kategoria: 'Kategoria', drive_link: 'Google Drive', actions: 'Akcje'
        }
    },
    financial: {
        name: '💰 Finansowy',
        columns: ['lp', 'typ', 'data_wystawienia', 'kontrahent', 'kwota_netto', 'vat', 'kwota_brutto', 'weryfikacja', 'status_platnosci', 'typ_kosztu', 'kategoria', 'drive_link', 'actions'],
        columnNames: {
            lp: 'LP', typ: 'Typ', data_wystawienia: 'Data', kontrahent: 'Kontrahent', 
            kwota_netto: 'Netto', vat: 'VAT', kwota_brutto: 'Brutto', weryfikacja: 'Weryfikacja', status_platnosci: 'Status', 
            typ_kosztu: 'Typ kosztu', kategoria: 'Kategoria', drive_link: 'Google Drive', actions: 'Akcje'
        }
    },
    detailed: {
        name: '📋 Szczegółowy',
        columns: ['lp', 'typ', 'data_dodania', 'data_wystawienia', 'numer_faktury', 'kontrahent', 'przedmiot', 'kwota_netto', 'vat', 'kwota_brutto', 'weryfikacja', 'status_platnosci', 'termin_platnosci', 'typ_kosztu', 'kategoria', 'lokal', 'drive_link', 'actions'],
        columnNames: {
            lp: 'LP', typ: 'Typ dokumentu', data_dodania: 'Data dodania', data_wystawienia: 'Data wystawienia', 
            numer_faktury: 'Nr faktury', kontrahent: 'Kontrahent', przedmiot: 'Przedmiot',
            kwota_netto: 'Netto', vat: 'VAT', kwota_brutto: 'Brutto', weryfikacja: 'Weryfikacja', status_platnosci: 'Status',
            termin_platnosci: 'Termin płatności', typ_kosztu: 'Typ kosztu', kategoria: 'Kategoria', lokal: 'Lokalizacja', drive_link: 'Google Drive', actions: 'Akcje'
        }
    },
    google_sheets: {
        name: '📊 Google Sheets',
        columns: ['lp', 'typ', 'data_dodania', 'data_wystawienia', 'numer_faktury', 'kontrahent', 'przedmiot', 'kwota_netto', 'vat', 'kwota_brutto', 'weryfikacja', 'status_platnosci', 'termin_platnosci', 'typ_kosztu', 'kategoria', 'lokal', 'numer_konta', 'nip', 'drive_link', 'currency', 'exchange_rate', 'dodane_przez', 'actions'],
        columnNames: {
            lp: 'LP', typ: 'Typ dokumentu', data_dodania: 'Data dodania', data_wystawienia: 'Data wystawienia', 
            numer_faktury: 'Numer faktury', kontrahent: 'Kontrahent', przedmiot: 'Przedmiot faktury',
            kwota_netto: 'Kwota netto', vat: 'VAT', kwota_brutto: 'Kwota brutto', 
            weryfikacja: 'Weryfikacja', status_platnosci: 'Status płatności', 
            termin_platnosci: 'Termin płatności', typ_kosztu: 'Typ kosztu', kategoria: 'Kategoria', lokal: 'Lokalizacja',
            numer_konta: 'Numer konta', nip: 'NIP', drive_link: 'Google Drive',
            currency: 'Waluta', exchange_rate: 'Kurs waluty', dodane_przez: 'Dodał', actions: 'Akcje'
        }
    }
};

let currentView = 'detailed'; // Start with detailed view by default

// ===== FIELD OPTIONS LOADING =====
async function loadFieldOptions() {
    try {
        console.log('🔄 Loading field options...');
        
        const response = await fetch('/api/field-options-all');
        const data = await response.json();
        
        if (data.categories) {
            fieldOptions.kategoria = data.categories;
        }
        if (data.lokale) {
            fieldOptions.lokal = data.lokale;
        }
        if (data.status_platnosci) {
            fieldOptions.status_platnosci = data.status_platnosci;
        }
        if (data.typ_kosztu) {
            fieldOptions.typ_kosztu = data.typ_kosztu;
        }
        if (data.typ) {
            fieldOptions.typ = data.typ;
        }
        
        // Update utils module with field options
        if (window.TableUtils) {
            Object.assign(window.TableUtils.FIELD_OPTIONS, fieldOptions);
        }
        
        console.log('✅ Field options loaded:', Object.keys(fieldOptions));
    } catch (error) {
        console.error('❌ Error loading field options:', error);
    }
}

// ===== DATA LOADING =====
async function loadData(filterOptions = {}) {
    try {
        console.log('📊 Loading invoices data...', filterOptions);
        
        const params = new URLSearchParams();
        params.set('per_page', filterOptions.perPage || '1000'); // Load more data initially
        params.set('page', filterOptions.page || '1');
        
        // Add filter options to params
        Object.keys(filterOptions).forEach(key => {
            if (key !== 'perPage' && key !== 'page' && filterOptions[key] !== undefined && filterOptions[key] !== null) {
                params.set(key, filterOptions[key]);
            }
        });
        
        console.log('🌐 Fetching from:', `/api/v2/invoices?${params.toString()}`);
        
        const response = await fetch(`/api/v2/invoices?${params.toString()}`, {
            method: 'GET',
            credentials: 'same-origin', // Include cookies for session auth
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        console.log('📡 Response status:', response.status, response.statusText);
        
        if (!response.ok) {
            const errorText = await response.text();
            console.error('❌ Response error:', errorText);
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        console.log('📊 Received data:', data);
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        invoicesData = data.invoices || [];
        filteredData = [...invoicesData];
        
        console.log(`✅ Loaded ${invoicesData.length} invoices`);
        
        // DEBUG: Check data formats
        if (invoicesData.length > 0) {
            const sample = invoicesData[0];
            console.log('🔍 Sample invoice data:', sample);
            console.log('🏢 Sample lokal:', typeof sample.lokal, sample.lokal);
            console.log('📂 Sample kategoria:', typeof sample.kategoria, sample.kategoria);
        }
        
        // Update other modules
        if (window.TableSummary && window.TableSummary.updateData) {
            window.TableSummary.updateData(filteredData);
        }
        
        renderTable();
        
    } catch (error) {
        console.error('❌ Error loading data:', error);
        showError('Błąd wczytywania danych: ' + error.message);
    }
}

// ===== TABLE RENDERING =====
function renderTable() {
    console.log('🔍 Looking for table elements...');
    
    // Debug: check what exists
    const allTables = document.querySelectorAll('table');
    console.log('Available tables:', allTables.length, Array.from(allTables).map(t => t.id || t.className));
    
    const allTbodies = document.querySelectorAll('tbody');
    console.log('Available tbodies:', allTbodies.length, Array.from(allTbodies).map(t => t.id || t.className));
    
    // Try multiple selectors
    let tableBody = document.querySelector('#tableBody');
    if (!tableBody) {
        tableBody = document.querySelector('tbody');
        console.log('🔍 Fallback to first tbody:', !!tableBody);
    }
    
    if (!tableBody) {
        console.error('❌ Table body not found - no tbody elements available');
        return;
    }
    console.log('✅ Found table body:', tableBody.id || tableBody.className);
    
    // Clear existing content
    tableBody.innerHTML = '';
    
    if (filteredData.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="20" class="text-center text-muted py-4">Brak danych do wyświetlenia</td></tr>';
        return;
    }
    
    const config = columnConfigs[currentView];
    const visibleColumns = config.columns;
    
    // Render header if needed
    renderTableHeader(visibleColumns, config.columnNames);
    
    // Render data rows
    filteredData.forEach(invoice => {
        const row = document.createElement('tr');
        
        visibleColumns.forEach(column => {
            const cell = document.createElement('td');
            const value = invoice[column];
            
            // Add data attributes and classes for editable fields
            if (window.TableUtils && window.TableUtils.EDITABLE_FIELDS[column]) {
                cell.classList.add('editable-cell');
                cell.dataset.field = column;
                cell.dataset.invoiceId = invoice.id;
                cell.style.cursor = 'pointer';
            }
            
            // Special handling for weryfikacja field
            if (column === 'weryfikacja') {
                cell.dataset.field = column;
                cell.dataset.invoiceId = invoice.id;
            }
            
            // Format value using TableUtils
            if (window.TableUtils && window.TableUtils.formatValue) {
                cell.innerHTML = window.TableUtils.formatValue(column, value, invoice.id, invoice);
            } else {
                cell.textContent = value || '';
            }
            
            row.appendChild(cell);
        });
        
        tableBody.appendChild(row);
    });
    
    console.log(`✅ Rendered ${filteredData.length} rows in ${currentView} view`);
    
    // Attach edit events after rendering
    if (window.TableEdit && window.TableEdit.attachEditEvents) {
        window.TableEdit.attachEditEvents();
    }
}

function renderTableHeader(columns, columnNames) {
    const tableHead = document.querySelector('#tableHead');
    if (!tableHead) return;
    
    // Clear existing header
    tableHead.innerHTML = '';
    
    const headerRow = document.createElement('tr');
    
    columns.forEach(column => {
        const th = document.createElement('th');
        th.textContent = columnNames[column] || column;
        th.setAttribute('data-column', column);
        
        // Add filter button if supported
        if (['kategoria', 'lokal', 'typ', 'status_platnosci', 'typ_kosztu', 'weryfikacja'].includes(column)) {
            const filterBtn = document.createElement('button');
            filterBtn.className = 'column-filter-btn';
            filterBtn.innerHTML = '▼';
            filterBtn.setAttribute('data-column', column);
            filterBtn.onclick = () => showColumnFilter(column, filterBtn);
            th.appendChild(filterBtn);
        }
        
        headerRow.appendChild(th);
    });
    
    tableHead.appendChild(headerRow);
}

// ===== COLUMN FILTERS =====
// Active filters state
let activeColumnFilters = {};

function showColumnFilter(column, button) {
    // Remove existing dropdowns
    document.querySelectorAll('.column-filter-dropdown').forEach(d => d.remove());
    
    const dropdown = document.createElement('div');
    dropdown.className = 'column-filter-dropdown show';
    dropdown.style.background = 'white';
    dropdown.style.border = '1px solid #ddd';
    dropdown.style.borderRadius = '4px';
    dropdown.style.boxShadow = '0 2px 10px rgba(0,0,0,0.1)';
    dropdown.style.padding = '8px';
    dropdown.style.minWidth = '220px';
    dropdown.style.maxHeight = '400px';
    dropdown.style.overflowY = 'auto';
    
    // Get unique values with special handling for different column types
    let uniqueValues = [];
    if (column === 'weryfikacja') {
        // Boolean column - show Yes/No options
        uniqueValues = ['Tak', 'Nie'];
    } else if (fieldOptions[column] && fieldOptions[column].length > 0) {
        // Use predefined field options if available (for typ, kategoria, lokal, etc.)
        uniqueValues = fieldOptions[column].map(option => option.label || option.value);
    } else {
        // Get unique string values from data, handling potential objects
        const rawValues = invoicesData.map(item => {
            let value = item[column];
            if (value && typeof value === 'object') {
                // Special handling for different object formats
                let displayValue;
                if (column === 'kategoria') {
                    // Categories use 'name' field
                    displayValue = value.name || value.nazwa || 'Nieznana kategoria';
                } else if (column === 'lokal') {
                    // Locations use 'nazwa' field  
                    displayValue = value.nazwa || value.name || 'Nieznany lokal';
                } else {
                    // Generic fallback
                    displayValue = value.nazwa || value.name || value.label || JSON.stringify(value);
                }
                return displayValue;
            }
            return value;
        }).filter(Boolean);
        
        uniqueValues = [...new Set(rawValues)];
    }
    
    if (uniqueValues.length === 0) {
        dropdown.innerHTML = '<div style="padding: 8px; color: #666;">Brak opcji</div>';
    } else {
        // Get current filter state (default: all selected)
        const currentFilters = activeColumnFilters[column] || uniqueValues;
        
        // Add "Select All" / "Deselect All" buttons
        const controlButtons = document.createElement('div');
        controlButtons.style.borderBottom = '1px solid #eee';
        controlButtons.style.marginBottom = '8px';
        controlButtons.style.paddingBottom = '8px';
        controlButtons.innerHTML = `
            <button class="filter-control-btn" data-action="select-all" style="margin-right: 4px; padding: 6px 12px; border: 1px solid #AFD117; background: #AFD117; color: white; cursor: pointer; font-size: 11px; border-radius: 3px; font-weight: bold;">✓ Wszystkie</button>
            <button class="filter-control-btn" data-action="deselect-all" style="padding: 6px 12px; border: 1px solid #dc3545; background: #dc3545; color: white; cursor: pointer; font-size: 11px; border-radius: 3px; font-weight: bold;">✗ Żadne</button>
        `;
        dropdown.appendChild(controlButtons);
        
        // Add checkboxes for each unique value
        uniqueValues.forEach(value => {
            const option = document.createElement('div');
            option.className = 'filter-option';
            option.style.padding = '4px 0';
            
            const isChecked = currentFilters.includes(value);
            option.innerHTML = `
                <label style="display: flex; align-items: center; cursor: pointer;">
                    <input type="checkbox" value="${value}" ${isChecked ? 'checked' : ''} style="margin-right: 8px;">
                    <span>${value}</span>
                </label>
            `;
            dropdown.appendChild(option);
        });
        
        // Add Apply button
        const applyButton = document.createElement('div');
        applyButton.style.borderTop = '1px solid #eee';
        applyButton.style.paddingTop = '8px';
        applyButton.style.marginTop = '8px';
        applyButton.innerHTML = `
            <button class="apply-filter-btn" style="width: 100%; padding: 8px; background: #AFD117; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">Zastosuj filtr</button>
        `;
        dropdown.appendChild(applyButton);
        
        // Event listeners
        dropdown.addEventListener('click', (e) => {
            if (e.target.matches('.filter-control-btn[data-action="select-all"]')) {
                dropdown.querySelectorAll('input[type="checkbox"]').forEach(cb => cb.checked = true);
            } else if (e.target.matches('.filter-control-btn[data-action="deselect-all"]')) {
                dropdown.querySelectorAll('input[type="checkbox"]').forEach(cb => cb.checked = false);
            } else if (e.target.matches('.apply-filter-btn')) {
                applyColumnFilter(column, dropdown);
                dropdown.remove();
            }
        });
    }
    
    // Position dropdown
    const rect = button.getBoundingClientRect();
    dropdown.style.position = 'fixed';
    dropdown.style.top = (rect.bottom + 5) + 'px';
    dropdown.style.left = rect.left + 'px';
    dropdown.style.zIndex = '1000';
    
    document.body.appendChild(dropdown);
    
    // Close on outside click
    setTimeout(() => {
        document.addEventListener('click', function closeDropdown(e) {
            if (!dropdown.contains(e.target) && e.target !== button) {
                dropdown.remove();
                document.removeEventListener('click', closeDropdown);
            }
        });
    }, 100);
}

function applyColumnFilter(column, dropdown) {
    const checkedBoxes = dropdown.querySelectorAll('input[type="checkbox"]:checked');
    const selectedValues = Array.from(checkedBoxes).map(cb => cb.value);
    
    // Update active filters
    if (selectedValues.length === 0) {
        // No values selected = show nothing
        activeColumnFilters[column] = [];
    } else {
        // Store selected values
        activeColumnFilters[column] = selectedValues;
    }
    
    // Apply all column filters
    applyAllColumnFilters();
    
    console.log(`🔍 Applied ${column} filter:`, selectedValues);
}

function applyAllColumnFilters() {
    // Start with all data
    filteredData = [...invoicesData];
    
    // Apply each active column filter
    Object.keys(activeColumnFilters).forEach(column => {
        const filterValues = activeColumnFilters[column];
        if (filterValues && filterValues.length > 0) {
            filteredData = filteredData.filter(invoice => {
                let value = invoice[column];
                
                // Special handling for different column types
                if (column === 'weryfikacja') {
                    // Convert boolean to Tak/Nie for comparison
                    const displayValue = value ? 'Tak' : 'Nie';
                    return filterValues.includes(displayValue);
                } else if (value && typeof value === 'object') {
                    // Handle object values with proper field mapping
                    let displayValue;
                    if (column === 'kategoria') {
                        displayValue = value.name || value.nazwa || 'Nieznana kategoria';
                    } else if (column === 'lokal') {
                        displayValue = value.nazwa || value.name || 'Nieznany lokal';
                    } else {
                        displayValue = value.nazwa || value.name || value.label || JSON.stringify(value);
                    }
                    return filterValues.includes(displayValue);
                } else {
                    // Simple string comparison
                    return filterValues.includes(value);
                }
            });
        } else if (filterValues && filterValues.length === 0) {
            // Empty filter = show nothing
            filteredData = [];
        }
    });
    
    console.log(`🔍 After column filters: ${filteredData.length} of ${invoicesData.length} invoices`);
    
    // Re-render table
    renderTable();
    
    // Update summary if available
    if (window.TableSummary && window.TableSummary.updateData) {
        window.TableSummary.updateData(filteredData);
    }
}

// ===== EVENT HANDLERS =====
function handleViewChange() {
    const viewSelector = document.getElementById('viewSelector');
    if (viewSelector) {
        viewSelector.addEventListener('change', (e) => {
            currentView = e.target.value;
            renderTable();
            console.log(`📋 View changed to: ${currentView}`);
        });
    }
}

function handlePeriodFilters() {
    const periodSubmenu = document.getElementById('periodSubmenu');
    if (periodSubmenu) {
        periodSubmenu.addEventListener('click', (e) => {
            if (e.target.dataset.action === 'clear-filter') {
                // Clear all filters
                activeColumnFilters = {};
                filteredData = [...invoicesData];
                renderTable();
                
                // Update summary
                if (window.TableSummary && window.TableSummary.updateData) {
                    window.TableSummary.updateData(filteredData);
                }
                
                console.log('🔄 All filters cleared');
            }
        });
    }
}

// ===== ERROR HANDLING =====
function showError(message) {
    const tableBody = document.querySelector('#tableBody');
    if (tableBody) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="20" class="text-center text-danger py-4">
                    ❌ ${message}
                </td>
            </tr>
        `;
    }
    console.error('Error:', message);
}

// ===== INITIALIZATION =====
async function initializeTable() {
    console.log('🚀 Initializing advanced table...');
    
    try {
        // Load field options first
        await loadFieldOptions();
        
        // Initialize modules that might exist
        if (window.TablePagination && window.TablePagination.initializePagination) {
            window.TablePagination.initializePagination();
        }
        
        if (window.TableFilters) {
            if (window.TableFilters.initializeGlobalSearch) {
                window.TableFilters.initializeGlobalSearch();
            }
            if (window.TableFilters.initializeDateFilters) {
                window.TableFilters.initializeDateFilters();
            }
        }
        
        // Set up event handlers
        handleViewChange();
        handlePeriodFilters();
        
        // Load and display data
        await loadData();
        
        console.log('✅ Table initialization complete');
        
    } catch (error) {
        console.error('❌ Table initialization failed:', error);
        showError('Błąd inicjalizacji tabeli: ' + error.message);
    }
}

// ===== GLOBAL EXPORTS =====
// Export loadData function globally for use by filters
window.loadData = loadData;

// ===== DELETE FUNCTION =====
// Global function for deleting invoices
window.deleteInvoice = async function(invoiceId, lp, kontrahent) {
    // Confirm deletion
    const confirmed = confirm(`Czy na pewno chcesz przenieść fakturę do kosza?\n\nLP: ${lp}\nKontrahent: ${kontrahent}\n\n💡 Faktura zostanie ukryta, ale można ją przywrócić.`);
    
    if (!confirmed) {
        return;
    }
    
    try {
        console.log(`🗑️ Usuwam fakturę ID: ${invoiceId}, LP: ${lp}`);
        
        const response = await fetch(`/api/v2/invoices/${invoiceId}`, {
            method: 'DELETE',
            credentials: 'same-origin', // Include cookies for session auth
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        
        if (response.ok && result.success) {
            console.log('✅ Faktura została usunięta:', result.message);
            
            // Show success message
            alert(`✅ ${result.message}`);
            
            // Reload table data
            await loadData();
            
        } else {
            console.error('❌ Błąd usuwania faktury:', result.error);
            alert(`❌ Błąd usuwania faktury: ${result.error}`);
        }
        
    } catch (error) {
        console.error('❌ Błąd sieci:', error);
        alert(`❌ Błąd połączenia: ${error.message}`);
    }
};

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', initializeTable);