/**
 * Global Timezone Fix for Fakturnik System
 * Fixes -2h offset issue in all date displays
 * Author: Claude Code
 * Version: 1.0.0
 */

window.TimezoneUtils = {
    /**
     * Format date with correct Polish timezone
     * @param {string|Date} dateInput - Date string or Date object
     * @param {boolean} includeTime - Whether to include time (default: true)
     * @returns {string} Formatted date string
     */
    formatPolishDate: function(dateInput, includeTime = true) {
        if (!dateInput) return '';
        
        try {
            const date = new Date(dateInput);
            if (isNaN(date.getTime())) return dateInput; // Return original if invalid
            
            const options = {
                timeZone: 'Europe/Warsaw',
                year: 'numeric',
                month: '2-digit',
                day: '2-digit'
            };
            
            if (includeTime) {
                options.hour = '2-digit';
                options.minute = '2-digit';
            }
            
            return date.toLocaleString('pl-PL', options);
        } catch (error) {
            console.warn('TimezoneUtils: Error formatting date:', error);
            return dateInput;
        }
    },

    /**
     * Format datetime for display in tables
     * @param {string|Date} dateInput - Date string or Date object  
     * @returns {string} Formatted datetime string
     */
    formatTableDateTime: function(dateInput) {
        return this.formatPolishDate(dateInput, true);
    },

    /**
     * Format date only (no time) for display
     * @param {string|Date} dateInput - Date string or Date object
     * @returns {string} Formatted date string
     */
    formatTableDate: function(dateInput) {
        return this.formatPolishDate(dateInput, false);
    },

    /**
     * Replace all toLocaleString calls with timezone-aware version
     * Call this function on page load to patch existing code
     */
    patchGlobalDateFormatting: function() {
        // Store original methods
        const originalToLocaleString = Date.prototype.toLocaleString;
        const originalToLocaleDateString = Date.prototype.toLocaleDateString;
        
        // Override toLocaleString to always use Warsaw timezone for Polish locale
        Date.prototype.toLocaleString = function(locale, options = {}) {
            if (locale && locale.includes('pl')) {
                options.timeZone = options.timeZone || 'Europe/Warsaw';
            }
            return originalToLocaleString.call(this, locale, options);
        };
        
        // Override toLocaleDateString to always use Warsaw timezone for Polish locale
        Date.prototype.toLocaleDateString = function(locale, options = {}) {
            if (locale && locale.includes('pl')) {
                options.timeZone = options.timeZone || 'Europe/Warsaw';
            }
            return originalToLocaleDateString.call(this, locale, options);
        };
        
        console.log('🕐 TimezoneUtils: Global date formatting patched for Europe/Warsaw');
    }
};

// Auto-patch on load
document.addEventListener('DOMContentLoaded', function() {
    window.TimezoneUtils.patchGlobalDateFormatting();
});

// Make utilities available globally
window.formatPolishDate = window.TimezoneUtils.formatPolishDate.bind(window.TimezoneUtils);
window.formatTableDateTime = window.TimezoneUtils.formatTableDateTime.bind(window.TimezoneUtils);
window.formatTableDate = window.TimezoneUtils.formatTableDate.bind(window.TimezoneUtils);