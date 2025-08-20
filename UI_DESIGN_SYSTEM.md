# 🎨 FAKTURNIK UI DESIGN SYSTEM
*Established: 2025-08-12 - Dropzone Redesign Success*

## 🌟 CORE PRINCIPLES

### Brand Identity - PEŁNA PALETA KOLORÓW 🎨
- **Primary Brand Color**: #AFD117 (Brand Green) - nagłówki tabeli, przyciski akcji
- **Brand Green CMYK**: #A9C81E (Alternative brand green for gradients)
- **Secondary Green**: #28a745 (Action Green)  
- **Dark Background**: #143134 (Sidebar + Header) - główne tło nawigacji
- **Dark Background CMYK**: #153235 (Alternative dark for variety)
- **Light Purple**: #9995FA (Accent color for special elements)
- **Light Purple CMYK**: #827EBA (Alternative light purple)
- **Dark Purple**: #6563E3 (Interactive elements, highlights)  
- **Dark Purple CMYK**: #5859A3 (Alternative dark purple)
- **Pink**: #F4C1E9 (Soft accent, notifications)
- **Pink CMYK**: #E6B3D4 (Alternative pink)
- **Error Red**: #dc3545
- **Info Blue**: #007bff
- **Neutral Gray**: #495057

### Typography - ELEGANCKA STYLISTYKA 📝
- **Font Family**: TransformaSans Variable (zawsze w font-family)
- **Header**: 16px, font-weight: 600 (ZMNIEJSZONE dla elegancji jak dropzone)
- **Body**: 12px, font-weight: 400-500 (DROPZONE STYLE - małe, czytelne)
- **Small text**: 10-11px (labels, hints)
- **Buttons**: 12-13px, font-weight: 500 (kompaktowe przyciski)
- **Progress text**: 12px (konsystencja z body)

### 🎯 KLUCZOWA REGUŁA ELEGANCJI
**"Mniejsze czcionki = bardziej eleganckie"** - jak pokazuje dropzone screenshot
- Unikaj font-size > 16px (poza mega-headerami)
- Preferuj 12px dla większości tekstu
- Używaj 10-11px dla labelów i opisów
- Zawsze dodawaj font-family: 'TransformaSans'

## 🏗️ LAYOUT ARCHITECTURE

### 📏 Header Bar System - REDESIGN v1.45.1
**⚠️ PROBLEM**: Górny pasek jako fixed element powoduje "wchodzenie" treści pod pasek

**✅ NOWE ROZWIĄZANIE**: Header jako element strony, nie template
- **Implementacja**: Każda podstrona zawiera własny header element (nie w base.html)
- **Wysokość**: 60px standardowo 
- **Pozycja**: `position: static` (część normalnego flow)
- **Treść główna**: Automatyczny margin-top nie potrzebny
- **Zachować**: Kolory, przyciski, funkcjonalność - tylko pozycjonowanie zmienić

**Template Structure (NOWY v1.45.10)**:
```html
<!-- Standalone page template (RECOMMENDED) -->
<body>
    {% include 'includes/sidebar.html' %}
    
    <!-- ✅ Header jako element strony (nie fixed) -->
    <header class="page-header">
        <div class="header-title">
            <i class="fas fa-icon"></i> Nazwa Strony
        </div>
        <div class="header-actions">
            <!-- Przyciski, wyszukiwarka, akcje -->
        </div>
    </header>

    <!-- ✅ Content używa body padding-left automatycznie -->
    <main class="page-content">
        <!-- Treść strony -->
    </main>
</body>
```

**CSS Pattern (v1.45.10)**:
```css
.page-header {
    background: #143134; /* Ciemny jak sidebar */
    padding: 15px 20px;
    color: white;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.page-content {
    padding: 20px; /* System używa body padding-left: 200px */
}

/* Brandowe nagłówki tabeli */
.table-dark {
    background-color: #AFD117 !important;
}
.table-dark th {
    background-color: #AFD117 !important;
    color: white !important;
}
```

### ✅ **SUCCESS CASE v1.45.10 - Strona Ajenci**

**Zaimplementowano z sukcesem:**
- ✅ Header jako element strony (#143134 - ciemny jak sidebar)
- ✅ Nagłówki tabeli (#AFD117 - jasny brandowy)  
- ✅ Naturalne body padding (system używa padding-left: 200px)
- ✅ Responsive collapse (50px przy collapsed sidebar)
- ✅ Mniejsze fonty (header 16px, tabela 13px)
- ✅ Eliminuje problem "wchodzenia" treści pod pasek

**File**: `templates/manage/ajenci_new_ui.html`
**Route**: `/ajenci` → `ajenci_new_ui.html`

## 🧱 COMPONENT LIBRARY

### 📊 Statistics Tiles
```css
.stat-tile {
    background: white;
    border-radius: 8px;
    padding: 50px 20px 30px 20px; /* CRITICAL: Extra large top padding for number visibility */
    text-align: left; /* Horizontal layout: label left, number right */
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    cursor: pointer;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    min-width: 120px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.stat-tile:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 8px rgba(0,0,0,0.15);
}

.stat-label {
    font-size: 12px;
    color: #666;
    font-weight: 500;
    flex: 1;
    margin-right: 10px;
}

.stat-number {
    font-size: 24px;
    font-weight: bold;
    color: #AFD117;
    margin: 0;
    flex-shrink: 0;
}
```

**Usage**: Statistics overview, KPI displays, dashboard metrics

### 🎯 Upload/Action Areas
```css
.upload-area {
    background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
    border: 3px dashed #AFD117;
    border-radius: 12px;
    padding: 20px 15px;
    text-align: center;
    cursor: pointer;
    transition: all 0.3s ease;
    min-height: 100px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
}

.upload-area:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(175, 209, 23, 0.25);
    border-color: #95b515;
}

.upload-icon {
    font-size: 28px;
    margin-bottom: 8px;
    opacity: 0.8;
}

.upload-title {
    font-size: 16px;
    font-weight: bold;
    color: #333;
    margin-bottom: 6px;
}

.upload-description {
    font-size: 12px;
    color: #666;
    margin-bottom: 8px;
    line-height: 1.3;
}
```

**Usage**: File upload areas, action zones, interactive cards

### 🔲 Buttons
```css
/* Primary Action */
.btn-primary {
    background: #AFD117;
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 14px;
    font-weight: 500;
    transition: all 0.2s ease;
}

.btn-primary:hover {
    background: #95b515;
    transform: translateY(-1px);
}

/* Secondary Action */
.btn-secondary {
    background: #6c757d;
    color: white;
}

/* Success Action */
.btn-success {
    background: #28a745;
    color: white;
}

/* Info Action */
.btn-info {
    background: #007bff;
    color: white;
}

/* Danger Action */
.btn-danger {
    background: #dc3545;
    color: white;
}
```

### 📋 Tables
```css
.data-table {
    font-size: 13px;
    width: 100%;
    border-collapse: collapse;
}

.data-table th {
    font-size: 12px;
    font-weight: 600;
    color: #495057;
    background: #f8f9fa;
    border-bottom: 2px solid #AFD117;
    padding: 12px;
    text-align: left;
}

.data-table td {
    padding: 10px 12px;
    border-bottom: 1px solid #eee;
    vertical-align: middle;
}

.data-table tr:hover {
    background: #f8f9fa;
}
```

### 🎭 Modals
```css
.modal-overlay {
    background: rgba(0,0,0,0.5);
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 1000;
    display: flex;
    justify-content: center;
    align-items: center;
}

.modal-content {
    background: white;
    border-radius: 12px;
    padding: 25px;
    max-width: 500px;
    width: 90%;
    box-shadow: 0 10px 30px rgba(0,0,0,0.3);
}

.modal-header {
    border-bottom: 2px solid #AFD117;
    padding-bottom: 15px;
    margin-bottom: 20px;
}

.modal-details {
    padding: 15px;
    background: #f8f9fa;
    border-radius: 8px;
    border-left: 4px solid #AFD117;
}
```

## 📐 LAYOUT PATTERNS

### Grid Layouts
```css
/* Two-column responsive */
.two-column-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 25px;
}

@media (max-width: 768px) {
    .two-column-grid {
        grid-template-columns: 1fr;
        gap: 20px;
    }
}

/* Stats row */
.stats-row {
    display: flex;
    gap: 15px;
    justify-content: center;
    margin-bottom: 25px;
}

@media (max-width: 768px) {
    .stats-row {
        flex-wrap: wrap;
        gap: 10px;
    }
}
```

### Spacing System
```css
/* Consistent spacing */
.margin-sm { margin: 10px; }
.margin-md { margin: 20px; }
.margin-lg { margin: 30px; }

.padding-sm { padding: 10px; }
.padding-md { padding: 20px; }
.padding-lg { padding: 30px; }

.gap-sm { gap: 10px; }
.gap-md { gap: 20px; }
.gap-lg { gap: 30px; }
```

## 🎯 INTERACTION PATTERNS

### Hover Effects
```css
/* Standard hover lift */
.hover-lift {
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.hover-lift:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 8px rgba(0,0,0,0.15);
}

/* Action hover */
.hover-action {
    transition: all 0.3s ease;
}

.hover-action:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(175, 209, 23, 0.25);
}
```

### Active States
```css
.active-state {
    border: 2px solid #AFD117;
    background: #f8fbf0;
}

.selected-state {
    background: #AFD117;
    color: white;
}
```

## 📱 RESPONSIVE RULES

### Breakpoints
- **Mobile**: < 768px
- **Tablet**: 768px - 1024px  
- **Desktop**: > 1024px

### Mobile Adaptations
```css
@media (max-width: 768px) {
    /* Stack grids */
    .grid-container {
        grid-template-columns: 1fr;
    }
    
    /* Reduce font sizes */
    .data-table {
        font-size: 12px;
    }
    
    /* Full-width buttons */
    .btn-mobile {
        width: 100%;
        justify-content: center;
    }
    
    /* Reduce padding */
    .container-mobile {
        padding: 15px;
    }
}
```

## 🎨 COLOR PSYCHOLOGY

### When to Use Each Color:
- **#AFD117 (Brand Green)**: Primary actions, success states, brand elements
- **#28a745 (Action Green)**: Positive actions, confirmations, "go" states  
- **#007bff (Info Blue)**: Information, help, secondary actions
- **#dc3545 (Error Red)**: Errors, warnings, destructive actions
- **#6c757d (Neutral)**: Cancel, neutral actions, disabled states

## 🏗️ COMPONENT HIERARCHY

### Information Architecture
1. **Page Header** - Title + primary actions
2. **Stats Overview** - Key metrics in tiles
3. **Main Content Areas** - Primary user actions
4. **Data Tables** - Detailed information
5. **Modals** - Detailed views, confirmations

### Visual Weight
1. **Most Important**: Brand color, large text, hover effects
2. **Important**: Secondary colors, medium text  
3. **Supporting**: Gray text, small fonts
4. **Background**: Light grays, subtle gradients

## ✨ BEST PRACTICES

### DO's:
- ✅ Use consistent spacing (10px increments)
- ✅ Maintain color consistency
- ✅ Include hover states for interactive elements
- ✅ Use TransformaSans font family
- ✅ Keep mobile-first responsive approach
- ✅ Use subtle shadows for depth
- ✅ Include loading states
- ✅ Provide clear visual hierarchy

### DON'Ts:
- ❌ Mix different border radius values randomly
- ❌ Use colors outside the defined palette
- ❌ Forget hover states on interactive elements  
- ❌ Use tiny font sizes (< 10px)
- ❌ Create inconsistent spacing
- ❌ Ignore mobile breakpoints
- ❌ Use too many different font weights
- ❌ **CRITICAL: Use insufficient top margins/padding - numbers get cut off!**

## 🔮 FUTURE COMPONENTS TO DEVELOP

### Priority 1 (Next):
- Enhanced modals with better UX
- Form components with validation
- Loading states and spinners
- Toast notifications

### Priority 2 (Later):
- Advanced data visualizations
- Complex form layouts
- Multi-step wizards
- Advanced table features

---

*"Keep it clean, consistent, and user-friendly. Every pixel should serve a purpose."*  
**— Fakturnik Design Philosophy**

*Last Updated: 2025-08-12*
*Reference Implementation: Dropzone Redesign*