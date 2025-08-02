# 🎛️ PLAN SYSTEMU ZARZĄDZANIA UPRAWNIENIAMI - UI

## 🎯 WIZJA: Checkboxes dla wszystkich funkcji

### 📋 DOSTĘPNE FUNKCJONALNOŚCI W SYSTEMIE

#### 📄 **FAKTURY & UPLOAD**
- [ ] `upload_invoices` - Upload nowych faktur
- [ ] `view_all_invoices` - Przeglądanie wszystkich faktur  
- [ ] `view_own_invoices` - Przeglądanie tylko swoich faktur (agents)
- [ ] `edit_invoices` - Edycja faktur
- [ ] `delete_invoices` - Usuwanie faktur
- [ ] `export_invoices` - Eksport faktur (CSV, Excel)

#### 💰 **ROZLICZENIA & BILANSE** 
- [ ] `view_all_bilanse` - Wszystkie rozliczenia (admin/centrala)
- [ ] `view_own_bilanse` - Własne rozliczenia (agent)
- [ ] `manage_bilanse` - Edycja rozliczeń
- [ ] `export_bilanse` - Eksport rozliczeń
- [ ] `manual_corrections` - Ręczne poprawki bilansów
- [ ] `recalculate_bilanse` - Przeliczanie bilansów

#### 📊 **PRZYCHODY & IMPORT**
- [ ] `import_revenues_csv` - Import przychodów z CSV
- [ ] `view_revenues` - Przeglądanie przychodów
- [ ] `edit_revenues` - Edycja przychodów
- [ ] `delete_revenues` - Usuwanie przychodów

#### 👥 **AJENCI**
- [ ] `view_all_agents` - Lista wszystkich ajentów
- [ ] `add_agents` - Dodawanie ajentów
- [ ] `edit_agents` - Edycja ajentów  
- [ ] `delete_agents` - Usuwanie ajentów
- [ ] `manage_agent_locations` - Zarządzanie lokalami ajentów
- [ ] `manage_business_units` - Zarządzanie business units

#### 🏢 **LOKALE & KATEGORIE**
- [ ] `view_locations` - Przeglądanie lokali
- [ ] `add_locations` - Dodawanie lokali
- [ ] `edit_locations` - Edycja lokali
- [ ] `delete_locations` - Usuwanie lokali
- [ ] `view_categories` - Przeglądanie kategorii
- [ ] `manage_categories` - Zarządzanie kategoriami

#### 🔧 **ADMINISTRACJA**
- [ ] `manage_users` - Zarządzanie użytkownikami
- [ ] `view_settings` - Przeglądanie ustawień
- [ ] `manage_settings` - Zarządzanie ustawieniami
- [ ] `view_statistics` - Statystyki systemu
- [ ] `system_backup` - Tworzenie kopii zapasowych

#### 🤖 **BAZA AI & ZAAWANSOWANE**
- [ ] `view_ai_database` - Przeglądanie bazy AI
- [ ] `manage_ai_database` - Zarządzanie bazą AI
- [ ] `advanced_table` - Dostęp do zaawansowanej tabeli
- [ ] `google_sheets_integration` - Integracja Google Sheets
- [ ] `email_notifications` - Powiadomienia email

## 🎨 MOCKUP UI

### Template: `templates/manage_user_permissions.html`
```html
<div class="permissions-manager">
    <h3>🔐 Uprawnienia użytkownika: {{ user.username }}</h3>
    
    <!-- Role-based permissions (read-only) -->
    <div class="role-permissions">
        <h4>📋 Uprawnienia z roli: {{ user.role }}</h4>
        <div class="permission-group readonly">
            {% for perm in role_permissions %}
            <label class="permission-item disabled">
                <input type="checkbox" checked disabled>
                <span class="permission-name">{{ perm }}</span>
                <span class="permission-desc">{{ permission_descriptions[perm] }}</span>
            </label>
            {% endfor %}
        </div>
    </div>
    
    <!-- Custom permissions (editable) -->
    <div class="custom-permissions">
        <h4>➕ Dodatkowe uprawnienia</h4>
        
        {% for category, perms in available_permissions.items() %}
        <div class="permission-category">
            <h5>{{ category_icons[category] }} {{ category }}</h5>
            
            {% for perm in perms %}
            <label class="permission-item">
                <input type="checkbox" 
                       name="custom_permissions" 
                       value="{{ perm.code }}"
                       {{ 'checked' if perm.code in user.custom_permissions }}>
                <span class="permission-name">{{ perm.name }}</span>
                <span class="permission-desc">{{ perm.description }}</span>
            </label>
            {% endfor %}
        </div>
        {% endfor %}
    </div>
    
    <!-- Quick role templates -->
    <div class="role-templates">
        <h4>⚡ Szybkie szablony</h4>
        <button type="button" onclick="applyTemplate('agent_full')">
            👤 Pełny Agent (bilanse + upload)
        </button>
        <button type="button" onclick="applyTemplate('centrala_viewer')">
            🏢 Centrala (tylko odczyt)
        </button>
        <button type="button" onclick="applyTemplate('admin_assistant')">
            🔧 Asystent Admin (bez usuwania)
        </button>
    </div>
</div>
```

## 🔧 IMPLEMENTACJA BACKEND

### 1. **Rozszerz AuthManager**
```python
# auth/auth_manager.py

class AuthManager:
    
    @staticmethod
    def get_all_available_permissions():
        """Zwraca wszystkie dostępne uprawnienia pogrupowane"""
        return {
            'Faktury & Upload': [
                {'code': 'upload_invoices', 'name': 'Upload faktur', 'description': 'Wgrywanie nowych faktur'},
                {'code': 'view_all_invoices', 'name': 'Wszystkie faktury', 'description': 'Przeglądanie wszystkich faktur'},
                {'code': 'edit_invoices', 'name': 'Edycja faktur', 'description': 'Modyfikacja istniejących faktur'},
                # ... więcej
            ],
            'Rozliczenia & Bilanse': [
                {'code': 'view_all_bilanse', 'name': 'Wszystkie bilanse', 'description': 'Dostęp do rozliczeń wszystkich ajentów'},
                {'code': 'view_own_bilanse', 'name': 'Własne bilanse', 'description': 'Tylko swoje rozliczenia'},
                # ... więcej  
            ],
            # ... więcej kategorii
        }
    
    def set_custom_permissions(self, username, permissions_list):
        """Ustawia listę custom permissions dla użytkownika"""
        users = self._load_users()
        if username in users:
            users[username]['custom_permissions'] = permissions_list
            return self._save_users(users)
        return False
    
    def has_any_permission(self, username, permissions_list):  
        """Sprawdza czy user ma którekolwiek z uprawnień z listy"""
        user_perms = self.get_user_all_permissions(username)
        return any(perm in user_perms for perm in permissions_list)
```

### 2. **Nowy Route w Manage**
```python
# blueprints/manage.py

@manage_bp.route('/users/<username>/permissions', methods=['GET', 'POST'])
def manage_user_permissions(username):
    """UI do zarządzania uprawnieniami użytkownika"""
    if not g.get('user') or g.user.get('role') != 'admin':
        flash('Brak uprawnień', 'danger')
        return redirect(url_for('manage.users_list'))
    
    auth = current_app.auth_manager
    user = auth.get_user(username)
    
    if request.method == 'POST':
        custom_perms = request.form.getlist('custom_permissions')
        success = auth.set_custom_permissions(username, custom_perms)
        
        if success:
            flash(f'Zaktualizowano uprawnienia dla {username}', 'success')
        else:
            flash('Błąd podczas zapisywania uprawnień', 'danger')
            
        return redirect(url_for('manage.users_list'))
    
    # GET - show form
    available_perms = AuthManager.get_all_available_permissions()
    role_perms = auth._get_default_permissions(user['role'])
    
    return render_template('manage_user_permissions.html',
                         user=user,
                         available_permissions=available_perms,
                         role_permissions=role_perms)
```

### 3. **Permission Decorators Enhancement**
```python
# Zastąp w całym kodzie:
# if g.user.get('role') not in ['admin']:

# Na:
@current_app.auth_manager.permission_required('manage_users')
def some_function():
    # function logic
```

## 📅 IMPLEMENTACJA TIMELINE

### 🔥 **PHASE 1** (2-3 dni):
1. ✅ Zdefiniuj wszystkie permissions w AuthManager
2. ✅ Stwórz template UI z checkboxami  
3. ✅ Implementuj routes do zarządzania permissions
4. ✅ Dodaj link w manage_users.html

### ⚡ **PHASE 2** (2-3 dni):
5. ✅ Zastąp role-based przez permission-based w krytycznych miejscach
6. ✅ Dodaj templates dla ról (quick apply)
7. ✅ Test wszystkich funkcjonalności

### 🎨 **PHASE 3** (po 14.08):
8. ✅ Advanced UI (drag&drop, search permissions)
9. ✅ Permission inheritance (grupy uprawnień)
10. ✅ Audit log (kto co zmieniał)

## 💡 PRZYKŁAD UŻYCIA

**Admin tworzy Ajenta:**
1. Role: `agent` (automatyczne: `view_own_invoices`, `add_invoices`)
2. ➕ Dodatkowo zaznacza: `view_own_bilanse`, `upload_invoices`, `export_bilanse`
3. 💾 Zapisuje - agent ma teraz 5 uprawnień total

**Centrala potrzebuje więcej dostępu:**
1. Role: `centrala` (automatyczne: widok wszystkich faktur)  
2. ➕ Admin dodaje: `manage_bilanse`, `manual_corrections`
3. 🚫 Ale NIE daje: `delete_invoices`, `manage_users`

## 🎯 KORZYŚCI

1. **Elastyczność** - dokładnie dostosuj uprawnienia
2. **Bezpieczeństwo** - zasada minimalnych uprawnień  
3. **Audit** - jasne kto co może robić
4. **Szybkość** - templates dla typowych ról
5. **Przejrzystość** - wizualne zarządzanie

---
**Status**: 📋 Gotowy do implementacji  
**Priorytet**: Średni (po naprawach krytycznych)  
**Effort**: ~5 dni pracy