# 🚀 GitHub Auto-Deploy Setup - Fakturnik v1.46

Automatyczny system deploy z GitHub na serwer produkcyjny.

## 📋 Przygotowane skrypty:

### 1. `scripts/github-auto-deploy.sh`
**Główny skrypt deploy** - wykonuje się po push do GitHub:
- ✅ Tworzy backup przed deploy
- ✅ Pobiera najnowszy kod z GitHub  
- ✅ Chroni bazy danych (exclude data/)
- ✅ Restartuje aplikację Flask
- ✅ Weryfikuje czy deploy się udał
- ✅ Czyści stare backupy

### 2. `scripts/setup-github-webhook.sh`  
**Konfiguracja webhook** - jednorazowe uruchomienie na serwerze:
- ✅ Instaluje webhook service
- ✅ Konfiguruje nginx proxy
- ✅ Tworzy systemd service
- ✅ Pokazuje instrukcje konfiguracji GitHub

## 🔧 **INSTALACJA - 3 kroki:**

### **KROK 1: Na serwerze**
```bash
# Skopiuj skrypty na serwer
scp scripts/*.sh root@134.122.80.166:/opt/faktury-app/scripts/

# Uruchom setup (jednorazowo)  
ssh root@134.122.80.166
cd /opt/faktury-app
chmod +x scripts/*.sh
./scripts/setup-github-webhook.sh
```

### **KROK 2: W GitHub**
1. Idź na https://github.com/phuArtyz/fakturnik-v146/settings/hooks
2. Kliknij **Add webhook**
3. Wpisz:
   - **Payload URL:** `http://webhook.fakturnik.artyz.pl/hooks/fakturnik-deploy`
   - **Content type:** `application/json` 
   - **Secret:** `fakturnik_deploy_webhook_2025`
   - **Events:** `Just the push event`
   - **Active:** ✅

### **KROK 3: Test**
```bash
# Lokalnie - test auto-deploy
git add .
git commit -m "Test auto-deploy"
git push origin main

# Sprawdź logi na serwerze
ssh root@134.122.80.166 "tail -f /opt/faktury-app/deploy.log"
```

## 🔄 **WORKFLOW PO INSTALACJI:**

```
LOKALNE ZMIANY → git commit → git push → AUTO-DEPLOY NA SERWER
     ↓              ↓           ↓              ↓
  Edytujesz    Zapisujesz    GitHub      Serwer się  
    kod         wersję      webhook     aktualizuje
```

## ✅ **KORZYŚCI:**

1. **Zero manual deploy** - push i gotowe
2. **Automatyczne backupy** - przed każdym deploy
3. **Bezpieczne** - bazy danych chronione  
4. **Szybkie rollback** - z backupów
5. **Logi wszystkich deploy** - w `/opt/faktury-app/deploy.log`

## 🎯 **DLA BILANSÓW JUTRO:**

Po instalacji wystarczy:
```bash
# Poprawki lokalne
git add .
git commit -m "Poprawka dla bilansów"  
git push origin main
# AUTOMATYCZNY DEPLOY! 🚀
```

System będzie gotowy na bilanse jutro!