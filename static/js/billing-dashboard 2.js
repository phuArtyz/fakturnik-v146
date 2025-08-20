/**
 * Billing Dashboard JavaScript - Modern Interactive Dashboard
 * Fakturnik v2.0 - Complete billing system with real-time updates
 */

class BillingDashboard {
    constructor() {
        this.currentPeriod = window.billingDashboardData?.currentPeriod || '15.07.25-14.08.25';
        this.currentPage = 0;
        this.pageSize = 25;
        this.currentSort = 'agent_name';
        this.currentOrder = 'asc';
        this.currentSearch = '';
        this.refreshInterval = null;
        this.charts = {};
        this.isLoading = false;
        
        this.init();
    }
    
    init() {
        console.log('🏢 Initializing Billing Dashboard v2.0');
        
        // Initialize components
        this.setupEventListeners();
        this.initializeCharts();
        
        // Load initial data
        this.loadKPIs();
        this.loadAgentBalances();
        
        // Start auto-refresh (every 30 seconds)
        this.startAutoRefresh();
        
        console.log('✅ Dashboard initialized successfully');
    }
    
    setupEventListeners() {
        // Search functionality
        const searchInput = document.getElementById('searchInput');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => this.debounce(() => {
                this.currentSearch = e.target.value;
                this.currentPage = 0;
                this.loadAgentBalances();
            }, 300)());
        }
        
        // Sort functionality
        document.querySelectorAll('.sortable').forEach(header => {
            header.addEventListener('click', () => {
                const sortField = header.dataset.sort;
                if (this.currentSort === sortField) {
                    this.currentOrder = this.currentOrder === 'asc' ? 'desc' : 'asc';
                } else {
                    this.currentSort = sortField;
                    this.currentOrder = 'asc';
                }
                this.updateSortIcons();
                this.loadAgentBalances();
            });
        });
        
        // Page size change
        const pageSizeSelector = document.getElementById('pageSizeSelector');
        if (pageSizeSelector) {
            pageSizeSelector.addEventListener('change', (e) => {
                this.pageSize = parseInt(e.target.value);
                this.currentPage = 0;
                this.loadAgentBalances();
            });
        }
    }
    
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
    
    updateSortIcons() {
        // Reset all sort icons
        document.querySelectorAll('.sortable i').forEach(icon => {
            icon.className = 'fas fa-sort ms-1';
        });
        
        // Update current sort icon
        const currentHeader = document.querySelector(`[data-sort="${this.currentSort}"] i`);
        if (currentHeader) {
            currentHeader.className = `fas fa-sort-${this.currentOrder === 'asc' ? 'up' : 'down'} ms-1`;
        }
    }
    
    initializeCharts() {
        // Initialize mini-charts for KPI cards
        const chartConfigs = [
            { id: 'revenueChart', color: '#28a745' },
            { id: 'costsChart', color: '#dc3545' },
            { id: 'balanceChart', color: '#17a2b8' },
            { id: 'invoicesChart', color: '#ffc107' }
        ];
        
        chartConfigs.forEach(config => {
            const ctx = document.getElementById(config.id);
            if (ctx) {
                this.charts[config.id] = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: ['', '', '', '', ''],
                        datasets: [{
                            data: [0, 0, 0, 0, 0],
                            borderColor: config.color,
                            backgroundColor: config.color + '20',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { display: false } },
                        scales: {
                            x: { display: false },
                            y: { display: false }
                        },
                        elements: {
                            point: { radius: 0 }
                        }
                    }
                });
            }
        });
    }
    
    async loadKPIs() {
        try {
            console.log(`📈 Loading KPIs for period ${this.currentPeriod}`);
            
            const response = await fetch(`/admin/billing/api/kpis/${this.currentPeriod}`);
            const data = await response.json();
            
            if (data.success) {
                this.updateKPICards(data.kpis);
                this.updateKPIMetadata(data.metadata);
                console.log('✅ KPIs loaded successfully');
            } else {
                throw new Error(data.error || 'Failed to load KPIs');
            }
            
        } catch (error) {
            console.error('❌ Error loading KPIs:', error);
            this.showErrorToast('Failed to load KPIs: ' + error.message);
        }
    }
    
    updateKPICards(kpis) {
        // Update Revenue KPI
        const revenueCard = kpis.total_revenue;
        document.getElementById('kpiRevenueValue').textContent = revenueCard.formatted;
        this.updateTrendIndicator('kpiRevenueTrend', revenueCard.trend, revenueCard.trend_direction);
        
        // Update Costs KPI
        const costsCard = kpis.total_costs;
        document.getElementById('kpiCostsValue').textContent = costsCard.formatted;
        this.updateTrendIndicator('kpiCostsTrend', costsCard.trend, costsCard.trend_direction);
        
        // Update Balance KPI
        const balanceCard = kpis.total_balance;
        document.getElementById('kpiBalanceValue').textContent = balanceCard.formatted;
        this.updateTrendIndicator('kpiBalanceTrend', balanceCard.trend, balanceCard.trend_direction);
        
        // Update balance card status
        const balanceKpiCard = document.querySelector('.kpi-balance');
        balanceKpiCard.classList.remove('kpi-positive', 'kpi-negative', 'kpi-neutral');
        balanceKpiCard.classList.add(`kpi-${balanceCard.status}`);
        
        // Update Invoices KPI
        const invoicesCard = kpis.invoices_due;
        document.getElementById('kpiInvoicesValue').textContent = invoicesCard.formatted;
        this.updateTrendIndicator('kpiInvoicesTrend', invoicesCard.trend, invoicesCard.trend_direction);
        
        // Update mini charts with trend data (mock data for now)
        this.updateMiniCharts(kpis);
    }
    
    updateTrendIndicator(elementId, trend, direction) {
        const element = document.getElementById(elementId);
        if (!element) return;
        
        const iconClass = direction === 'up' ? 'fa-arrow-up' : 
                         direction === 'down' ? 'fa-arrow-down' : 'fa-minus';
        const colorClass = direction === 'up' ? 'text-success' : 
                          direction === 'down' ? 'text-danger' : 'text-muted';
        
        element.innerHTML = `<i class="fas ${iconClass}"></i> ${Math.abs(trend)}%`;
        element.className = `kpi-trend ${colorClass}`;
    }
    
    updateMiniCharts(kpis) {
        // Generate mock trend data based on current values
        // In production, this would come from historical data
        const generateTrendData = (currentValue, trend) => {
            const baseValue = currentValue / (1 + (trend / 100));
            return [
                baseValue * 0.8,
                baseValue * 0.9,
                baseValue * 1.1,
                baseValue * 1.05,
                currentValue
            ];
        };
        
        if (this.charts.revenueChart) {
            this.charts.revenueChart.data.datasets[0].data = generateTrendData(
                kpis.total_revenue.value, 
                kpis.total_revenue.trend
            );
            this.charts.revenueChart.update('none');
        }
        
        if (this.charts.costsChart) {
            this.charts.costsChart.data.datasets[0].data = generateTrendData(
                kpis.total_costs.value, 
                kpis.total_costs.trend
            );
            this.charts.costsChart.update('none');
        }
        
        if (this.charts.balanceChart) {
            this.charts.balanceChart.data.datasets[0].data = generateTrendData(
                kpis.total_balance.value, 
                kpis.total_balance.trend
            );
            this.charts.balanceChart.update('none');
        }
        
        if (this.charts.invoicesChart) {
            this.charts.invoicesChart.data.datasets[0].data = generateTrendData(
                kpis.invoices_due.amount, 
                kpis.invoices_due.trend
            );
            this.charts.invoicesChart.update('none');
        }
    }
    
    updateKPIMetadata(metadata) {
        const metadataText = `${metadata.successful_calculations}/${metadata.total_agents} agents calculated successfully (${metadata.calculation_success_rate}%)`;
        document.getElementById('kpiMetadata').textContent = metadataText;
        document.getElementById('lastUpdated').textContent = new Date(metadata.calculated_at).toLocaleTimeString();
    }
    
    async loadAgentBalances() {
        if (this.isLoading) return;
        
        try {
            this.isLoading = true;
            this.showLoadingState();
            
            const params = new URLSearchParams({
                search: this.currentSearch,
                sort: this.currentSort,
                order: this.currentOrder,
                limit: this.pageSize,
                offset: this.currentPage * this.pageSize
            });
            
            console.log(`📋 Loading agent balances: ${params.toString()}`);
            
            const response = await fetch(`/admin/billing/api/agent-balances/${this.currentPeriod}?${params}`);
            const data = await response.json();
            
            if (data.success) {
                this.renderAgentBalances(data.data);
                this.updatePagination(data.pagination);
                this.updateTableSummary(data.summary);
                console.log(`✅ Loaded ${data.data.length} agent balances`);
            } else {
                throw new Error(data.error || 'Failed to load agent balances');
            }
            
        } catch (error) {
            console.error('❌ Error loading agent balances:', error);
            this.showErrorToast('Failed to load agent balances: ' + error.message);
            this.renderErrorState(error.message);
        } finally {
            this.isLoading = false;
        }
    }
    
    showLoadingState() {
        const tbody = document.getElementById('agentBalancesBody');
        tbody.innerHTML = `
            <tr>
                <td colspan="9" class="text-center py-4">
                    <div class="spinner-border spinner-border-sm text-primary me-2" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                    Ładowanie bilansów ajentów...
                </td>
            </tr>
        `;
    }
    
    renderAgentBalances(balances) {
        const tbody = document.getElementById('agentBalancesBody');
        
        if (balances.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="9" class="text-center py-4 text-muted">
                        <i class="fas fa-search fa-2x mb-3"></i>
                        <div>Nie znaleziono ajentów</div>
                        <small>Spróbuj dostosować kryteria wyszukiwania</small>
                    </td>
                </tr>
            `;
            return;
        }
        
        tbody.innerHTML = balances.map(agent => {
            if (agent.has_error) {
                return `
                    <tr class="table-warning">
                        <td><strong>${agent.agent_name}</strong></td>
                        <td class="text-center">${agent.city || '-'}</td>
                        <td colspan="7" class="text-center">
                            <span class="text-danger">
                                <i class="fas fa-exclamation-triangle"></i> 
                                ${agent.error}
                            </span>
                        </td>
                    </tr>
                `;
            }
            
            return `
                <tr>
                    <td>
                        <strong>${agent.agent_name}</strong>
                        <br><small class="text-muted">${agent.business_units} business units</small>
                    </td>
                    <td class="text-center">${agent.city || '-'}</td>
                    <td class="text-end">
                        <span class="badge bg-info">${agent.total_rooms}</span>
                    </td>
                    <td class="text-end">
                        <strong>${this.formatNumber(agent.agent_share)} zł</strong>
                        <br><small class="text-muted">${this.formatNumber(agent.revenue_per_room)} zł/room</small>
                    </td>
                    <td class="text-end">
                        <strong>${this.formatNumber(agent.total_costs)} zł</strong>
                        <br><small class="text-muted">${this.formatNumber(agent.cost_per_room)} zł/room</small>
                    </td>
                    <td class="text-end">
                        <strong class="${agent.monthly_balance >= 0 ? 'text-success' : 'text-danger'}">
                            ${this.formatNumber(agent.monthly_balance)} zł
                        </strong>
                        <br><small class="text-muted">${agent.profit_margin_percent}% margin</small>
                    </td>
                    <td class="text-end">
                        <strong class="${agent.current_cumulative >= 0 ? 'text-success' : 'text-danger'}">
                            ${this.formatNumber(agent.current_cumulative)} zł
                        </strong>
                        <br><small class="text-muted">from ${this.formatNumber(agent.previous_cumulative)} zł</small>
                    </td>
                    <td class="text-center">
                        ${agent.invoice_required ? 
                            '<span class="badge bg-warning text-dark"><i class="fas fa-file-invoice"></i> Wymagana</span>' : 
                            '<span class="badge bg-secondary">Brak</span>'
                        }
                    </td>
                    <td class="text-center">
                        <div class="btn-group btn-group-sm" role="group">
                            <button class="btn btn-outline-primary btn-sm" 
                                    onclick="dashboard.showAgentDetails(${agent.agent_id})" 
                                    title="View Details">
                                <i class="fas fa-chart-line"></i>
                            </button>
                            <button class="btn btn-outline-secondary btn-sm" 
                                    onclick="dashboard.recalculateAgent(${agent.agent_id})" 
                                    title="Recalculate">
                                <i class="fas fa-sync-alt"></i>
                            </button>
                            <button class="btn btn-outline-info btn-sm" 
                                    onclick="dashboard.generateInvoice(${agent.agent_id})" 
                                    title="Generate Invoice"
                                    ${!agent.invoice_required ? 'disabled' : ''}>
                                <i class="fas fa-file-invoice-dollar"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `;
        }).join('');
    }
    
    renderErrorState(errorMessage) {
        const tbody = document.getElementById('agentBalancesBody');
        tbody.innerHTML = `
            <tr>
                <td colspan="9" class="text-center py-4 text-danger">
                    <i class="fas fa-exclamation-triangle fa-2x mb-3"></i>
                    <div><strong>Error Loading Data</strong></div>
                    <small>${errorMessage}</small>
                    <br>
                    <button class="btn btn-outline-primary btn-sm mt-2" onclick="dashboard.loadAgentBalances()">
                        <i class="fas fa-retry"></i> Retry
                    </button>
                </td>
            </tr>
        `;
    }
    
    updatePagination(pagination) {
        // Update pagination info
        const paginationInfo = document.getElementById('paginationInfo');
        const start = pagination.offset + 1;
        const end = Math.min(pagination.offset + pagination.limit, pagination.total_records);
        paginationInfo.textContent = `Showing ${start}-${end} of ${pagination.total_records} agents`;
        
        // Update pagination controls
        const controls = document.getElementById('paginationControls');
        let paginationHTML = '';
        
        // Previous button
        paginationHTML += `
            <li class="page-item ${!pagination.has_previous ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="dashboard.changePage(${pagination.current_page - 2}); return false;">
                    Previous
                </a>
            </li>
        `;
        
        // Page numbers
        const startPage = Math.max(1, pagination.current_page - 2);
        const endPage = Math.min(pagination.pages, pagination.current_page + 2);
        
        for (let i = startPage; i <= endPage; i++) {
            paginationHTML += `
                <li class="page-item ${i === pagination.current_page ? 'active' : ''}">
                    <a class="page-link" href="#" onclick="dashboard.changePage(${i - 1}); return false;">
                        ${i}
                    </a>
                </li>
            `;
        }
        
        // Next button
        paginationHTML += `
            <li class="page-item ${!pagination.has_next ? 'disabled' : ''}">
                <a class="page-link" href="#" onclick="dashboard.changePage(${pagination.current_page}); return false;">
                    Next
                </a>
            </li>
        `;
        
        controls.innerHTML = paginationHTML;
    }
    
    updateTableSummary(summary) {
        // Could add a summary section showing totals
        console.log('Table summary:', summary);
    }
    
    formatNumber(num) {
        if (num === null || num === undefined) return '0.00';
        return parseFloat(num).toLocaleString('en-US', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }
    
    // Event handlers
    changePage(page) {
        this.currentPage = page;
        this.loadAgentBalances();
    }
    
    changePageSize(size) {
        this.pageSize = parseInt(size);
        this.currentPage = 0;
        this.loadAgentBalances();
    }
    
    clearSearch() {
        document.getElementById('searchInput').value = '';
        this.currentSearch = '';
        this.currentPage = 0;
        this.loadAgentBalances();
    }
    
    handleSearch(event) {
        if (event.key === 'Enter') {
            this.currentSearch = event.target.value;
            this.currentPage = 0;
            this.loadAgentBalances();
        }
    }
    
    async recalculateAgent(agentId) {
        try {
            console.log(`🔄 Recalculating agent ${agentId}`);
            
            const response = await fetch(`/admin/billing/api/actions/recalculate/${agentId}/${this.currentPeriod}`, {
                method: 'POST'
            });
            const result = await response.json();
            
            if (result.success) {
                this.showSuccessToast(`Agent recalculated successfully`);
                this.loadAgentBalances();
                this.loadKPIs(); // Refresh KPIs as well
            } else {
                throw new Error(result.error || 'Recalculation failed');
            }
            
        } catch (error) {
            console.error('❌ Error recalculating agent:', error);
            this.showErrorToast('Failed to recalculate agent: ' + error.message);
        }
    }
    
    async recalculateAllAgents() {
        if (!confirm(`Recalculate all agents for period ${this.currentPeriod}? This may take a few moments.`)) {
            return;
        }
        
        try {
            this.showLoadingOverlay();
            console.log(`🏢 Batch recalculating period ${this.currentPeriod}`);
            
            const response = await fetch(`/admin/billing/api/actions/recalculate-period/${this.currentPeriod}`, {
                method: 'POST'
            });
            const result = await response.json();
            
            if (result.success) {
                this.showSuccessToast(`Recalculated ${result.results.successful} agents successfully`);
                this.loadAgentBalances();
                this.loadKPIs();
            } else {
                throw new Error(result.error || 'Batch recalculation failed');
            }
            
        } catch (error) {
            console.error('❌ Error batch recalculating:', error);
            this.showErrorToast('Failed to recalculate agents: ' + error.message);
        } finally {
            this.hideLoadingOverlay();
        }
    }
    
    async exportData(format) {
        try {
            console.log(`📤 Exporting data in ${format} format`);
            
            const response = await fetch(`/admin/billing/api/export/${this.currentPeriod}?format=${format}`);
            const result = await response.json();
            
            if (result.success) {
                if (format === 'json') {
                    // For JSON, download the data directly
                    this.downloadJSON(result.data, `billing-${this.currentPeriod}.json`);
                } else {
                    this.showSuccessToast(`Export prepared: ${result.total_records} records`);
                    // For CSV/Excel, would typically trigger file download
                }
            } else {
                throw new Error(result.error || 'Export failed');
            }
            
        } catch (error) {
            console.error('❌ Error exporting data:', error);
            this.showErrorToast('Failed to export data: ' + error.message);
        }
    }
    
    downloadJSON(data, filename) {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }
    
    showAgentDetails(agentId) {
        console.log(`📊 Showing details for agent ${agentId}`);
        // TODO: Implement agent details modal
        this.showInfoToast('Agent details modal coming soon');
    }
    
    generateInvoice(agentId) {
        console.log(`📄 Generating invoice for agent ${agentId}`);
        // TODO: Implement invoice generation
        this.showInfoToast('Invoice generation coming soon');
    }
    
    changePeriod(newPeriod) {
        if (newPeriod === this.currentPeriod) return;
        
        console.log(`📅 Changing period from ${this.currentPeriod} to ${newPeriod}`);
        window.location.href = `/admin/billing/${newPeriod}`;
    }
    
    refreshKPIs() {
        console.log('🔄 Refreshing KPIs');
        this.loadKPIs();
    }
    
    startAutoRefresh() {
        // Refresh every 30 seconds
        this.refreshInterval = setInterval(() => {
            if (!this.isLoading) {
                console.log('🔄 Auto-refreshing dashboard data');
                this.loadKPIs();
                // Don't auto-refresh table to avoid disrupting user interaction
            }
        }, 30000);
    }
    
    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }
    
    showLoadingOverlay() {
        document.getElementById('loadingOverlay').classList.remove('d-none');
    }
    
    hideLoadingOverlay() {
        document.getElementById('loadingOverlay').classList.add('d-none');
    }
    
    showSuccessToast(message) {
        document.getElementById('successToastBody').textContent = message;
        const toast = new bootstrap.Toast(document.getElementById('successToast'));
        toast.show();
    }
    
    showErrorToast(message) {
        document.getElementById('errorToastBody').textContent = message;
        const toast = new bootstrap.Toast(document.getElementById('errorToast'));
        toast.show();
    }
    
    showInfoToast(message) {
        // Create info toast if needed, for now use success
        this.showSuccessToast(message);
    }
}

// Global functions for template onclick handlers
window.changePeriod = (period) => window.dashboard?.changePeriod(period);
window.recalculateAllAgents = () => window.dashboard?.recalculateAllAgents();
window.exportData = (format) => window.dashboard?.exportData(format);
window.handleSearch = (event) => window.dashboard?.handleSearch(event);
window.clearSearch = () => window.dashboard?.clearSearch();
window.changePageSize = (size) => window.dashboard?.changePageSize(size);
window.refreshKPIs = () => window.dashboard?.refreshKPIs();

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.dashboard = new BillingDashboard();
});

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (window.dashboard) {
        window.dashboard.stopAutoRefresh();
    }
});