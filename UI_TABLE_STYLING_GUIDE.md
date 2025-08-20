# 📊 UI TABLE STYLING GUIDE - Fakturnik v1.45
**Przewodnik stylistyki tabel - wszystkie wzorce i reguły**

## 🎨 **PERFECT PATTERN - Standard tabel Fakturnik**

### 🔤 **CZCIONKI**
```css
/* ✅ ZAWSZE używać TransformaSans */
font-family: 'TransformaSans', -apple-system, BlinkMacSystemFont, sans-serif !important;

/* ✅ ROZMIARY CZCIONEK */
- Nagłówki tabeli: 14px, font-weight: 600
- Zawartość tabeli: 13px, font-weight: normal  
- Przyciski w tabeli: 12px
- NIP/Code elementy: 13px (taka sama jak zawartość)
```

### 🎨 **KOLORY MARKI**
```css
/* ✅ GŁÓWNE KOLORY */
--brand-green: #AFD117;        /* Główny zielony */
--brand-green-hover: #9BC015;  /* Hover zielony */
--brand-dark: #143134;         /* Ciemny (sidebar, header) */
--brand-gray: #f8f9fa;         /* Szary nagłówek tabeli */
--text-black: black;           /* Czarny tekst */
--text-gray: #495057;          /* Szary tekst nagłówków */

/* ✅ DODATKOWE KOLORY MARKI */
--brand-purple: #9995FA;       /* Fioletowy */
--brand-purple-dark: #6563E3;  /* Ciemny fioletowy */ 
--brand-pink: #F4C1E9;         /* Różowy */
--brand-cmyk-alt: #A9C81E;     /* Alternatywny zielony */
--brand-cmyk-dark: #153235;    /* Alternatywny ciemny */
```

### 📋 **NAGŁÓWKI TABEL**
```css
/* ✅ PERFECT PATTERN - Szare nagłówki z zieloną linią */
.table thead th {
    background-color: #f8f9fa !important;
    color: #495057 !important;
    font-weight: 600 !important;
    border-bottom: 3px solid #AFD117 !important;
    font-family: 'TransformaSans', sans-serif !important;
    font-size: 14px !important;
}
```

### 📝 **ZAWARTOŚĆ TABEL**
```css
/* ✅ ZAWARTOŚĆ - Czarny tekst, TransformaSans */
.table tbody td {
    font-family: 'TransformaSans', sans-serif !important;
    color: black !important;
    font-size: 13px !important;
    border-bottom: 1px solid #dee2e6;
}

/* ✅ CODE ELEMENTY (NIP, numery) */
.table tbody td code {
    font-family: 'TransformaSans', sans-serif !important;
    color: black !important;
    font-size: 13px !important;
    background-color: #f8f9fa;
}
```

### 🚫 **CO UNIKAĆ**
```css
/* ❌ NIE używać striped rows */
.table-striped /* USUNĄĆ */

/* ❌ UNIKAĆ alternating row colors */
.table > tbody > tr:nth-of-type(odd) > td {
    background-color: white !important; /* Force white */
}
```

### 🔘 **PRZYCISKI W TABELACH**
```css
/* ✅ STANDARD TABLE BUTTONS */
.btn-sm.btn-outline-secondary {
    font-family: 'TransformaSans', sans-serif !important;
    font-size: 12px !important;
}

/* ❌ UNIKAĆ */
.btn-outline-primary /* Za bardzo wyróżnia się */
```

## 🖥️ **IMPLEMENTACJA W PRAKTYCE**

### 📄 **HTML Structure**
```html
<!-- ✅ GOOD: Bez table-striped -->
<table class="table mb-0" id="dataTable">
    <thead>
        <tr>
            <th style="font-family: 'TransformaSans', sans-serif !important; font-size: 14px;">Nagłówek</th>
        </tr>
    </thead>
    <tbody id="tableBody">
        <!-- Zawartość generowana przez JS -->
    </tbody>
</table>
```

### 📜 **JavaScript Implementation**
```javascript
// ✅ PROPER TABLE ROW STYLING
const nipCell = `<td style="font-family: 'TransformaSans', sans-serif !important; color: black !important; font-size: 13px;"><code style="font-family: 'TransformaSans', sans-serif !important; color: black !important; font-size: 13px;">${data.nip}</code></td>`;

const nameCell = `<td style="font-family: 'TransformaSans', sans-serif !important; color: black !important; font-size: 13px;">${data.nazwa}</td>`;

const actionButtons = `
    <div class="btn-group btn-group-sm">
        <button class="btn btn-sm btn-outline-secondary" onclick="editItem('${id}')" title="Edytuj" style="font-family: 'TransformaSans', sans-serif !important; font-size: 12px;">
            <i class="fas fa-edit"></i>
        </button>
    </div>
`;

const tableRow = `
    <tr style="border-bottom: 1px solid #dee2e6;">
        ${nipCell}
        ${nameCell}
        <td style="font-family: 'TransformaSans', sans-serif !important; font-size: 13px;">${actionButtons}</td>
    </tr>
`;
```

## 🎯 **TESTED IMPLEMENTATIONS**

### ✅ **BAZA AI TABLE (v1.45.22)**
- **File:** `templates/ai/dashboard_new_ui.html`
- **Status:** ✅ WORKING PERFECTLY
- **Features:**
  - Removed `table-striped` 
  - TransformaSans 13px black text throughout
  - Gray headers with green line
  - Secondary buttons consistent with system
  - No alternating row colors

### ✅ **TABELA ZAAWANSOWANA**
- **File:** `templates/tabela/tabela_zaawansowana.html`
- **CSS:** `static/css/table-elegant.css`
- **Status:** ✅ REFERENCE IMPLEMENTATION
- **Features:** Standard design pattern używany jako wzorzec

### ✅ **AJENCI TABLE**
- **File:** `templates/manage/ajenci_new_ui.html`
- **CSS:** `static/css/agent-manager.css` 
- **Status:** ✅ CONSISTENT WITH PATTERN

## 📋 **CHECKLIST - Nowa tabela**
Przy tworzeniu każdej nowej tabeli:

- [ ] ✅ Usunąć `table-striped` z class
- [ ] ✅ Nagłówki: gray background, green bottom border, TransformaSans 14px
- [ ] ✅ Zawartość: black text, TransformaSans 13px
- [ ] ✅ Code elementy: TransformaSans 13px, gray background
- [ ] ✅ Przyciski: `btn-sm btn-outline-secondary`, TransformaSans 12px
- [ ] ✅ Bez alternating row colors (force white background)
- [ ] ✅ Border bottom na każdym row: 1px solid #dee2e6
- [ ] ✅ Test na różnych rozdzielczościach

## 🔍 **DEBUGGING TIPS**

### 🔧 **CSS Override Issues**
```css
/* Jeśli style nie działają, użyj !important */
font-family: 'TransformaSans', sans-serif !important;
color: black !important;
font-size: 13px !important;
```

### 🚨 **Common Issues**
1. **Bootstrap overrides** - Zawsze użyj `!important` dla TransformaSans
2. **Striped rows** - Sprawdź czy nie ma `table-striped` w HTML
3. **Font loading** - Upewnij się że TransformaSans-Variable.ttf jest loaded
4. **Color inheritance** - Explicit `color: black !important` dla każdego td

---
**💾 Generated:** 2025-08-15  
**📝 Version:** Fakturnik v1.45.22  
**🔗 Reference:** BAZA AI table implementation