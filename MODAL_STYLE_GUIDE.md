# 🎨 FAKTURNIK MODAL STYLE GUIDE v1.46

## 📋 **Oficjalna Stylistyka Modali**

Ta dokumentacja opisuje standardową stylistykę modali w systemie Fakturnik, opartą na eleganckim designie z dashboard lokali.

## 🏗️ **Struktura Modala**

### **Header (Nagłówek)**
```html
<div class="modal-header" style="background: linear-gradient(135deg, #143134 0%, #1a4044 100%); color: white; border: none; padding: 1.5rem 2rem;">
    <div class="d-flex align-items-center">
        <div style="background: rgba(175, 209, 23, 0.2); width: 40px; height: 40px; border-radius: 8px; display: flex; align-items: center; justify-content: center; margin-right: 12px;">
            <i class="fas fa-edit" style="color: #AFD117; font-size: 18px;"></i>
        </div>
        <div>
            <h5 class="modal-title" style="font-family: 'TransformaSans', sans-serif; font-size: 16px; font-weight: 600; margin: 0;">
                Tytuł Modala
            </h5>
            <div style="font-size: 12px; opacity: 0.8; margin-top: 2px;">
                Podtytuł lub opis
            </div>
        </div>
    </div>
    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" style="filter: brightness(0) invert(1);"></button>
</div>
```

### **Body (Zawartość)**
```html
<div class="modal-body" style="padding: 2rem; background: #fafbfc;">
    <form id="formId">
        <!-- Sekcje z zawartością -->
    </form>
</div>
```

### **Sekcje Zawartości**
```html
<div class="section-group" style="background: white; padding: 1.5rem; border-radius: 8px; margin-bottom: 1.5rem; border-left: 4px solid #AFD117;">
    <h6 style="font-family: 'TransformaSans', sans-serif; color: #143134; font-size: 14px; font-weight: 600; margin-bottom: 1rem;">
        <i class="fas fa-icon me-2" style="color: #AFD117;"></i>Tytuł Sekcji
    </h6>
    <!-- Zawartość sekcji -->
</div>
```

## 🎨 **Kolory Sekcji**

| Sekcja | Kolor Border | Kolor Ikony | Przeznaczenie |
|--------|-------------|-------------|---------------|
| Podstawowe informacje | `#AFD117` (zielony) | `#AFD117` | Główne dane |
| Konfiguracja/Ustawienia | `#9995FA` (fioletowy) | `#9995FA` | Konfiguracje techniczne |
| Dodatkowe informacje | `#F4C1E9` (różowy) | `#F4C1E9` | Opcjonalne dane |
| Kontakt/Komunikacja | `#6563E3` (niebieski) | `#6563E3` | Dane kontaktowe |

## 💫 **Floating Labels**
```html
<div class="form-floating">
    <input type="text" class="form-control" id="fieldId" style="font-family: 'TransformaSans', sans-serif; font-size: 13px;">
    <label for="fieldId" style="font-family: 'TransformaSans', sans-serif; font-size: 12px;">Etykieta *</label>
</div>
```

## ℹ️ **Alert Boxes**
```html
<div class="alert" style="background: linear-gradient(45deg, #e3f2fd 0%, #f3e5f5 100%); border: 1px solid #e1bee7; border-radius: 6px; padding: 12px; margin: 0;">
    <div style="display: flex; align-items: center;">
        <i class="fas fa-info-circle" style="color: #9995FA; font-size: 14px; margin-right: 8px;"></i>
        <span style="font-family: 'TransformaSans', sans-serif; font-size: 11px; color: #143134;">
            Tekst informacyjny
        </span>
    </div>
</div>
```

## 🔧 **CSS Properties**

### **Główne właściwości:**
- **Font**: `TransformaSans, sans-serif`
- **Rozmiary fontów**: Title: 16px, Labels: 12px, Content: 13px, Info: 11px
- **Padding**: Modal body: 2rem, Sekcje: 1.5rem
- **Border radius**: Modal: 12px, Sekcje: 8px
- **Shadow**: `0 10px 30px rgba(0,0,0,0.2)`

### **Responsywność:**
- Modal: `modal-lg` (large)
- Grid: Bootstrap `col-md-*` classes
- Minimum breakpoint: 768px

## ✨ **Ikony**

| Kontekst | Ikona | Klasa FontAwesome |
|----------|-------|-------------------|
| Edytowanie | ✏️ | `fas fa-edit` |
| Dodawanie | ➕ | `fas fa-plus` |
| Informacje | ℹ️ | `fas fa-info-circle` |
| Konfiguracja | 🔧 | `fas fa-cog` |
| Kontakt | 📧 | `fas fa-envelope` |
| Lokalizacja | 📍 | `fas fa-map-marker-alt` |
| Osoba | 👤 | `fas fa-user` |

## 🎯 **Przykład Zastosowania**

Zobacz implementację w:
- `templates/lokale/dashboard.html` (linie 200-300)
- Sekcje: Informacje podstawowe, Konfiguracja sal, Dodatkowe informacje

---

**📝 Notatka:** Zawsze używaj tej stylistyki dla nowych modali w systemie Fakturnik. Konsystencja wizualna jest kluczowa dla UX.