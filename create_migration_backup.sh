#\!/bin/bash
# Kompletna kopia bezpieczeństwa przed migracją na bazę danych
BACKUP_DIR="backups/migration_backup_20250804_221005"
mkdir -p $BACKUP_DIR

echo "🔒 Tworzenie kompletnej kopii bezpieczeństwa..."

# 1. Wszystkie pliki JSON
echo "📄 Kopiowanie plików JSON..."
cp system_memory.json $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak system_memory.json"
cp fakturnik.json $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak fakturnik.json" 
cp monthly_balances.json $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak monthly_balances.json"
cp revenue_entries.json $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak revenue_entries.json"
cp agent_invoices.json $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak agent_invoices.json"
cp kontrahenci_baza.json $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak kontrahenci_baza.json"
cp uploads/dropzone_processed.json $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak dropzone cache"

# 2. Folder data/
echo "🗂️ Kopiowanie folderu data/..."
cp -r data/ $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak folderu data"

# 3. Baza SQLite
echo "🗄️ Kopiowanie baz danych..."
cp data/fakturnik.db $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak fakturnik.db"
cp data/dropzone_tracking.db $BACKUP_DIR/ 2>/dev/null || echo "⚠️ Brak dropzone_tracking.db"

# 4. Kod (dla pewności)
echo "💻 Kopiowanie kodu..."
tar -czf $BACKUP_DIR/code_backup.tar.gz *.py blueprints/ services/ templates/ static/ config/ 2>/dev/null

# 5. Sprawdzenie integralności
echo "✅ Weryfikacja kopii..."
ls -la $BACKUP_DIR/
du -sh $BACKUP_DIR/

echo "🎯 Kopia bezpieczeństwa gotowa: $BACKUP_DIR"
echo "📍 Ścieżka pełna: /opt/faktury-app/$BACKUP_DIR"
