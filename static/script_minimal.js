// Minimalny test script
console.log('✅ Script loaded successfully');

window.addEventListener('load', function() {
    console.log('🚀 Window loaded');
    
    // Test upload area
    const uploadArea = document.getElementById('uploadArea');
    const singleUploadBtn = document.getElementById('singleUploadBtn');
    const singleFileInput = document.getElementById('singleFileInput');
    
    console.log('Elements found:', {
        uploadArea: !!uploadArea,
        singleUploadBtn: !!singleUploadBtn,
        singleFileInput: !!singleFileInput
    });
    
    if (uploadArea) {
        // Click handler
        uploadArea.addEventListener('click', function(e) {
            console.log('📋 Upload area clicked');
            if (e.target.closest('.upload-options')) {
                console.log('🚫 Clicked button, ignoring');
                return;
            }
            if (singleFileInput) {
                singleFileInput.click();
            }
        });
        
        // Drag & drop
        uploadArea.addEventListener('dragover', function(e) {
            e.preventDefault();
            console.log('🔄 Dragover');
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', function(e) {
            e.preventDefault();
            console.log('👋 Dragleave');
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', function(e) {
            e.preventDefault();
            console.log('📂 Drop');
            uploadArea.classList.remove('dragover');
            const files = Array.from(e.dataTransfer.files);
            console.log('Files dropped:', files.length);
            // Tu normalnie byłoby processFiles(files)
        });
    }
    
    if (singleUploadBtn && singleFileInput) {
        singleUploadBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            console.log('🔘 Button clicked');
            singleFileInput.click();
        });
    }
    
    if (singleFileInput) {
        singleFileInput.addEventListener('change', function(e) {
            console.log('📁 File selected:', e.target.files[0]?.name);
            // Tu normalnie byłoby processFiles(e.target.files)
        });
    }
});