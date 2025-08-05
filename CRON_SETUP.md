# 🕐 CRON SETUP - Automatyczne dropzone co 15 minut

## Setup na serwerze produkcyjnym

### 1. Dodaj cron job dla root użytkownika:
```bash
sudo crontab -e
```

### 2. Dodaj linię:
```bash
# Dropzone automatyczne sprawdzanie co 15 minut
*/15 * * * * cd /opt/faktury-app && /opt/faktury-app/venv/bin/python /opt/faktury-app/scripts/auto_dropzone.py >> /var/log/faktury-dropzone.log 2>&1
```

### 3. Stwórz folder logs:
```bash
sudo mkdir -p /opt/faktury-app/logs
sudo chown root:root /opt/faktury-app/logs
sudo chmod 755 /opt/faktury-app/logs
```

### 4. Test ręczny:
```bash
cd /opt/faktury-app
/opt/faktury-app/venv/bin/python /opt/faktury-app/scripts/auto_dropzone.py
```

### 5. Sprawdź logi:
```bash
tail -f /var/log/faktury-dropzone.log
tail -f /opt/faktury-app/logs/auto_dropzone.log
```

## Co się dzieje automatycznie:

**Co 15 minut system:**
1. 📥 Skanuje inbox za nowymi plikami (ostatnie 24h)
2. 🔄 Przetwarza każdy nowy plik: OCR + AI
3. 📁 Przenosi do processing folder 
4. 📋 Tworzy sesję dla unified editor
5. 📝 Loguje wyniki

**Użytkownik:**
1. 🌐 Wchodzi na `/dropzone-test` 
2. 👀 Widzi statystyki folderów
3. 🔄 Może kliknąć "Sprawdź nowe" dla instant check
4. ✏️ Klika "Edytuj" aby poprawić dane
5. 💾 Zapisuje → plik przenoszony do głównego folderu

## Monitoring:

### Sprawdź czy cron działa:
```bash
sudo systemctl status cron
grep -i cron /var/log/syslog | tail -5
```

### Sprawdź logi dropzone:
```bash
tail -20 /var/log/faktury-dropzone.log
```

### Lista aktywnych cron jobs:
```bash
sudo crontab -l
```

---
*Setup: 2025-08-03 - Automatyczne dropzone co 15 minut*