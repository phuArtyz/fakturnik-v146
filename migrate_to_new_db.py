#\!/usr/bin/env python3
"""
Migracja danych do nowej bazy
"""
import json
import sqlite3
from datetime import datetime

def migrate_agents_and_locations():
    print("🔄 MIGRACJA AGENTÓW I LOKALI")
    print("="*40)
    
    # Połączenia z bazami
    new_conn = sqlite3.connect('data/fakturnik_v2.db')
    new_cursor = new_conn.cursor()
    
    # Wczytaj system_memory.json
    with open('system_memory.json', 'r') as f:
        system_data = json.load(f)
    
    # 1. MIGRACJA KATEGORII
    print("\n📁 Migracja kategorii...")
    categories = system_data.get('business_data', {}).get('kategorie', [])
    for cat in categories:
        try:
            new_cursor.execute('''
                INSERT INTO categories (name, cost_type, multiplier)
                VALUES (?, ?, ?)
            ''', (
                cat.get('name', ''),
                cat.get('costType', 'Zmienny'),
                cat.get('multiplier', 1.0)
            ))
            print(f"  ✅ {cat.get('name')}")
        except Exception as e:
            print(f"  ❌ {cat.get('name')}: {e}")
    
    # 2. MIGRACJA LOKALI
    print("\n🏢 Migracja lokali...")
    lokale = system_data.get('business_data', {}).get('lokale', [])
    location_map = {}  # stara nazwa -> nowe id
    
    for lokal in lokale:
        try:
            new_cursor.execute('''
                INSERT INTO locations (name, rooms_count)
                VALUES (?, ?)
            ''', (
                lokal.get('name', ''),
                lokal.get('sale', 0)
            ))
            location_map[lokal.get('name')] = new_cursor.lastrowid
            print(f"  ✅ {lokal.get('name')} ({lokal.get('sale', 0)} sal)")
        except Exception as e:
            print(f"  ❌ {lokal.get('name')}: {e}")
    
    # 3. MIGRACJA AGENTÓW
    print("\n👥 Migracja agentów...")
    ajenci = system_data.get('ajenci', [])
    agent_map = {}  # stare id -> nowe id
    
    for agent in ajenci:
        try:
            new_cursor.execute('''
                INSERT INTO agents (first_name, last_name, email, city, active, billing_mode)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                agent.get('firstName', ''),
                agent.get('lastName', ''),
                agent.get('email', ''),
                agent.get('city', ''),
                agent.get('active', True),
                agent.get('billingMode', 'separate')
            ))
            new_agent_id = new_cursor.lastrowid
            agent_map[agent.get('id')] = new_agent_id
            print(f"  ✅ {agent.get('firstName')} {agent.get('lastName')}")
            
            # Powiąż agenta z lokalami
            for lokal_name in agent.get('lokale', []):
                if lokal_name in location_map:
                    new_cursor.execute('''
                        INSERT INTO agent_locations (agent_id, location_id)
                        VALUES (?, ?)
                    ''', (new_agent_id, location_map[lokal_name]))
            
            # Dodaj business units
            for unit in agent.get('businessUnits', []):
                location_id = location_map.get(unit.get('location'))
                new_cursor.execute('''
                    INSERT INTO business_units (agent_id, name, location_id)
                    VALUES (?, ?, ?)
                ''', (new_agent_id, unit.get('name', ''), location_id))
                
        except Exception as e:
            print(f"  ❌ {agent.get('firstName')} {agent.get('lastName')}: {e}")
    
    new_conn.commit()
    
    # Pokaż statystyki
    print("\n📊 STATYSTYKI MIGRACJI:")
    for table in ['categories', 'locations', 'agents', 'agent_locations', 'business_units']:
        new_cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = new_cursor.fetchone()[0]
        print(f"├── {table}: {count} rekordów")
    
    new_conn.close()
    return agent_map, location_map

def migrate_ai_learning():
    print("\n🤖 MIGRACJA AI LEARNING DATA")
    print("="*40)
    
    new_conn = sqlite3.connect('data/fakturnik_v2.db')
    new_cursor = new_conn.cursor()
    
    # Wczytaj fakturnik.json
    with open('fakturnik.json', 'r') as f:
        ai_data = json.load(f)
    
    migrated = 0
    for nip_key, data in ai_data.items():
        try:
            nip = nip_key.replace('nip_', '')
            new_cursor.execute('''
                INSERT INTO ai_learning (nip, kontrahent, kategoria, lokal, status_platnosci, use_count, last_used)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                nip,
                data.get('kontrahent', ''),
                data.get('kategoria', ''),
                data.get('lokal', ''),
                data.get('status_platnosci', ''),
                data.get('count', 1),
                data.get('last_used', datetime.now().isoformat())
            ))
            migrated += 1
        except Exception as e:
            print(f"  ❌ {nip_key}: {e}")
    
    new_conn.commit()
    print(f"✅ Zmigrowano {migrated}/{len(ai_data)} rekordów AI")
    new_conn.close()

def create_admin_user():
    print("\n👤 TWORZENIE KONTA ADMINA")
    print("="*40)
    
    new_conn = sqlite3.connect('data/fakturnik_v2.db')
    new_cursor = new_conn.cursor()
    
    # Hasło domyślne (do zmiany po pierwszym logowaniu)
    from werkzeug.security import generate_password_hash
    default_password = generate_password_hash('admin123')
    
    new_cursor.execute('''
        INSERT INTO users (username, password_hash, email, full_name, role, active)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('admin', default_password, 'admin@artyz.pl', 'Administrator', 'admin', 1))
    
    new_conn.commit()
    print("✅ Utworzono konto admin (hasło: admin123 - ZMIEŃ PO ZALOGOWANIU\!)")
    new_conn.close()

if __name__ == '__main__':
    print("🚀 ROZPOCZYNAM MIGRACJĘ DO NOWEJ BAZY DANYCH")
    print("="*50)
    
    # Migruj dane
    agent_map, location_map = migrate_agents_and_locations()
    migrate_ai_learning()
    create_admin_user()
    
    print("\n✅ MIGRACJA ZAKOŃCZONA\!")
    print("📍 Nowa baza: data/fakturnik_v2.db")
