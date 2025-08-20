const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  // Navigate and login
  await page.goto('http://localhost:5032/auth/login');
  await page.fill('#username', 'admin');
  await page.fill('#password', 'admin123');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/');
  
  // Go to agents page
  await page.goto('http://localhost:5032/ajenci');
  await page.waitForTimeout(2000);
  
  // Check localStorage
  const sidebarCollapsed = await page.evaluate(() => {
    return localStorage.getItem('sidebarCollapsed');
  });
  console.log('localStorage sidebarCollapsed:', sidebarCollapsed);
  
  // Check sidebar computed styles
  const sidebarStyles = await page.evaluate(() => {
    const sidebar = document.getElementById('sidebar');
    if (!sidebar) return 'NO SIDEBAR FOUND';
    
    const computed = window.getComputedStyle(sidebar);
    return {
      position: computed.position,
      width: computed.width,
      background: computed.backgroundColor,
      left: computed.left,
      top: computed.top,
      display: computed.display,
      visibility: computed.visibility
    };
  });
  console.log('Sidebar computed styles:', sidebarStyles);
  
  // Check if classes are applied
  const sidebarClasses = await page.evaluate(() => {
    const sidebar = document.getElementById('sidebar');
    return sidebar ? sidebar.className : 'NO SIDEBAR';
  });
  console.log('Sidebar classes:', sidebarClasses);
  
  // Take screenshot
  await page.screenshot({ path: 'debug-final.png' });
  
  await browser.close();
})();