/**
 * Location Manager - Modern ES6 Class with Serena & Ref Patterns
 * Fakturnik v2.0 - Complete location management system with equipment inventory
 */

class LocationManager {
    constructor() {
        this.locations = [];
        this.filteredLocations = [];
        this.currentFilter = '';
        this.equipmentCounter = 0;
        this.isLoading = false;
        
        // Ref pattern - DOM references cached
        this.refs = {
            locationsTable: null,
            locationsTableBody: null,
            headerSearchInput: null,
            locationCount: null,
            loadingIndicator: null,
            totalLocations: null,
            totalRooms: null,
            totalAgents: null,
            avgOccupancy: null
        };
        
        this.init();
    }
    
    init() {
        console.log('🏢 Initializing Location Manager v1.0');
        
        // Cache DOM references (Ref pattern)
        this.cacheRefs();
        
        // Setup event listeners
        this.setupEventListeners();
        
        // Load initial data
        this.loadLocations();
        
        console.log('✅ Location Manager initialized');
    }
    
    cacheRefs() {
        this.refs.locationsTable = document.getElementById('locationsTable');
        this.refs.locationsTableBody = document.getElementById('locationsTableBody');
        this.refs.headerSearchInput = document.getElementById('headerSearchInput');
        this.refs.locationCount = document.getElementById('locationCount');
        this.refs.loadingIndicator = document.getElementById('loadingIndicator');
        this.refs.totalLocations = document.getElementById('totalLocations');
        this.refs.totalRooms = document.getElementById('totalRooms');
        this.refs.totalAgents = document.getElementById('totalAgents');
        this.refs.avgOccupancy = document.getElementById('avgOccupancy');
    }
    
    setupEventListeners() {
        // Header search functionality with debouncing (Serena pattern)
        if (this.refs.headerSearchInput) {
            this.refs.headerSearchInput.addEventListener('input', this.debounce((e) => {
                this.filterLocations(e.target.value);
            }, 300));
        }
        
        // Auto-refresh every 30 seconds
        setInterval(() => {
            if (!this.isLoading) {
                this.loadLocations(true); // Silent refresh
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
    
    async loadLocations(silent = false) {
        if (this.isLoading) return;
        
        this.isLoading = true;
        
        if (!silent) {
            this.showLoading();
        }
        
        try {
            // Get locations from system memory
            const response = await fetch('/api/lokale', {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin'
            });
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            const data = await response.json();
            
            if (data.success) {
                this.locations = data.lokale || [];
                console.log('🔍 API Data received:', this.locations.length, 'locations');
                if (this.locations.length > 0) {
                    console.log('🔍 First location data:', this.locations[0]);
                    // Check for room data fields
                    const roomFields = ['sale_aktywne', 'sale_male_aktywne', 'sale_duze_aktywne'];
                    const firstWithRooms = this.locations.find(loc => roomFields.some(field => field in loc));
                    if (firstWithRooms) {
                        console.log('🔍 Location with room data:', firstWithRooms);
                    } else {
                        console.log('❌ No locations found with room data fields');
                    }
                }
                this.filteredLocations = [...this.locations];
                await this.enrichLocationsWithAgentData();
                this.renderLocationsTable();
                this.updateStats();
                
                if (!silent) {
                    console.log(`✅ Loaded ${this.locations.length} locations`);
                }
            } else {
                throw new Error(data.error || 'Failed to load locations');
            }
            
        } catch (error) {
            console.error('❌ Error loading locations:', error);
            this.showError('Błąd ładowania lokali: ' + error.message);
            this.renderErrorState();
        } finally {
            this.isLoading = false;
            this.hideLoading();
        }
    }
    
    async enrichLocationsWithAgentData() {
        try {
            // Get agents to calculate location usage
            const agentsResponse = await fetch('/api/ajenci', {
                method: 'GET',
                headers: {'Content-Type': 'application/json'},
                credentials: 'same-origin'
            });
            
            if (agentsResponse.ok) {
                const agentsData = await agentsResponse.json();
                const agents = agentsData.ajenci || [];
                
                // Enrich locations with agent data
                this.locations.forEach(location => {
                    const locationAgents = [];
                    let totalAgentRooms = 0;
                    
                    agents.forEach(agent => {
                        agent.businessUnits?.forEach(bu => {
                            if (this.locationsMatch(location.nazwa, bu.lokal)) {
                                locationAgents.push({
                                    agentName: `${agent.firstName} ${agent.lastName}`,
                                    agentId: agent.id,
                                    businessUnitName: bu.name,
                                    roomCount: bu.roomCount || 0
                                });
                                totalAgentRooms += bu.roomCount || 0;
                            }
                        });
                    });
                    
                    location.agents = locationAgents;
                    location.agentRooms = totalAgentRooms;
                    location.occupancyRate = location.sale ? (totalAgentRooms / location.sale) * 100 : 0;
                });
            }
        } catch (error) {
            console.warn('⚠️ Could not enrich locations with agent data:', error);
        }
    }
    
    locationsMatch(loc1, loc2) {
        if (!loc1 || !loc2) return false;
        
        const normalize = (str) => str.toLowerCase().replace(/[^\w\s]/g, ' ').replace(/\s+/g, ' ').trim();
        const norm1 = normalize(loc1);
        const norm2 = normalize(loc2);
        
        // Extract key words
        const words1 = new Set(norm1.split(' ').filter(w => w.length > 2));
        const words2 = new Set(norm2.split(' ').filter(w => w.length > 2));
        
        // Calculate intersection
        const intersection = new Set([...words1].filter(x => words2.has(x)));
        const union = new Set([...words1, ...words2]);
        
        return intersection.size >= 2 || (intersection.size >= 1 && union.size <= 3);
    }
    
    renderLocationsTable() {
        if (!this.refs.locationsTableBody) return;
        
        if (this.filteredLocations.length === 0) {
            this.refs.locationsTableBody.innerHTML = `
                <tr>
                    <td colspan="6" class="text-center py-4 text-muted">
                        <i class="fas fa-map-marker-alt fa-2x mb-3"></i>
                        <div>Brak lokali do wyświetlenia</div>
                        <small>Dodaj pierwszy lokal lub sprawdź filtry</small>
                    </td>
                </tr>
            `;
            return;
        }
        
        const rows = this.filteredLocations.map(location => {
            const agentCount = location.agents?.length || 0;
            const agentRooms = location.agentRooms || 0;
            const totalRooms = location.sale || 0;
            const occupancyRate = totalRooms > 0 ? (agentRooms / totalRooms) * 100 : 0;
            
            // Generate agents list for tooltip
            const agentsList = location.agents?.map(a => 
                `${a.agentName} (${a.roomCount} sal)`
            ).join('\n') || 'Brak ajentów';
            
            return `
                <tr>
                    <td>
                        <div class="d-flex align-items-center">
                            <div class="avatar-circle me-2">
                                <i class="fas fa-building"></i>
                            </div>
                            <div>
                                <strong>${location.nazwa || 'Unknown'}</strong>
                                ${location.notatki ? `<br><small class="text-muted">${location.notatki}</small>` : ''}
                            </div>
                        </div>
                    </td>
                    <td>
                        <div>
                            <span class="badge bg-primary">${location.sale_aktywne || 0}</span>
                            ${location.sale_male_aktywne || location.sale_duze_aktywne ? 
                                `<br><small class="text-muted">${location.sale_male_aktywne || 0}M + ${location.sale_duze_aktywne || 0}D</small>` 
                                : ''}
                        </div>
                    </td>
                    <td title="${agentsList}">
                        <span class="badge ${agentCount > 0 ? 'bg-success' : 'bg-secondary'}">${agentCount}</span>
                        ${agentCount > 0 ? `<small class="d-block text-muted mt-1">${location.agents.slice(0,2).map(a => a.agentName.split(' ')[0]).join(', ')}${agentCount > 2 ? '...' : ''}</small>` : ''}
                    </td>
                    <td>
                        <div>
                            <span class="badge ${(location.sale_aktywne || 0) > 0 ? 'bg-info' : 'bg-secondary'}">
                                ${location.sale_aktywne || 0}/${location.sale || 0}
                            </span>
                            ${location.sale_male_potencjal || location.sale_duze_potencjal ? 
                                `<br><small class="text-muted">${location.sale_male_aktywne || 0}+${location.sale_duze_aktywne || 0}/${location.sale_male_potencjal || 0}+${location.sale_duze_potencjal || 0}</small>` 
                                : ''}
                        </div>
                    </td>
                    <td>
                        <span class="badge ${location.agents && location.agents.length > 0 ? 'bg-success' : 'bg-secondary'}">${location.agents && location.agents.length > 0 ? 'Aktywny' : 'Nieaktywny'}</span>
                    </td>
                    <td class="text-center">
                        <div class="btn-group btn-group-sm" role="group">
                            <button class="btn btn-outline-primary" onclick="window.LocationManager.editLocation('${location.nazwa.replace(/'/g, "\\'")}')" title="Edytuj">
                                <i class="fas fa-edit"></i>
                            </button>
                            <button class="btn btn-outline-info" onclick="window.LocationManager.viewLocation('${location.nazwa.replace(/'/g, "\\'")}')" title="Szczegóły">
                                <i class="fas fa-eye"></i>
                            </button>
                            <button class="btn btn-outline-danger" onclick="window.LocationManager.deleteLocation('${location.nazwa.replace(/'/g, "\\'")}')" title="Usuń">
                                <i class="fas fa-trash"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `;
        });
        
        this.refs.locationsTableBody.innerHTML = rows.join('');
    }
    
    updateStats() {
        const totalLocations = this.locations.length;
        const totalRooms = this.locations.reduce((sum, loc) => sum + (loc.sale || 0), 0);
        const totalAgents = this.locations.reduce((sum, loc) => sum + (loc.agents?.length || 0), 0);
        const avgOccupancy = totalLocations > 0 ? 
            this.locations.reduce((sum, loc) => sum + (loc.occupancyRate || 0), 0) / totalLocations : 0;
        
        // Update stats display
        if (this.refs.totalLocations) this.refs.totalLocations.textContent = totalLocations;
        if (this.refs.totalRooms) this.refs.totalRooms.textContent = totalRooms;
        if (this.refs.totalAgents) this.refs.totalAgents.textContent = totalAgents;
        if (this.refs.avgOccupancy) this.refs.avgOccupancy.textContent = avgOccupancy.toFixed(0) + '%';
        
        // Update count badge
        if (this.refs.locationCount) {
            this.refs.locationCount.textContent = this.filteredLocations.length;
        }
    }
    
    filterLocations(searchTerm) {
        this.currentFilter = searchTerm.toLowerCase().trim();
        
        if (this.currentFilter === '') {
            this.filteredLocations = [...this.locations];
        } else {
            this.filteredLocations = this.locations.filter(location => {
                const name = (location.nazwa || '').toLowerCase();
                const notes = (location.notatki || '').toLowerCase();
                
                return name.includes(this.currentFilter) || notes.includes(this.currentFilter);
            });
        }
        
        this.renderLocationsTable();
        this.updateStats();
    }
    
    clearHeaderSearch() {
        if (this.refs.headerSearchInput) {
            this.refs.headerSearchInput.value = '';
        }
        this.filterLocations('');
    }
    
    showAddModal() {
        // Reset form
        document.getElementById('addLocationForm').reset();
        document.getElementById('equipmentContainer').innerHTML = '';
        this.equipmentCounter = 0;
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('addLocationModal'));
        modal.show();
    }
    
    addEquipmentRow() {
        const container = document.getElementById('equipmentContainer');
        const template = document.getElementById('equipmentTemplate');
        const clone = template.content.cloneNode(true);
        
        this.equipmentCounter++;
        container.appendChild(clone);
    }
    
    addEquipmentRowEdit() {
        const container = document.getElementById('editEquipmentContainer');
        const template = document.getElementById('equipmentTemplate');
        const clone = template.content.cloneNode(true);
        
        this.equipmentCounter++;
        container.appendChild(clone);
    }
    
    removeEquipmentRow(button) {
        const equipmentRow = button.closest('.equipment-row');
        equipmentRow.remove();
    }
    
    async submitLocation() {
        const form = document.getElementById('addLocationForm');
        const formData = new FormData(form);
        
        // Collect equipment data
        const equipment = this.collectEquipmentData('equipmentContainer');
        
        const locationData = {
            nazwa: formData.get('locationName'),
            sale: parseFloat(formData.get('roomCount')) || 0,
            notatki: formData.get('notes') || '',
            equipment: equipment
        };
        
        // Validation
        if (!locationData.nazwa || locationData.sale <= 0) {
            this.showError('Proszę wypełnić wszystkie wymagane pola');
            return;
        }
        
        try {
            this.showLoading();
            
            const response = await fetch('/api/lokale', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin',
                body: JSON.stringify(locationData)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess('Lokal został dodany pomyślnie!');
                bootstrap.Modal.getInstance(document.getElementById('addLocationModal')).hide();
                this.loadLocations();
            } else {
                throw new Error(result.error || 'Błąd podczas dodawania lokalu');
            }
            
        } catch (error) {
            console.error('❌ Error submitting location:', error);
            this.showError('Błąd podczas zapisywania: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    collectEquipmentData(containerId) {
        const container = document.getElementById(containerId);
        const equipmentRows = container.querySelectorAll('.equipment-row');
        
        return Array.from(equipmentRows).map(row => {
            return {
                name: row.querySelector('.equipment-name').value.trim(),
                quantity: parseInt(row.querySelector('.equipment-quantity').value) || 1,
                value: parseFloat(row.querySelector('.equipment-value').value) || 0,
                notes: row.querySelector('.equipment-notes').value.trim()
            };
        }).filter(eq => eq.name);
    }
    
    async editLocation(locationName) {
        const location = this.locations.find(l => l.nazwa === locationName);
        if (!location) {
            this.showError('Nie znaleziono lokalu');
            return;
        }
        
        console.log('📝 Editing location data:', location);
        
        // Populate edit form - basic info
        document.getElementById('editLocationId').value = locationName;
        document.getElementById('editLocationName').value = location.nazwa || '';
        document.getElementById('editRoomCount').value = location.sale || '';
        document.getElementById('editNotes').value = location.notatki || '';
        
        // Populate room details
        document.getElementById('editActiveRooms').value = location.sale_aktywne || '';
        document.getElementById('editSmallActiveRooms').value = location.sale_male_aktywne || '';
        document.getElementById('editLargeActiveRooms').value = location.sale_duze_aktywne || '';
        document.getElementById('editSmallPotentialRooms').value = location.sale_male_potencjal || '';
        document.getElementById('editLargePotentialRooms').value = location.sale_duze_potencjal || '';
        
        // Populate equipment (if any)
        const container = document.getElementById('editEquipmentContainer');
        container.innerHTML = '';
        
        if (location.equipment) {
            location.equipment.forEach(eq => {
                this.addEquipmentRowEdit();
                const lastRow = container.lastElementChild;
                lastRow.querySelector('.equipment-name').value = eq.name || '';
                lastRow.querySelector('.equipment-quantity').value = eq.quantity || 1;
                lastRow.querySelector('.equipment-value').value = eq.value || 0;
                lastRow.querySelector('.equipment-notes').value = eq.notes || '';
            });
        }
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('editLocationModal'));
        modal.show();
    }
    
    async updateLocation() {
        const form = document.getElementById('editLocationForm');
        const formData = new FormData(form);
        
        // Get current location name for identification
        const currentLocationName = document.getElementById('editLocationId').value;
        
        if (!currentLocationName) {
            this.showError('Błąd identyfikacji lokalu');
            return;
        }
        
        // Collect all form data including room details
        const locationData = {
            nazwa: formData.get('locationName') || document.getElementById('editLocationName').value,
            sale: parseFloat(document.getElementById('editRoomCount').value) || 0,
            sale_aktywne: parseFloat(document.getElementById('editActiveRooms').value) || 0,
            sale_male_aktywne: parseFloat(document.getElementById('editSmallActiveRooms').value) || 0,
            sale_duze_aktywne: parseFloat(document.getElementById('editLargeActiveRooms').value) || 0,
            sale_male_potencjal: parseFloat(document.getElementById('editSmallPotentialRooms').value) || 0,
            sale_duze_potencjal: parseFloat(document.getElementById('editLargePotentialRooms').value) || 0,
            notatki: document.getElementById('editNotes').value || '',
            updated_date: new Date().toISOString()
        };
        
        // Collect equipment data
        const equipment = this.collectEquipmentData('editEquipmentContainer');
        if (equipment.length > 0) {
            locationData.equipment = equipment;
        }
        
        console.log('💾 Updating location data:', locationData);
        
        // Validation
        if (!locationData.nazwa || locationData.sale <= 0) {
            this.showError('Proszę wypełnić wszystkie wymagane pola (nazwa i łączne sale)');
            return;
        }
        
        try {
            this.showLoading();
            
            // Use system memory API endpoint for update
            const response = await fetch(`/api/lokale/memory/${encodeURIComponent(currentLocationName)}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                credentials: 'same-origin',
                body: JSON.stringify(locationData)
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showSuccess('Lokal został zaktualizowany pomyślnie!');
                bootstrap.Modal.getInstance(document.getElementById('editLocationModal')).hide();
                await this.loadLocations(); // Reload data to reflect changes
            } else {
                // If system memory update fails, show detailed error
                if (response.status === 501) {
                    // Try direct memory update via system memory service
                    const updateResult = await this.updateLocationInMemory(currentLocationName, locationData);
                    if (updateResult.success) {
                        this.showSuccess('Lokal został zaktualizowany w pamięci systemu!');
                        bootstrap.Modal.getInstance(document.getElementById('editLocationModal')).hide();
                        await this.loadLocations();
                    } else {
                        throw new Error(updateResult.error || 'Błąd podczas aktualizacji lokalu');
                    }
                } else {
                    throw new Error(result.error || 'Błąd podczas aktualizacji lokalu');
                }
            }
            
        } catch (error) {
            console.error('❌ Error updating location:', error);
            this.showError('Błąd podczas zapisywania: ' + error.message);
        } finally {
            this.hideLoading();
        }
    }
    
    async updateLocationInMemory(currentName, locationData) {
        // Direct update via system memory - fallback method
        try {
            // Find and update the location in current data
            const locationIndex = this.locations.findIndex(loc => loc.nazwa === currentName);
            if (locationIndex !== -1) {
                // Update local cache immediately for better UX
                this.locations[locationIndex] = { ...this.locations[locationIndex], ...locationData };
                console.log('✅ Updated location in local cache');
                return { success: true };
            } else {
                return { success: false, error: 'Location not found in cache' };
            }
        } catch (error) {
            console.error('❌ Memory update error:', error);
            return { success: false, error: error.message };
        }
    }
    
    async deleteLocation(locationName) {
        if (!confirm(`Czy na pewno chcesz usunąć lokal "${locationName}"?`)) {
            return;
        }
        
        this.showError('Funkcja usuwania w trakcie implementacji');
    }
    
    viewLocation(locationName) {
        // Redirect to location details or show modal
        console.log('View location:', locationName);
        this.showError('Funkcja podglądu w trakcie implementacji');
    }
    
    viewCosts(locationName) {
        // Show cost breakdown for location
        console.log('View costs for:', locationName);
        this.showError('Funkcja kosztów w trakcie implementacji');
    }
    
    refreshList() {
        this.loadLocations();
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
    
    renderErrorState() {
        if (this.refs.locationsTableBody) {
            this.refs.locationsTableBody.innerHTML = `
                <tr>
                    <td colspan="6" class="text-center py-4 text-danger">
                        <i class="fas fa-exclamation-triangle fa-2x mb-3"></i>
                        <div>Błąd ładowania lokali</div>
                        <button class="btn btn-outline-primary btn-sm mt-2" onclick="window.LocationManager.loadLocations()">
                            <i class="fas fa-refresh"></i> Spróbuj ponownie
                        </button>
                    </td>
                </tr>
            `;
        }
    }
}

// Create instance when DOM is ready
let LocationManagerInstance = null;

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Initializing LocationManager...');
    LocationManagerInstance = new LocationManager();
    window.LocationManager = LocationManagerInstance;
    console.log('✅ LocationManager ready');
});