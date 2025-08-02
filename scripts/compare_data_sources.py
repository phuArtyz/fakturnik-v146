#!/usr/bin/env python3
"""
Porównanie danych między bazą SQLite a Google Sheets
"""

import sys
import os
import sqlite3

# Add the parent directory to the path
sys.path.append('/opt/faktury-app')

from services.google_sheets_reader import GoogleSheetsReader

def compare_data_sources():
    print("🔍 Porównanie źródeł danych - Baza SQLite vs Google Sheets")
    print("=" * 60)
    
    # Check database
    try:
        conn = sqlite3.connect('/opt/faktury-app/data/fakturnik.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL')
        total_db = cursor.fetchone()[0]
        
        # Get sample records from database
        cursor.execute('''
            SELECT id, lp, kontrahent, kwota_brutto, data_wystawienia, numer_faktury
            FROM faktury 
            WHERE deleted_at IS NULL 
            ORDER BY id DESC 
            LIMIT 5
        ''')
        
        db_records = cursor.fetchall()
        conn.close()
        
        print(f"📊 Baza danych SQLite:")
        print(f"   Wszystkich faktur: {total_db}")
        print(f"   Ostatnie 5 rekordów:")
        for record in db_records:
            print(f"   ID: {record[0]:3d} | LP: {record[1]:<12} | {record[2]:<40} | {record[3]:>10} PLN")
        
    except Exception as e:
        print(f"❌ Błąd bazy danych: {e}")
        return
    
    print("\n" + "-" * 60)
    
    # Check Google Sheets
    try:
        reader = GoogleSheetsReader()
        sheet_data = reader.get_all_data()
        
        print(f"📊 Google Sheets:")
        print(f"   Wszystkich rekordów: {len(sheet_data)}")
        print(f"   Ostatnie 5 rekordów:")
        
        for i, record in enumerate(sheet_data[-5:], 1):
            lp = record.get('LP', 'N/A')
            kontrahent = record.get('KONTRAHENT', 'N/A')
            if kontrahent and len(kontrahent) > 40:
                kontrahent = kontrahent[:37] + "..."
            kwota = record.get('KWOTA BRUTTO', 'N/A')
            
            print(f"   {len(sheet_data)-5+i:3d}. LP: {lp:<12} | {kontrahent:<40} | {kwota:>10}")
        
    except Exception as e:
        print(f"❌ Błąd Google Sheets: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print("\n" + "=" * 60)
    print("🔍 PORÓWNANIE:")
    print(f"   Baza danych:  {total_db} rekordów")
    print(f"   Google Sheets: {len(sheet_data)} rekordów")
    
    if len(sheet_data) != total_db:
        difference = abs(len(sheet_data) - total_db)
        print(f"   ❌ RÓŻNICA: {difference} rekordów")
        
        if len(sheet_data) > total_db:
            print(f"   📈 Google Sheets ma więcej rekordów (+{difference})")
        else:
            print(f"   📉 Baza danych ma więcej rekordów (+{difference})")
    else:
        print(f"   ✅ Liczba rekordów się zgadza")
    
    # Look for specific discrepancies
    print(f"\n🔍 Sprawdzanie konkretnych różnic...")
    
    # Check if LP numbers match
    db_lps = set()
    try:
        conn = sqlite3.connect('/opt/faktury-app/data/fakturnik.db')
        cursor = conn.cursor()
        cursor.execute('SELECT lp FROM faktury WHERE deleted_at IS NULL AND lp IS NOT NULL')
        db_lps = {row[0] for row in cursor.fetchall()}
        conn.close()
    except:
        pass
    
    sheet_lps = {record.get('LP') for record in sheet_data if record.get('LP')}
    
    only_in_db = db_lps - sheet_lps
    only_in_sheets = sheet_lps - db_lps
    
    if only_in_db:
        print(f"   📋 Tylko w bazie danych ({len(only_in_db)}): {sorted(list(only_in_db))[:10]}")
    
    if only_in_sheets:
        print(f"   📊 Tylko w Google Sheets ({len(only_in_sheets)}): {sorted(list(only_in_sheets))[:10]}")
    
    if not only_in_db and not only_in_sheets:
        print(f"   ✅ Numery LP są zsynchronizowane")

if __name__ == "__main__":
    compare_data_sources()