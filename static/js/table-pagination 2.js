/**
 * Table Pagination Module
 * Paginacja, eksport danych i nawigacja dla zaawansowanej tabeli
 * Version: 1.0.0
 */

// ===== PAGINATION STATE =====
let currentPage = 1;
let perPage = 300;
let totalPages = 1;

// ===== PAGINATION FUNCTIONS =====

/**
 * Update pagination controls and display
 */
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

/**
 * Change page (navigation)
 */
function changePage(direction) {
    const newPage = currentPage + direction;
    if (newPage >= 1 && newPage <= totalPages) {
        currentPage = newPage;
        // Call renderTable from main module
        if (typeof renderTable === 'function') {
            renderTable(currentPreset);
        }
        updatePagination();
    }
}

/**
 * Change items per page
 */
function changePerPage() {
    const perPageSelect = document.getElementById('perPageSelect');
    if (perPageSelect) {
        perPage = parseInt(perPageSelect.value);
        currentPage = 1; // Reset to first page
        
        // Call renderTable from main module
        if (typeof renderTable === 'function') {
            renderTable(currentPreset);
        }
        updatePagination();
    }
}

/**
 * Go to specific page
 */
function goToPage(pageNumber) {
    const targetPage = parseInt(pageNumber);
    if (targetPage >= 1 && targetPage <= totalPages) {
        currentPage = targetPage;
        if (typeof renderTable === 'function') {
            renderTable(currentPreset);
        }
        updatePagination();
    }
}

/**
 * Go to first page
 */
function goToFirstPage() {
    currentPage = 1;
    if (typeof renderTable === 'function') {
        renderTable(currentPreset);
    }
    updatePagination();
}

/**
 * Go to last page
 */
function goToLastPage() {
    currentPage = totalPages;
    if (typeof renderTable === 'function') {
        renderTable(currentPreset);
    }
    updatePagination();
}

// ===== EXPORT FUNCTIONS =====

/**
 * Export current filtered data to CSV
 */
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

/**
 * Export to Excel format
 */
function exportToExcel() {
    const columns = presets[currentPreset].columns.join(',');
    const filters = getCurrentFilters();
    
    const params = new URLSearchParams();
    params.append('columns', columns);
    params.append('format', 'xlsx');
    
    Object.entries(filters).forEach(([key, value]) => {
        if (value && value !== '') {
            params.append(key, value);
        }
    });
    
    const url = `/api/v2/export?${params.toString()}`;
    console.log('📊 Starting Excel export:', url);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = `faktury_export_${new Date().toISOString().split('T')[0]}.xlsx`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    console.log('✅ Excel export download triggered');
}

/**
 * Export to PDF format
 */
function exportToPDF() {
    const columns = presets[currentPreset].columns.join(',');
    const filters = getCurrentFilters();
    
    const params = new URLSearchParams();
    params.append('columns', columns);
    params.append('format', 'pdf');
    
    Object.entries(filters).forEach(([key, value]) => {
        if (value && value !== '') {
            params.append(key, value);
        }
    });
    
    const url = `/api/v2/export?${params.toString()}`;
    console.log('📊 Starting PDF export:', url);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = `faktury_export_${new Date().toISOString().split('T')[0]}.pdf`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    console.log('✅ PDF export download triggered');
}

/**
 * Show export options modal
 */
function showExportModal() {
    const modal = document.createElement('div');
    modal.id = 'exportModal';
    modal.style.cssText = `
        position: fixed; top: 0; left: 0; width: 100%; height: 100%;
        background: rgba(0,0,0,0.5); z-index: 10000;
        display: flex; align-items: center; justify-content: center;
    `;
    
    modal.innerHTML = `
        <div style="background: white; padding: 30px; border-radius: 8px; max-width: 400px; width: 90%;">
            <h3 style="margin-top: 0; color: #143134;">📊 Eksportuj dane</h3>
            <p style="color: #666; margin-bottom: 20px;">
                Wybierz format eksportu dla aktualnie przefiltrowanych danych:
            </p>
            <div style="display: flex; flex-direction: column; gap: 10px;">
                <button onclick="exportData(); closeExportModal();" 
                        style="padding: 12px; background: #AFD117; color: white; border: none; border-radius: 4px; cursor: pointer;">
                    📄 CSV (zalecane)
                </button>
                <button onclick="exportToExcel(); closeExportModal();" 
                        style="padding: 12px; background: #28a745; color: white; border: none; border-radius: 4px; cursor: pointer;">
                    📈 Excel (XLSX)
                </button>
                <button onclick="exportToPDF(); closeExportModal();" 
                        style="padding: 12px; background: #dc3545; color: white; border: none; border-radius: 4px; cursor: pointer;">
                    📋 PDF
                </button>
            </div>
            <div style="margin-top: 20px; text-align: center;">
                <button onclick="closeExportModal()" 
                        style="padding: 8px 16px; background: none; border: 1px solid #ccc; border-radius: 4px; cursor: pointer;">
                    Anuluj
                </button>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
}

/**
 * Close export modal
 */
window.closeExportModal = function() {
    const modal = document.getElementById('exportModal');
    if (modal) {
        modal.remove();
    }
}

/**
 * Get pagination info for API calls
 */
function getPaginationParams() {
    return {
        page: currentPage,
        per_page: perPage
    };
}

/**
 * Calculate pagination info from API response
 */
function updatePaginationFromAPI(paginationData) {
    if (paginationData) {
        currentPage = paginationData.current_page || 1;
        totalPages = paginationData.total_pages || 1;
        perPage = paginationData.per_page || 300;
        
        // Update UI
        updatePagination();
    }
}

/**
 * Initialize pagination controls
 */
function initializePagination() {
    // Attach event listeners
    const prevPageBtn = document.getElementById('prevPage');
    const nextPageBtn = document.getElementById('nextPage');
    const perPageSelect = document.getElementById('perPageSelect');
    const exportBtn = document.getElementById('exportBtn');
    
    if (prevPageBtn) {
        prevPageBtn.addEventListener('click', () => changePage(-1));
    }
    
    if (nextPageBtn) {
        nextPageBtn.addEventListener('click', () => changePage(1));
    }
    
    if (perPageSelect) {
        perPageSelect.addEventListener('change', changePerPage);
    }
    
    if (exportBtn) {
        exportBtn.addEventListener('click', showExportModal);
    }
    
    // Set initial per page value
    if (perPageSelect && !perPageSelect.value) {
        perPageSelect.value = perPage;
    }
}

// Export functions for use in other modules
window.TablePagination = {
    currentPage,
    perPage,
    totalPages,
    updatePagination,
    changePage,
    changePerPage,
    goToPage,
    goToFirstPage,
    goToLastPage,
    exportData,
    exportToExcel,
    exportToPDF,
    showExportModal,
    getPaginationParams,
    updatePaginationFromAPI,
    initializePagination
};