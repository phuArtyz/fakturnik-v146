/**
 * Table Summary Module
 * Funkcje sumowania i podsumowań dla zaawansowanej tabeli
 * Version: 1.0.0
 */

// ===== SUMMARY STATE =====
let currentSummaryField = null; // Summary field state

// ===== GLOBAL FUNCTIONS =====

/**
 * Global function for HTML onclick - show summary dropdown
 */
window.showSummaryDropdown = function(event) {
    if (event) {
        event.stopPropagation();
    }
    
    const dropdown = document.getElementById('sumSubmenu');
    const periodSubmenu = document.getElementById('periodSubmenu');
    const viewsSubmenu = document.getElementById('viewsSubmenu');
    
    // Close other dropdowns
    if (periodSubmenu) periodSubmenu.classList.remove('show');
    if (viewsSubmenu) viewsSubmenu.classList.remove('show');
    
    if (dropdown) {
        // Toggle dropdown visibility
        dropdown.classList.toggle('show');
        
        // If showing dropdown, calculate summaries
        if (dropdown.classList.contains('show')) {
            calculateAllSummaries();
        }
    }
}

// ===== SUMMARY FUNCTIONS =====

/**
 * Calculate all summaries for dropdown
 */
async function calculateAllSummaries() {
    try {
        console.log('🧮 Calculating all summaries for dropdown...');
        
        // 🔧 SERENA FIX: Show loading state while calculating
        showSummaryLoading();
        
        // 🔧 SERENA FIX: Use correct filter state from TableFilters module
        const filterOptions = window.TableFilters ? window.TableFilters.getCurrentFilters() : {};
        
        // Build URL parameters for API call - request ALL filtered data
        const params = new URLSearchParams();
        params.append('per_page', '-1'); // 🔧 FIX: Request ALL records (no pagination)
        params.append('page', '1');
        params.append('summary_mode', 'true'); // Flag for backend optimization
        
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
        
        const response = await fetch('/api/v2/invoices?' + params.toString(), {
            credentials: 'same-origin'
        });
        const data = await response.json();
        
        console.log('📊 API Response for summaries:', data);
        console.log('📊 Number of invoices received:', data.invoices?.length || 0);
        console.log('📊 Total count from API:', data.total_count);
        console.log('📊 User context from API:', data.user_context);
        console.log('📊 Filters applied:', data.filters_applied);
        console.log('📊 Pagination info:', data.pagination);
        
        let totalNetto = 0, totalBrutto = 0, totalVat = 0, count = 0;
        
        if (data.invoices) {
            data.invoices.forEach(row => {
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
        updateSummaryDisplay(totalNetto, totalBrutto, totalVat, count, data.pagination);
        
        console.log(`🧮 Sumy - Netto: ${totalNetto.toFixed(2)}, Brutto: ${totalBrutto.toFixed(2)}, VAT: ${totalVat.toFixed(2)}, Pozycji: ${count}`);
        
    } catch (error) {
        console.error('❌ Error calculating summaries:', error);
        showSummaryError();
    }
}

/**
 * Update summary display in dropdown
 */
function updateSummaryDisplay(totalNetto, totalBrutto, totalVat, count, pagination) {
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
        const totalCount = pagination ? pagination.total_count : count;
        summaryCount.innerHTML = `Pozycji: <span style="font-weight: bold;">${count}${totalCount !== count ? ` z ${totalCount}` : ''}</span>`;
    }
}

/**
 * Show loading state in summary display
 */
function showSummaryLoading() {
    const loadingText = '🔄 Obliczam...';
    ['summaryNetto', 'summaryBrutto', 'summaryVat', 'summaryCount'].forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            element.innerHTML = loadingText;
        }
    });
}

/**
 * Show error in summary display
 */
function showSummaryError() {
    const errorText = '❌ Błąd';
    ['summaryNetto', 'summaryBrutto', 'summaryVat', 'summaryCount'].forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            element.innerHTML = element.innerHTML.replace('obliczam...', errorText).replace('🔄 Obliczam...', errorText);
        }
    });
}

/**
 * Calculate summaries for specific field
 */
async function calculateFieldSummary(fieldName) {
    try {
        console.log(`🧮 Calculating summary for field: ${fieldName}`);
        
        // 🔧 SERENA FIX: Use correct filter state from TableFilters module  
        const filterOptions = window.TableFilters ? window.TableFilters.getCurrentFilters() : {};
        const params = new URLSearchParams();
        params.append('per_page', '10000');
        params.append('page', '1');
        
        Object.keys(filterOptions).forEach(key => {
            if (Array.isArray(filterOptions[key])) {
                if (key === 'weryfikacja') {
                    const values = filterOptions[key].map(val => val === true ? '1' : '0');
                    params.append(key, values.join(','));
                } else {
                    params.append(key, filterOptions[key].join(','));
                }
            } else {
                params.append(key, filterOptions[key]);
            }
        });
        
        const response = await fetch('/api/v2/invoices?' + params.toString(), {
            credentials: 'same-origin'
        });
        const data = await response.json();
        
        if (data.success && data.data) {
            const fieldSummary = {};
            let total = 0;
            
            data.data.forEach(row => {
                const fieldValue = row[fieldName] || 'Brak wartości';
                const amount = parseFloat(row.kwota_brutto || 0);
                
                if (!fieldSummary[fieldValue]) {
                    fieldSummary[fieldValue] = { count: 0, total: 0 };
                }
                fieldSummary[fieldValue].count++;
                fieldSummary[fieldValue].total += amount;
                total += amount;
            });
            
            // Sort by total amount (descending)
            const sortedSummary = Object.entries(fieldSummary)
                .sort(([,a], [,b]) => b.total - a.total);
            
            displayFieldSummary(fieldName, sortedSummary, total);
        }
        
    } catch (error) {
        console.error(`❌ Error calculating field summary for ${fieldName}:`, error);
    }
}

/**
 * Display field summary in modal or dedicated area
 */
function displayFieldSummary(fieldName, summaryData, total) {
    console.log(`📊 Field summary for ${fieldName}:`, summaryData);
    
    // Create or update summary display
    let summaryContainer = document.getElementById('fieldSummaryContainer');
    if (!summaryContainer) {
        summaryContainer = document.createElement('div');
        summaryContainer.id = 'fieldSummaryContainer';
        summaryContainer.style.cssText = `
            position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
            background: white; border: 2px solid #AFD117; border-radius: 8px;
            padding: 20px; max-width: 600px; max-height: 80vh; overflow-y: auto;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3); z-index: 10000;
        `;
        document.body.appendChild(summaryContainer);
    }
    
    let html = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
            <h3 style="margin: 0; color: #143134;">📊 Podsumowanie: ${fieldName}</h3>
            <button onclick="closeSummaryModal()" style="background: none; border: none; font-size: 18px; cursor: pointer;">✕</button>
        </div>
        <div style="margin-bottom: 15px; font-weight: bold; color: #AFD117;">
            Suma całkowita: ${total.toFixed(2)} zł
        </div>
        <table style="width: 100%; border-collapse: collapse;">
            <thead>
                <tr style="background: #f8f9fa;">
                    <th style="padding: 8px; text-align: left; border-bottom: 1px solid #ddd;">Wartość</th>
                    <th style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd;">Ilość</th>
                    <th style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd;">Suma</th>
                    <th style="padding: 8px; text-align: right; border-bottom: 1px solid #ddd;">%</th>
                </tr>
            </thead>
            <tbody>
    `;
    
    summaryData.forEach(([value, data]) => {
        const percentage = total > 0 ? (data.total / total * 100).toFixed(1) : 0;
        html += `
            <tr>
                <td style="padding: 8px; border-bottom: 1px solid #eee;">${value}</td>
                <td style="padding: 8px; text-align: right; border-bottom: 1px solid #eee;">${data.count}</td>
                <td style="padding: 8px; text-align: right; border-bottom: 1px solid #eee;">${data.total.toFixed(2)} zł</td>
                <td style="padding: 8px; text-align: right; border-bottom: 1px solid #eee;">${percentage}%</td>
            </tr>
        `;
    });
    
    html += `
            </tbody>
        </table>
    `;
    
    summaryContainer.innerHTML = html;
}

/**
 * Close summary modal
 */
window.closeSummaryModal = function() {
    const modal = document.getElementById('fieldSummaryContainer');
    if (modal) {
        modal.remove();
    }
}

// Export functions
window.TableSummary = {
    currentSummaryField,
    calculateAllSummaries,
    calculateFieldSummary,
    displayFieldSummary,
    updateSummaryDisplay,
    showSummaryLoading,
    showSummaryError
};