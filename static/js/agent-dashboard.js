/**
 * Agent Dashboard JavaScript
 * Fakturnik v1.2 - Agent-specific functionality
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize agent dashboard
    initializeAgentDashboard();
    
    // Add hover effects to cards
    addCardInteractions();
    
    // Load agent stats (placeholder for future implementation)
    loadAgentStats();
});

function initializeAgentDashboard() {
    console.log('🏢 Agent Dashboard initialized');
    
    // Add welcome animation
    const welcomeSection = document.querySelector('.welcome-section');
    if (welcomeSection) {
        welcomeSection.style.opacity = '0';
        welcomeSection.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            welcomeSection.style.transition = 'all 0.6s ease';
            welcomeSection.style.opacity = '1';
            welcomeSection.style.transform = 'translateY(0)';
        }, 100);
    }
}

function addCardInteractions() {
    const cards = document.querySelectorAll('.dashboard-card');
    
    cards.forEach(card => {
        // Add ripple effect on click (for active cards)
        const action = card.querySelector('.card-action:not(.disabled)');
        if (action) {
            action.addEventListener('click', function(e) {
                createRipple(e, this);
            });
        }
        
        // Enhanced hover effects
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-3px)';
            this.style.boxShadow = '0 8px 25px rgba(0,0,0,0.15)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(-2px)';
            this.style.boxShadow = '0 4px 20px rgba(0,0,0,0.12)';
        });
    });
}

function createRipple(event, element) {
    const ripple = document.createElement('span');
    const rect = element.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x = event.clientX - rect.left - size / 2;
    const y = event.clientY - rect.top - size / 2;
    
    ripple.style.width = ripple.style.height = size + 'px';
    ripple.style.left = x + 'px';
    ripple.style.top = y + 'px';
    ripple.classList.add('ripple');
    
    element.appendChild(ripple);
    
    setTimeout(() => {
        ripple.remove();
    }, 600);
}

function loadAgentStats() {
    // Placeholder function for loading agent statistics
    // This will be implemented when the backend API is ready
    
    const statNumbers = document.querySelectorAll('.stat-number');
    
    // Animate numbers (placeholder animation)
    statNumbers.forEach((stat, index) => {
        setTimeout(() => {
            stat.style.transform = 'scale(1.1)';
            setTimeout(() => {
                stat.style.transform = 'scale(1)';
            }, 200);
        }, index * 100);
    });
}

// Show coming soon modal with enhanced UX
function showComingSoon(featureName) {
    document.getElementById('featureName').textContent = featureName;
    
    const modal = new bootstrap.Modal(document.getElementById('comingSoonModal'));
    modal.show();
    
    // Add pulse animation to feature icon
    const featureIcon = document.querySelector('.feature-icon i');
    if (featureIcon) {
        featureIcon.style.animation = 'pulse 1s infinite';
    }
}

// CSS for ripple effect and animations
const style = document.createElement('style');
style.textContent = `
    .ripple {
        position: absolute;
        border-radius: 50%;
        background: rgba(175, 209, 23, 0.3);
        pointer-events: none;
        animation: rippleAnimation 0.6s ease-out;
    }
    
    @keyframes rippleAnimation {
        from {
            opacity: 1;
            transform: scale(0);
        }
        to {
            opacity: 0;
            transform: scale(1);
        }
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.1); }
    }
    
    .card-action {
        position: relative;
        overflow: hidden;
    }
    
    .dashboard-card {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
`;

document.head.appendChild(style);

// Utility function for future API calls
async function fetchAgentData(endpoint) {
    try {
        const response = await fetch(`/api/agent/${endpoint}`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('Error fetching agent data:', error);
        return null;
    }
}

// Export functions for global access
window.AgentDashboard = {
    showComingSoon,
    fetchAgentData,
    createRipple
};