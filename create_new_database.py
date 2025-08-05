#\!/usr/bin/env python3
"""
Tworzenie nowej struktury bazy danych
"""
import sqlite3
import os
from datetime import datetime

def create_new_database():
    print("🗄️ TWORZENIE NOWEJ STRUKTURY BAZY DANYCH")
    print("="*50)
    
    # Utwórz nową bazę lub użyj istniejącej
    db_path = 'data/fakturnik_v2.db'
    
    # Backup starej bazy jeśli istnieje
    if os.path.exists(db_path):
        backup_path = f'{db_path}.backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
        os.rename(db_path, backup_path)
        print(f"📦 Backup starej bazy: {backup_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 1. USERS - nowa struktura z rolami
    print("👤 Tworzenie tabeli users...")
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE,
            full_name TEXT,
            role TEXT DEFAULT 'viewer', -- admin/manager/agent/viewer
            permissions TEXT, -- JSON array dodatkowch uprawnień
            active BOOLEAN DEFAULT 1,
            last_login TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 2. AGENTS (ajenci)
    print("👥 Tworzenie tabeli agents...")
    cursor.execute('''
        CREATE TABLE agents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT UNIQUE,
            phone TEXT,
            city TEXT,
            address TEXT,
            active BOOLEAN DEFAULT 1,
            billing_mode TEXT DEFAULT 'separate',
            user_id INTEGER, -- powiązanie z kontem użytkownika
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # 3. LOCATIONS (lokale)
    print("🏢 Tworzenie tabeli locations...")
    cursor.execute('''
        CREATE TABLE locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            address TEXT,
            city TEXT,
            rooms_count INTEGER DEFAULT 0,
            active BOOLEAN DEFAULT 1,
            manager_name TEXT,
            manager_phone TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 4. CATEGORIES (kategorie kosztów)
    print("📁 Tworzenie tabeli categories...")
    cursor.execute('''
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            cost_type TEXT DEFAULT 'Zmienny', -- Stały/Zmienny
            multiplier REAL DEFAULT 1.0,
            description TEXT,
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 5. AGENT_LOCATIONS (który agent obsługuje które lokale)
    print("🔗 Tworzenie tabeli agent_locations...")
    cursor.execute('''
        CREATE TABLE agent_locations (
            agent_id INTEGER NOT NULL,
            location_id INTEGER NOT NULL,
            role TEXT DEFAULT 'manager', -- manager/assistant
            PRIMARY KEY (agent_id, location_id),
            FOREIGN KEY (agent_id) REFERENCES agents(id),
            FOREIGN KEY (location_id) REFERENCES locations(id)
        )
    ''')
    
    # 6. BUSINESS_UNITS (jednostki biznesowe agentów)
    print("🏪 Tworzenie tabeli business_units...")
    cursor.execute('''
        CREATE TABLE business_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            location_id INTEGER,
            description TEXT,
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (agent_id) REFERENCES agents(id),
            FOREIGN KEY (location_id) REFERENCES locations(id)
        )
    ''')
    
    # 7. AI_LEARNING (dane do uczenia AI)
    print("🤖 Tworzenie tabeli ai_learning...")
    cursor.execute('''
        CREATE TABLE ai_learning (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nip TEXT NOT NULL,
            kontrahent TEXT,
            kategoria TEXT,
            lokal TEXT,
            status_platnosci TEXT,
            use_count INTEGER DEFAULT 1,
            last_used TIMESTAMP,
            confidence REAL DEFAULT 1.0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 8. MONTHLY_BALANCES (bilanse miesięczne)
    print("💰 Tworzenie tabeli monthly_balances...")
    cursor.execute('''
        CREATE TABLE monthly_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER NOT NULL,
            period_start DATE NOT NULL,
            period_end DATE NOT NULL,
            total_revenue REAL DEFAULT 0,
            total_costs REAL DEFAULT 0,
            balance REAL DEFAULT 0,
            status TEXT DEFAULT 'draft', -- draft/confirmed/paid
            notes TEXT,
            calculated_at TIMESTAMP,
            FOREIGN KEY (agent_id) REFERENCES agents(id),
            UNIQUE(agent_id, period_start, period_end)
        )
    ''')
    
    # INDEKSY dla wydajności
    print("🚀 Tworzenie indeksów...")
    cursor.execute('CREATE INDEX idx_agents_active ON agents(active)')
    cursor.execute('CREATE INDEX idx_locations_active ON locations(active)')
    cursor.execute('CREATE INDEX idx_ai_learning_nip ON ai_learning(nip)')
    cursor.execute('CREATE INDEX idx_ai_learning_kontrahent ON ai_learning(kontrahent)')
    cursor.execute('CREATE INDEX idx_monthly_balances_agent ON monthly_balances(agent_id)')
    cursor.execute('CREATE INDEX idx_monthly_balances_period ON monthly_balances(period_start, period_end)')
    
    # TRIGGERY dla updated_at
    print("⚙️ Tworzenie triggerów...")
    tables_with_updated_at = ['users', 'agents', 'locations', 'ai_learning']
    
    for table in tables_with_updated_at:
        cursor.execute(f'''
            CREATE TRIGGER update_{table}_timestamp 
            AFTER UPDATE ON {table}
            FOR EACH ROW
            BEGIN
                UPDATE {table} SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END
        ''')
    
    conn.commit()
    
    # Pokaż utworzone tabele
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    
    print(f"\n✅ UTWORZONE TABELE:")
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
        count = cursor.fetchone()[0]
        print(f"├── {table[0]}: {count} rekordów")
    
    conn.close()
    print(f"\n🎯 Baza danych utworzona: {db_path}")
    return True

if __name__ == '__main__':
    if create_new_database():
        print("✅ Sukces\!")
    else:
        print("❌ Błąd\!")
