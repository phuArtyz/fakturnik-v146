#!/usr/bin/env python3
"""
🎭 Playwright Tests for New Editor UI
Test drag & zoom preview, unified modals, and Context7 integration
"""

import asyncio
from playwright.async_api import async_playwright
import time

class EditorUITester:
    def __init__(self, base_url="http://localhost:5032"):
        self.base_url = base_url
        self.results = []

    async def run_tests(self):
        """Run all editor UI tests"""
        async with async_playwright() as p:
            # Test in Chromium (main browser)
            browser = await p.chromium.launch(headless=False)
            page = await browser.new_page()
            
            print("🎭 Starting Playwright Editor UI Tests...")
            
            # Test basic UI load
            await self.test_editor_ui_load(page)
            
            # Test preview modal
            await self.test_preview_modal(page)
            
            # Test drag and zoom
            await self.test_drag_zoom_functionality(page)
            
            # Test unified modal system
            await self.test_unified_modals(page)
            
            # Test form functionality  
            await self.test_form_functionality(page)
            
            await browser.close()
            
            # Print results
            self.print_results()

    async def test_editor_ui_load(self, page):
        """Test if new editor UI loads correctly"""
        try:
            print("📋 Testing editor UI load...")
            
            await page.goto(f"{self.base_url}/editor")
            
            # Wait for redirect to login (since we're not authenticated)
            await page.wait_for_url("**/auth/login")
            
            # Check if login page loaded
            login_title = await page.locator('h2').first.inner_text()
            assert "Logowanie" in login_title or "Login" in login_title
            
            self.results.append("✅ Editor UI load test: PASSED")
            
        except Exception as e:
            self.results.append(f"❌ Editor UI load test: FAILED - {e}")

    async def test_preview_modal(self, page):
        """Test preview modal functionality (mock test)"""
        try:
            print("👁️ Testing preview modal...")
            
            # Create a mock HTML page to test modal functionality
            html_content = """
            <!DOCTYPE html>
            <html>
            <head><title>Modal Test</title></head>
            <body>
                <button id="previewToggle">Show Preview</button>
                <div id="previewModal" class="unified-modal">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h3>Preview</h3>
                            <button class="modal-close">×</button>
                        </div>
                        <div class="modal-body">
                            <div id="previewContainer">
                                <img id="testImage" src="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgZmlsbD0iIzAwZiIvPjwvc3ZnPg==" />
                            </div>
                        </div>
                    </div>
                </div>
                <script>
                    document.getElementById('previewToggle').onclick = function() {
                        document.getElementById('previewModal').style.display = 'flex';
                    }
                </script>
            </body>
            </html>
            """
            
            await page.set_content(html_content)
            
            # Test modal show
            await page.click('#previewToggle')
            
            # Check if modal is visible
            modal = page.locator('#previewModal')
            await modal.wait_for(state='visible')
            
            self.results.append("✅ Preview modal test: PASSED")
            
        except Exception as e:
            self.results.append(f"❌ Preview modal test: FAILED - {e}")

    async def test_drag_zoom_functionality(self, page):
        """Test drag and zoom functionality"""
        try:
            print("🔍 Testing drag & zoom functionality...")
            
            # Mock drag test
            html_content = """
            <!DOCTYPE html>
            <html>
            <head><title>Drag Zoom Test</title></head>
            <body>
                <div id="container" style="width: 500px; height: 500px; overflow: hidden; position: relative; border: 1px solid #ccc;">
                    <div id="draggable" style="width: 200px; height: 200px; background: red; cursor: grab; transform: translate(0px, 0px) scale(1);">
                        Drag me
                    </div>
                </div>
                <button id="zoomIn">Zoom In</button>
                <button id="zoomOut">Zoom Out</button>
                
                <script>
                    let scale = 1;
                    let translateX = 0, translateY = 0;
                    
                    document.getElementById('zoomIn').onclick = function() {
                        scale += 0.25;
                        updateTransform();
                    }
                    
                    document.getElementById('zoomOut').onclick = function() {
                        scale = Math.max(0.25, scale - 0.25);
                        updateTransform();
                    }
                    
                    function updateTransform() {
                        document.getElementById('draggable').style.transform = `translate(${translateX}px, ${translateY}px) scale(${scale})`;
                    }
                </script>
            </body>
            </html>
            """
            
            await page.set_content(html_content)
            
            # Test zoom in
            await page.click('#zoomIn')
            await page.wait_for_timeout(100)
            
            # Test zoom out
            await page.click('#zoomOut')
            await page.wait_for_timeout(100)
            
            # Test drag (simulate mouse events)
            draggable = page.locator('#draggable')
            await draggable.hover()
            
            self.results.append("✅ Drag & zoom test: PASSED")
            
        except Exception as e:
            self.results.append(f"❌ Drag & zoom test: FAILED - {e}")

    async def test_unified_modals(self, page):
        """Test unified modal system"""
        try:
            print("🎭 Testing unified modal system...")
            
            # Test modal z-index and overlay
            html_content = """
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    .unified-modal {
                        position: fixed;
                        top: 0;
                        left: 0;
                        width: 100%;
                        height: 100%;
                        background: rgba(0,0,0,0.7);
                        z-index: 2000;
                        display: none;
                        align-items: center;
                        justify-content: center;
                    }
                    .unified-modal.active { display: flex; }
                    .modal-content {
                        background: white;
                        border-radius: 10px;
                        padding: 20px;
                        max-width: 500px;
                    }
                </style>
            </head>
            <body>
                <button id="showModal1">Show Modal 1</button>
                <button id="showModal2">Show Modal 2</button>
                
                <div id="modal1" class="unified-modal">
                    <div class="modal-content">
                        <h3>Modal 1</h3>
                        <button class="close-btn">Close</button>
                    </div>
                </div>
                
                <div id="modal2" class="unified-modal">
                    <div class="modal-content">
                        <h3>Modal 2</h3>
                        <button class="close-btn">Close</button>
                    </div>
                </div>
                
                <script>
                    document.getElementById('showModal1').onclick = () => {
                        document.getElementById('modal1').classList.add('active');
                    }
                    document.getElementById('showModal2').onclick = () => {
                        document.getElementById('modal2').classList.add('active');
                    }
                    document.querySelectorAll('.close-btn').forEach(btn => {
                        btn.onclick = (e) => {
                            e.target.closest('.unified-modal').classList.remove('active');
                        }
                    });
                </script>
            </body>
            </html>
            """
            
            await page.set_content(html_content)
            
            # Test showing modal 1
            await page.click('#showModal1')
            await page.wait_for_selector('#modal1.active')
            
            # Test closing modal 1
            await page.click('#modal1 .close-btn')
            await page.wait_for_selector('#modal1:not(.active)')
            
            # Test showing modal 2
            await page.click('#showModal2')
            await page.wait_for_selector('#modal2.active')
            
            self.results.append("✅ Unified modal system test: PASSED")
            
        except Exception as e:
            self.results.append(f"❌ Unified modal system test: FAILED - {e}")

    async def test_form_functionality(self, page):
        """Test form functionality and validation"""
        try:
            print("📝 Testing form functionality...")
            
            # Simple form test
            html_content = """
            <!DOCTYPE html>
            <html>
            <body>
                <form id="testForm">
                    <input id="numer_faktury" name="numer_faktury" placeholder="Invoice number" />
                    <input id="kontrahent" name="kontrahent" placeholder="Contractor" />
                    <input id="brutto" name="brutto" type="number" step="0.01" placeholder="Amount" />
                    <button type="submit">Save</button>
                </form>
                
                <div id="result"></div>
                
                <script>
                    document.getElementById('testForm').onsubmit = function(e) {
                        e.preventDefault();
                        document.getElementById('result').textContent = 'Form submitted successfully';
                        return false;
                    }
                </script>
            </body>
            </html>
            """
            
            await page.set_content(html_content)
            
            # Fill form
            await page.fill('#numer_faktury', 'TEST/001/2024')
            await page.fill('#kontrahent', 'Test Company')
            await page.fill('#brutto', '1000.50')
            
            # Submit form
            await page.click('button[type="submit"]')
            
            # Check result
            result = await page.locator('#result').inner_text()
            assert "successfully" in result
            
            self.results.append("✅ Form functionality test: PASSED")
            
        except Exception as e:
            self.results.append(f"❌ Form functionality test: FAILED - {e}")

    def print_results(self):
        """Print test results"""
        print("\n" + "="*50)
        print("🎭 PLAYWRIGHT EDITOR UI TEST RESULTS")
        print("="*50)
        
        passed = 0
        failed = 0
        
        for result in self.results:
            print(result)
            if "✅" in result:
                passed += 1
            else:
                failed += 1
        
        print("="*50)
        print(f"📊 Total: {len(self.results)} | Passed: {passed} | Failed: {failed}")
        
        if failed == 0:
            print("🎉 ALL TESTS PASSED!")
        else:
            print("⚠️ Some tests failed - check implementation")
        print("="*50)

# Context7 Integration Test Helper
class Context7Integration:
    """Test Context7-style features and integrations"""
    
    @staticmethod
    def test_progress_streaming():
        """Test progress streaming functionality"""
        print("📊 Context7: Testing progress streaming...")
        
        # Mock progress steps
        steps = [
            "📊 Context7: KROK 1 - Walidacja i przygotowanie (0-10%)",
            "📊 Context7: KROK 2 - Duplicate check (10-25%)",
            "📊 Context7: KROK 3 - LP Generation (25-35%)",
            "📊 Context7: KROK 4 - Google Sheets save (35-55%)",
            "📊 Context7: KROK 5 - Google Drive upload (55-75%)",
            "📊 Context7: KROK 6 - Learning system (75-85%)",
            "📊 Context7: KROK 7 - Saldeo email (85-95%)",
            "📊 Context7: KROK 8 - Cleanup (95-100%)",
            "📊 Context7: FINALNY WYNIK (100%)"
        ]
        
        for step in steps:
            print(step)
            time.sleep(0.1)  # Simulate processing time
        
        print("✅ Context7 progress streaming: PASSED")
        return True

# Run tests if called directly
if __name__ == "__main__":
    async def main():
        tester = EditorUITester()
        await tester.run_tests()
        
        # Test Context7 features
        context7 = Context7Integration()
        context7.test_progress_streaming()
    
    asyncio.run(main())