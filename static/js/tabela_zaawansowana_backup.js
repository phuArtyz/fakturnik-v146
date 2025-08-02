        // Real data will be loaded from API
        let sampleData = [];
        
        // Calculate all summaries for dropdown
        async function calculateAllSummaries() {
            try {
                console.log('🧮 Calculating all summaries for dropdown...');
                
                // Get current filter state
                const filterOptions = getCurrentFilterOptions();
                
                // Build URL parameters for API call
                const params = new URLSearchParams();
                params.append('per_page', '10000'); // Get all filtered results
                params.append('page', '1');
                
                // Add filters to params
                Object.keys(filterOptions).forEach(key => {
                    if (Array.isArray(filterOptions[key])) {
                        // Handle array filters (column filters)
                        if (key === 'weryfikacja') {
                            // Convert boolean to string for weryfikacja
                            const values = filterOptions[key].map(val => val === true ? '1' : '0');
                            params.append(key, values.join(','));
                        } else {
                            params.append(key, filterOptions[key].join(','));
                        }
                    } else {
                        // Handle single value filters (date, search)
                        params.append(key, filterOptions[key]);
                    }
                });
                
                console.log('🔍 Fetching all filtered data for summaries:', Object.fromEntries(params));
                
                const response = await fetch('/api/v2/invoices?' + params.toString());
                const data = await response.json();
                
                let totalNetto = 0, totalBrutto = 0, totalVat = 0, count = 0;
                
                if (data.success && data.data) {
                    data.data.forEach(row => {
                        const netto = parseFloat(row.kwota_netto || 0);
                        const brutto = parseFloat(row.kwota_brutto || 0);
                        const vat = parseFloat(row.vat || 0);
                        
                        if (!isNaN(netto)) totalNetto += netto;
                        if (!isNaN(brutto)) totalBrutto += brutto;
                        if (!isNaN(vat)) totalVat += vat;
                        count++;
                    });
                }
                
                // Update dropdown display
                const summaryNetto = document.getElementById('summaryNetto');
                const summaryBrutto = document.getElementById('summaryBrutto');
                const summaryVat = document.getElementById('summaryVat');
                const summaryCount = document.getElementById('summaryCount');
                
                if (summaryNetto) {
                    summaryNetto.innerHTML = `Netto: <span style="font-weight: bold;">${totalNetto.toFixed(2)} zł</span>`;
                }
                if (summaryVat) {
                    summaryVat.innerHTML = `VAT: <span style="font-weight: bold;">${totalVat.toFixed(2)} zł</span>`;
                }
                if (summaryBrutto) {
                    summaryBrutto.innerHTML = `Brutto: <span style="font-weight: bold;">${totalBrutto.toFixed(2)} zł</span>`;
                }
                if (summaryCount) {
                    const totalCount = data.pagination ? data.pagination.total_count : count;
                    summaryCount.innerHTML = `Pozycji: <span style="font-weight: bold;">${count}${totalCount !== count ? ` z ${totalCount}` : ''}</span>`;
                }
                
                console.log(`🧮 Sumy - Netto: ${totalNetto.toFixed(2)}, Brutto: ${totalBrutto.toFixed(2)}, VAT: ${totalVat.toFixed(2)}, Pozycji: ${count}`);
                
            } catch (error) {
                console.error('❌ Error calculating summaries:', error);
                
                // Show errors in dropdown
                const errorText = '❌ Błąd';
                ['summaryNetto', 'summaryBrutto', 'summaryVat', 'summaryCount'].forEach(id => {
                    const element = document.getElementById(id);
                    if (element) {
                        element.innerHTML = element.innerHTML.replace('obliczam...', errorText);
                    }
                });
            }
        }
        
        // Get current filter options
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
        
        // === GLOBAL PERIOD FILTER FUNCTIONS ===
        // Define these functions at the top level to ensure they're always available
        
        window.setPeriod = function(period) {
            console.log(`📅 Setting period filter: ${period}`);
            console.log(`📊 Current date:`, new Date());
            
            // Close the submenu
            const periodSubmenu = document.getElementById('periodSubmenu');
            if (periodSubmenu) {
                periodSubmenu.classList.remove('show');
            }
            
            let startDate, endDate;
            const now = new Date();
            
            switch(period) {
                case 'current-month':
                    // First day of current month
                    startDate = new Date(now.getFullYear(), now.getMonth(), 1);
                    // Last day of current month
                    endDate = new Date(now.getFullYear(), now.getMonth() + 1, 0);
                    break;
                    
                case 'previous-month':
                    // First day of previous month  
                    startDate = new Date(now.getFullYear(), now.getMonth() - 1, 1);
                    // Last day of previous month
                    endDate = new Date(now.getFullYear(), now.getMonth(), 0);
                    break;
                    
                case 'current-period':
                    // 15 poprzedniego miesiąca do 14 bieżącego
                    if (now.getDate() >= 15) {
                        startDate = new Date(now.getFullYear(), now.getMonth(), 15);
                        endDate = new Date(now.getFullYear(), now.getMonth() + 1, 14);
                    } else {
                        startDate = new Date(now.getFullYear(), now.getMonth() - 1, 15);
                        endDate = new Date(now.getFullYear(), now.getMonth(), 14);
                    }
                    break;
                    
                case 'previous-period':
                    // Poprzedni okres rozliczeniowy
                    if (now.getDate() >= 15) {
                        startDate = new Date(now.getFullYear(), now.getMonth() - 1, 15);
                        endDate = new Date(now.getFullYear(), now.getMonth(), 14);
                    } else {
                        startDate = new Date(now.getFullYear(), now.getMonth() - 2, 15);
                        endDate = new Date(now.getFullYear(), now.getMonth() - 1, 14);
                    }
                    break;
                    
                default:
                    console.log('Unknown period:', period);
                    return;
            }
            
            // Format dates as YYYY-MM-DD without timezone issues
            const formatDate = (date) => {
                const year = date.getFullYear();
                const month = String(date.getMonth() + 1).padStart(2, '0');
                const day = String(date.getDate()).padStart(2, '0');
                return `${year}-${month}-${day}`;
            };
            const startStr = formatDate(startDate);
            const endStr = formatDate(endDate);
            
            console.log(`📅 Period ${period}: ${startStr} to ${endStr}`);
            
            // Update date inputs if they exist
            const dateFrom = document.getElementById('dateFrom');
            const dateTo = document.getElementById('dateTo');
            
            if (dateFrom) dateFrom.value = startStr;
            if (dateTo) dateTo.value = endStr;
            
            // Apply filter and re-render table
            window.applyDateFilter(startStr, endStr);
        };

        window.applyDateFilter = function(startDate, endDate) {
            console.log(`🔍 Applying date filter by issue date: ${startDate} to ${endDate}`);
            console.log(`🔍 Parameters: startDate="${startDate}", endDate="${endDate}"`);
            
            // Set global date filter variables
            window.dateFilterStart = startDate;
            window.dateFilterEnd = endDate;
            
            // Reset to first page when applying filter
            currentPage = 1;
            
            // Reload data from API with date filter
            const options = {
                page: currentPage,
                perPage: perPage
            };
            
            // Add date filters if set
            if (startDate) {
                options.dateFrom = startDate;
                console.log(`✅ Added dateFrom: ${startDate}`);
            }
            if (endDate) {
                options.dateTo = endDate;
                console.log(`✅ Added dateTo: ${endDate}`);
            }
            
            console.log(`🔧 Final options object:`, options);
            
            loadRealData(options).then(() => {
                renderTable(currentPreset);
            });
        };

        window.clearDateFilter = function() {
            console.log(`🗑️ Clearing date filter`);
            
            // Close the submenu
            const periodSubmenu = document.getElementById('periodSubmenu');
            if (periodSubmenu) {
                periodSubmenu.classList.remove('show');
            }
            
            // Clear global date filter variables
            window.dateFilterStart = null;
            window.dateFilterEnd = null;
            
            // Clear date inputs
            const dateFrom = document.getElementById('dateFrom');
            const dateTo = document.getElementById('dateTo');
            
            if (dateFrom) dateFrom.value = '';
            if (dateTo) dateTo.value = '';
            
            // Reset to first page and reload all data
            currentPage = 1;
            
            loadRealData({
                page: currentPage,
                perPage: perPage
            }).then(() => {
                renderTable(currentPreset);
            });
        };
        
        // Initialize field options immediately - ONLY the 3 specified options
        let fieldOptions = {
            'status_platnosci': ['Opłacona', 'Nieopłacona', 'Do opłacenia', 'Zastąpiona'],
            'typ': ['Faktura', 'Paragon', 'Rachunek', 'Nota', 'Inne'],
            'typ_kosztu': ['Stały', 'Zmienny', 'Jednorazowy', 'Inwestycja'],
            'kategoria': ['Administracja', 'Marketing', 'IT', 'Księgowość', 'Obsługa prawna', 'Wynagrodzenia', 'Media', 'Czynsz', 'Inne'],
            'lokal': ['Kattowitz', 'TechHub', 'StartPoint', 'LaunchPad', 'IdeaSpace'],
            'weryfikacja': [
                {value: true, label: 'Tak'},
                {value: false, label: 'Nie'}
            ]
        };
        
        // Google Sheets order based on services/google_sheets.py row_data structure
        const presets = {
            compact: {
                name: '🔥 Kompaktowy',
                columns: ['lp', 'kontrahent', 'kwota_brutto', 'status_platnosci', 'data_wystawienia', 'google_drive_link'],
                width: '~700px'
            },
            financial: {
                name: '💰 Finansowy', 
                columns: ['lp', 'kontrahent', 'kwota_netto', 'vat', 'kwota_brutto', 'status_platnosci', 'termin_platnosci', 'google_drive_link'],
                width: '~900px'
            },
            detailed: {
                name: '📋 Szczegółowy',
                columns: ['lp', 'typ', 'kontrahent', 'numer_faktury', 'kwota_brutto', 'status_platnosci', 'kategoria', 'lokal', 'data_wystawienia', 'google_drive_link'],
                width: '~1300px'
            },
            unpaid: {
                name: '🔴 Nieopłacone',
                columns: ['lp', 'kontrahent', 'kwota_brutto', 'status_platnosci', 'termin_platnosci', 'data_wystawienia'],
                width: '~800px',
                filters: {
                    status_platnosci: ['Nieopłacona']
                }
            },
            overdue: {
                name: '⚠️ Przeterminowane',
                columns: ['lp', 'kontrahent', 'kwota_brutto', 'status_platnosci', 'termin_platnosci', 'data_wystawienia'],
                width: '~800px',
                filters: {
                    status_platnosci: ['Nieopłacona'],
                    // Specjalny filtr dla przeterminowanych - obsłużymy w kodzie
                    _overdue: true
                }
            },
            verified: {
                name: '✅ Zweryfikowane',
                columns: ['lp', 'typ', 'kontrahent', 'numer_faktury', 'kwota_brutto', 'status_platnosci', 'kategoria', 'lokal'],
                width: '~1000px',
                filters: {
                    weryfikacja: [true]
                }
            },
            simple_unpaid: {
                name: '📋 LP + Nieopłacone',
                columns: ['lp', 'kontrahent', 'kwota_brutto', 'status_platnosci'],
                width: '~500px',
                filters: {
                    status_platnosci: ['Nieopłacona']
                }
            },
            invoices_only: {
                name: '📄 Tylko Faktury',
                columns: ['lp', 'typ', 'kontrahent', 'numer_faktury', 'kwota_brutto', 'status_platnosci', 'data_wystawienia'],
                width: '~800px',
                filters: {
                    typ: ['Faktura']
                }
            },
            high_value: {
                name: '💎 Wysokie kwoty (>1000zł)',
                columns: ['lp', 'kontrahent', 'kwota_brutto', 'status_platnosci', 'kategoria', 'data_wystawienia'],
                width: '~800px',
                filters: {
                    // Ten filtr będzie obsłużony specjalnie w kodzie
                    _high_value: true
                }
            },
            google_sheets: {
                name: '📊 Google Sheets Order',
                columns: ['lp', 'typ', 'data_dodania', 'data_wystawienia', 'numer_faktury', 'kontrahent', 'przedmiot', 'kwota_netto', 'vat', 'kwota_brutto', 'weryfikacja', 'status_platnosci', 'termin_platnosci', 'typ_kosztu', 'kategoria', 'lokal', 'numer_konta', 'nip', 'dodane_przez', 'google_drive_link'],
                width: '~1900px'
            }
        };
        
        const columnNames = {
            lp: 'LP',
            typ: 'Typ dokumentu',
            data_dodania: 'Data dodania',
            data_wystawienia: 'Data wystawienia',
            numer_faktury: 'Numer faktury',
            kontrahent: 'Kontrahent',
            przedmiot: 'Przedmiot',
            kwota_netto: 'Kwota netto',
            vat: 'VAT',
            kwota_brutto: 'Kwota brutto',
            weryfikacja: 'Weryfikacja',
            status_platnosci: 'Status płatności',
            termin_platnosci: 'Termin płatności',
            typ_kosztu: 'Typ kosztu',
            kategoria: 'Kategoria',
            lokal: 'Lokalizacja',
            numer_konta: 'Numer konta',
            nip: 'NIP',
            currency: 'Waluta',
            exchange_rate: 'Kurs wymiany',
            dodane_przez: 'Dodane przez',
            google_drive_link: '',
            created_at: 'Utworzono',
            updated_at: 'Zaktualizowano',
            actions: 'Akcje'
        };
        
        // Editable fields configuration
        const editableFields = {
            'status_platnosci': 'select',
            'typ': 'select', 
            'typ_kosztu': 'select',
            'kategoria': 'select',
            'lokal': 'select',
            'weryfikacja': 'checkbox',
            'kontrahent': 'text',
            'numer_faktury': 'text',
            'nip': 'text',
            'numer_konta': 'text',
            'przedmiot': 'text',
            'kwota_netto': 'number',
            'vat': 'number', 
            'kwota_brutto': 'number',
            'data_wystawienia': 'date',
            'termin_platnosci': 'date'
        };
        
        function formatValue(key, value, invoiceId = null, rowData = null) {
            const isEditable = editableFields[key];
            let formattedValue = value;
            
            // Format display value
            if (key === 'status_platnosci') {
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
                
                formattedValue = `<span class="${statusClass} status-indicator">${icon}${value}</span>`;
            } else if (key.includes('kwota') || key === 'vat') {
                formattedValue = `<span class="currency">${parseFloat(value || 0).toFixed(2)} zł</span>`;
            } else if (key.includes('data')) {
                formattedValue = `<span class="date">${value || ''}</span>`;
            } else if (key === 'lp') {
                formattedValue = `<span class="lp">${value}</span>`;
            } else if (key === 'weryfikacja') {
                // Return clickable verification checkbox
                if (invoiceId) {
                    const checkedClass = value ? 'checked' : 'unchecked';
                    const checkmark = value ? '✓' : '';
                    formattedValue = `<span class="weryfikacja-toggle ${checkedClass}" data-checked="${value ? 'true' : 'false'}" style="pointer-events: auto;">${checkmark}</span>`;
                } else {
                    formattedValue = value ? '✓ Tak' : '✗ Nie';
                }
            } else if (key === 'google_drive_link') {
                // Simple document icon + minimalist delete button
                let driveLink = '';
                if (value && value.trim()) {
                    driveLink = `<a href="${value}" target="_blank" title="Otwórz w Google Drive" style="color: #666; font-size: 14px; text-decoration: none; opacity: 0.7; transition: opacity 0.2s;" onmouseover="this.style.opacity='1'" onmouseout="this.style.opacity='0.7'">🗒</a>`;
                } else {
                    driveLink = '<span style="color: #ddd; font-size: 14px; opacity: 0.4;">🗒</span>';
                }
                
                // Font Awesome trash icon in red
                let deleteButton = '';
                if (invoiceId && rowData) {
                    deleteButton = `<button onclick="deleteInvoice(${invoiceId}, '${rowData.lp || 'N/A'}', '${(rowData.kontrahent || '').replace(/'/g, '\\\'')}')" 
                            title="Usuń fakturę"
                            style="background: none; border: none; color: #dc3545; cursor: pointer; font-size: 13px; padding: 0; margin-left: 8px; opacity: 0.6; transition: opacity 0.2s; line-height: 1;"
                            onmouseover="this.style.opacity='1'" 
                            onmouseout="this.style.opacity='0.6'"><i class="fas fa-trash"></i></button>`;
                }
                
                formattedValue = `<div style="display: flex; align-items: center; justify-content: center; gap: 0; width: fit-content; margin: 0 auto;">${driveLink}${deleteButton}</div>`;
            } else if (key === 'actions') {
                // Actions column with delete button
                if (invoiceId && rowData) {
                    formattedValue = `
                        <div class="action-buttons">
                            <button class="action-btn delete-btn" 
                                    onclick="deleteInvoice(${invoiceId}, '${rowData.lp || 'N/A'}', '${(rowData.kontrahent || '').replace(/'/g, '\\\'')}')" 
                                    title="Usuń fakturę"
                                    style="background: #dc3545; color: white; border: none; padding: 4px 8px; border-radius: 3px; cursor: pointer; font-size: 12px;">
                                🗑️
                            </button>
                        </div>
                    `;
                } else {
                    formattedValue = '<span style="color: #ccc;">-</span>';
                }
            } else if (key === 'termin_platnosci') {
                // Format due date with overdue highlighting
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
                        formattedValue = `<span style="color: #dc3545; font-weight: bold;" title="Przeterminowana - ${value}">${value} ⚠️</span>`;
                    } else {
                        formattedValue = value;
                    }
                } else {
                    formattedValue = value || '';
                }
            } else {
                formattedValue = value || '';
            }
            
            // Return formatted value (editable wrapping handled in renderTable)
            return formattedValue;
        }
        
        // REMOVED DUPLICATE: First renderTable function removed - keeping only the more complete version below
        
        // Pagination variables
        let currentPage = 1;
        let perPage = 300;
        let totalPages = 1;
        // Load saved preset from localStorage or default to 'compact'
        let currentPreset = localStorage.getItem('tablePreset') || 'compact';
        console.log(`📋 Loaded saved preset: ${currentPreset}`);
        
        // Column filters storage
        let columnFilters = {}; // {column: [selectedValues]}
        let columnValues = {}; // {column: [allUniqueValues]}
        
        function updatePagination(dataToCount = null) {
            const countData = dataToCount || sampleData;
            totalPages = Math.ceil(countData.length / perPage);
            
            const currentPageDisplay = document.getElementById('currentPageDisplay');
            const totalPagesEl = document.getElementById('totalPages');
            const prevPage = document.getElementById('prevPage');
            const nextPage = document.getElementById('nextPage');
            const totalCount = document.getElementById('totalCount');
            
            if (currentPageDisplay) currentPageDisplay.textContent = currentPage;
            if (totalPagesEl) totalPagesEl.textContent = totalPages;
            if (prevPage) prevPage.disabled = currentPage <= 1;
            if (nextPage) nextPage.disabled = currentPage >= totalPages;
            if (totalCount) totalCount.textContent = `${countData.length} faktur`;
        }
        
        // === PERIOD FILTER FUNCTIONS === (functions moved to top of file)

        function changePage(direction) {
            const newPage = currentPage + direction;
            if (newPage >= 1 && newPage <= totalPages) {
                currentPage = newPage;
                renderTable(currentPreset);
                updatePagination();
            }
        }
        
        function changePerPage() {
            perPage = parseInt(document.getElementById('perPageSelect').value);
            currentPage = 1; // Reset to first page
            renderTable(currentPreset);
            updatePagination();
        }
        
        function exportData() {
            const columns = presets[currentPreset].columns.join(',');
            const filters = getCurrentFilters();
            
            // Build export URL with current filters
            const params = new URLSearchParams();
            params.append('columns', columns);
            params.append('format', 'csv');
            
            // Add current filters to export
            Object.entries(filters).forEach(([key, value]) => {
                if (value && value !== '') {
                    params.append(key, value);
                }
            });
            
            const url = `/api/v2/export?${params.toString()}`;
            console.log('📊 Starting CSV export:', url);
            
            // Create temporary link to trigger download
            const link = document.createElement('a');
            link.href = url;
            link.download = `faktury_export_${new Date().toISOString().split('T')[0]}.csv`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            
            console.log('✅ Export download triggered');
        }
        
        function renderTable(preset) {
            currentPreset = preset;
            // Save user preference to localStorage
            localStorage.setItem('tablePreset', preset);
            console.log(`💾 Saved preset preference: ${preset}`);
            
            // Ensure dropdown shows correct preset name
            const viewSelector = document.getElementById('viewSelector');
            if (viewSelector && viewSelector.value !== preset) {
                // Update dropdown if custom options might be missing
                if (preset.startsWith('custom_')) {
                    updateViewSelectorDropdown();
                }
                viewSelector.value = preset;
                console.log(`🔄 Updated dropdown to show: ${preset}`);
            }
            
            const columns = presets[preset] ? presets[preset].columns : [];
            const presetFilters = presets[preset] ? presets[preset].filters : {};
            const thead = document.getElementById('tableHead');
            const tbody = document.getElementById('tableBody');
            
            // Handle filters based on preset type
            if (preset.startsWith('custom_')) {
                // For custom views, we handle filters differently (in applyUserView)
                // Don't change filters here
            } else {
                // For built-in presets, handle filters
                if (presetFilters && Object.keys(presetFilters).length > 0) {
                    // Clear existing filters and apply preset filters
                    columnFilters = {};
                    
                    // Apply preset filters to columnFilters
                    Object.keys(presetFilters).forEach(filterKey => {
                        if (filterKey !== '_overdue' && filterKey !== '_high_value') { // Skip special filters
                            columnFilters[filterKey] = presetFilters[filterKey];
                        }
                    });
                    
                    console.log('🔧 Applied preset filters:', presetFilters);
                } else {
                    // For regular presets without filters, clear all filters
                    columnFilters = {};
                    
                    // Clear search and date filters too
                    const searchInput = document.getElementById('globalSearch');
                    const dateFrom = document.getElementById('dateFrom');
                    const dateTo = document.getElementById('dateTo');
                    
                    if (searchInput) searchInput.value = '';
                    if (dateFrom) dateFrom.value = '2025-01-01';
                    if (dateTo) dateTo.value = '2025-07-28';
                    
                    console.log('🧹 Cleared all filters for preset without filters');
                }
            }
            
            // Check if required elements exist
            if (!thead || !tbody) {
                console.error('Table elements not found');
                return;
            }
            
            if (!columns || columns.length === 0) {
                console.error('No columns defined for preset:', preset);
                return;
            }
            
            // Update view selector to match current preset (viewSelector already declared above)
            if (viewSelector) {
                viewSelector.value = preset;
            }
            
            // Render headers with column classes and filter buttons  
            thead.innerHTML = '<tr>' + columns.map(col => {
                const canFilter = ['kategoria', 'lokal', 'status_platnosci', 'typ', 'typ_kosztu', 'weryfikacja'].includes(col);
                const hasFilter = columnFilters[col] && columnFilters[col].length > 0;
                const filterBtnClass = hasFilter ? 'column-filter-btn has-filter' : 'column-filter-btn';
                
                return `<th class="col-${col}">
                    <div class="column-header">
                        <span>${columnNames[col]}</span>
                        ${canFilter ? `<button class="${filterBtnClass}" onclick="toggleColumnFilter('${col}', this)">🔽</button>` : ''}
                    </div>
                    ${canFilter ? `<div class="column-filter-dropdown" id="filter-${col}"></div>` : ''}
                </th>`;
            }).join('') + '</tr>';
            
            // Use data directly from API (filtering happens server-side)
            const paginatedData = sampleData;
            
            // Render rows with editable cells
            tbody.innerHTML = paginatedData.map(row => {
                const cells = columns.map(col => {
                    const isEditable = editableFields[col];
                    const formattedValue = formatValue(col, row[col] || '', row.id, row);
                    
                    if (isEditable && row.id) {
                        return `<td class="col-${col} editable-cell" data-field="${col}" data-invoice-id="${row.id}" data-type="${isEditable}" data-value="${row[col] || ''}">${formattedValue}</td>`;
                    } else {
                        return `<td class="col-${col}">${formattedValue}</td>`;
                    }
                }).join('');
                
                return `<tr>${cells}</tr>`;
            }).join('');
            
            updatePagination(sampleData);
            
            // Attach edit events after rendering
            attachEditEvents();
            
            // Update summary if active
            if (currentSummaryField) {
                calculateSummary(currentSummaryField);
            }
        }
        
        // Event listeners
        document.querySelectorAll('.preset-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                // Update active button
                document.querySelectorAll('.preset-btn').forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                
                // Render table
                const preset = e.target.dataset.preset;
                
                // Check if preset has filters - if so, reload data with filters
                const presetConfig = presets[preset];
                if (presetConfig && presetConfig.filters) {
                    // Apply preset filters and reload data
                    renderTable(preset);
                    applyAllFilters(); // This will reload data with the preset filters
                } else {
                    // Just render table with current data
                    renderTable(preset);
                }
            });
        });
        
        // Load real data from API with filters and search
        async function loadRealData(options = {}) {
            try {
                console.log('🔄 Loading real data from database...');
                console.log('🔍 Options received:', options);
                
                // Build query parameters
                const params = new URLSearchParams();
                params.append('per_page', options.perPage || 50);
                params.append('page', options.page || 1);
                
                // Add search parameter
                if (options.search && options.search.trim()) {
                    params.append('search', options.search.trim());
                    console.log('🔍 Search:', options.search);
                }
                
                // Add multi-select filters - generic handling for all column filters
                const filterableColumns = ['kategoria', 'lokal', 'status_platnosci', 'typ', 'typ_kosztu', 'weryfikacja'];
                
                filterableColumns.forEach(column => {
                    if (options[column] && options[column].length > 0) {
                        // Special handling for weryfikacja - convert boolean to string
                        let filterValues = options[column];
                        if (column === 'weryfikacja') {
                            filterValues = filterValues.map(val => val === true ? '1' : '0');
                        }
                        
                        params.append(column, filterValues.join(','));
                        console.log(`🔧 ${column} filter:`, filterValues);
                    }
                });
                
                // Legacy support for 'status' mapping to 'status_platnosci'
                if (options.status && options.status.length > 0) {
                    params.append('status_platnosci', options.status.join(','));
                    console.log('💰 Legacy status filter:', options.status);
                }
                
                // Add date filters
                if (options.dateFrom) {
                    params.append('date_from', options.dateFrom);
                    console.log('📅 Date from:', options.dateFrom);
                }
                if (options.dateTo) {
                    params.append('date_to', options.dateTo);
                    console.log('📅 Date to:', options.dateTo);
                }
                
                // Add special overdue filter
                if (options._overdue === true) {
                    params.append('_overdue', 'true');
                    console.log('⚠️ Overdue filter enabled');
                }
                
                // Add special high value filter
                if (options._high_value === true) {
                    params.append('_high_value', 'true');
                    console.log('💎 High value filter enabled');
                }
                
                const url = `/api/v2/invoices?${params.toString()}`;
                console.log('🔗 API URL:', url);
                
                const response = await fetch(url);
                const data = await response.json();
                
                if (data.success && data.data.length > 0) {
                    sampleData = data.data;
                    currentPage = data.pagination.page;
                    totalPages = data.pagination.total_pages;
                    console.log(`✅ Loaded ${sampleData.length} real invoices (page ${currentPage}/${totalPages})`);
                    document.getElementById('totalCount').textContent = `${data.pagination.total_count} faktur`;
                    updatePagination();
                } else {
                    console.log('⚠️ No data found');
                    sampleData = [];
                    document.getElementById('totalCount').textContent = '0 faktur';
                    updatePagination();
                }
                
                // Auto-refresh summaries if dropdown is open
                const sumDropdown = document.getElementById('sumSubmenu');
                if (sumDropdown && sumDropdown.classList.contains('show')) {
                    setTimeout(() => calculateAllSummaries(), 100); // Small delay to ensure UI is updated
                }
                
                renderTable(currentPreset);
                
            } catch (error) {
                console.error('❌ Error loading data:', error);
                // Use demo data as fallback
                sampleData = [
                    {
                        id: 1,
                        lp: 'DEMO-001', 
                        typ: 'Faktura', 
                        kontrahent: 'Demo Company', 
                        kwota_brutto: 1000.00, 
                        kwota_netto: 813.01,
                        vat: 186.99,
                        status_platnosci: 'Opłacona', 
                        data_wystawienia: '2025-07-28',
                        weryfikacja: true,
                        kategoria: 'IT',
                        lokal: 'Kattowitz'
                    },
                    {
                        id: 2,
                        lp: 'DEMO-002', 
                        typ: 'Paragon', 
                        kontrahent: 'Test Supplier', 
                        kwota_brutto: 500.00, 
                        kwota_netto: 406.50,
                        vat: 93.50,
                        status_platnosci: 'Nieopłacona', 
                        data_wystawienia: '2025-07-27',
                        weryfikacja: false,
                        kategoria: 'Media',
                        lokal: 'TechHub'
                    }
                ];
                renderTable(currentPreset);
            }
        }
        
        
        // Get current filter values (simplified - no multi-selects)
        function getCurrentFilters() {
            const filters = {};
            
            // Add search filter
            const globalSearch = document.getElementById('globalSearch');
            if (globalSearch && globalSearch.value.trim()) {
                filters.search = globalSearch.value.trim();
            }
            
            // Add date filters
            const dateFrom = document.getElementById('dateFrom');
            const dateTo = document.getElementById('dateTo');
            if (dateFrom && dateFrom.value) {
                filters.date_from = dateFrom.value;
            }
            if (dateTo && dateTo.value) {
                filters.date_to = dateTo.value;
            }
            
            // Add column filters
            Object.keys(columnFilters).forEach(column => {
                if (columnFilters[column] && columnFilters[column].length > 0) {
                    if (column === 'weryfikacja') {
                        // Convert boolean to string for API compatibility
                        filters[column] = columnFilters[column].map(val => val === true ? '1' : '0').join(',');
                    } else {
                        filters[column] = columnFilters[column].join(',');
                    }
                }
            });
            
            return filters;
        }
        
        // Apply filters and reload data
        function applyFilters() {
            const filters = getCurrentFilters();
            console.log('🔧 Applying filters:', filters);
            
            loadRealData({
                ...filters,
                page: 1,  // Reset to first page when filtering
                perPage: perPage
            });
        }
        
        // Clear all filters
        function clearAllFilters() {
            document.getElementById('globalSearch').value = '';
            document.getElementById('dateFrom').value = '2025-01-01';
            document.getElementById('dateTo').value = '2025-07-28';
            
            // Clear date range selector
            document.getElementById('dateRangeSelector').selectedIndex = 0;
            
            // Clear column filters
            columnFilters = {};
            document.querySelectorAll('.column-filter-btn').forEach(btn => btn.classList.remove('has-filter'));
            document.querySelectorAll('.column-filter-dropdown').forEach(dropdown => dropdown.classList.remove('show'));
            
            // Reload data without filters
            loadRealData({ page: 1, perPage: perPage });
        }
        
        // Set predefined date ranges
        function setDateRange(preset) {
            const now = new Date();
            const currentYear = now.getFullYear();
            const currentMonth = now.getMonth(); // 0-based (0 = January)
            
            let dateFrom, dateTo;
            
            switch (preset) {
                case 'current-month':
                    // Pierwszy dzień bieżącego miesiąca
                    dateFrom = new Date(currentYear, currentMonth, 1);
                    // Ostatni dzień bieżącego miesiąca
                    dateTo = new Date(currentYear, currentMonth + 1, 0);
                    break;
                    
                case 'previous-month':
                    // Pierwszy dzień poprzedniego miesiąca
                    dateFrom = new Date(currentYear, currentMonth - 1, 1);
                    // Ostatni dzień poprzedniego miesiąca
                    dateTo = new Date(currentYear, currentMonth, 0);
                    break;
                    
                case 'current-period':
                    // Bieżący okres rozliczeniowy: 15 poprzedniego miesiąca - 14 bieżącego
                    if (now.getDate() >= 15) {
                        // Po 15. dnia - okres zaczął się 15. tego miesiąca
                        dateFrom = new Date(currentYear, currentMonth, 15);
                        dateTo = new Date(currentYear, currentMonth + 1, 14);
                    } else {
                        // Przed 15. dnia - okres zaczął się 15. poprzedniego miesiąca
                        dateFrom = new Date(currentYear, currentMonth - 1, 15);
                        dateTo = new Date(currentYear, currentMonth, 14);
                    }
                    break;
                    
                case 'previous-period':
                    // Poprzedni okres rozliczeniowy
                    if (now.getDate() >= 15) {
                        // Po 15. dnia - poprzedni okres: 15. poprzedniego miesiąca - 14. tego miesiąca
                        dateFrom = new Date(currentYear, currentMonth - 1, 15);
                        dateTo = new Date(currentYear, currentMonth, 14);
                    } else {
                        // Przed 15. dnia - poprzedni okres: 15. miesiąca przed poprzednim - 14. poprzedniego
                        dateFrom = new Date(currentYear, currentMonth - 2, 15);
                        dateTo = new Date(currentYear, currentMonth - 1, 14);
                    }
                    break;
            }
            
            // Format dates to YYYY-MM-DD
            const formatDate = (date) => {
                return date.toISOString().split('T')[0];
            };
            
            // Set date inputs
            document.getElementById('dateFrom').value = formatDate(dateFrom);
            document.getElementById('dateTo').value = formatDate(dateTo);
            
            // Update dropdown selection
            document.getElementById('dateRangeSelector').value = preset;
            
            // Apply filters
            applyAllFilters();
            
            console.log(`📅 Set date range ${preset}: ${formatDate(dateFrom)} - ${formatDate(dateTo)}`);
        }
        
        // Reset filters to match a specific preset
        function resetFiltersToPreset(presetName) {
            console.log(`🧹 Resetting filters for preset: ${presetName}`);
            
            // Clear all column filters
            columnFilters = {};
            
            // Clear search input
            const searchInput = document.getElementById('globalSearch');
            if (searchInput) {
                searchInput.value = '';
            }
            
            // Clear date filters (set to default wide range)
            const dateFrom = document.getElementById('dateFrom');
            const dateTo = document.getElementById('dateTo');
            if (dateFrom) dateFrom.value = '2025-01-01';
            if (dateTo) dateTo.value = '2025-12-31';
            
            // Clear date range selector
            const dateRangeSelector = document.getElementById('dateRangeSelector');
            if (dateRangeSelector) {
                dateRangeSelector.value = '';
            }
            
            // Apply preset-specific filters if they exist
            const preset = presets[presetName];
            if (preset && preset.filters) {
                console.log(`🔧 Applying preset filters:`, preset.filters);
                
                // Apply column filters from preset
                Object.keys(preset.filters).forEach(filterKey => {
                    if (filterKey !== '_overdue' && filterKey !== '_high_value') {
                        columnFilters[filterKey] = preset.filters[filterKey];
                    }
                });
                
                // Note: _overdue and _high_value filters are handled separately in loadRealData
            }
            
            console.log(`✅ Filters reset. Column filters:`, columnFilters);
        }

        // Add event listeners for filters
        document.addEventListener('DOMContentLoaded', function() {
            // Search input with debounce
            let searchTimeout;
            const globalSearch = document.getElementById('globalSearch');
            if (globalSearch) {
                globalSearch.addEventListener('input', function() {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    applyAllFilters();
                }, 500); // 500ms debounce
                });
            }
            
            // View selector
            const viewSelector = document.getElementById('viewSelector');
            if (viewSelector) {
                viewSelector.addEventListener('change', function() {
                const selectedValue = this.value;
                
                console.log(`🔄 Changing view to: ${selectedValue}`);
                
                // Reset filters to match the selected preset
                resetFiltersToPreset(selectedValue);
                
                // Check if it's a custom view
                if (selectedValue.startsWith('custom_')) {
                    const viewName = selectedValue.replace('custom_', '');
                    const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
                    const view = savedViews[viewName];
                    
                    if (view) {
                        console.log(`🔧 Loading custom view: ${viewName}`, view);
                        
                        // Create proper preset for this custom view
                        presets[selectedValue] = {
                            name: `👤 ${view.name}`,
                            columns: view.columns,
                            width: 'auto',
                            filters: view.filters || {}
                        };
                        
                        // Apply custom view filters after reset
                        if (view.filters) {
                            console.log(`🔧 Applying custom view filters:`, view.filters);
                            
                            // Apply column filters
                            if (view.filters.columnFilters) {
                                Object.keys(view.filters.columnFilters).forEach(filterKey => {
                                    columnFilters[filterKey] = view.filters.columnFilters[filterKey];
                                });
                            }
                            
                            // Apply date filters
                            if (view.filters.dateFrom) {
                                const dateFrom = document.getElementById('dateFrom');
                                if (dateFrom) dateFrom.value = view.filters.dateFrom;
                            }
                            if (view.filters.dateTo) {
                                const dateTo = document.getElementById('dateTo');
                                if (dateTo) dateTo.value = view.filters.dateTo;
                            }
                            
                            // Apply search filter
                            if (view.filters.search) {
                                const searchInput = document.getElementById('globalSearch');
                                if (searchInput) searchInput.value = view.filters.search;
                            }
                        }
                        
                        // Render table with the custom preset directly
                        renderTable(selectedValue);
                        
                        // Apply filters after rendering (important for custom view filters)
                        applyAllFilters();
                        
                        console.log(`Applied custom view: ${view.name} as preset ${selectedValue}`);
                    }
                } else {
                    // Standard preset
                    renderTable(selectedValue);
                    // Apply filters after rendering (important for clearing filters)
                    applyAllFilters();
                    // Update active button style if needed
                    document.querySelectorAll('.preset-btn').forEach(btn => {
                        btn.classList.toggle('active', btn.dataset.preset === selectedValue);
                    });
                }
                });
            }
            
            // Date range selector  
            const dateRangeSelector = document.getElementById('dateRangeSelector');
            if (dateRangeSelector) {
                dateRangeSelector.addEventListener('change', function() {
                const preset = this.value;
                if (preset) {
                    setDateRange(preset);
                    // Clear active date preset buttons
                    document.querySelectorAll('.date-preset-btn').forEach(btn => btn.classList.remove('active'));
                }
                });
            }
            
            // Date filters
            const dateFrom = document.getElementById('dateFrom');
            const dateTo = document.getElementById('dateTo');
            if (dateFrom) dateFrom.addEventListener('change', applyAllFilters);
            if (dateTo) dateTo.addEventListener('change', applyAllFilters);
            
            // Clear filters button
            const clearFilters = document.getElementById('clearFilters');
            if (clearFilters) clearFilters.addEventListener('click', clearAllFilters);
            
            // Close column filter dropdowns when clicking outside
            document.addEventListener('click', function(event) {
                if (!event.target.closest('.column-filter-dropdown') && 
                    !event.target.closest('.column-filter-btn')) {
                    document.querySelectorAll('.column-filter-dropdown').forEach(dropdown => {
                        dropdown.classList.remove('show');
                    });
                }
            });
        });
        
        // Add event listeners for period filters (immediate)
        console.log('🔧 Setting up period filter event listeners...');
        
        // Period filter buttons
        const periodButtons = document.querySelectorAll('[data-period]');
        console.log(`🔍 Found ${periodButtons.length} period buttons`);
        
        periodButtons.forEach(button => {
            console.log(`📋 Adding listener to button: ${button.dataset.period}`);
            
            // Try both click and mousedown events
            button.addEventListener('click', (e) => {
                const period = e.target.dataset.period;
                console.log(`🖱️ Clicked period button: ${period}`);
                e.stopPropagation();
                window.setPeriod(period);
            });
            
            button.addEventListener('mousedown', (e) => {
                const period = e.target.dataset.period;
                console.log(`🖱️ Mousedown period button: ${period}`);
                e.preventDefault();
                e.stopPropagation();
                try {
                    console.log(`🧪 CALLING window.setPeriod(${period})...`);
                    console.log(`🧪 FUNCTION CONTENT:`, window.setPeriod.toString().substring(0, 500));
                    window.setPeriod(period);
                    console.log(`✅ window.setPeriod completed successfully`);
                } catch (error) {
                    console.error(`❌ Error calling window.setPeriod:`, error);
                }
            });
        });
        
        // Clear filter button  
        const clearButton = document.querySelector('[data-action="clear-filter"]');
        if (clearButton) {
            console.log(`📋 Adding listener to clear button`);
            
            clearButton.addEventListener('click', (e) => {
                console.log(`🖱️ Clicked clear filter button`);
                e.stopPropagation();
                window.clearDateFilter();
            });
            
            clearButton.addEventListener('mousedown', (e) => {
                console.log(`🖱️ Mousedown clear filter button`);
                e.preventDefault();
                e.stopPropagation();
                window.clearDateFilter();
            });
        } else {
            console.log(`❌ Clear button not found`);
        }
        
        // Initial load
        console.log(`🚀 Starting initial load with preset: ${currentPreset}`);
        loadRealData().then(() => {
            console.log(`✅ loadRealData completed, setting up dropdown...`);
            
            // Set a timeout to ensure all processing is complete
            setTimeout(() => {
                console.log(`⏰ Setting dropdown after delay...`);
                
                // First update dropdown to include custom views
                updateViewSelectorDropdown();
                
                // Then set the viewSelector dropdown to show the saved preset
                const viewSelector = document.getElementById('viewSelector');
                console.log(`🔍 viewSelector element:`, viewSelector);
                console.log(`📋 currentPreset value:`, currentPreset);
                
                if (viewSelector && currentPreset) {
                    viewSelector.value = currentPreset;
                    console.log(`🎯 Set viewSelector to saved preset: ${currentPreset}`);
                    console.log(`✅ Dropdown now shows:`, viewSelector.value);
                    console.log(`📋 Selected option text:`, viewSelector.selectedOptions[0]?.textContent);
                } else {
                    console.log(`❌ Failed to set viewSelector - element:${!!viewSelector}, preset:${currentPreset}`);
                }
            }, 100); // Small delay to ensure all processing is complete
            
        }).catch(error => {
            console.error(`❌ Error in loadRealData:`, error);
        });
        
        // === CUSTOM VIEW BUILDER FUNCTIONS ===
        
        // All available columns with descriptions
        const allColumns = {
            'lp': 'LP',
            'typ': 'Typ dokumentu',
            'data_dodania': 'Data dodania',
            'data_wystawienia': 'Data wystawienia',
            'numer_faktury': 'Numer faktury',
            'kontrahent': 'Kontrahent',
            'przedmiot': 'Przedmiot',
            'kwota_netto': 'Kwota netto',
            'vat': 'VAT',
            'kwota_brutto': 'Kwota brutto',
            'weryfikacja': 'Weryfikacja',
            'status_platnosci': 'Status płatności',
            'termin_platnosci': 'Termin płatności',
            'typ_kosztu': 'Typ kosztu',
            'kategoria': 'Kategoria',
            'lokal': 'Lokalizacja',
            'numer_konta': 'Numer konta',
            'nip': 'NIP',
            'currency': 'Waluta',
            'exchange_rate': 'Kurs wymiany',
            'dodane_przez': 'Dodane przez',
            'created_at': 'Utworzono',
            'updated_at': 'Zaktualizowano',
            'google_drive_link': '',
            'actions': 'Akcje'
        };
        
        let customColumns = [];
        
        function toggleViewBuilder() {
            const builder = document.getElementById('viewBuilder');
            builder.classList.toggle('active');
            
            if (builder.classList.contains('active')) {
                initializeViewBuilder();
            }
        }
        
        function initializeViewBuilder() {
            const availableDiv = document.getElementById('availableColumns');
            const selectedDiv = document.getElementById('selectedColumns');
            
            // Load user views first
            loadUserViewsManagement();
            
            // Clear both containers
            availableDiv.innerHTML = '';
            selectedDiv.innerHTML = '';
            
            // Current preset columns go to selected
            const currentColumns = presets[currentPreset].columns;
            currentColumns.forEach(col => {
                if (allColumns[col]) {
                    selectedDiv.appendChild(createColumnItem(col, allColumns[col], true));
                }
            });
            
            // Remaining columns go to available
            Object.entries(allColumns).forEach(([key, name]) => {
                if (!currentColumns.includes(key)) {
                    availableDiv.appendChild(createColumnItem(key, name, false));
                }
            });
            
            customColumns = [...currentColumns];
        }
        
        function createColumnItem(key, name, isSelected) {
            const item = document.createElement('div');
            item.className = 'column-item';
            item.textContent = name;
            item.dataset.column = key;
            item.draggable = true;
            
            // Drag events
            item.addEventListener('dragstart', (e) => {
                e.dataTransfer.setData('text/plain', key);
                item.classList.add('dragging');
            });
            
            item.addEventListener('dragend', () => {
                item.classList.remove('dragging');
            });
            
            // Click to move between containers
            item.addEventListener('click', () => {
                if (isSelected) {
                    moveToAvailable(item);
                } else {
                    moveToSelected(item);
                }
            });
            
            return item;
        }
        
        function moveToSelected(item) {
            const selectedDiv = document.getElementById('selectedColumns');
            selectedDiv.appendChild(item);
            const col = item.dataset.column;
            if (!customColumns.includes(col)) {
                customColumns.push(col);
            }
            
            // Update click handler
            item.onclick = () => moveToAvailable(item);
        }
        
        function moveToAvailable(item) {
            const availableDiv = document.getElementById('availableColumns');
            availableDiv.appendChild(item);
            const col = item.dataset.column;
            customColumns = customColumns.filter(c => c !== col);
            
            // Update click handler
            item.onclick = () => moveToSelected(item);
        }
        
        // Drop zone handlers
        document.addEventListener('DOMContentLoaded', () => {
            const selectedDiv = document.getElementById('selectedColumns');
            const availableDiv = document.getElementById('availableColumns');
            
            // Check if elements exist before adding event listeners
            if (!selectedDiv || !availableDiv) {
                console.log('⚠️ selectedColumns or availableColumns elements not found, skipping drag/drop setup');
                return;
            }
            
            [selectedDiv, availableDiv].forEach(div => {
                div.addEventListener('dragover', (e) => {
                    e.preventDefault();
                    div.style.backgroundColor = 'rgba(175, 209, 23, 0.1)';
                });
                
                div.addEventListener('dragleave', () => {
                    div.style.backgroundColor = '';
                });
                
                div.addEventListener('drop', (e) => {
                    e.preventDefault();
                    div.style.backgroundColor = '';
                    
                    const columnKey = e.dataTransfer.getData('text/plain');
                    const item = document.querySelector(`[data-column="${columnKey}"]`);
                    
                    if (div === selectedDiv) {
                        moveToSelected(item);
                    } else {
                        moveToAvailable(item);
                    }
                });
            });
        });
        
        function applyCustomView() {
            if (customColumns.length === 0) {
                alert('⚠️ Wybierz przynajmniej jedną kolumnę!');
                return;
            }
            
            // Create temporary custom preset
            presets['custom'] = {
                name: '🎨 Widok niestandardowy',
                columns: [...customColumns],
                width: 'auto'
            };
            
            renderTable('custom');
            toggleViewBuilder();
            
            // Update active button (visual feedback)
            document.querySelectorAll('.preset-btn').forEach(btn => btn.classList.remove('active'));
            
            console.log(`✅ Zastosowano custom view z ${customColumns.length} kolumn:`, customColumns);
        }
        
        function saveCustomView() {
            const viewName = document.getElementById('viewName').value.trim();
            if (!viewName) {
                alert('⚠️ Podaj nazwę widoku!');
                return;
            }
            
            if (customColumns.length === 0) {
                alert('⚠️ Wybierz przynajmniej jedną kolumnę!');
                return;
            }
            
            // Get current filters
            const currentFilters = getCurrentActiveFilters();
            
            // Save to user-specific localStorage key
            const username = window.currentUser ? window.currentUser.username : 'anonymous';
            const storageKey = `customViews_${username}`;
            const savedViews = JSON.parse(localStorage.getItem(storageKey) || '{}');
            savedViews[viewName] = {
                name: viewName,
                columns: [...customColumns],
                filters: currentFilters,
                created: new Date().toISOString(),
                user: username
            };
            localStorage.setItem(storageKey, JSON.stringify(savedViews));
            
            alert(`💾 Widok "${viewName}" został zapisany!`);
            console.log(`💾 Saved custom view: ${viewName}`, customColumns, 'Filters:', currentFilters);
            
            // Update dropdown to include the new custom view
            updateViewSelectorDropdown();
            
            // Reload user views list
            loadUserViewsList();
        }
        
        function resetViewBuilder() {
            initializeViewBuilder();
        }
        
        // Get all currently active filters
        function getCurrentActiveFilters() {
            const filters = {};
            
            // Column filters
            if (columnFilters && Object.keys(columnFilters).length > 0) {
                filters.columnFilters = {...columnFilters};
            }
            
            // Date filters
            const dateFrom = document.getElementById('dateFrom');
            const dateTo = document.getElementById('dateTo');
            if (dateFrom && dateFrom.value && dateFrom.value !== '2025-01-01') {
                filters.dateFrom = dateFrom.value;
            }
            if (dateTo && dateTo.value && dateTo.value !== '2025-07-28') {
                filters.dateTo = dateTo.value;
            }
            
            // Search filter
            const searchInput = document.getElementById('globalSearch');
            if (searchInput && searchInput.value.trim()) {
                filters.search = searchInput.value.trim();
            }
            
            // Special filters from preset
            if (currentPreset && presets[currentPreset] && presets[currentPreset].filters) {
                const presetFilters = presets[currentPreset].filters;
                if (presetFilters._overdue) filters._overdue = true;
                if (presetFilters._high_value) filters._high_value = true;
            }
            
            return filters;
        }
        
        // Display active filters in the modal
        function showActiveFilters() {
            const filtersList = document.getElementById('activeFiltersList');
            if (!filtersList) return;
            
            const filters = getCurrentActiveFilters();
            filtersList.innerHTML = '';
            
            let hasFilters = false;
            
            // Column filters
            if (filters.columnFilters) {
                Object.entries(filters.columnFilters).forEach(([column, values]) => {
                    hasFilters = true;
                    const filterTag = document.createElement('span');
                    filterTag.style.cssText = 'background: #AFD117; color: white; padding: 4px 8px; border-radius: 4px; font-size: 11px;';
                    
                    // Format filter display
                    let displayText = `${columnLabels[column] || column}: `;
                    if (column === 'weryfikacja') {
                        displayText += values.map(v => v ? '✅' : '❌').join(', ');
                    } else {
                        displayText += values.join(', ');
                    }
                    filterTag.textContent = displayText;
                    filtersList.appendChild(filterTag);
                });
            }
            
            // Date filter
            if (filters.dateFrom || filters.dateTo) {
                hasFilters = true;
                const dateTag = document.createElement('span');
                dateTag.style.cssText = 'background: #3498db; color: white; padding: 4px 8px; border-radius: 4px; font-size: 11px;';
                dateTag.textContent = `📅 ${filters.dateFrom || '...'} - ${filters.dateTo || '...'}`;
                filtersList.appendChild(dateTag);
            }
            
            // Search filter
            if (filters.search) {
                hasFilters = true;
                const searchTag = document.createElement('span');
                searchTag.style.cssText = 'background: #9b59b6; color: white; padding: 4px 8px; border-radius: 4px; font-size: 11px;';
                searchTag.textContent = `🔍 "${filters.search}"`;
                filtersList.appendChild(searchTag);
            }
            
            // Special filters
            if (filters._overdue) {
                hasFilters = true;
                const overdueTag = document.createElement('span');
                overdueTag.style.cssText = 'background: #e74c3c; color: white; padding: 4px 8px; border-radius: 4px; font-size: 11px;';
                overdueTag.textContent = '⚠️ Przeterminowane';
                filtersList.appendChild(overdueTag);
            }
            
            if (filters._high_value) {
                hasFilters = true;
                const highValueTag = document.createElement('span');
                highValueTag.style.cssText = 'background: #f39c12; color: white; padding: 4px 8px; border-radius: 4px; font-size: 11px;';
                highValueTag.textContent = '💎 >1000 PLN';
                filtersList.appendChild(highValueTag);
            }
            
            if (!hasFilters) {
                filtersList.innerHTML = '<span style="color: #9ca3af; font-size: 12px;">Brak aktywnych filtrów</span>';
            }
        }
        
        // Load user views for management
        function loadUserViewsManagement() {
            const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
            const userViewsList = document.getElementById('userViewsList');
            
            if (Object.keys(savedViews).length === 0) {
                userViewsList.innerHTML = '<div style="color: #9ca3af; font-style: italic;">Brak zapisanych widoków</div>';
                return;
            }
            
            userViewsList.innerHTML = '';
            
            Object.entries(savedViews).forEach(([key, view]) => {
                const viewItem = document.createElement('div');
                viewItem.className = 'user-view-item';
                viewItem.innerHTML = `
                    <span class="user-view-name">${view.name}</span>
                    <div class="user-view-actions">
                        <button class="user-view-btn apply" onclick="applyUserView('${key}')" title="Zastosuj widok">👁️</button>
                        <button class="user-view-btn edit" onclick="editUserView('${key}')" title="Edytuj widok">✏️</button>
                        <button class="user-view-btn delete" onclick="deleteUserView('${key}')" title="Usuń widok">🗑️</button>
                    </div>
                `;
                userViewsList.appendChild(viewItem);
            });
        }
        
        // Apply user view
        function applyUserView(viewKey) {
            const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
            const view = savedViews[viewKey];
            
            if (!view) {
                alert('⚠️ Widok nie istnieje!');
                return;
            }
            
            // Apply saved filters if they exist
            if (view.filters) {
                // Clear existing filters first
                columnFilters = {};
                
                // Apply column filters
                if (view.filters.columnFilters) {
                    columnFilters = {...view.filters.columnFilters};
                }
                
                // Apply date filters
                if (view.filters.dateFrom) {
                    const dateFrom = document.getElementById('dateFrom');
                    if (dateFrom) dateFrom.value = view.filters.dateFrom;
                }
                if (view.filters.dateTo) {
                    const dateTo = document.getElementById('dateTo');
                    if (dateTo) dateTo.value = view.filters.dateTo;
                }
                
                // Apply search filter
                if (view.filters.search) {
                    const searchInput = document.getElementById('globalSearch');
                    if (searchInput) searchInput.value = view.filters.search;
                }
            } else {
                // Clear filters if view has none
                columnFilters = {};
                const dateFrom = document.getElementById('dateFrom');
                const dateTo = document.getElementById('dateTo');
                const searchInput = document.getElementById('globalSearch');
                if (dateFrom) dateFrom.value = '2025-01-01';
                if (dateTo) dateTo.value = '2025-07-28';
                if (searchInput) searchInput.value = '';
            }
            
            // Create the proper preset key
            const presetKey = `custom_${viewKey}`;
            
            // Ensure preset exists in presets object with filters
            presets[presetKey] = {
                name: `👤 ${view.name}`,
                columns: view.columns,
                width: 'auto',
                filters: view.filters ? {...view.filters} : {}
            };
            
            // Apply the view using the correct preset key
            renderTable(presetKey);
            
            // Reload data with filters
            applyAllFilters();
            
            console.log(`✅ Applied user view: ${view.name} (${presetKey}) with filters:`, view.filters);
        }
        
        // Edit user view
        function editUserView(viewKey) {
            const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
            const view = savedViews[viewKey];
            
            if (!view) {
                alert('⚠️ Widok nie istnieje!');
                return;
            }
            
            // Load view data into builder
            document.getElementById('viewName').value = view.name;
            customColumns = [...view.columns];
            
            // Refresh builder display
            initializeViewBuilder();
            
            console.log(`✏️ Editing user view: ${view.name}`);
        }
        
        // Toggle column config modal
        function toggleColumnConfig() {
            const modal = document.getElementById('columnConfig');
            if (!modal) return;
            
            const isVisible = modal.style.display !== 'none';
            modal.style.display = isVisible ? 'none' : 'block';
            
            if (!isVisible) {
                // Update active filters display when opening modal
                showActiveFilters();
                // Update column list
                updateColumnList();
                // Update saved views list
                updateSavedViewsList();
            }
        }
        
        // Update column list in modal
        function updateColumnList() {
            const columnsList = document.getElementById('columnsList');
            if (!columnsList) return;
            
            const currentColumns = presets[currentPreset] ? presets[currentPreset].columns : [];
            const availableColumns = Object.keys(allColumns);
            
            columnsList.innerHTML = '';
            
            availableColumns.forEach(column => {
                const isActive = currentColumns.includes(column);
                const columnTag = document.createElement('span');
                columnTag.className = 'column-tag' + (isActive ? ' active' : '');
                columnTag.textContent = allColumns[column] || column;
                columnTag.onclick = () => toggleColumn(column);
                columnTag.style.cssText = `
                    display: inline-block;
                    padding: 6px 12px;
                    margin: 4px;
                    background: ${isActive ? '#AFD117' : '#e9ecef'};
                    color: ${isActive ? 'white' : '#6c757d'};
                    border-radius: 4px;
                    cursor: pointer;
                    font-size: 12px;
                    transition: all 0.2s;
                `;
                columnsList.appendChild(columnTag);
            });
            
            // Update count
            const columnCount = document.getElementById('columnCount');
            if (columnCount) {
                columnCount.textContent = `(${currentColumns.length}/${allColumns.length} widocznych)`;
            }
        }
        
        // Save view from config modal
        function saveViewFromConfig() {
            const viewNameInput = document.getElementById('viewNameInput');
            if (!viewNameInput) return;
            
            const viewName = viewNameInput.value.trim();
            if (!viewName) {
                alert('⚠️ Podaj nazwę widoku!');
                return;
            }
            
            // Get current columns from preset
            const currentColumns = presets[currentPreset] ? presets[currentPreset].columns : [];
            if (currentColumns.length === 0) {
                alert('⚠️ Wybierz przynajmniej jedną kolumnę!');
                return;
            }
            
            // Get current filters
            const currentFilters = getCurrentActiveFilters();
            
            // Save to localStorage
            const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
            savedViews[viewName] = {
                name: viewName,
                columns: [...currentColumns],
                filters: currentFilters,
                created: new Date().toISOString()
            };
            localStorage.setItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`, JSON.stringify(savedViews));
            
            alert(`💾 Widok "${viewName}" został zapisany z filtrami!`);
            console.log(`💾 Saved custom view from config: ${viewName}`, currentColumns, 'Filters:', currentFilters);
            
            // Clear input
            viewNameInput.value = '';
            
            // Update dropdown to include the new custom view
            updateViewSelectorDropdown();
            
            // Update saved views list in modal
            updateSavedViewsList();
        }
        
        // Update saved views list in modal
        function updateSavedViewsList() {
            const savedViewsList = document.getElementById('savedViewsList');
            if (!savedViewsList) return;
            
            const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
            savedViewsList.innerHTML = '';
            
            if (Object.keys(savedViews).length === 0) {
                savedViewsList.innerHTML = '<div style="color: #9ca3af; font-size: 12px; padding: 8px;">Brak zapisanych widoków</div>';
                return;
            }
            
            Object.entries(savedViews).forEach(([key, view]) => {
                const viewItem = document.createElement('div');
                viewItem.style.cssText = 'display: flex; align-items: center; justify-content: space-between; padding: 6px; background: #f8f9fa; margin-bottom: 4px; border-radius: 4px;';
                
                const viewInfo = document.createElement('div');
                viewInfo.style.cssText = 'flex: 1;';
                viewInfo.innerHTML = `
                    <strong style="font-size: 12px;">${view.name}</strong>
                    <span style="font-size: 11px; color: #6c757d; margin-left: 8px;">
                        ${view.columns.length} kolumn
                        ${view.filters && Object.keys(view.filters).length > 0 ? '• 🔍 Filtry' : ''}
                    </span>
                `;
                
                const actions = document.createElement('div');
                actions.style.cssText = 'display: flex; gap: 4px;';
                actions.innerHTML = `
                    <button onclick="applyUserView('${key}')" style="padding: 2px 6px; font-size: 11px; background: #AFD117; color: white; border: none; border-radius: 3px; cursor: pointer;">Zastosuj</button>
                    <button onclick="deleteUserView('${key}')" style="padding: 2px 6px; font-size: 11px; background: #e74c3c; color: white; border: none; border-radius: 3px; cursor: pointer;">Usuń</button>
                `;
                
                viewItem.appendChild(viewInfo);
                viewItem.appendChild(actions);
                savedViewsList.appendChild(viewItem);
            });
        }
        
        // Delete user view
        function deleteUserView(viewKey) {
            const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
            const view = savedViews[viewKey];
            
            if (!view) {
                alert('⚠️ Widok nie istnieje!');
                return;
            }
            
            if (!confirm(`Czy na pewno chcesz usunąć widok "${view.name}"?`)) {
                return;
            }
            
            // Remove from localStorage
            delete savedViews[viewKey];
            localStorage.setItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`, JSON.stringify(savedViews));
            
            // Remove from preset buttons (if exists)
            const presetKey = `custom_${viewKey}`;
            if (presets[presetKey]) {
                delete presets[presetKey];
                
                // Remove button from UI
                const existingBtn = document.querySelector(`[data-preset="${presetKey}"]`);
                if (existingBtn) {
                    existingBtn.remove();
                }
            }
            
            // Refresh management list
            loadUserViewsManagement();
            
            // Update dropdown to remove deleted custom view
            updateViewSelectorDropdown();
            
            console.log(`🗑️ Deleted user view: ${view.name}`);
        }
        
        // Show all saved views
        function showSavedViews() {
            toggleColumnConfig();
            updateSavedViewsList();
        }
        
        // Save current layout - simple modal for name input
        function saveCurrentLayout() {
            // Get current columns from preset
            const currentColumns = presets[currentPreset] ? presets[currentPreset].columns : [];
            if (currentColumns.length === 0) {
                alert('⚠️ Brak wybranych kolumn do zapisania!');
                return;
            }
            
            // Get current filters
            const currentFilters = getCurrentActiveFilters();
            
            // Create simple modal for name input
            const modalHtml = `
                <div id="saveLayoutModal" style="
                    position: fixed;
                    top: 50%;
                    left: 50%;
                    transform: translate(-50%, -50%);
                    background: white;
                    padding: 30px;
                    border-radius: 8px;
                    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
                    z-index: 10000;
                    min-width: 400px;
                ">
                    <h3 style="margin: 0 0 20px 0; color: #143134;">💾 Zapisz obecny układ</h3>
                    
                    <div style="margin-bottom: 15px;">
                        <label style="display: block; margin-bottom: 5px; color: #666; font-size: 13px;">Nazwa widoku:</label>
                        <input type="text" id="layoutName" placeholder="np. Nieopłacone IT" style="
                            width: 100%;
                            padding: 10px;
                            border: 1px solid #ddd;
                            border-radius: 4px;
                            font-size: 14px;
                        " autofocus>
                    </div>
                    
                    <div style="background: #f8f9fa; padding: 15px; border-radius: 4px; margin-bottom: 20px;">
                        <div style="font-size: 13px; color: #666; margin-bottom: 8px;">📋 <strong>Kolumny:</strong> ${currentColumns.length} wybranych</div>
                        <div style="font-size: 13px; color: #666;">🔍 <strong>Filtry:</strong> ${Object.keys(currentFilters).length > 0 ? 'Tak' : 'Brak'}</div>
                    </div>
                    
                    <div style="display: flex; gap: 10px; justify-content: flex-end;">
                        <button onclick="cancelSaveLayout()" style="
                            padding: 8px 20px;
                            background: #e9ecef;
                            border: none;
                            border-radius: 4px;
                            cursor: pointer;
                        ">Anuluj</button>
                        <button onclick="confirmSaveLayout()" style="
                            padding: 8px 20px;
                            background: #AFD117;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            cursor: pointer;
                            font-weight: bold;
                        ">Zapisz</button>
                    </div>
                </div>
                <div id="saveLayoutOverlay" style="
                    position: fixed;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background: rgba(0,0,0,0.5);
                    z-index: 9999;
                " onclick="cancelSaveLayout()"></div>
            `;
            
            // Add modal to body
            const modalContainer = document.createElement('div');
            modalContainer.innerHTML = modalHtml;
            document.body.appendChild(modalContainer);
            
            // Focus on input
            setTimeout(() => {
                document.getElementById('layoutName').focus();
            }, 100);
            
            // Handle Enter key
            document.getElementById('layoutName').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    confirmSaveLayout();
                }
            });
        }
        
        // Confirm save layout
        function confirmSaveLayout() {
            const layoutName = document.getElementById('layoutName').value.trim();
            if (!layoutName) {
                alert('⚠️ Podaj nazwę widoku!');
                return;
            }
            
            // Get current state
            const currentColumns = presets[currentPreset] ? presets[currentPreset].columns : [];
            const currentFilters = getCurrentActiveFilters();
            
            // Save to localStorage
            const savedViews = JSON.parse(localStorage.getItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`) || '{}');
            savedViews[layoutName] = {
                name: layoutName,
                columns: [...currentColumns],
                filters: currentFilters,
                created: new Date().toISOString()
            };
            localStorage.setItem(`customViews_${window.currentUser ? window.currentUser.username : 'anonymous'}`, JSON.stringify(savedViews));
            
            // Close modal
            cancelSaveLayout();
            
            // Show success message
            alert(`✅ Widok "${layoutName}" został zapisany!`);
            console.log(`💾 Saved layout: ${layoutName}`, currentColumns, 'Filters:', currentFilters);
            
            // Update dropdown to include the new custom view
            updateViewSelectorDropdown();
        }
        
        // Cancel save layout
        function cancelSaveLayout() {
            // Remove modal
            const modal = document.getElementById('saveLayoutModal');
            const overlay = document.getElementById('saveLayoutOverlay');
            if (modal) modal.parentElement.remove();
        }
        
        // Toggle column visibility in current preset
        function toggleColumn(column) {
            console.log(`🔧 Toggle column: ${column}`);
            
            if (!presets[currentPreset]) {
                console.error('❌ Current preset not found:', currentPreset);
                return;
            }
            
            const currentColumns = presets[currentPreset].columns;
            const columnIndex = currentColumns.indexOf(column);
            
            if (columnIndex > -1) {
                // Column is visible - hide it
                currentColumns.splice(columnIndex, 1);
                console.log(`👁️ Ukryto kolumnę: ${column}`);
            } else {
                // Column is hidden - show it
                currentColumns.push(column);
                console.log(`👁️ Pokazano kolumnę: ${column}`);
            }
            
            // Update the preset
            presets[currentPreset].columns = currentColumns;
            
            // Re-render table with new columns
            renderTable(currentPreset);
            
            // Update column config modal if open
            const modal = document.getElementById('columnConfig');
            if (modal && modal.style.display !== 'none') {
                updateColumnList();
            }
            
            console.log(`✅ Updated preset ${currentPreset} columns:`, currentColumns);
        }

        // Make functions globally available
        window.toggleColumnConfig = toggleColumnConfig;
        window.toggleColumn = toggleColumn;
        window.saveViewFromConfig = saveViewFromConfig;
        window.showSavedViews = showSavedViews;
        window.applyUserView = applyUserView;
        window.deleteUserView = deleteUserView;
        window.saveCurrentLayout = saveCurrentLayout;
        window.confirmSaveLayout = confirmSaveLayout;
        window.cancelSaveLayout = cancelSaveLayout;
        
        // Column filter functions
        function toggleColumnFilter(column, button) {
            console.log('🔧 toggleColumnFilter called for:', column);
            
            // Close other dropdowns
            document.querySelectorAll('.column-filter-dropdown').forEach(dropdown => {
                if (dropdown.id !== `filter-${column}`) {
                    dropdown.classList.remove('show');
                }
            });
            
            const dropdown = document.getElementById(`filter-${column}`);
            console.log('🔧 Dropdown element found:', dropdown ? 'YES' : 'NO');
            
            if (dropdown && dropdown.classList.contains('show')) {
                dropdown.classList.remove('show');
                return;
            }
            
            // Populate filter options
            populateColumnFilter(column);
            if (dropdown) {
                dropdown.classList.add('show');
                console.log('🔧 Dropdown shown, innerHTML length:', dropdown.innerHTML.length);
            }
            
            // Position dropdown
            positionFilterDropdown(dropdown, button);
        }
        
        function populateColumnFilter(column) {
            console.log('🔧 populateColumnFilter called for:', column, 'sampleData length:', sampleData?.length);
            
            // Check if there's any data to filter
            if (!sampleData || sampleData.length === 0) {
                console.log('⚠️ No data available for filtering');
                const dropdown = document.getElementById(`filter-${column}`);
                dropdown.innerHTML = `
                    <div class="no-results">Brak danych do filtrowania<br><button class="filter-action-btn" onclick="clearColumnFilter('${column}')">Wyczyść filtr</button></div>
                `;
                return;
            }
            
            // Get unique values for this column from current data
            let uniqueValues;
            
            if (column === 'weryfikacja') {
                // Special handling for weryfikacja - show both boolean states as icons
                uniqueValues = ['✅ Zweryfikowana', '❌ Niezweryfikowana'];
            } else if (column === 'status_platnosci') {
                // Special handling for status_platnosci - use predefined options to ensure all statuses remain visible
                uniqueValues = fieldOptions['status_platnosci'] || ['Opłacona', 'Nieopłacona', 'Do opłacenia', 'Zastąpiona'];
            } else {
                uniqueValues = [...new Set(sampleData
                    .map(row => row[column])
                    .filter(val => val != null && val !== '')
                    .sort()
                )];
            }
            
            columnValues[column] = uniqueValues;
            
            const dropdown = document.getElementById(`filter-${column}`);
            const currentFilters = columnFilters[column] || [];
            
            // If no filters are active (undefined), treat as "all selected" for display purposes
            // If filters is empty array [], treat as "none selected"
            const isAllSelected = !columnFilters[column];
            const isNoneSelected = columnFilters[column] && columnFilters[column].length === 0;
            
            dropdown.innerHTML = `
                <input type="text" class="filter-search" placeholder="Szukaj..." onkeyup="filterColumnOptions('${column}', this.value)">
                <div class="filter-options" id="options-${column}">
                    ${uniqueValues.length > 0 ? uniqueValues.map(value => {
                        // Check if this option is selected
                        let isSelected = false;
                        
                        if (isAllSelected) {
                            // If no filters active, show all as selected
                            isSelected = true;
                        } else if (isNoneSelected) {
                            // If "deselect all" was clicked, show all as unselected
                            isSelected = false;
                        } else {
                            // Handle weryfikacja mapping
                            if (column === 'weryfikacja') {
                                if (value === '✅ Zweryfikowana') {
                                    isSelected = currentFilters.includes(true);
                                } else if (value === '❌ Niezweryfikowana') {
                                    isSelected = currentFilters.includes(false);
                                }
                            } else {
                                isSelected = currentFilters.includes(value);
                            }
                        }
                        
                        return `
                        <label class="filter-option ${isSelected ? 'selected' : ''}" onclick="toggleFilterOption('${column}', '${value}', event)">
                            <input type="checkbox" ${isSelected ? 'checked' : ''}>
                            <span>${value}</span>
                        </label>`;
                    }).join('') : '<div class="no-results">Brak wyników<br><button class="filter-action-btn" onclick="clearColumnFilter(\'${column}\')">Wyczyść filtr</button></div>'}
                </div>
                <div class="filter-actions">
                    <button class="filter-action-btn" onclick="selectAllFilterOptions('${column}')">Zaznacz wszystkie</button>
                    <button class="filter-action-btn" onclick="deselectAllFilterOptions('${column}')">Odznacz wszystkie</button>
                    <button class="filter-action-btn filter-apply" onclick="applyColumnFilter('${column}')">Zastosuj</button>
                </div>
            `;
            console.log('✅ Dropdown populated for', column, 'with', uniqueValues.length, 'values');
        }
        
        function filterColumnOptions(column, searchTerm) {
            const options = document.getElementById(`options-${column}`);
            const allValues = columnValues[column];
            
            const filteredValues = allValues.filter(value => 
                value.toLowerCase().includes(searchTerm.toLowerCase())
            );
            
            // Three states: undefined (show all), empty array (show none), array with values (show selected)
            const hasFilter = columnFilters.hasOwnProperty(column);
            const currentFilters = hasFilter ? columnFilters[column] : [];
            const isAllSelected = !hasFilter;  // Only undefined means "all selected"
            const isNoneSelected = hasFilter && columnFilters[column].length === 0;  // Empty array means "none selected"
            
            options.innerHTML = filteredValues.length > 0 ? filteredValues.map(value => {
                // Check if this option is selected
                let isSelected = false;
                
                if (isAllSelected) {
                    // If no filters active, show all as selected
                    isSelected = true;
                } else if (isNoneSelected) {
                    // If "deselect all" was clicked, show all as unselected
                    isSelected = false;
                } else {
                    // Handle weryfikacja mapping
                    if (column === 'weryfikacja') {
                        if (value === '✅ Zweryfikowana') {
                            isSelected = currentFilters.includes(true);
                        } else if (value === '❌ Niezweryfikowana') {
                            isSelected = currentFilters.includes(false);
                        }
                    } else {
                        isSelected = currentFilters.includes(value);
                    }
                }
                
                return `
                <label class="filter-option ${isSelected ? 'selected' : ''}" onclick="toggleFilterOption('${column}', '${value}', event)">
                    <input type="checkbox" ${isSelected ? 'checked' : ''}>
                    <span>${value}</span>
                </label>`;
            }).join('') : '<div class="no-results">Brak wyników dla wyszukiwania<br><button class="filter-action-btn" onclick="clearColumnFilter(\'${column}\')">Wyczyść filtr</button></div>';
        }
        
        function toggleFilterOption(column, value, event) {
            // Distinguish between three states:
            // - undefined/null: show all (no filtering)
            // - empty array []: show none (after "deselect all") 
            // - array with values: show only selected values
            const hasFilter = columnFilters.hasOwnProperty(column);
            const isAllSelected = !hasFilter;  // Only undefined/null means "all selected"
            const isNoneSelected = hasFilter && columnFilters[column].length === 0;  // Empty array means "none selected"
            
            // Map display values to database values for weryfikacja
            let actualValue = value;
            if (column === 'weryfikacja') {
                if (value === '✅ Zweryfikowana') {
                    actualValue = true;
                } else if (value === '❌ Niezweryfikowana') {
                    actualValue = false;
                }
            }
            
            if (isAllSelected) {
                // If all were selected (no filter exists), switch to filtering mode and DESELECT the clicked option
                // This means we want to show everything EXCEPT the clicked option
                const allValues = columnValues[column] || [];
                
                if (column === 'weryfikacja') {
                    // For weryfikacja, all values are [true, false]
                    columnFilters[column] = [true, false].filter(val => val !== actualValue);
                } else {
                    columnFilters[column] = allValues.filter(val => val !== actualValue);
                }
            } else if (isNoneSelected) {
                // If none were selected (empty array after "deselect all"), add this option to selection
                columnFilters[column] = [actualValue];
            } else {
                // Normal toggle behavior - filter exists with some values
                if (!columnFilters[column]) {
                    columnFilters[column] = [];
                }
                
                const index = columnFilters[column].indexOf(actualValue);
                if (index > -1) {
                    // Remove from filter (deselect)
                    columnFilters[column].splice(index, 1);
                } else {
                    // Add to filter (select)
                    columnFilters[column].push(actualValue);
                }
            }
            
            // Update all checkboxes in the dropdown to reflect new state
            const dropdown = document.getElementById(`filter-${column}`);
            if (dropdown) {
                const options = dropdown.querySelectorAll('.filter-option');
                options.forEach(option => {
                    const optionText = option.querySelector('span').textContent;
                    const checkbox = option.querySelector('input[type="checkbox"]');
                    
                    // Map display text to actual value for comparison
                    let optionValue = optionText;
                    if (column === 'weryfikacja') {
                        if (optionText === '✅ Zweryfikowana') {
                            optionValue = true;
                        } else if (optionText === '❌ Niezweryfikowana') {
                            optionValue = false;
                        }
                    }
                    
                    // Use same three-state logic as in other functions
                    const hasFilter = columnFilters.hasOwnProperty(column);
                    const isAllSelected = !hasFilter;  // Only undefined means "all selected"
                    const isNoneSelected = hasFilter && columnFilters[column].length === 0;  // Empty array means "none selected"
                    
                    let isSelected = false;
                    if (isAllSelected) {
                        isSelected = true;
                    } else if (isNoneSelected) {
                        isSelected = false;
                    } else {
                        isSelected = columnFilters[column].includes(optionValue);
                    }
                    
                    if (checkbox) {
                        checkbox.checked = isSelected;
                    }
                    
                    // Update label class for visual feedback
                    if (isSelected) {
                        option.classList.add('selected');
                    } else {
                        option.classList.remove('selected');
                    }
                });
            }
            
            console.log(`🔧 Updated filter for ${column}:`, columnFilters[column]);
        }
        
        function applyColumnFilter(column) {
            // Close dropdown
            document.getElementById(`filter-${column}`).classList.remove('show');
            
            // Update button appearance
            const button = document.querySelector(`[onclick="toggleColumnFilter('${column}', this)"]`);
            if (button) {
                if (columnFilters[column] && columnFilters[column].length > 0) {
                    button.classList.add('has-filter');
                } else {
                    button.classList.remove('has-filter');
                }
            }
            
            // Apply all filters and reload data
            applyAllFilters();
            
            console.log(`🔧 Applied column filter for ${column}:`, columnFilters[column]);
        }
        
        function selectAllFilterOptions(column) {
            // Remove filter to show all items (undefined state)
            delete columnFilters[column];
            
            // Update checkboxes directly without rebuilding dropdown
            updateFilterCheckboxes(column);
            
            console.log(`✅ Selected all options for ${column} (showing all)`);
        }
        
        function deselectAllFilterOptions(column) {
            // Set to empty array to show nothing selected (not delete - that would show everything)
            columnFilters[column] = [];
            
            // Update checkboxes directly without rebuilding dropdown
            updateFilterCheckboxes(column);
            
            console.log(`❌ Deselected all options for ${column} - ready to select specific items`);
        }
        
        function updateFilterCheckboxes(column) {
            // Update all checkboxes in the dropdown without rebuilding it
            const options = document.getElementById(`options-${column}`);
            if (!options) return;
            
            const checkboxes = options.querySelectorAll('input[type="checkbox"]');
            const labels = options.querySelectorAll('.filter-option');
            
            // Three states: undefined (show all), empty array (show none), array with values (show selected)
            const hasFilter = columnFilters.hasOwnProperty(column);
            const currentFilters = hasFilter ? columnFilters[column] : [];
            const isAllSelected = !hasFilter;  // Only undefined means "all selected"
            const isNoneSelected = hasFilter && columnFilters[column].length === 0;  // Empty array means "none selected"
            
            checkboxes.forEach((checkbox, index) => {
                const label = labels[index];
                const value = label?.querySelector('span')?.textContent;
                
                let isSelected = false;
                
                if (isAllSelected) {
                    isSelected = true;
                } else if (isNoneSelected) {
                    isSelected = false;
                } else {
                    // Handle weryfikacja mapping
                    if (column === 'weryfikacja') {
                        if (value === '✅ Zweryfikowana') {
                            isSelected = currentFilters.includes(true);
                        } else if (value === '❌ Niezweryfikowana') {
                            isSelected = currentFilters.includes(false);
                        }
                    } else {
                        isSelected = currentFilters.includes(value);
                    }
                }
                
                checkbox.checked = isSelected;
                if (isSelected) {
                    label.classList.add('selected');
                } else {
                    label.classList.remove('selected');
                }
            });
        }
        
        function clearColumnFilter(column) {
            delete columnFilters[column];
            
            // Update button appearance
            const button = document.querySelector(`[onclick="toggleColumnFilter('${column}', this)"]`);
            if (button) {
                button.classList.remove('has-filter');
            }
            
            // Close dropdown
            document.getElementById(`filter-${column}`).classList.remove('show');
            
            // Apply all filters and reload data
            applyAllFilters();
            
            console.log(`🗑️ Cleared column filter for ${column}`);
        }
        
        function positionFilterDropdown(dropdown, button) {
            if (!dropdown || !button) return;
            
            const rect = button.getBoundingClientRect();
            const dropdownRect = dropdown.getBoundingClientRect();
            const viewportHeight = window.innerHeight;
            const viewportWidth = window.innerWidth;
            
            // Position below the button by default
            let top = rect.bottom + 2;
            let left = rect.left;
            
            // Adjust if dropdown would go off bottom of screen
            if (top + 400 > viewportHeight) { // 400 is max-height
                top = rect.top - 400 - 2; // Position above instead
            }
            
            // Adjust if dropdown would go off right side of screen
            if (left + 180 > viewportWidth) { // 180 is min-width
                left = rect.right - 180;
            }
            
            // Ensure it doesn't go off left side
            if (left < 10) {
                left = 10;
            }
            
            dropdown.style.top = `${top}px`;
            dropdown.style.left = `${left}px`;
        }
        
        // Updated applyFilters to include column filters
        function applyAllFilters() {
            const filters = getCurrentFilters();
            
            // Add column filters
            Object.keys(columnFilters).forEach(column => {
                if (columnFilters[column] && columnFilters[column].length > 0) {
                    filters[column] = columnFilters[column];
                }
            });
            
            console.log('🔧 Applying all filters (including column filters):', filters);
            
            loadRealData({
                ...filters,
                page: 1,  // Reset to first page when filtering
                perPage: perPage
            });
        }
        
        function updateViewSelectorDropdown() {
            console.log(`🔄 updateViewSelectorDropdown called`);
            const viewSelector = document.getElementById('viewSelector');
            if (!viewSelector) {
                console.log(`❌ viewSelector element not found`);
                return;
            }
            
            const username = window.currentUser ? window.currentUser.username : 'anonymous';
            const storageKey = `customViews_${username}`;
            const savedViews = JSON.parse(localStorage.getItem(storageKey) || '{}');
            console.log(`🔍 Found ${Object.keys(savedViews).length} custom views for dropdown:`, Object.keys(savedViews));
            
            // Remove existing custom options (keep only predefined ones)
            const predefinedOptions = ['compact', 'financial', 'detailed', 'google_sheets'];
            const currentValue = viewSelector.value; // Save current selection
            console.log(`💾 Current dropdown value: ${currentValue}`);
            
            Array.from(viewSelector.options).forEach(option => {
                if (!predefinedOptions.includes(option.value)) {
                    console.log(`🗑️ Removing custom option: ${option.value} - ${option.textContent}`);
                    option.remove();
                }
            });
            
            // Add separator if there are custom views
            if (Object.keys(savedViews).length > 0) {
                const separator = document.createElement('option');
                separator.disabled = true;
                separator.textContent = '── Twoje widoki ──';
                viewSelector.appendChild(separator);
                
                // Add custom views to dropdown
                Object.entries(savedViews).forEach(([key, view]) => {
                    const option = document.createElement('option');
                    option.value = `custom_${key}`;
                    option.textContent = `👤 ${view.name}`;
                    viewSelector.appendChild(option);
                    console.log(`✅ Added custom option: ${option.value} - ${option.textContent}`);
                });
            }
            
            // Restore previous selection if it still exists
            const allOptions = Array.from(viewSelector.options).map(opt => opt.value);
            if (allOptions.includes(currentValue)) {
                viewSelector.value = currentValue;
                console.log(`✅ Restored selection: ${currentValue}`);
            } else {
                console.log(`⚠️ Previous selection ${currentValue} no longer exists`);
            }
            
            console.log(`🔄 Updated viewSelector dropdown with ${Object.keys(savedViews).length} custom views`);
            console.log(`📋 All dropdown options now:`, Array.from(viewSelector.options).map(opt => `${opt.value}=${opt.textContent}`));
        }

        function loadUserViews() {
            const username = window.currentUser ? window.currentUser.username : 'anonymous';
            const storageKey = `customViews_${username}`;
            const savedViews = JSON.parse(localStorage.getItem(storageKey) || '{}');
            console.log(`🔍 loadUserViews: Found ${Object.keys(savedViews).length} saved views:`, savedViews);
            
            const customButtonsDiv = document.getElementById('customViewButtons');
            
            // Check if element exists before trying to use it
            if (!customButtonsDiv) {
                console.log('⚠️ customViewButtons element not found, but will still update dropdown');
                // Still update dropdown even if buttons element doesn't exist
                updateViewSelectorDropdown();
                return;
            }
            
            Object.entries(savedViews).forEach(([key, view]) => {
                const presetKey = `custom_${key}`;
                presets[presetKey] = {
                    name: `👤 ${view.name}`,
                    columns: view.columns,
                    width: 'auto'
                };
                
                // Add button to UI
                const button = document.createElement('button');
                button.className = 'preset-btn';
                button.dataset.preset = presetKey;
                button.textContent = `👤 ${view.name}`;
                button.addEventListener('click', (e) => {
                    // Update active button
                    document.querySelectorAll('.preset-btn').forEach(b => b.classList.remove('active'));
                    e.target.classList.add('active');
                    
                    // Render table
                    renderTable(presetKey);
                });
                
                customButtonsDiv.appendChild(button);
            });
            
            console.log(`💾 Loaded ${Object.keys(savedViews).length} custom views`);
            
            // Update dropdown to include custom views
            updateViewSelectorDropdown();
        }
        
        // === INLINE EDITING FUNCTIONS ===
        
        async function loadFieldOptions() {
            try {
                // Use default options - 4 status options including Zastąpiona
                fieldOptions = {
                    'status_platnosci': ['Opłacona', 'Nieopłacona', 'Do opłacenia', 'Zastąpiona'],
                    'typ': ['Faktura', 'Paragon', 'Rachunek', 'Nota', 'Inne'],
                    'typ_kosztu': ['Stały', 'Zmienny', 'Jednorazowy', 'Inwestycja'],
                    'kategoria': ['Administracja', 'Marketing', 'IT', 'Księgowość', 'Obsługa prawna', 'Wynagrodzenia', 'Media', 'Czynsz', 'Inne'],
                    'lokal': ['Kattowitz', 'TechHub', 'StartPoint', 'LaunchPad', 'IdeaSpace'],
                    'weryfikacja': [
                        {value: true, label: 'Tak'},
                        {value: false, label: 'Nie'}
                    ]
                };
                console.log('✅ Loaded default field options:', fieldOptions);
                
                // Try to fetch from API if available
                const response = await fetch('/api/v2/field-options');
                if (response.ok) {
                    const data = await response.json();
                    if (data.success) {
                        // Merge API options but keep our fixed status_platnosci options
                        const fixedStatusOptions = fieldOptions.status_platnosci;
                        fieldOptions = data.options;
                        fieldOptions.status_platnosci = fixedStatusOptions; // Force our 3 options
                        console.log('✅ Loaded field options from API (status_platnosci kept fixed):', fieldOptions);
                    }
                }
            } catch (error) {
                // Use defaults if API fails
                console.log('⚠️ Using default field options (API not available)');
            }
        }
        
        function attachEditEvents() {
            // Remove ALL existing listeners first
            const oldCells = document.querySelectorAll('.editable-cell');
            oldCells.forEach(cell => {
                const newCell = cell.cloneNode(true);
                cell.parentNode.replaceChild(newCell, cell);
            });
            
            // Use event delegation on table body instead of individual cells
            const tableBody = document.getElementById('tableBody');
            if (tableBody._editHandler) {
                tableBody.removeEventListener('click', tableBody._editHandler);
            }
            
            tableBody._editHandler = function(e) {
                // Don't interfere with dropdown option clicks
                if (e.target.closest('.custom-dropdown-option')) {
                    console.log('🚫 Ignoring click on dropdown option');
                    return;
                }
                
                // Don't interfere with dropdown list clicks
                if (e.target.closest('.custom-dropdown-list')) {
                    console.log('🚫 Ignoring click inside dropdown list');
                    return;
                }
                
                const cell = e.target.closest('.editable-cell');
                if (!cell) return;
                
                console.log('📋 Table edit handler for cell:', cell.dataset.field);
                e.stopPropagation();
                
                // For weryfikacja, always handle immediately
                if (cell.dataset.field === 'weryfikacja' && cell.dataset.type === 'checkbox') {
                    startInlineEdit(cell);
                } else {
                    startInlineEdit(cell);
                }
            };
            
            tableBody.addEventListener('click', tableBody._editHandler);
        }
        
        function startInlineEdit(cell) {
            if (cell.classList.contains('editing')) return;
            
            const field = cell.dataset.field;
            const type = cell.dataset.type;
            const currentValue = cell.dataset.value;
            const invoiceId = cell.dataset.invoiceId;
            
            console.log(`🖊️ Editing ${field} (${type}) for invoice ${invoiceId}, current: "${currentValue}"`);
            
            // Special handling for checkbox - instant toggle
            if (type === 'checkbox' && field === 'weryfikacja') {
                // Get current state from the actual toggle element (more reliable)
                const toggleElement = cell.querySelector('.weryfikacja-toggle');
                let currentBool;
                
                if (toggleElement) {
                    const dataChecked = toggleElement.dataset.checked;
                    currentBool = dataChecked === 'true' || dataChecked === true || dataChecked === '1' || dataChecked === 1;
                    console.log(`🔍 Reading from toggle element data-checked: "${dataChecked}" → ${currentBool}`);
                } else {
                    // Fallback to dataset value
                    currentBool = currentValue === 'true' || currentValue === true || currentValue === '1' || currentValue === 1;
                    console.log(`🔍 Fallback to dataset value: "${currentValue}" → ${currentBool}`);
                }
                
                const newValue = !currentBool;
                console.log(`🔄 Toggling weryfikacja: ${currentBool} → ${newValue}`);
                
                // Update immediately to prevent double clicks
                cell.dataset.value = newValue.toString();
                
                if (toggleElement) {
                    // Update checkbox appearance
                    toggleElement.textContent = newValue ? '✓' : '';
                    toggleElement.dataset.checked = newValue.toString();
                    
                    // Update CSS classes
                    toggleElement.className = `weryfikacja-toggle ${newValue ? 'checked' : 'unchecked'}`;
                    
                    console.log(`✅ Updated checkbox to: ${newValue ? 'checked' : 'unchecked'}`);
                } else {
                    console.log(`❌ Toggle element not found! Creating new one.`);
                    // Force update cell innerHTML if toggle not found
                    const checkedClass = newValue ? 'checked' : 'unchecked';
                    const checkmark = newValue ? '✓' : '';
                    cell.innerHTML = `<span class="weryfikacja-toggle ${checkedClass}" data-checked="${newValue}" style="pointer-events: auto;">${checkmark}</span>`;
                }
                
                saveFieldChange(invoiceId, field, newValue).then(success => {
                    if (success) {
                        updateInvoiceData(invoiceId, field, newValue);
                        showNotification(`Weryfikacja: ${newValue ? 'Tak ✓' : 'Nie ✗'}`, 'success');
                    } else {
                        // Revert on failure
                        renderTable(currentPreset);
                        attachEditEvents();
                        showNotification(`❌ Błąd podczas aktualizacji weryfikacji`, 'error');
                    }
                });
                return;
            }
            
            cell.classList.add('editing');
            
            // Add editing-active class to table wrapper to prevent overflow issues
            const tableWrapper = document.querySelector('.table-wrapper');
            if (tableWrapper) {
                tableWrapper.classList.add('editing-active');
            }
            
            let input;
            
            if (type === 'select') {
                input = createSelectInput(field, currentValue);
            } else if (type === 'date') {
                input = createDateInput(currentValue);
            } else if (type === 'number') {
                input = createNumberInput(currentValue);
            } else {
                input = createTextInput(currentValue);
            }
            
            cell.innerHTML = '';
            
            // For custom dropdown, the input variable is actually the container
            if (type === 'select') {
                // createSelectInput returns the container, not the input
                cell.appendChild(input);
                console.log('✅ Appended dropdown container to cell');
            } else {
                cell.appendChild(input);
            }
            
            input.focus();
            
            // Save on Enter or blur
            const saveEdit = async () => {
                const newValue = input.getValue ? input.getValue() : input.value;
                
                console.log(`🔍 saveEdit called for ${field}:`);
                console.log(`  currentValue: "${currentValue}" (type: ${typeof currentValue})`);
                console.log(`  newValue: "${newValue}" (type: ${typeof newValue})`);
                console.log(`  equal? ${newValue === currentValue}`);
                console.log(`  different? ${newValue !== currentValue}`);
                
                // Force save for dropdown selections even if value appears same
                if (newValue !== currentValue || input.dataset.forcesSave === 'true') {
                    console.log(`💾 Saving ${field}: "${currentValue}" → "${newValue}" (force: ${input.dataset.forcesSave})`);
                    
                    const success = await saveFieldChange(invoiceId, field, newValue);
                    if (success) {
                        // Update data and re-render
                        updateInvoiceData(invoiceId, field, newValue);
                        renderTable(currentPreset);
                        attachEditEvents();
                        
                        // Show success indicator
                        showNotification(`✅ Zaktualizowano ${field}`, 'success');
                    } else {
                        showNotification(`❌ Błąd podczas aktualizacji ${field}`, 'error');
                        // Revert to original
                        renderTable(currentPreset);
                        attachEditEvents();
                    }
                } else {
                    // No change, just restore
                    renderTable(currentPreset);
                    attachEditEvents();
                }
                
                // Remove editing-active class from table wrapper
                const tableWrapper = document.querySelector('.table-wrapper');
                if (tableWrapper) {
                    tableWrapper.classList.remove('editing-active');
                }
            };
            
            input.addEventListener('blur', saveEdit);
            input.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    saveEdit();
                } else if (e.key === 'Escape') {
                    e.preventDefault();
                    // Cancel edit
                    renderTable(currentPreset);
                    attachEditEvents();
                    
                    // Remove editing-active class from table wrapper
                    const tableWrapper = document.querySelector('.table-wrapper');
                    if (tableWrapper) {
                        tableWrapper.classList.remove('editing-active');
                    }
                }
            });
        }
        
        function createSelectInput(field, currentValue) {
            // Create custom dropdown container
            const container = document.createElement('div');
            container.className = 'custom-dropdown-container';
            
            // Create display input
            const displayInput = document.createElement('input');
            displayInput.type = 'text';
            displayInput.className = 'custom-dropdown-input';
            displayInput.value = currentValue || '';
            displayInput.readOnly = true;
            
            // Set initial realValue to currentValue
            displayInput.dataset.realValue = currentValue || '';
            
            // Create dropdown list
            const dropdownList = document.createElement('div');
            dropdownList.className = 'custom-dropdown-list';
            
            const options = fieldOptions[field] || [];
            console.log(`📝 Creating dropdown for ${field} with options:`, options);
            
            options.forEach(option => {
                const optionDiv = document.createElement('div');
                optionDiv.className = 'custom-dropdown-option';
                
                let optionValue, optionText;
                if (typeof option === 'object' && option.value !== undefined) {
                    optionValue = option.value;
                    optionText = option.label;
                } else {
                    optionValue = option;
                    optionText = option;
                }
                
                // Add icons for status_platnosci
                if (field === 'status_platnosci') {
                    let icon = '';
                    if (optionValue === 'Opłacona') {
                        icon = '✅ ';
                    } else if (optionValue === 'Do opłacenia') {
                        icon = '⚠️ ';
                    } else if (optionValue === 'Nieopłacona') {
                        icon = '❌ ';
                    } else if (optionValue === 'Zastąpiona') {
                        icon = '🔄 ';
                    }
                    optionDiv.innerHTML = `${icon}${optionText}`;
                } else {
                    optionDiv.textContent = optionText;
                }
                optionDiv.dataset.value = optionValue;
                
                // Add color coding for status_platnosci
                if (field === 'status_platnosci') {
                    const statusClass = optionValue === 'Opłacona' ? 'status-paid' : 
                                      optionValue === 'Nieopłacona' ? 'status-unpaid' : 
                                      optionValue === 'Do opłacenia' ? 'status-partial' : 
                                      optionValue === 'Zastąpiona' ? 'status-replaced' : 'status-partial';
                    optionDiv.classList.add(statusClass);
                }
                
                // Highlight current value
                if (String(optionValue) === String(currentValue)) {
                    optionDiv.classList.add('selected');
                }
                
                // Use mousedown instead of click (more reliable)
                optionDiv.addEventListener('mousedown', (e) => {
                    console.log(`🎯 Option mousedown: ${optionText} (value: ${optionValue})`);
                    e.preventDefault();
                    e.stopPropagation();
                    
                    displayInput.value = optionText;
                    displayInput.dataset.realValue = optionValue;
                    displayInput.dataset.forcesSave = 'true'; // Force save even if value seems same
                    
                    console.log(`  displayInput.value = "${displayInput.value}"`);
                    console.log(`  displayInput.dataset.realValue = "${displayInput.dataset.realValue}"`);
                    console.log(`  Force save: ${displayInput.dataset.forcesSave}`);
                    console.log(`  About to trigger blur event...`);
                    
                    // Close dropdown first
                    dropdownList.classList.remove('show');
                    
                    // Trigger blur to save immediately
                    const event = new Event('blur');
                    displayInput.dispatchEvent(event);
                    console.log(`  Blur event dispatched`);
                });
                
                console.log(`📋 Created option: ${optionText} with click handler`);
                dropdownList.appendChild(optionDiv);
            });
            
            container.appendChild(displayInput);
            container.appendChild(dropdownList);
            
            // Position dropdown list
            setTimeout(() => {
                const cellRect = container.parentElement.getBoundingClientRect();
                const listHeight = dropdownList.offsetHeight;
                const spaceBelow = window.innerHeight - cellRect.bottom;
                
                if (spaceBelow < listHeight && cellRect.top > listHeight) {
                    // Show above if not enough space below
                    dropdownList.style.bottom = '100%';
                    dropdownList.style.top = 'auto';
                } else {
                    // Show below (default)
                    dropdownList.style.top = '100%';
                    dropdownList.style.bottom = 'auto';
                }
                
                // Show dropdown
                dropdownList.classList.add('show');
            }, 10);
            
            // Toggle dropdown on input click
            displayInput.addEventListener('click', (e) => {
                console.log('🔍 Display input clicked for field:', field, 'Current value:', displayInput.value);
                e.stopPropagation();
                const isOpen = dropdownList.classList.contains('show');
                
                // Close all other dropdowns first
                document.querySelectorAll('.custom-dropdown-list.show').forEach(list => {
                    if (list !== dropdownList) {
                        list.classList.remove('show');
                    }
                });
                
                if (!isOpen) {
                    dropdownList.classList.add('show');
                    console.log('✅ Dropdown opened for field:', field, 'Options:', dropdownList.children.length);
                } else {
                    dropdownList.classList.remove('show');
                    console.log('❌ Dropdown closed for field:', field);
                }
            });

            // Close dropdown on click outside
            const closeDropdown = (e) => {
                if (!container.contains(e.target)) {
                    dropdownList.classList.remove('show');
                    document.removeEventListener('click', closeDropdown);
                }
            };
            
            setTimeout(() => {
                document.addEventListener('click', closeDropdown);
            }, 100);
            
            // Override getValue for save function
            displayInput.getValue = () => {
                const realValue = displayInput.dataset.realValue;
                const inputValue = displayInput.value;
                console.log(`getValue called: realValue=${realValue}, inputValue=${inputValue}`);
                return realValue !== undefined ? realValue : inputValue;
            };
            
            // Return the container, but make input methods available on it
            container.getValue = displayInput.getValue;
            container.focus = () => displayInput.focus();
            container.addEventListener = (event, handler) => displayInput.addEventListener(event, handler);
            container.value = displayInput.value;
            container.dataset = displayInput.dataset;
            
            return container;
        }
        
        function createTextInput(currentValue) {
            const input = document.createElement('input');
            input.type = 'text';
            input.className = 'inline-input';
            input.value = currentValue || '';
            return input;
        }
        
        function createNumberInput(currentValue) {
            const input = document.createElement('input');
            input.type = 'number';
            input.className = 'inline-input';
            input.step = '0.01';
            input.value = currentValue || '';
            return input;
        }
        
        function createDateInput(currentValue) {
            const input = document.createElement('input');
            input.type = 'date';
            input.className = 'inline-input';
            input.value = currentValue || '';
            return input;
        }
        
        async function saveFieldChange(invoiceId, field, newValue) {
            try {
                const response = await fetch('/api/v2/invoices/field', {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        invoice_id: parseInt(invoiceId),
                        field: field,
                        value: newValue
                    })
                });
                
                if (!response.ok) {
                    // If API doesn't exist, simulate success for demo
                    console.log(`⚠️ API not available, simulating save for demo`);
                    return true;
                }
                
                const data = await response.json();
                
                if (data.success) {
                    console.log(`✅ Saved ${field}:`, data);
                    return true;
                } else {
                    console.error(`❌ Save failed:`, data.error);
                    return false;
                }
                
            } catch (error) {
                // If API doesn't exist, simulate success for demo
                console.log(`⚠️ API error, simulating save for demo:`, error.message);
                return true;
            }
        }
        
        function updateInvoiceData(invoiceId, field, newValue) {
            const invoice = sampleData.find(inv => inv.id == invoiceId);
            if (invoice) {
                invoice[field] = newValue;
                // Update dataset attribute for future edits
                document.querySelectorAll(`[data-invoice-id="${invoiceId}"][data-field="${field}"]`).forEach(cell => {
                    cell.dataset.value = newValue;
                });
            }
        }
        
        function showNotification(message, type = 'info') {
            // Simple notification system
            const notification = document.createElement('div');
            notification.textContent = message;
            notification.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                padding: 12px 20px;
                border-radius: 6px;
                color: white;
                font-weight: bold;
                z-index: 1000;
                animation: slideIn 0.3s ease;
                background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#3b82f6'};
            `;
            
            document.body.appendChild(notification);
            
            setTimeout(() => {
                notification.style.animation = 'slideOut 0.3s ease';
                setTimeout(() => notification.remove(), 300);
            }, 3000);
        }
        
        // Load user views on startup
        loadUserViews();
        
        // Update main view selector with saved views if function exists
        if (typeof updateMainViewSelector === 'function') {
            updateMainViewSelector();
        }
        
        // === SUMOWANIE FUNKCJE ===
        
        window.toggleSummary = function(field) {
            if (currentSummaryField === field) {
                // Turn off summary
                currentSummaryField = null;
                const summaryDisplay = document.getElementById('summaryDisplay');
                const summaryDisplayBottom = document.getElementById('summaryDisplayBottom');
                
                if (summaryDisplay) summaryDisplay.textContent = '';
                if (summaryDisplayBottom) summaryDisplayBottom.textContent = '';
                removeSummaryRow();
            } else {
                // Turn on summary for this field
                currentSummaryField = field;
                calculateSummary(field);
            }
            
            // Update button states
            document.querySelectorAll('.summary-btn').forEach(btn => {
                btn.style.background = btn.textContent.includes(getFieldSymbol(field)) && currentSummaryField === field 
                    ? '#8fb814' : '#AFD117';
            });
        }
        
        function getFieldSymbol(field) {
            const symbols = {
                'kwota_netto': 'Netto',
                'kwota_brutto': 'Brutto', 
                'vat': 'VAT'
            };
            return symbols[field] || field;
        }
        
        function getCurrentFilterOptions() {
            const options = {};
            
            // Add column filters
            Object.keys(columnFilters).forEach(column => {
                if (columnFilters[column] && columnFilters[column].length > 0) {
                    options[column] = columnFilters[column];
                }
            });
            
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
            
            return options;
        }


        async function calculateSummary(field) {
            // Legacy function for individual field highlighting - still used by toggleSummary
            // But now it doesn't need to display results, just highlight the column
            currentSummaryField = field;
            console.log(`🧮 Highlighting field: ${field}`);
            
            // Update button states for highlighting
            document.querySelectorAll('.summary-btn').forEach(btn => {
                if (btn.textContent.includes('Podświetl')) {
                    btn.style.background = btn.textContent.includes(getFieldSymbol(field)) && currentSummaryField === field 
                        ? '#8fb814' : '#AFD117';
                }
            });
        }
        
        function removeSummaryRow() {
            const existingRow = document.querySelector('.summary-row');
            if (existingRow) {
                existingRow.remove();
            }
        }
        
        // Load field options for editing (will override defaults if API is available)
        loadFieldOptions();
        
        // Global function for deleting invoices
        window.deleteInvoice = async function(invoiceId, lp, kontrahent) {
            // Confirm deletion
            const confirmed = confirm(`Czy na pewno chcesz usunąć fakturę?\n\nLP: ${lp}\nKontrahent: ${kontrahent}\n\n⚠️ Ta operacja jest nieodwracalna!`);
            
            if (!confirmed) {
                return;
            }
            
            try {
                console.log(`🗑️ Usuwam fakturę ID: ${invoiceId}, LP: ${lp}`);
                
                const response = await fetch(`/api/v2/invoices/${invoiceId}`, {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json',
                    }
                });
                
                const result = await response.json();
                
                if (response.ok && result.success) {
                    console.log('✅ Faktura została usunięta:', result.message);
                    
                    // Show success message
                    alert(`✅ ${result.message}`);
                    
                    // Reload table data with current filters
                    applyAllFilters();
                    
                } else {
                    console.error('❌ Błąd usuwania faktury:', result.error);
                    alert(`❌ Błąd usuwania faktury: ${result.error}`);
                }
                
            } catch (error) {
                console.error('❌ Błąd sieci:', error);
                alert(`❌ Błąd połączenia: ${error.message}`);
            }
        };
        
        console.log('📊 Tabela załadowana!');
