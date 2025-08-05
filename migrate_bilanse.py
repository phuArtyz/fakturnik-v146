#\!/usr/bin/env python3
"""
Migracja bilansów miesięcznych
"""
import json
import sqlite3
from datetime import datetime

def migrate_monthly_balances():
    print("💰 MIGRACJA BILANSÓW MIESIĘCZNYCH")
    print("="*40)
    
    conn = sqlite3.connect('data/fakturnik_v2.db')
    cursor = conn.cursor()
    
    # Sprawdź czy plik istnieje
    try:
        with open('monthly_balances.json', 'r') as f:
            balances_data = json.load(f)
        print(f"📄 Znaleziono {len(balances_data)} bilansów")
    except FileNotFoundError:
        print("⚠️ Brak pliku monthly_balances.json - tworzę pustą strukturę")
        balances_data = []
    
    # Mapuj agentów (first_name last_name -> id)
    cursor.execute("SELECT id, first_name, last_name FROM agents")
    agents = cursor.fetchall()
    agent_map = {}
    for agent_id, fname, lname in agents:
        full_name = f"{fname} {lname}"
        agent_map[full_name] = agent_id
    
    print(f"👥 Zmapowano {len(agent_map)} agentów")
    
    migrated = 0
    for balance in balances_data:
        try:
            agent_name = balance.get('agent_name', '')
            agent_id = agent_map.get(agent_name)
            
            if not agent_id:
                print(f"⚠️ Nie znaleziono agenta: {agent_name}")
                continue
            
            cursor.execute('''
                INSERT OR REPLACE INTO monthly_balances 
                (agent_id, period_start, period_end, total_revenue, total_costs, balance, status, calculated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                agent_id,
                balance.get('period_start', ''),
                balance.get('period_end', ''),
                balance.get('total_revenue', 0),
                balance.get('total_costs', 0),
                balance.get('balance', 0),
                balance.get('status', 'confirmed'),
                balance.get('calculated_at', datetime.now().isoformat())
            ))
            migrated += 1
            
        except Exception as e:
            print(f"❌ Błąd migracji bilansu: {e}")
    
    conn.commit()
    
    # Sprawdź wyniki
    cursor.execute('SELECT COUNT(*) FROM monthly_balances')
    count = cursor.fetchone()[0]
    
    print(f"\n📊 WYNIKI:")
    print(f"├── Zmigrowano: {migrated}/{len(balances_data)}")
    print(f"└── W bazie: {count} bilansów")
    
    conn.close()
    return True

if __name__ == '__main__':
    if migrate_monthly_balances():
        print("✅ Migracja bilansów zakończona\!")
    else:
        print("❌ Błąd migracji bilansów\!")
