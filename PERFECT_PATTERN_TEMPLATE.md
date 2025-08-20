# PERFECT PATTERN TEMPLATE - Fakturnik v1.45

## 🎯 STANDARDOWY SZABLON DLA NOWYCH TABEL

Ten dokument zawiera **OBOWIĄZUJĄCY** szablon dla wszystkich nowych tabel w systemie Fakturnik.

## 📋 STRUKTURA HTML

```html
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Fakturnik - [NAZWA_TABELI]</title>
    <link rel="icon" type="image/svg+xml" href="{{ url_for('static', filename='favicon.svg') }}">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/bootstrap/5.3.0/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/sidebar.css') }}?v=1.0.3">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/global-table-fix.css') }}?v=1.0.0">
    <style>
        /* ✅ PERFECT PATTERN: WYMAGANE CSS */
        @font-face {
            font-family: 'TransformaSans';
            src: url('{{ url_for("static", filename="fonts/TransformaSans-Variable.ttf") }}') format('truetype');
            font-weight: 100 900;
            font-style: normal;
        }
        
        body, p, h1, h2, h3, h4, h5, h6, span, div, input, button, select, textarea, label {
            font-family: 'TransformaSans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
        }
        
        i {
            font-family: "Font Awesome 6 Free" !important;
            font-weight: 900 !important;
        }

        /* ✅ PERFECT PATTERN: Header jako element strony */
        .page-header {
            background: #143134; /* Ciemny kolor jak sidebar */
            padding: 15px 20px;
            color: white;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }

        .page-content {
            padding: 20px;
            margin-top: -80px; /* Dostosowany margin */
        }

        .header-title {
            font-size: 16px;
            font-weight: 600;
            margin: 0;
        }

        .header-actions {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        /* ✅ PERFECT PATTERN: Summary cards - bardzo blada zieleń */
        .summary-card-primary {
            background: linear-gradient(135deg, rgba(175, 209, 23, 0.1) 0%, rgba(175, 209, 23, 0.05) 100%);
            border-left: 4px solid #AFD117;
        }
        
        .summary-card-success {
            background: linear-gradient(135deg, rgba(175, 209, 23, 0.12) 0%, rgba(175, 209, 23, 0.06) 100%);
            border-left: 4px solid #AFD117;
        }
        
        .summary-card-info {
            background: linear-gradient(135deg, rgba(175, 209, 23, 0.08) 0%, rgba(175, 209, 23, 0.04) 100%);
            border-left: 4px solid #AFD117;
        }
        
        .summary-card-warning {
            background: linear-gradient(135deg, rgba(175, 209, 23, 0.15) 0%, rgba(175, 209, 23, 0.08) 100%);
            border-left: 4px solid #AFD117;
        }

        .summary-card-content {
            height: 50px;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 0 15px;
            font-size: 14px;
            color: #495057;
        }

        .summary-card-number {
            font-size: 18px;
            font-weight: bold;
        }

        .summary-card-primary .summary-card-number { color: #AFD117; }
        .summary-card-success .summary-card-number { color: #28a745; }
        .summary-card-info .summary-card-number { color: #17a2b8; }
        .summary-card-warning .summary-card-number { color: #ffc107; }

        /* ✅ PERFECT PATTERN: Table styling - SZARE NAGŁÓWKI Z ZIELONĄ LINIĄ */
        .table th {
            font-size: 12px;
            padding: 8px 12px;
        }
        
        .table td {
            font-size: 12px;
            padding: 8px 12px;
        }

        .table thead th {
            background-color: #f8f9fa !important;
            color: #495057 !important;
            font-weight: 600;
            border-bottom: 3px solid #AFD117 !important;
        }

        .google-btn {
            background: #AFD117;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 6px;
            font-weight: 500;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            transition: all 0.2s ease;
            cursor: pointer;
        }

        .google-btn:hover {
            background: #9BC015;
            color: white;
            transform: translateY(-1px);
            text-decoration: none;
        }

        .google-btn.secondary {
            background: #6c757d;
        }
    </style>
</head>
<body>
    <!-- Unified Sidebar -->
    {% include 'includes/sidebar.html' %}

    <!-- ✅ NEW: Page Header -->
    <header class="page-header">
        <div class="header-title">
            <i class="fas fa-[IKONA]"></i> [NAZWA_TABELI]
        </div>
        <div class="header-actions">
            <div class="input-group me-3" style="max-width: 250px;">
                <span class="input-group-text bg-white">
                    <i class="fas fa-search text-muted"></i>
                </span>
                <input type="text" id="globalSearch" class="form-control" placeholder="Szukaj...">
                <button class="btn btn-outline-secondary" onclick="clearSearch()" title="Wyczyść">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <button class="google-btn" onclick="showAddModal()">
                <i class="fas fa-plus"></i> Dodaj
            </button>
            <button class="google-btn secondary" onclick="refreshData()">
                <i class="fas fa-sync-alt"></i> Odśwież
            </button>
        </div>
    </header>

    <!-- ✅ NEW: Page Content -->
    <main class="page-content">
        <div class="container-fluid">
            <!-- ✅ PERFECT PATTERN: Summary Cards (4 KOLUMNY) -->
            <div class="row mb-3">
                <div class="col-md-3">
                    <div class="card summary-card-primary summary-card-content">
                        <span>[NAZWA1]: <span class="summary-card-number" id="count1">0</span></span>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card summary-card-success summary-card-content">
                        <span>[NAZWA2]: <span class="summary-card-number" id="count2">0</span></span>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card summary-card-info summary-card-content">
                        <span>[NAZWA3]: <span class="summary-card-number" id="count3">0</span></span>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card summary-card-warning summary-card-content">
                        <span>[NAZWA4]: <span class="summary-card-number" id="count4">0</span></span>
                    </div>
                </div>
            </div>
            
            <!-- ✅ PERFECT PATTERN: Table Card -->
            <div class="card">
                <div class="card-body p-0">
                    <div class="table-responsive">
                        <table class="table table-hover mb-0" id="dataTable">
                            <thead style="background-color: #f8f9fa; border-bottom: 3px solid #AFD117;">
                                <tr>
                                    <th>[KOLUMNA1]</th>
                                    <th>[KOLUMNA2]</th>
                                    <th>[KOLUMNA3]</th>
                                    <th class="text-center">Akcje</th>
                                </tr>
                            </thead>
                            <tbody id="tableBody">
                                <tr>
                                    <td colspan="4" class="text-center py-4">
                                        <i class="fas fa-spinner fa-spin"></i> Ładowanie...
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </main>

    <!-- Scripts -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/jquery/3.7.1/jquery.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/bootstrap/5.3.0/js/bootstrap.bundle.min.js"></script>
    <script src="{{ url_for('static', filename='js/sidebar.js') }}?v=1.0.0"></script>
    <script>
        // ✅ PERFECT PATTERN: STANDARD JAVASCRIPT
        console.log('🚀 [NAZWA_TABELI] Loading...');

        let allData = [];
        let isLoading = false;

        document.addEventListener('DOMContentLoaded', function() {
            console.log('🚀 [NAZWA_TABELI] system initializing...');
            setupEventListeners();
            loadData();
        });

        function setupEventListeners() {
            const searchInput = document.getElementById('globalSearch');
            if (searchInput) {
                searchInput.addEventListener('input', debounce(filterData, 300));
            }
        }

        async function loadData() {
            if (isLoading) return;
            
            try {
                isLoading = true;
                showLoading();
                
                const response = await fetch('/api/[endpoint]');
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}`);
                }
                
                const data = await response.json();
                if (!data.success) {
                    throw new Error(data.error || 'API error');
                }
                
                allData = data.[data_property] || [];
                console.log(`✅ Loaded ${allData.length} items`);
                
                renderTable();
                
            } catch (error) {
                console.error('❌ Error loading data:', error);
                showError('Błąd ładowania: ' + error.message);
            } finally {
                isLoading = false;
                hideLoading();
            }
        }

        function renderTable() {
            const tbody = document.getElementById('tableBody');
            if (!tbody) return;
            
            if (allData.length === 0) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="4" class="text-center py-4 text-muted">
                            <i class="fas fa-database fa-2x mb-2"></i><br>
                            Brak danych w systemie
                        </td>
                    </tr>
                `;
                return;
            }
            
            tbody.innerHTML = allData.map(item => {
                return `
                    <tr>
                        <td>${escapeHtml(item.[property1])}</td>
                        <td>${escapeHtml(item.[property2])}</td>
                        <td>${escapeHtml(item.[property3])}</td>
                        <td class="text-center">
                            <div class="d-flex justify-content-center gap-1">
                                <button class="btn-action btn-edit" onclick="editItem(${item.id})" title="Edytuj">
                                    <i class="fas fa-edit"></i>
                                </button>
                                <button class="btn-action btn-delete" onclick="deleteItem(${item.id})" title="Usuń">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </td>
                    </tr>
                `;
            }).join('');
            
            updateSummaryCards();
        }

        function updateSummaryCards() {
            // Aktualizuj liczniki w summary cards
            document.getElementById('count1').textContent = allData.length;
            // TODO: Dodaj więcej logiki dla pozostałych liczników
        }

        // Utility functions
        function filterData() {
            const searchTerm = document.getElementById('globalSearch').value.toLowerCase();
            const tbody = document.getElementById('tableBody');
            const rows = tbody.querySelectorAll('tr');
            
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(searchTerm) ? '' : 'none';
            });
        }

        function clearSearch() {
            document.getElementById('globalSearch').value = '';
            filterData();
        }

        function showAddModal() {
            alert('Modal dodawania w przygotowaniu');
        }

        function refreshData() {
            loadData();
        }

        function editItem(id) {
            alert(`Edycja ID: ${id}`);
        }

        function deleteItem(id) {
            if (confirm('Czy na pewno chcesz usunąć?')) {
                // TODO: Implementuj usuwanie
            }
        }

        function showLoading() {
            // TODO: Implementuj loading state
        }

        function hideLoading() {
            // TODO: Implementuj hide loading
        }

        function showError(message) {
            alert('❌ ' + message);
        }

        function escapeHtml(text) {
            if (!text) return '';
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        function debounce(func, wait) {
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

        console.log('✅ [NAZWA_TABELI] Loaded');
    </script>
</body>
</html>
```

## 🎨 KOLORY MARKI (OBOWIĄZUJĄCE)

### Główne kolory
- **Zielony brandowy**: `#AFD117` (primary)
- **Zielony hover**: `#9BC015` 
- **Ciemny sidebar**: `#143134`
- **Szary header tabeli**: `#f8f9fa`

### Summary Cards
- **Primary**: `rgba(175, 209, 23, 0.1)` → `rgba(175, 209, 23, 0.05)`
- **Success**: `rgba(175, 209, 23, 0.12)` → `rgba(175, 209, 23, 0.06)`
- **Info**: `rgba(175, 209, 23, 0.08)` → `rgba(175, 209, 23, 0.04)`
- **Warning**: `rgba(175, 209, 23, 0.15)` → `rgba(175, 209, 23, 0.08)`

### Liczby w Summary Cards
- **Primary number**: `#AFD117`
- **Success number**: `#28a745`
- **Info number**: `#17a2b8`  
- **Warning number**: `#ffc107`

## 📐 WYMIARY I ODSTĘPY

- **Summary Cards wysokość**: `50px`
- **Page content margin-top**: `-80px`
- **Header padding**: `15px 20px`
- **Font size header**: `16px`
- **Font size tabela**: `12px`
- **Font size summary**: `14px` (tekst), `18px` (liczby)

## 🔧 GRID SYSTEM

### 4 kolumny (standardowo)
```html
<div class="col-md-3"> <!-- 4 równe kolumny -->
```

### 3 kolumny (jak dropzone)
```html
<div class="col-md-4"> <!-- 3 równe kolumny -->
```

## ✅ CHECKLISTY

### Przed dodaniem nowej tabeli:
- [ ] Skopiuj szablon z tego pliku
- [ ] Zamień wszystkie `[PLACEHOLDER]` na właściwe wartości
- [ ] Ustaw odpowiednią ikonę FontAwesome
- [ ] Dodaj logikę dla summary cards
- [ ] Dodaj API endpoint i logikę ładowania danych
- [ ] Przetestuj responsywność

### Sprawdź czy masz:
- [ ] TransformaSans font loading
- [ ] Szare nagłówki tabeli z zieloną linią  
- [ ] Summary cards z bardzo bladą zielenią i zieloną linią po lewej
- [ ] Header jako element strony (nie fixed)
- [ ] Margin-top -80px dla page-content
- [ ] Unified sidebar include
- [ ] Google-btn styling dla przycisków

## 🚨 NIGDY NIE ZMIENIAJ

1. **Kolorów marki** - ustalone w UI_DESIGN_SYSTEM.md
2. **Marginesu -80px** - wypracowany dla wszystkich stron
3. **TransformaSans** - firmowy font
4. **Struktury summary cards** - spójność z resztą systemu
5. **Header jako element strony** - rozwiązuje problemy z fixed positioning

---

**Autor**: Claude Code v1.45  
**Data utworzenia**: 2025-08-15  
**Status**: OBOWIĄZUJĄCY dla wszystkich nowych tabel