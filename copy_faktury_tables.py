#\!/usr/bin/env python3
"""
Kopiowanie tabel faktur do nowej bazy danych
"""
import sqlite3
import shutil
from datetime import datetime

def copy_faktury_tables():
    print("📋 KOPIOWANIE TABEL FAKTUR DO NOWEJ BAZY")
    print("="*50)
    
    # 1. Backup starej bazy
    backup_name = f'data/fakturnik_backup_before_copy_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
    shutil.copy('data/fakturnik.db', backup_name)
    print(f"🔒 Backup utworzony: {backup_name}")
    
    # 2. Połącz z obiema bazami
    conn_old = sqlite3.connect('data/fakturnik.db')
    conn_new = sqlite3.connect('data/fakturnik_v2.db')
    
    cursor_old = conn_old.cursor()
    cursor_new = conn_new.cursor()
    
    # 3. Sprawdź co mamy w starej bazie
    cursor_old.execute("SELECT name FROM sqlite_master WHERE type='table'")
    old_tables = [row[0] for row in cursor_old.fetchall()]
    print(f"📊 Tabele w starej bazie: {len(old_tables)}")
    
    # 4. Tabele do skopiowania
    tables_to_copy = [
        'faktury',
        'faktury_historia', 
        'notifications',
        'invoice_permissions'
    ]
    
    copied_tables = []
    for table_name in tables_to_copy:
        if table_name in old_tables:
            try:
                # Sprawdź ile rekordów
                cursor_old.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor_old.fetchone()[0]
                
                if count > 0:
                    # Pobierz strukturę tabeli
                    cursor_old.execute(f"SELECT sql FROM sqlite_master WHERE name='{table_name}'")
                    create_sql = cursor_old.fetchone()[0]
                    
                    # Usuń tabelę z nowej bazy jeśli istnieje
                    cursor_new.execute(f"DROP TABLE IF EXISTS {table_name}")
                    
                    # Utwórz tabelę w nowej bazie
                    cursor_new.execute(create_sql)
                    
                    # Skopiuj dane
                    cursor_old.execute(f"SELECT * FROM {table_name}")
                    rows = cursor_old.fetchall()
                    
                    # Pobierz nazwy kolumn
                    cursor_old.execute(f"PRAGMA table_info({table_name})")
                    columns_info = cursor_old.fetchall()
                    column_names = [col[1] for col in columns_info]
                    
                    # Wstaw dane
                    placeholders = ','.join(['?' for _ in column_names])
                    cursor_new.execute(f"DELETE FROM {table_name}")  # Wyczyść jeśli były dane
                    cursor_new.executemany(f"INSERT INTO {table_name} VALUES ({placeholders})", rows)
                    
                    print(f"✅ {table_name}: {count} rekordów skopiowanych")
                    copied_tables.append(table_name)
                else:
                    print(f"⚠️ {table_name}: pusta tabela, pomijam")
                    
            except Exception as e:
                print(f"❌ Błąd kopiowania {table_name}: {e}")
        else:
            print(f"⚠️ {table_name}: nie istnieje w starej bazie")
    
    # 5. Commit changes
    conn_new.commit()
    
    # 6. Weryfikacja
    print(f"\n📊 WERYFIKACJA:")
    for table_name in copied_tables:
        cursor_new.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor_new.fetchone()[0]
        print(f"├── {table_name}: {count} rekordów w nowej bazie")
    
    # 7. Sprawdź wszystkie tabele w nowej bazie
    cursor_new.execute("SELECT name FROM sqlite_master WHERE type='table'")
    new_tables = [row[0] for row in cursor_new.fetchall()]
    print(f"\n🗄️ Wszystkie tabele w fakturnik_v2.db: {len(new_tables)}")
    for table in sorted(new_tables):
        cursor_new.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor_new.fetchone()[0]
        print(f"├── {table}: {count} rekordów")
    
    conn_old.close()
    conn_new.close()
    
    print(f"\n✅ KOPIOWANIE ZAKOŃCZONE\!")
    print(f"📍 Nowa kompletna baza: data/fakturnik_v2.db")
    print(f"🔒 Backup: {backup_name}")
    
    return True

if __name__ == '__main__':
    if copy_faktury_tables():
        print("🎉 Sukces\!")
    else:
        print("❌ Błąd\!")
