# Fakturnik - Wzorce szablonów i tabel

## 🎨 Wzorzec tabeli danych (na podstawie users.html)

### CSS dla kompaktowych tabel:
```css
.table-container {
    background: #ffffff;
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 2px 10px rgba(0,0,0,0.08);
}

.data-table {
    width: 100%;
    border-collapse: collapse;
}

.data-table th {
    background: #f8f9fa;
    padding: 8px 12px;
    text-align: left;
    font-weight: 600;
    color: #2d3436;
    border-bottom: 2px solid #e9ecef;
    font-size: 13px;
}

.data-table td {
    padding: 8px 12px;
    border-bottom: 1px solid #e9ecef;
    font-size: 13px;
}

.data-table tr:hover {
    background: #f8f9fa;
}

/* Badge'y dla statusów */
.status-badge {
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 500;
    text-transform: uppercase;
}

.status-active {
    background: #d4edda;
    color: #155724;
}

.status-inactive {
    background: #f8d7da;
    color: #721c24;
}

/* Badge'y dla ról */
.role-badge {
    padding: 4px 12px;
    border-radius: 4px;
    font-size: 12px;
    font-weight: 500;
}

.role-admin {
    background: #AFD117;
    color: white;
}

.role-user {
    background: #6c757d;
    color: white;
}

/* Akcje - ikony zamiast przycisków */
.btn-action {
    padding: 8px;
    margin: 0 3px;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-size: 14px;
    text-decoration: none;
    display: inline-block;
    width: 32px;
    height: 32px;
    text-align: center;
    line-height: 16px;
}

.btn-edit {
    background: #007bff;
    color: white;
}

.btn-edit:hover {
    background: #0056b3;
}

.btn-delete {
    background: #dc3545;
    color: white;
}

.btn-delete:hover {
    background: #c82333;
}
```

### HTML struktura tabeli:
```html
<div class="table-container">
    <table class="data-table">
        <thead>
            <tr>
                <th>Kolumna 1</th>
                <th>Kolumna 2</th>
                <th>Status</th>
                <th>Akcje</th>
            </tr>
        </thead>
        <tbody id="tableBody">
            <!-- Dane ładowane przez JavaScript -->
        </tbody>
    </table>
</div>
```

### JavaScript wzorzec ładowania danych:
```javascript
function loadData() {
    const tbody = document.getElementById('tableBody');
    tbody.innerHTML = `
        <tr>
            <td colspan="X" style="text-align: center; padding: 40px; color: #6c757d;">
                <i class="fas fa-spinner fa-spin fa-2x" style="margin-bottom: 15px;"></i><br>
                Ładowanie danych...
            </td>
        </tr>
    `;
    
    fetch('/api/endpoint')
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="X" style="text-align: center; padding: 40px; color: #dc3545;">
                            <i class="fas fa-exclamation-triangle fa-2x" style="margin-bottom: 15px;"></i><br>
                            Błąd: ${data.error}
                        </td>
                    </tr>
                `;
                return;
            }
            
            tbody.innerHTML = data.items.map(item => `
                <tr>
                    <td><strong>${item.name}</strong></td>
                    <td>${item.value}</td>
                    <td><span class="status-badge status-${item.active ? 'active' : 'inactive'}">${item.active ? 'Aktywny' : 'Nieaktywny'}</span></td>
                    <td>
                        <button class="btn-action btn-edit" onclick="editItem('${item.id}')" title="Edytuj">
                            <i class="fas fa-edit"></i>
                        </button>
                        <button class="btn-action btn-delete" onclick="deleteItem('${item.id}')" title="Usuń">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                </tr>
            `).join('');
        })
        .catch(error => {
            tbody.innerHTML = `
                <tr>
                    <td colspan="X" style="text-align: center; padding: 40px; color: #dc3545;">
                        <i class="fas fa-exclamation-triangle fa-2x" style="margin-bottom: 15px;"></i><br>
                        Błąd połączenia z serwerem
                    </td>
                </tr>
            `;
        });
}
```

## 📄 Wzorzec nowej podstrony

### 1. Struktura pliku template (np. categories.html):
```html
{% extends "base.html" %}

{% block title %}Fakturnik - Kategorie{% endblock %}
{% block header_title %}📂 Kategorie{% endblock %}

{% block header_actions %}
<button class="google-btn" onclick="showAddModal()" style="background: #AFD117; color: white; border-color: #AFD117;">
    <i class="fas fa-plus"></i> Dodaj kategorię
</button>
{% endblock %}

{% block extra_css %}
<style>
/* Tutaj CSS specyficzny dla strony */
</style>
{% endblock %}

{% block extra_js %}
<script>
// Tutaj JavaScript specyficzny dla strony
document.addEventListener('DOMContentLoaded', loadData);
</script>
{% endblock %}

{% block content %}
<div class="main-content">
    <!-- Tutaj zawartość strony -->
</div>
{% endblock %}
```

### 2. Route w app.py:
```python
@app.route('/categories')
@app.auth_manager.login_required
@app.auth_manager.role_required('admin')  # Jeśli tylko dla adminów
def categories():
    """Categories page"""
    from flask import render_template
    return render_template('categories.html')

@app.route('/api/categories')
@app.auth_manager.login_required
@app.auth_manager.role_required('admin')
def api_categories():
    """API endpoint for categories"""
    from flask import jsonify
    try:
        # Logika pobierania danych
        return jsonify({'categories': categories_list})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
```

### 3. Link w sidebar.html:
```html
<div class="nav-item">
    <a href="/categories" class="nav-link {{ 'active' if request.endpoint == 'categories' }}">
        <i class="fas fa-tags"></i>
        <span class="nav-text">Kategorie</span>
    </a>
</div>
```

## 🎯 Standardy UI

### Kolory brand:
- **Zielony główny**: #AFD117
- **Zielony ciemny**: #A9C81E
- **Tło główne**: #143134
- **Tło jasne**: #f8f9fa

### Font:
- **Główny**: TransformaSans-Variable.ttf (Artyz brand font)
- **Ikony**: Font Awesome 6 Free (wymuszony dla elementów `<i>`)

### Przyciski:
- **Główny**: `.google-btn` z background #AFD117
- **Akcje w tabeli**: Kwadratowe 32x32px z ikonami
- **Hover states**: Zawsze ciemniejszy odcień

### Modals:
- **Overlay**: `rgba(0,0,0,0.5)`
- **Content**: Białe tło, border-radius 10px
- **Actions**: Flex justify-end z gap 10px

## ✅ Checklist nowej strony:

1. [ ] Template dziedziczy z `base.html`
2. [ ] Ma własny `block title` i `block header_title`
3. [ ] Ma przycisk w `block header_actions` jeśli potrzebny
4. [ ] CSS w `block extra_css`
5. [ ] JavaScript w `block extra_js`
6. [ ] Route w app.py z odpowiednimi decoratorami
7. [ ] API endpoint jeśli potrzebny
8. [ ] Link w sidebar.html z prawidłowym endpoint
9. [ ] Font TransformaSans działa poprawnie
10. [ ] Ikony Font Awesome działają poprawnie

## 🔐 Kontrola dostępu:

### Role systemowe:
- **admin**: Pełny dostęp (zarządzanie użytkownikami, kategoriami, lokalami)
- **user**: Podstawowy dostęp (tylko upload i podgląd)
- **centrala**: Dostęp jak user + dodatkowe uprawnienia

### Decoratory:
```python
@app.auth_manager.login_required  # Wymaga logowania
@app.auth_manager.role_required('admin')  # Wymaga roli admin
@app.auth_manager.role_required('admin', 'centrala')  # Wymaga jednej z ról
```