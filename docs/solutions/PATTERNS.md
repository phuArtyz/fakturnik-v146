# Fakturnik - Wzorce i Architektura

## 🗄️ Database Migration Pattern

**Wzorzec:** JSON → SQLite migration z wrapper
**Implementacja:**
1. Nowa klasa SystemMemoryDB 
2. Wrapper dla backward compatibility
3. Stopniowa migracja endpoints

**Przykład:**
```python
# Stary kod
with open('system_memory.json') as f: data = json.load(f)

# Nowy kod  
from services.system_memory_wrapper import get_system_memory
sm = get_system_memory()
```

## 🔄 API Endpoint Pattern

**Struktura:** Blueprint-based routing
**Lokalizacja:** blueprints/
**Format response:**
```python
return jsonify({
    'success': True,
    'files': data,
    'count': len(data)  # Pamiętać o count dla frontend\!
})
```

## 🐛 Debug Pattern

**1. SSH troubleshooting:**
- Test z różnych sieci  
- Sprawdź systemctl status
- tail -f /var/log/faktury-error.log

**2. JavaScript issues:**
- F12 → Console + Network tab
- Sprawdź API response structure  
- console.log dla debug

**3. Database issues:**
- Test komponenty osobno
- python3 -c "from services.X import Y"

## 🚀 Deployment Pattern

**1. Backup zawsze przed zmianami**
**2. Restart po zmianach w Python**  
**3. Reload nginx po zmianach static**
**4. Test na localhost:5000 przed production**
EOF < /dev/null