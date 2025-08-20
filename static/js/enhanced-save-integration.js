/**
 * 🚀 ENHANCED SAVE INTEGRATION - Replaces standard save with elegant modal
 * Integrates with existing save_v105 endpoint while showing progress
 */

class EnhancedSaveIntegration {
    constructor() {
        this.originalFetch = window.fetch;
        this.isEnabled = true;
        this.init();
    }

    init() {
        this.patchFetch();
        this.replaceSaveFunctions();
    }

    patchFetch() {
        const self = this;
        
        window.fetch = async function(url, options = {}) {
            // Intercept save_v105 calls
            if (url === '/save_v105' || url.includes('save_v105')) {
                return self.handleSaveRequest(url, options);
            }
            
            // Pass through other requests with proper context binding
            return self.originalFetch.call(window, url, options);
        };
    }

    async handleSaveRequest(url, options) {
        console.log('🚀 Enhanced save intercepted:', url);
        
        // Show the elegant modal
        if (window.elegantSaveModal) {
            window.elegantSaveModal.show();
            
            try {
                // Start progress simulation
                this.simulateProgress();
                
                // Make the actual request with proper context binding
                const response = await this.originalFetch.call(window, url, options);
                const result = await response.json();
                
                // Wait for progress to complete
                await this.delay(1000);
                
                if (result.success) {
                    // Show success in modal
                    window.elegantSaveModal.showSuccess({
                        message: result.message || 'Faktura zapisana pomyślnie!',
                        lp: result.lp || result.lp_number || 'N/A',
                        invoice_number: result.invoice_number || result.numer_faktury || 'N/A',
                        processing_time: result.processing_time || 'N/A'
                    });
                } else {
                    // Show error in modal
                    window.elegantSaveModal.showError({
                        message: result.error || 'Wystąpił błąd podczas zapisywania',
                        details: result.details || ''
                    });
                }
                
                // Return the original response for compatibility
                return new Response(JSON.stringify(result), {
                    status: response.status,
                    statusText: response.statusText,
                    headers: response.headers
                });
                
            } catch (error) {
                console.error('Enhanced save error:', error);
                
                // Show error in modal
                window.elegantSaveModal.showError({
                    message: 'Błąd połączenia z serwerem',
                    details: error.message
                });
                
                // Re-throw error for compatibility
                throw error;
            }
        } else {
            // Fallback to original request if modal not available
            return this.originalFetch.call(window, url, options);
        }
    }

    async simulateProgress() {
        if (!window.elegantSaveModal) return;
        
        // Step 1: Local DB (fast)
        window.elegantSaveModal.updateProgress('local_db', 'active', 'Zapisywanie do bazy lokalnej...');
        await this.delay(300);
        window.elegantSaveModal.updateProgress('local_db', 'completed');
        
        // Step 2: Google Sheets (medium)
        window.elegantSaveModal.updateProgress('google_sheets', 'active', 'Zapisywanie do Google Sheets...');
        await this.delay(800);
        window.elegantSaveModal.updateProgress('google_sheets', 'completed');
        
        // Step 3: Google Drive (slower)
        window.elegantSaveModal.updateProgress('google_drive', 'active', 'Przesyłanie do Google Drive...');
        await this.delay(1200);
        window.elegantSaveModal.updateProgress('google_drive', 'completed');
        
        // Step 4: Saldeo (conditional, fast)
        window.elegantSaveModal.updateProgress('saldeo', 'active', 'Sprawdzanie Saldeo...');
        await this.delay(400);
        window.elegantSaveModal.updateProgress('saldeo', 'completed');
    }

    replaceSaveFunctions() {
        // Replace form submission handlers
        document.addEventListener('submit', (e) => {
            const form = e.target;
            if (form.action && form.action.includes('save_v105')) {
                console.log('🚀 Enhanced save form submission intercepted');
                
                // Prevent default form submission
                e.preventDefault();
                
                // Show modal and handle submission manually
                if (window.elegantSaveModal) {
                    this.handleFormSubmission(form);
                } else {
                    // Fallback to normal submission
                    form.submit();
                }
            }
        });
        
        // Replace direct save function calls
        if (window.saveInvoice) {
            const originalSaveInvoice = window.saveInvoice;
            window.saveInvoice = async function(...args) {
                console.log('🚀 Enhanced save function intercepted');
                
                if (window.elegantSaveModal) {
                    // Show modal and let the fetch patch handle the rest
                    return originalSaveInvoice.apply(this, args);
                } else {
                    return originalSaveInvoice.apply(this, args);
                }
            };
        }
    }

    async handleFormSubmission(form) {
        if (!window.elegantSaveModal) return;
        
        console.log('🚀 Handling form submission with elegant modal');
        
        // Show modal
        window.elegantSaveModal.show();
        
        try {
            // Start progress
            this.simulateProgress();
            
            // Prepare form data
            const formData = new FormData(form);
            
            // Make the request
            const response = await fetch(form.action, {
                method: form.method || 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            // Wait for progress to complete
            await this.delay(1500);
            
            if (result.success) {
                // Show success
                window.elegantSaveModal.showSuccess({
                    message: result.message || 'Faktura zapisana pomyślnie!',
                    lp: result.lp || 'N/A',
                    invoice_number: result.invoice_number || 'N/A',
                    processing_time: result.processing_time || 'N/A'
                });
            } else {
                // Show error
                window.elegantSaveModal.showError({
                    message: result.error || 'Wystąpił błąd podczas zapisywania',
                    details: result.details || ''
                });
            }
            
        } catch (error) {
            console.error('Form submission error:', error);
            
            // Show error
            window.elegantSaveModal.showError({
                message: 'Błąd połączenia z serwerem',
                details: error.message
            });
        }
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    disable() {
        this.isEnabled = false;
        window.fetch = this.originalFetch;
        console.log('🔄 Enhanced save integration disabled');
    }

    enable() {
        this.isEnabled = true;
        this.patchFetch();
        console.log('🚀 Enhanced save integration enabled');
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    // Wait for elegant modal to be ready
    setTimeout(() => {
        if (window.elegantSaveModal) {
            window.enhancedSaveIntegration = new EnhancedSaveIntegration();
            console.log('🚀 Enhanced Save Integration initialized');
        } else {
            console.warn('⚠️ Elegant Save Modal not found, falling back to standard save');
        }
    }, 100);
});

// Global function to trigger save with modal
window.saveWithElegantModal = async function(formData) {
    if (window.elegantSaveModal) {
        window.elegantSaveModal.show();
        
        try {
            // Simulate progress
            if (window.enhancedSaveIntegration) {
                window.enhancedSaveIntegration.simulateProgress();
            }
            
            // Make save request
            const response = await fetch('/save_v105', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (result.success) {
                setTimeout(() => {
                    window.elegantSaveModal.showSuccess({
                        message: result.message || 'Faktura zapisana pomyślnie!',
                        lp: result.lp || 'N/A',
                        invoice_number: result.invoice_number || 'N/A',
                        processing_time: result.processing_time || 'N/A'
                    });
                }, 2000);
            } else {
                setTimeout(() => {
                    window.elegantSaveModal.showError({
                        message: result.error || 'Wystąpił błąd podczas zapisywania'
                    });
                }, 1000);
            }
            
            return result;
            
        } catch (error) {
            console.error('Save with elegant modal error:', error);
            setTimeout(() => {
                window.elegantSaveModal.showError({
                    message: 'Błąd połączenia z serwerem',
                    details: error.message
                });
            }, 1000);
            throw error;
        }
    } else {
        console.warn('Elegant modal not available, using standard save');
        throw new Error('Elegant modal not available');
    }
};

// Export for external use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = EnhancedSaveIntegration;
}