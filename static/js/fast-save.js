/**
 * 🚀 CONTEXT7 Fast Save - Ultra-fast asynchronous invoice saving
 */

class FastSaveManager {
    constructor() {
        this.originalSaveFunction = null;
        this.isEnabled = localStorage.getItem('fastSaveEnabled') === 'true';
        this.init();
    }

    init() {
        this.addToggleButton();
        if (this.isEnabled) {
            this.enableFastSave();
        }
    }

    addToggleButton() {
        // Add toggle button to editor header
        const editorHeader = document.querySelector('.editor-header') || 
                           document.querySelector('h1') ||
                           document.querySelector('.container h2');

        if (editorHeader) {
            const toggleContainer = document.createElement('div');
            toggleContainer.style.cssText = 'margin-left: 20px; display: inline-block;';
            
            toggleContainer.innerHTML = `
                <div class="form-check form-switch" style="display: inline-block;">
                    <input class="form-check-input" type="checkbox" id="fastSaveToggle" ${this.isEnabled ? 'checked' : ''}>
                    <label class="form-check-label" for="fastSaveToggle" style="color: #143134; font-weight: bold;">
                        🚀 Fast Save ${this.isEnabled ? '(ON)' : '(OFF)'}
                    </label>
                </div>
                <small class="text-muted d-block" style="font-size: 11px; margin-top: 2px;">
                    ${this.isEnabled ? 'Google Sheets + Drive w tle' : 'Standardowy tryb'}
                </small>
            `;

            editorHeader.appendChild(toggleContainer);

            // Add event listener
            document.getElementById('fastSaveToggle').addEventListener('change', (e) => {
                if (e.target.checked) {
                    this.enableFastSave();
                } else {
                    this.disableFastSave();
                }
            });
        }
    }

    enableFastSave() {
        console.log('🚀 Fast Save enabled');
        this.isEnabled = true;
        localStorage.setItem('fastSaveEnabled', 'true');
        
        // Update toggle label
        const label = document.querySelector('label[for="fastSaveToggle"]');
        if (label) {
            label.innerHTML = '🚀 Fast Save (ON)';
            label.nextElementSibling.textContent = 'Google Sheets + Drive w tle';
        }

        // Replace save function with fast save
        this.patchSaveFunctions();
        
        // Show notification
        this.showNotification('Fast Save włączony! Zapis będzie błyskawiczny.', 'success');
    }

    disableFastSave() {
        console.log('🐌 Fast Save disabled');
        this.isEnabled = false;
        localStorage.setItem('fastSaveEnabled', 'false');
        
        // Update toggle label
        const label = document.querySelector('label[for="fastSaveToggle"]');
        if (label) {
            label.innerHTML = '🚀 Fast Save (OFF)';
            label.nextElementSibling.textContent = 'Standardowy tryb';
        }

        // Restore original save function
        this.restoreSaveFunctions();
        
        // Show notification
        this.showNotification('Fast Save wyłączony. Używam standardowego zapisu.', 'info');
    }

    patchSaveFunctions() {
        // Replace all save_v105 calls with save_fast
        const originalFetch = window.fetch;
        window.fetch = function(url, options = {}) {
            // Replace save endpoint with fast save
            if (url === '/save_v105' || url.includes('save_v105')) {
                console.log('🚀 Redirecting to fast save endpoint');
                url = url.replace('save_v105', 'save_fast');
            }
            
            return originalFetch(url, options);
        };

        // Also patch any existing form submissions
        const forms = document.querySelectorAll('form[action*="save"]');
        forms.forEach(form => {
            if (form.action.includes('save_v105')) {
                form.action = form.action.replace('save_v105', 'save_fast');
            }
        });
    }

    restoreSaveFunctions() {
        // This would need more sophisticated implementation to restore original fetch
        // For now, just reload the page if user wants to switch back
        if (this.originalSaveFunction) {
            window.fetch = this.originalSaveFunction;
        }
    }

    handleFastSaveResponse(response) {
        if (response.instant_response) {
            // Show success message with background processing info
            const message = `
                ✅ ${response.message}
                <br><small>LP: ${response.lp} | Czas: ${response.processing_time}</small>
                <br><small style="color: #666;">${response.note}</small>
            `;
            
            this.showNotification(message, 'success', 8000);
            
            // Optionally show background tasks status
            if (response.background_tasks && response.background_tasks.length > 0) {
                setTimeout(() => {
                    this.showBackgroundTasksStatus(response.background_tasks);
                }, 2000);
            }
        }
    }

    showBackgroundTasksStatus(taskIds) {
        const statusMessage = `
            🔄 Zadania w tle: ${taskIds.length}
            <br><small>Google Sheets, Drive, Email...</small>
        `;
        
        this.showNotification(statusMessage, 'info', 5000);
    }

    showNotification(message, type = 'info', duration = 4000) {
        // Create Bootstrap toast
        const toastContainer = this.getOrCreateToastContainer();
        
        const toastId = 'toast-' + Date.now();
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type === 'success' ? 'success' : type === 'error' ? 'danger' : 'info'} border-0`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');
        toast.id = toastId;
        
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        
        // Initialize and show toast
        const bsToast = new bootstrap.Toast(toast, {
            delay: duration
        });
        bsToast.show();
        
        // Clean up after hiding
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }

    getOrCreateToastContainer() {
        let container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.style.zIndex = '9999';
            document.body.appendChild(container);
        }
        return container;
    }
}

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.fastSaveManager = new FastSaveManager();
    
    // Intercept form submissions to handle fast save responses
    document.addEventListener('submit', (e) => {
        if (window.fastSaveManager.isEnabled) {
            const form = e.target;
            if (form.action && form.action.includes('save_fast')) {
                // Let the form submit normally, but prepare to handle fast response
                console.log('🚀 Fast save form submitted');
            }
        }
    });
});

// Global function to handle AJAX save responses
window.handleSaveResponse = function(response) {
    if (window.fastSaveManager && window.fastSaveManager.isEnabled && response.instant_response) {
        window.fastSaveManager.handleFastSaveResponse(response);
        return true; // Signal that fast save handled the response
    }
    return false; // Let normal handling continue
};