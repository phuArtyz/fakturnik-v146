// Unified Sidebar JavaScript
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const body = document.body;
    
    sidebar.classList.toggle('collapsed');
    body.classList.toggle('sidebar-collapsed');
    
    // Save state to localStorage
    localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
}

// Toggle submenu functionality
function toggleSubmenu(element) {
    const navItem = element.parentElement;
    const isOpen = navItem.classList.contains('open');
    
    // Close all other submenus first
    document.querySelectorAll('.nav-item.has-submenu.open').forEach(item => {
        if (item !== navItem) {
            item.classList.remove('open');
        }
    });
    
    // Toggle current submenu
    navItem.classList.toggle('open', !isOpen);
    
    // Prevent default link behavior
    return false;
}

// Auto-open submenu if current page is in submenu
function autoOpenSubmenu() {
    // Check for active submenu link
    const activeSubmenuLink = document.querySelector('.submenu-link.active');
    if (activeSubmenuLink) {
        const parentNavItem = activeSubmenuLink.closest('.nav-item.has-submenu');
        if (parentNavItem) {
            parentNavItem.classList.add('open');
        }
    }
    
    // Removed auto-opening of Statystyki for /przychody/* pages
    // User feedback: "niepotrzebnie się rozwijają"
    
    // Also check for nav-item that already has 'open' class from server-side rendering
    const serverOpenItems = document.querySelectorAll('.nav-item.has-submenu.open');
    serverOpenItems.forEach(item => {
        // Keep these open - they were set by server-side logic
        // No additional action needed, but ensure they stay open
    });
}

// Restore sidebar state on page load
window.addEventListener('load', function() {
    const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    if (isCollapsed) {
        document.getElementById('sidebar').classList.add('collapsed');
        document.body.classList.add('sidebar-collapsed');
    }
    
    // Auto-open submenu for active page
    autoOpenSubmenu();
});