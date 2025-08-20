# 🚨🚨🚨 CRITICAL DATABASE PROTECTION RULES 🚨🚨🚨

## ABSOLUTNE ZAKAZY - NIGDY NIE RÓB TEGO:

### ❌ NIGDY NIE KOPIUJ LOKALNEJ BAZY NA PRODUKCJĘ:
```bash
# ❌❌❌ ZABRONIONE - SPOWODUJE UTRATĘ DANYCH ❌❌❌
scp data/fakturnik.db root@server:/opt/faktury-app/data/  # NIE!
rsync -avz . root@server:/opt/faktury-app/  # NIE BEZ EXCLUDE!
```

### ✅ ZAWSZE UŻYWAJ EXCLUDE DLA BAZ DANYCH:
```bash
# ✅ JEDYNY BEZPIECZNY SPOSÓB DEPLOY:
rsync -avz \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude '.git' \
  --exclude 'data/' \           # KRYTYCZNE!
  --exclude '*.db' \             # KRYTYCZNE!
  --exclude '*.json' \           # KRYTYCZNE!
  --exclude 'logs/' \
  . root@134.122.80.166:/opt/faktury-app/
```

## 🛡️ ZABEZPIECZENIA SYSTEMOWE DO WDROŻENIA:

### 1. READ-ONLY PERMISSIONS NA PRODUKCJI:
```bash
# Na serwerze produkcyjnym:
chmod 644 /opt/faktury-app/data/fakturnik.db  # Read dla app, no write z zewnątrz
chattr +i /opt/faktury-app/data/*.json        # Immutable flag - chroni przed przypadkowym nadpisaniem
```

### 2. BACKUP PRZED KAŻDYM DEPLOYEM:
```bash
# Automatyczny backup w safe-deploy.sh:
BACKUP_NAME="backup-$(date +%Y%m%d-%H%M%S).db"
cp data/fakturnik.db data/$BACKUP_NAME
echo "✅ Backup utworzony: $BACKUP_NAME"
```

### 3. WERYFIKACJA PO DEPLOY:
```bash
# Sprawdź licznik faktur przed i po:
BEFORE=$(sqlite3 data/fakturnik.db "SELECT COUNT(*) FROM faktury")
# ... deploy ...
AFTER=$(sqlite3 data/fakturnik.db "SELECT COUNT(*) FROM faktury")
if [ $AFTER -lt $BEFORE ]; then
  echo "🚨 ALERT: Utrata danych! Było: $BEFORE, Jest: $AFTER"
  # Automatyczne przywrócenie z backup
fi
```

## 📝 DEPLOY CHECKLIST:

- [ ] **NIGDY** nie kopiuj data/ directory
- [ ] **ZAWSZE** używaj --exclude 'data/' w rsync
- [ ] **ZAWSZE** używaj --exclude '*.db'
- [ ] **ZAWSZE** używaj --exclude '*.json'
- [ ] **PRZED** deployem: backup bazy
- [ ] **PO** deploy: weryfikuj licznik faktur

## 🔴 CZERWONE FLAGI - GDY TO WIDZISZ, STOP!

1. Komenda zawiera: `scp.*fakturnik.db`
2. Rsync bez `--exclude 'data/'`
3. Kopiowanie plików .json na produkcję
4. Jakiekolwiek `cp` lub `mv` baz danych

## ⚡ QUICK SAFE DEPLOY:

```bash
# Alias do ~/.bashrc lub ~/.zshrc:
alias safe-deploy='rsync -avz --exclude "__pycache__" --exclude "*.pyc" --exclude ".git" --exclude "data/" --exclude "*.db" --exclude "*.json" --exclude "logs/" . root@134.122.80.166:/opt/faktury-app/'
```

## 🚨 PAMIĘTAJ:
**PRODUKCYJNA BAZA = ŚWIĘTA**
**NIGDY JEJ NIE NADPISUJ**
**ZAWSZE EXCLUDE W RSYNC**