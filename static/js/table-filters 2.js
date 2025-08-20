/**
 * Table Filters Module
 * Filtry dat, kolumn, wyszukiwania dla zaawansowanej tabeli
 * Version: 1.0.0
 */

// ===== FILTER STATE =====
let columnFilters = {}; // {column: [selectedValues]}
let columnValues = {}; // {column: [allUniqueValues]}
window.dateFilterStart = null;
window.dateFilterEnd = null;

// ===== GLOBAL PERIOD FILTER FUNCTIONS =====

/**
 * Set period filter (global function for HTML onclick)
 */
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

/**
 * Apply date filter (global function)
 */
window.applyDateFilter = function(startDate, endDate) {
    console.log(`🔍 Applying date filter by issue date: ${startDate} to ${endDate}`);
    console.log(`🔍 Parameters: startDate="${startDate}", endDate="${endDate}"`);
    
    // Set global date filter variables
    window.dateFilterStart = startDate;
    window.dateFilterEnd = endDate;
    
    // Reset to first page when applying filter
    if (typeof window.TablePagination !== 'undefined') {
        window.TablePagination.currentPage = 1;
    }
    
    // Reload data from API with date filter
    const options = {
        page: window.TablePagination ? window.TablePagination.currentPage : 1,
        perPage: window.TablePagination ? window.TablePagination.perPage : 300
    };
    
    // Add date filters if set (use underscore format for API)
    if (startDate) {
        options.date_from = startDate;
        console.log(`✅ Added date_from: ${startDate}`);
    }
    if (endDate) {
        options.date_to = endDate;
        console.log(`✅ Added date_to: ${endDate}`);
    }
    
    console.log(`🔧 Final options object:`, options);
    
    // Call loadData from main module
    if (typeof loadData === 'function') {
        loadData(options).then(() => {
            if (typeof renderTable === 'function') {
                renderTable();
            }
        });
    }
};

/**
 * Clear date filter (global function)
 */
window.clearDateFilter = function() {
    console.log(`🗑️ Clearing date filter`);
    
    // Close the submenu
    const periodSubmenu = document.getElementById('periodSubmenu');
    if (periodSubmenu) {
        periodSubmenu.classList.remove('show');
    }
    
    // Clear global filter variables
    window.dateFilterStart = null;
    window.dateFilterEnd = null;
    
    // Reset date inputs to default range
    const dateFrom = document.getElementById('dateFrom');
    const dateTo = document.getElementById('dateTo');
    
    if (dateFrom) dateFrom.value = '2025-01-01';
    if (dateTo) dateTo.value = '2025-12-31';
    
    // Reset to first page
    if (typeof window.TablePagination !== 'undefined') {
        window.TablePagination.currentPage = 1;
    }
    
    // Reload data without date filter
    const options = {
        page: window.TablePagination ? window.TablePagination.currentPage : 1,
        perPage: window.TablePagination ? window.TablePagination.perPage : 300
    };
    
    if (typeof loadData === 'function') {
        loadData(options).then(() => {
            if (typeof renderTable === 'function') {
                renderTable();
            }
        });
    }
    
    console.log(`✅ Date filter cleared and table reloaded`);
};

// ===== COLUMN FILTER FUNCTIONS =====

/**
 * Get current filter state for all columns
 */
function getCurrentFilters() {
    const filters = {};
    
    // Add column filters
    Object.keys(columnFilters).forEach(column => {
        if (columnFilters[column] && columnFilters[column].length > 0) {
            filters[column] = columnFilters[column];
        }
    });
    
    // Add date filters (use underscore format for API)
    if (window.dateFilterStart) {
        filters.date_from = window.dateFilterStart;
    }
    if (window.dateFilterEnd) {
        filters.date_to = window.dateFilterEnd;
    }
    
    // Add search filter
    const searchInput = document.getElementById('globalSearch');
    if (searchInput && searchInput.value.trim()) {
        filters.search = searchInput.value.trim();
    }
    
    return filters;
}

/**
 * Apply all current filters
 */
function applyFilters() {
    console.log('🔍 Applying all filters...');
    console.log('🔍 loadData available:', typeof loadData);
    console.log('🔍 renderTable available:', typeof renderTable);
    console.log('🔍 window.loadData available:', typeof window.loadData);
    console.log('🔍 window.renderTable available:', typeof window.renderTable);
    
    // Reset to first page
    if (typeof window.TablePagination !== 'undefined') {
        window.TablePagination.currentPage = 1;
    }
    
    // Get all current filters
    const filters = getCurrentFilters();
    console.log('🔍 Current filters:', filters);
    
    // Prepare options for API call
    const options = {
        page: window.TablePagination ? window.TablePagination.currentPage : 1,
        perPage: window.TablePagination ? window.TablePagination.perPage : 300
    };
    
    // Add filters to options
    Object.assign(options, filters);
    console.log('🔍 API options:', options);
    
    // Load data and re-render - try window.loadData first
    const loadDataFunc = window.loadData || loadData;
    const renderTableFunc = window.renderTable || renderTable;
    
    if (typeof loadDataFunc === 'function') {
        console.log('🔍 Calling loadData with options...');
        loadDataFunc(options).then(() => {
            console.log('✅ loadData completed');
            if (typeof renderTableFunc === 'function') {
                console.log('🔍 Calling renderTable...');
                renderTableFunc();
                console.log('✅ renderTable completed');
            } else {
                console.error('❌ renderTable function not available');
            }
        }).catch(error => {
            console.error('❌ loadData failed:', error);
        });
    } else {
        console.error('❌ loadData function not available');
    }
}

/**
 * Apply all filters (alias for compatibility)
 */
function applyAllFilters() {
    applyFilters();
}

/**
 * Clear all filters
 */
function clearAllFilters() {
    console.log('🗑️ Clearing all filters...');
    
    // Clear column filters
    columnFilters = {};
    
    // Clear date filters
    window.dateFilterStart = null;
    window.dateFilterEnd = null;
    
    // Reset date inputs
    const dateFrom = document.getElementById('dateFrom');
    const dateTo = document.getElementById('dateTo');
    if (dateFrom) dateFrom.value = '2025-01-01';
    if (dateTo) dateTo.value = '2025-07-28';
    
    // Clear search
    const searchInput = document.getElementById('globalSearch');
    if (searchInput) searchInput.value = '';
    
    // Clear any preset-specific filters by resetting to basic preset
    resetFiltersToPreset('compact');
    
    console.log('✅ All filters cleared');
}

/**
 * Set date range filter
 */
function setDateRange(preset) {
    const now = new Date();
    let startDate, endDate;
    
    switch (preset) {
        case 'today':
            startDate = endDate = new Date();
            break;
        case 'yesterday':
            const yesterday = new Date();
            yesterday.setDate(yesterday.getDate() - 1);
            startDate = endDate = yesterday;
            break;
        case 'this-week':
            const startOfWeek = new Date();
            startOfWeek.setDate(now.getDate() - now.getDay());
            const endOfWeek = new Date();
            endOfWeek.setDate(now.getDate() + (6 - now.getDay()));
            startDate = startOfWeek;
            endDate = endOfWeek;
            break;
        case 'last-week':
            const lastWeekStart = new Date();
            lastWeekStart.setDate(now.getDate() - now.getDay() - 7);
            const lastWeekEnd = new Date();
            lastWeekEnd.setDate(now.getDate() - now.getDay() - 1);
            startDate = lastWeekStart;
            endDate = lastWeekEnd;
            break;
        default:
            return;
    }
    
    // Format dates
    const formatDate = (date) => {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
    };
    
    const startStr = formatDate(startDate);
    const endStr = formatDate(endDate);
    
    // Update inputs and apply filter
    const dateFrom = document.getElementById('dateFrom');
    const dateTo = document.getElementById('dateTo');
    if (dateFrom) dateFrom.value = startStr;
    if (dateTo) dateTo.value = endStr;
    
    window.applyDateFilter(startStr, endStr);
}

/**
 * Reset filters to match preset requirements
 */
function resetFiltersToPreset(presetName) {
    console.log(`🔄 Resetting filters for preset: ${presetName}`);
    
    // Clear existing filters
    columnFilters = {};
    
    // Apply preset-specific filters if any
    if (presets[presetName] && presets[presetName].filters) {
        const presetFilters = presets[presetName].filters;
        
        // Apply special filters
        if (presetFilters._overdue) {
            // This will be handled in the API call
            console.log('📅 Preset includes overdue filter');
        }
        
        if (presetFilters._high_value) {
            // This will be handled in the API call
            console.log('💰 Preset includes high value filter');
        }
        
        // Apply column-specific filters
        Object.keys(presetFilters).forEach(key => {
            if (!key.startsWith('_')) {
                columnFilters[key] = presetFilters[key];
            }
        });
    }
    
    // Apply the filters
    applyFilters();
}

/**
 * Toggle column filter value
 */
function toggleColumnFilter(column, value) {
    if (!columnFilters[column]) {
        columnFilters[column] = [];
    }
    
    const index = columnFilters[column].indexOf(value);
    if (index > -1) {
        columnFilters[column].splice(index, 1);
        if (columnFilters[column].length === 0) {
            delete columnFilters[column];
        }
    } else {
        columnFilters[column].push(value);
    }
    
    console.log(`🔄 Toggled filter for ${column}:`, columnFilters[column]);
    applyFilters();
}

/**
 * Set column filter values
 */
function setColumnFilter(column, values) {
    if (values && values.length > 0) {
        columnFilters[column] = [...values];
    } else {
        delete columnFilters[column];
    }
    
    console.log(`📝 Set filter for ${column}:`, columnFilters[column]);
    applyFilters();
}

/**
 * Get active filter display text
 */
function getActiveFiltersText() {
    const filters = getCurrentFilters();
    const parts = [];
    
    // Date filters
    if (filters.date_from || filters.date_to) {
        if (filters.date_from && filters.date_to) {
            parts.push(`📅 ${filters.date_from} - ${filters.date_to}`);
        } else if (filters.date_from) {
            parts.push(`📅 od ${filters.date_from}`);
        } else if (filters.date_to) {
            parts.push(`📅 do ${filters.date_to}`);
        }
    }
    
    // Search filter
    if (filters.search) {
        parts.push(`🔍 "${filters.search}"`);
    }
    
    // Column filters
    Object.keys(filters).forEach(key => {
        if (!['date_from', 'date_to', 'search'].includes(key) && Array.isArray(filters[key])) {
            parts.push(`${key}: ${filters[key].join(', ')}`);
        }
    });
    
    return parts.length > 0 ? parts.join(' | ') : 'Brak filtrów';
}

/**
 * Initialize search functionality
 */
function initializeGlobalSearch() {
    const searchInput = document.getElementById('globalSearch');
    if (searchInput) {
        console.log('🔍 Initializing global search in table-filters.js...');
        console.log('🔍 window.TableUtils available:', !!window.TableUtils);
        console.log('🔍 window.TableUtils.debounce available:', !!(window.TableUtils && window.TableUtils.debounce));
        
        // Debounced search to avoid too many API calls
        if (window.TableUtils && window.TableUtils.debounce) {
            const debouncedSearch = window.TableUtils.debounce(() => {
                console.log('🔍 Debounced search triggered, applying filters...');
                applyFilters();
            }, 500);
            
            searchInput.addEventListener('input', debouncedSearch);
            searchInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    console.log('🔍 Enter key pressed, applying filters...');
                    applyFilters();
                }
            });
            
            console.log('✅ Global search initialized with debounce');
        } else {
            // Fallback without debounce
            console.log('⚠️ TableUtils.debounce not available, using fallback');
            let searchTimeout;
            
            searchInput.addEventListener('input', () => {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    console.log('🔍 Fallback search triggered, applying filters...');
                    applyFilters();
                }, 500);
            });
            
            searchInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    console.log('🔍 Enter key pressed, applying filters...');
                    applyFilters();
                }
            });
            
            console.log('✅ Global search initialized with fallback timeout');
        }
    } else {
        console.error('❌ Global search input #globalSearch not found');
    }
}

/**
 * Initialize date filter controls
 */
function initializeDateFilters() {
    const dateFrom = document.getElementById('dateFrom');
    const dateTo = document.getElementById('dateTo');
    
    if (dateFrom) {
        dateFrom.addEventListener('change', () => {
            const startDate = dateFrom.value;
            const endDate = dateTo ? dateTo.value : null;
            if (startDate) {
                window.applyDateFilter(startDate, endDate);
            }
        });
    }
    
    if (dateTo) {
        dateTo.addEventListener('change', () => {
            const startDate = dateFrom ? dateFrom.value : null;
            const endDate = dateTo.value;
            if (startDate && endDate) {
                window.applyDateFilter(startDate, endDate);
            }
        });
    }
}

// Export functions for use in other modules
window.TableFilters = {
    columnFilters,
    columnValues,
    getCurrentFilters,
    applyFilters,
    applyAllFilters,
    clearAllFilters,
    setDateRange,
    resetFiltersToPreset,
    toggleColumnFilter,
    setColumnFilter,
    getActiveFiltersText,
    initializeGlobalSearch,
    initializeDateFilters,
    setPeriod: window.setPeriod
};