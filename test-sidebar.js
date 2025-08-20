const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  // Intercept and log console messages
  page.on('console', msg => {
    console.log('BROWSER LOG:', msg.text());
  });
  
  // Navigate to page
  await page.goto('http://localhost:5032/auth/login');
  
  // Login
  await page.fill('#username', 'admin');
  await page.fill('#password', 'admin123');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/');
  
  // Go to agents page
  await page.goto('http://localhost:5032/ajenci');
  await page.waitForTimeout(2000);
  
  // Check sidebar visibility
  const sidebar = await page.locator('.sidebar').isVisible();
  console.log('Sidebar visible:', sidebar);
  
  // Check if sidebar HTML is present
  const sidebarHTML = await page.locator('.sidebar').innerHTML();
  console.log('Sidebar HTML length:', sidebarHTML.length);
  
  // Check for any JavaScript errors
  const errors = await page.evaluate(() => {
    return window.errors || [];
  });
  console.log('JS Errors:', errors);
  
  // Take screenshot
  await page.screenshot({ path: 'sidebar-debug.png' });
  
  await browser.close();
})();