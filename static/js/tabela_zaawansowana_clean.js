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
    ]
};

// Column configuration for different views
const columnConfigs = {
    compact: {
        name: '🔥 Kompaktowy',
        columns: ['lp', 'data_wystawienia', 'kontrahent', 'kategoria', 'kwota_brutto', 'status_platnosci', 'drive_link'],
        columnNames: {
            lp: 'LP', data_wystawienia: 'Data', kontrahent: 'Kontrahent', 
            kategoria: 'Kategoria', kwota_brutto: 'Kwota', status_platnosci: 'Status', drive_link: 'Akcje'
        }
    },
    financial: {
        name: '💰 Finansowy',
        columns: ['lp', 'data_wystawienia', 'kontrahent', 'kwota_netto', 'vat', 'kwota_brutto', 'status_platnosci', 'drive_link'],
        columnNames: {
            lp: 'LP', data_wystawienia: 'Data', kontrahent: 'Kontrahent',
            kwota_netto: 'Netto', vat: 'VAT', kwota_brutto: 'Brutto', status_platnosci: 'Status', drive_link: 'Akcje'
        }
    },
    detailed: {
        name: '📋 Szczegółowy',
        columns: ['lp', 'data_wystawienia', 'data_dodania', 'kontrahent', 'przedmiot', 'kategoria', 'lokal', 'typ_kosztu', 'kwota_netto', 'vat', 'kwota_brutto', 'status_platnosci', 'weryfikacja', 'drive_link'],
        columnNames: {
            lp: 'LP', data_wystawienia: 'Data wyst.', data_dodania: 'Data dodania', kontrahent: 'Kontrahent',
            przedmiot: 'Przedmiot', kategoria: 'Kategoria', lokal: 'Lokal', typ_kosztu: 'Typ kosztu',
            kwota_netto: 'Netto', vat: 'VAT', kwota_brutto: 'Brutto', status_platnosci: 'Status',
            weryfikacja: 'Weryfikacja', drive_link: 'Akcje'
        }
    }
};

let currentView = 'compact';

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
async function loadData() {
    try {
        console.log('📊 Loading invoices data...');
        
        const params = new URLSearchParams();
        params.set('per_page', '1000'); // Load more data initially
        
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
        if (['kategoria', 'lokal', 'status_platnosci', 'typ_kosztu'].includes(column)) {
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
function showColumnFilter(column, button) {
    // Remove existing dropdowns
    document.querySelectorAll('.column-filter-dropdown').forEach(d => d.remove());
    
    const dropdown = document.createElement('div');
    dropdown.className = 'column-filter-dropdown show';
    
    const options = fieldOptions[column] || [];
    
    if (options.length === 0) {
        dropdown.innerHTML = '<div style="padding: 8px; color: #666;">Brak opcji</div>';
    } else {
        const uniqueValues = [...new Set(invoicesData.map(item => item[column]).filter(Boolean))];
        
        uniqueValues.forEach(value => {
            const option = document.createElement('div');
            option.className = 'filter-option';
            option.innerHTML = `
                <label>
                    <input type="checkbox" value="${value}"> ${value}
                </label>
            `;
            dropdown.appendChild(option);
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
                filteredData = [...invoicesData];
                renderTable();
                console.log('🔄 Filters cleared');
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

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', initializeTable);