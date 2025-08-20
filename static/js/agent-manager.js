/**
 * Agent Manager - Modern ES6 Class with Serena & Ref Patterns
 * Fakturnik v2.0 - Complete agent management system
 */

class AgentManager {
    constructor() {
        this.agents = [];
        this.filteredAgents = [];
        this.currentFilter = '';
        this.businessUnitCounter = 0;
        this.isLoading = false;
        
        // Ref pattern - DOM references cached
        this.refs = {
            agentsTable: null,
            agentsTableBody: null,
            searchInput: null,
            headerSearchInput: null,
            agentCount: null,
            loadingIndicator: null
        };
        
        this.init();
    }
    
    init() {
        console.log('🏢 Initializing Agent Manager v2.0');
        
        // Cache DOM references (Ref pattern)
        this.cacheRefs();
        
        // Setup event listeners
        this.setupEventListeners();
        
        // Load initial data
        this.loadAgents();
        
        console.log('✅ Agent Manager initialized');
    }
    
    cacheRefs() {
        this.refs.agentsTable = document.getElementById('agentsTable');
        this.refs.agentsTableBody = document.getElementById('agentsTableBody');
        this.refs.searchInput = document.getElementById('searchInput');
        this.refs.headerSearchInput = document.getElementById('headerSearchInput');
        this.refs.agentCount = document.getElementById('agentCount');
        this.refs.loadingIndicator = document.getElementById('loadingIndicator');
    }
    
    setupEventListeners() {
        // Search functionality with debouncing - table search (legacy)
        if (this.refs.searchInput) {
            this.refs.searchInput.addEventListener('input', this.debounce((e) => {
                this.filterAgents(e.target.value);
            }, 300));
        }
        
        // Header search functionality with debouncing (Serena pattern)
        if (this.refs.headerSearchInput) {
            this.refs.headerSearchInput.addEventListener('input', this.debounce((e) => {
                this.filterAgents(e.target.value);
            }, 300));
        }
        
        // Auto-refresh every 30 seconds
        setInterval(() => {
            if (!this.isLoading) {
                this.loadAgents(true); // Silent refresh
            }
        }, 30000);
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
    
    async loadAgents(silent = false, forceReload = false) {
        if (this.isLoading) return;
        
        this.isLoading = true;
        
        if (!silent) {
            this.showLoading();
        }
        
        try {
            const url = forceReload ? '/api/ajenci?force_reload=true' : '/api/ajenci';
            const response = await fetch(url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin'  // Include cookies for session
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            const data = await response.json();
            
            if (data.success) {
                this.agents = data.ajenci || [];
                this.filteredAgents = [...this.agents];
                this.renderAgentsTable();
                this.updateStats();
                
                if (!silent) {
                    console.log(`✅ Loaded ${this.agents.length} agents`);
                }
            } else {
                throw new Error(data.error || 'Failed to load agents');
            }
            
        } catch (error) {
            console.error('❌ Error loading agents:', error);
            this.showError('Błąd ładowania ajentów: ' + error.message);
            this.renderErrorState();
        } finally {
            this.isLoading = false;
            this.hideLoading();
        }
    }
    
    renderAgentsTable() {
        if (!this.refs.agentsTableBody) return;
        
        if (this.filteredAgents.length === 0) {
            this.refs.agentsTableBody.innerHTML = `
                <tr>
                    <td colspan="7" class="text-center py-4 text-muted">
                        <i class="fas fa-users fa-2x mb-3"></i>
                        <div>Brak ajentów do wyświetlenia</div>
                        <small>Dodaj pierwszego ajenta lub sprawdź filtry</small>
                    </td>
                </tr>
            `;
            return;
        }
        
        // Sort by lastName first, then firstName (dla polskiego alfabetu)
        const sortedAgents = [...this.filteredAgents].sort((a, b) => {
            const lastNameA = (a.lastName || '').toLowerCase();
            const lastNameB = (b.lastName || '').toLowerCase();
            
            if (lastNameA < lastNameB) return -1;
            if (lastNameA > lastNameB) return 1;
            
            // If lastName is the same, sort by firstName
            const firstNameA = (a.firstName || '').toLowerCase();
            const firstNameB = (b.firstName || '').toLowerCase();
            
            return firstNameA.localeCompare(firstNameB);
        });
        
        const rows = sortedAgents.map(agent => {
            const totalRooms = this.calculateTotalRooms(agent);
            const companiesCount = agent.businessUnits ? agent.businessUnits.length : 0;
            const locationsCount = agent.lokale ? agent.lokale.length : 0;
            
            return `
                <tr>
                    <td>
                        <strong>${agent.firstName || ''} ${agent.lastName || ''}</strong>
                        <br><small class="text-muted">${agent.email || ''}</small>
                    </td>
                    <td>
                        ${agent.city || 'Nie podano'}
                    </td>
                    <td>
                        ${companiesCount}
                        ${companiesCount > 0 ? '<small class="d-block text-muted mt-1">' + 
                          (agent.businessUnits || []).map(bu => bu.name).join(', ').substring(0, 30) + 
                          (agent.businessUnits.map(bu => bu.name).join(', ').length > 30 ? '...' : '') + '</small>' : ''}
                    </td>
                    <td>
                        ${locationsCount}
                        ${locationsCount > 0 ? '<small class="d-block text-muted mt-1">' + 
                          (agent.lokale || []).join(', ').substring(0, 30) + 
                          ((agent.lokale || []).join(', ').length > 30 ? '...' : '') + '</small>' : ''}
                    </td>
                    <td>
                        <span class="room-count">${totalRooms.toFixed(2)}</span>
                    </td>
                    <td>
                        ${agent.active ? 
                            '<span class="status-active">Aktywny</span>' : 
                            '<span class="status-inactive">Nieaktywny</span>'
                        }
                    </td>
                    <td class="text-center">
                        <div class="d-flex justify-content-center gap-1">
                            <button class="btn-action btn-view" onclick="window.AgentManager.viewAgent(${agent.id})" title="Dashboard">
                                <i class="fas fa-eye"></i>
                            </button>
                            <button class="btn-action btn-edit" onclick="window.AgentManager.editAgent(${agent.id})" title="Edytuj">
                                <i class="fas fa-edit"></i>
                            </button>
                            <button class="btn-action btn-delete" onclick="window.AgentManager.deleteAgent(${agent.id})" title="Usuń">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `;
        });
        
        this.refs.agentsTableBody.innerHTML = rows.join('');
    }
    
    calculateTotalRooms(agent) {
        if (!agent.businessUnits) return 0;
        return agent.businessUnits.reduce((total, bu) => total + (bu.roomCount || 0), 0);
    }
    
    updateStats() {
        const totalAgents = this.agents.length;
        const activeAgents = this.agents.filter(a => a.active).length;
        const totalCompanies = this.agents.reduce((sum, a) => sum + (a.businessUnits ? a.businessUnits.length : 0), 0);
        const totalRooms = this.agents.reduce((sum, a) => sum + this.calculateTotalRooms(a), 0);
        
        // Update compact summary
        const totalAgentsEl = document.getElementById('totalAgentsCount');
        const activeAgentsEl = document.getElementById('activeAgentsCount');
        const totalCompaniesEl = document.getElementById('totalCompaniesCount');
        const totalRoomsEl = document.getElementById('totalRoomsCount');
        
        if (totalAgentsEl) totalAgentsEl.textContent = totalAgents;
        if (activeAgentsEl) activeAgentsEl.textContent = activeAgents;
        if (totalCompaniesEl) totalCompaniesEl.textContent = totalCompanies;
        if (totalRoomsEl) totalRoomsEl.textContent = totalRooms.toFixed(1);
        
        // Also update old stats cards if they exist (fallback)
        const oldTotalAgents = document.getElementById('totalAgents');
        const oldActiveAgents = document.getElementById('activeAgents');
        const oldTotalCompanies = document.getElementById('totalCompanies');
        const oldTotalRooms = document.getElementById('totalRooms');
        
        if (oldTotalAgents) oldTotalAgents.textContent = totalAgents;
        if (oldActiveAgents) oldActiveAgents.textContent = activeAgents;
        if (oldTotalCompanies) oldTotalCompanies.textContent = totalCompanies;
        if (oldTotalRooms) oldTotalRooms.textContent = totalRooms.toFixed(1);
    }
    
    filterAgents(searchTerm) {
        this.currentFilter = searchTerm.toLowerCase().trim();
        
        if (this.currentFilter === '') {
            this.filteredAgents = [...this.agents];
        } else {
            this.filteredAgents = this.agents.filter(agent => {
                const fullName = `${agent.firstName || ''} ${agent.lastName || ''}`.toLowerCase();
                const email = (agent.email || '').toLowerCase();
                const city = (agent.city || '').toLowerCase();
                
                return fullName.includes(this.currentFilter) || 
                       email.includes(this.currentFilter) || 
                       city.includes(this.currentFilter);
            });
        }
        
        this.renderAgentsTable();
        this.updateStats();
    }
    
    clearSearch() {
        if (this.refs.searchInput) {
            this.refs.searchInput.value = '';
        }
        this.filterAgents('');
    }
    
    clearHeaderSearch() {
        if (this.refs.headerSearchInput) {
            this.refs.headerSearchInput.value = '';
        }
        this.filterAgents('');
    }
    
    showAddModal() {
        // Reset form
        document.getElementById('addAgentForm').reset();
        document.getElementById('businessUnitsContainer').innerHTML = '';
        this.businessUnitCounter = 0;
        
        // Add first business unit by default
        this.addBusinessUnit();
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('addAgentModal'));
        modal.show();
    }
    
    addBusinessUnit() {
        const container = document.getElementById('businessUnitsContainer');
        const template = document.getElementById('businessUnitTemplate');
        const clone = template.content.cloneNode(true);
        
        // Set unique IDs if needed
        this.businessUnitCounter++;
        
        container.appendChild(clone);
    }
    
    addBusinessUnitEdit() {
        const container = document.getElementById('editBusinessUnitsContainer');
        const template = document.getElementById('businessUnitTemplate');
        const clone = template.content.cloneNode(true);
        
        this.businessUnitCounter++;
        
        container.appendChild(clone);
    }
    
    removeBusinessUnit(button) {
        const businessUnitRow = button.closest('.business-unit-row');
        businessUnitRow.remove();
    }
    
    async submitAgent() {
        const form = document.getElementById('addAgentForm');
        const formData = new FormData(form);
        
        // Collect business units
        const businessUnits = this.collectBusinessUnits('businessUnitsContainer');
        
        const agentData = {
            firstName: formData.get('firstName'),
            lastName: formData.get('lastName'),
            email: formData.get('email'),
            city: formData.get('city'),
            billingMode: formData.get('billingMode'),
            active: formData.get('active') === 'on',
            businessUnits: businessUnits
        };
        
        // Validation
        if (!agentData.firstName || !agentData.lastName || !agentData.email) {
            this.showError('Proszę wypełnić wszystkie wymagane pola');
            return;
        }
        
        if (businessUnits.length === 0) {
            this.showError('Dodaj co najmniej jedną firmę');
            return;
        }
        
        try {
            this.showLoading();
            
            const response = await fetch('/api/ajenci', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin',
                body: JSON.stringify(agentData)
            });
            
            const result = await response.json();
            
            if (result.success) {
                // v1.46.12: Enhanced success messaging with business unit details
                let successMessage = result.message || 'Ajent został dodany pomyślnie!';
                
                // Add business unit details if available
                if (result.business_units) {
                    const { created_count, failed_count, failed } = result.business_units;
                    
                    if (failed_count > 0) {
                        // Show detailed error information for failed business units
                        let failedDetails = failed.map(f => `• ${f.name} (CSV ID: ${f.csvId}): ${f.error}`).join('\n');
                        successMessage += `\n\n⚠️ Problemy z firmami:\n${failedDetails}`;
                        
                        if (created_count > 0) {
                            successMessage += `\n\n✅ Utworzono ${created_count} firm(y) pomyślnie.`;
                        }
                        
                        // Use warning style for partial success
                        this.showWarning(successMessage);
                    } else {
                        this.showSuccess(successMessage);
                    }
                } else {
                    this.showSuccess(successMessage);
                }
                
                bootstrap.Modal.getInstance(document.getElementById('addAgentModal')).hide();
                this.loadAgents(); // Refresh list
            } else {
                throw new Error(result.error || 'Błąd podczas dodawania ajenta');
            }
            
        } catch (error) {
            console.error('❌ Error submitting agent:', error);
            this.showError('Błąd podczas zapisywania: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    collectBusinessUnits(containerId) {
        const container = document.getElementById(containerId);
        const businessUnitRows = container.querySelectorAll('.business-unit-row');
        
        return Array.from(businessUnitRows).map(row => {
            return {
                name: row.querySelector('.company-name').value.trim(),
                csvId: row.querySelector('.csv-id').value.trim(),
                lokal: row.querySelector('.location').value.trim(),
                roomCount: parseFloat(row.querySelector('.room-count').value) || 0
            };
        }).filter(bu => bu.name && bu.csvId); // Location is optional for business units
    }
    
    viewAgent(agentId) {
        const agent = this.agents.find(a => a.id === agentId);
        if (!agent) {
            this.showError('Nie znaleziono ajenta');
            return;
        }
        
        // Convert agent name to URL format (firstName_lastName)
        const agentName = `${agent.firstName}_${agent.lastName}`;
        const dashboardUrl = `/ajenci/${agentName}`;
        
        // Open dashboard in same tab
        window.location.href = dashboardUrl;
    }

    async editAgent(agentId) {
        const agent = this.agents.find(a => a.id === agentId);
        if (!agent) {
            this.showError('Nie znaleziono ajenta');
            return;
        }
        
        // Populate edit form
        document.getElementById('editAgentId').value = agent.id;
        document.getElementById('editFirstName').value = agent.firstName || '';
        document.getElementById('editLastName').value = agent.lastName || '';
        document.getElementById('editEmail').value = agent.email || '';
        document.getElementById('editCity').value = agent.city || '';
        document.getElementById('editBillingMode').value = agent.billingMode || 'separate';
        document.getElementById('editActive').checked = agent.active !== false;
        
        // Populate business units
        const container = document.getElementById('editBusinessUnitsContainer');
        container.innerHTML = '';
        
        if (agent.businessUnits) {
            agent.businessUnits.forEach(bu => {
                this.addBusinessUnitEdit();
                const lastRow = container.lastElementChild;
                lastRow.querySelector('.company-name').value = bu.name || '';
                lastRow.querySelector('.csv-id').value = bu.csvId || '';
                lastRow.querySelector('.location').value = bu.lokal || '';
                lastRow.querySelector('.room-count').value = bu.roomCount || 0;
            });
        }
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('editAgentModal'));
        modal.show();
    }
    
    async updateAgent() {
        const form = document.getElementById('editAgentForm');
        const formData = new FormData(form);
        
        const businessUnits = this.collectBusinessUnits('editBusinessUnitsContainer');
        
        const agentData = {
            id: parseInt(formData.get('agentId')),
            firstName: formData.get('firstName'),
            lastName: formData.get('lastName'),
            email: formData.get('email'),
            city: formData.get('city'),
            billingMode: formData.get('billingMode'),
            active: formData.get('active') === 'on',
            businessUnits: businessUnits
        };
        
        try {
            this.showLoading();
            
            const response = await fetch(`/api/ajenci/${agentData.id}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin',
                body: JSON.stringify(agentData)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess('Ajent został zaktualizowany!');
                bootstrap.Modal.getInstance(document.getElementById('editAgentModal')).hide();
                this.loadAgents();
            } else {
                throw new Error(result.error || 'Błąd podczas aktualizacji');
            }
            
        } catch (error) {
            console.error('❌ Error updating agent:', error);
            this.showError('Błąd aktualizacji: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    async deleteAgent(agentId) {
        const agent = this.agents.find(a => a.id === agentId);
        if (!agent) {
            console.log(`🔍 Agent ${agentId} not found in current list - might be already deleted`);
            this.loadAgents(false, true); // Force refresh
            return;
        }
        
        if (!confirm(`Czy na pewno chcesz usunąć ajenta ${agent.firstName} ${agent.lastName}?`)) {
            return;
        }
        
        try {
            this.showLoading();
            
            const response = await fetch(`/api/ajenci/${agentId}`, {
                method: 'DELETE',
                credentials: 'same-origin'
            });
            
            // Handle 404 as success (agent already deleted)
            if (response.status === 404) {
                this.showSuccess('Ajent został już usunięty');
                this.loadAgents(false, true); // Force reload after deletion
                return;
            }
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess('Ajent został usunięty');
                this.loadAgents(false, true); // Force reload after deletion
            } else {
                throw new Error(result.error || 'Błąd podczas usuwania');
            }
            
        } catch (error) {
            console.error('❌ Error deleting agent:', error);
            this.showError('Błąd usuwania: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    
    refreshList() {
        this.loadAgents(false, true); // Force reload when explicitly refreshing
    }
    
    // Utility methods
    showLoading() {
        if (this.refs.loadingIndicator) {
            this.refs.loadingIndicator.classList.remove('d-none');
        }
    }
    
    hideLoading() {
        if (this.refs.loadingIndicator) {
            this.refs.loadingIndicator.classList.add('d-none');
        }
    }
    
    showSuccess(message) {
        document.getElementById('successMessage').textContent = message;
        const toast = new bootstrap.Toast(document.getElementById('successToast'));
        toast.show();
    }
    
    showError(message) {
        document.getElementById('errorMessage').textContent = message;
        const toast = new bootstrap.Toast(document.getElementById('errorToast'));
        toast.show();
    }
    
    // v1.46.12: Add warning notification for partial success scenarios
    showWarning(message) {
        // Use error toast with warning styling for detailed CSV ID conflict messages
        document.getElementById('errorMessage').textContent = message;
        const toast = new bootstrap.Toast(document.getElementById('errorToast'));
        toast.show();
    }
    
    renderErrorState() {
        if (this.refs.agentsTableBody) {
            this.refs.agentsTableBody.innerHTML = `
                <tr>
                    <td colspan="7" class="text-center py-4 text-danger">
                        <i class="fas fa-exclamation-triangle fa-2x mb-3"></i>
                        <div>Błąd ładowania ajentów</div>
                        <button class="btn btn-outline-primary btn-sm mt-2" onclick="AgentManager.loadAgents()">
                            <i class="fas fa-refresh"></i> Spróbuj ponownie
                        </button>
                    </td>
                </tr>
            `;
        }
    }
}

// Create instance when DOM is ready
let AgentManagerInstance = null;

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Initializing AgentManager...');
    AgentManagerInstance = new AgentManager();
    window.AgentManager = AgentManagerInstance;
    console.log('✅ AgentManager ready');
});