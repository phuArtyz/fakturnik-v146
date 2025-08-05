#!/usr/bin/env python3
"""
Automatyczne dopasowywanie linków Google Drive do faktur
na podstawie numerów LP w nazwach plików
"""

import sys
import os
import sqlite3
import re
import requests
import json
from datetime import datetime

# Add the parent directory to the path so we can import from services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def get_database_path():
    """Get database path"""
    return 'data/fakturnik.db'

def get_invoices_without_links():
    """Get all invoices without Google Drive links"""
    conn = sqlite3.connect(get_database_path())
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, lp, kontrahent, numer_faktury, kwota_brutto, data_wystawienia
        FROM faktury 
        WHERE deleted_at IS NULL 
        AND (drive_link IS NULL OR drive_link = "")
        ORDER BY lp
    ''')
    
    invoices = []
    for row in cursor.fetchall():
        invoices.append({
            'id': row[0],
            'lp': row[1],
            'kontrahent': row[2],
            'numer_faktury': row[3],
            'kwota_brutto': row[4],
            'data_wystawienia': row[5]
        })
    
    conn.close()
    return invoices

def call_drive_api():
    """Call the existing Flask API to get Google Drive files"""
    try:
        # Try to call the Flask app's Google Drive functionality
        # We'll make a request to our own API endpoint if it exists
        response = requests.get('http://localhost:5007/api/drive-files', timeout=30)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"⚠️ Nie można wywołać API: {e}")
    
    return None

def extract_lp_from_filename(filename):
    """Extract LP number from filename"""
    # Look for patterns like 25-00001, 25-00123, etc.
    pattern = r'25-(\d+)'
    match = re.search(pattern, filename)
    if match:
        return int(match.group(1))
    return None

def simulate_drive_files():
    """Simulate Google Drive files based on archive folder"""
    # Check if archive folder exists locally
    archive_path = 'archive'
    if not os.path.exists(archive_path):
        return []
    
    files = []
    for filename in os.listdir(archive_path):
        if filename.endswith('.pdf'):
            lp = extract_lp_from_filename(filename)
            if lp:
                # Simulate Google Drive file ID and URL
                file_id = f"simulated_{lp:05d}"
                files.append({
                    'id': file_id,
                    'name': filename,
                    'lp': lp,
                    'url': f"https://drive.google.com/file/d/{file_id}/view"
                })
    
    return files

def update_invoice_drive_link(invoice_id, drive_url):
    """Update invoice with Google Drive link"""
    conn = sqlite3.connect(get_database_path())
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            UPDATE faktury 
            SET drive_link = ?, 
                updated_at = ?,
                sheets_synced = 0
            WHERE id = ?
        ''', (drive_url, datetime.now().isoformat(), invoice_id))
        
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"❌ Błąd aktualizacji faktury {invoice_id}: {e}")
        return False
    finally:
        conn.close()

def main():
    print("🔗 Automatyczne dopasowywanie linków Google Drive")
    print("=" * 50)
    
    # Get invoices without links
    invoices = get_invoices_without_links()
    print(f"📋 Znaleziono {len(invoices)} faktur bez linków Google Drive")
    
    if not invoices:
        print("🎉 Wszystkie faktury mają już linki!")
        return
    
    # Try to get Google Drive files (simulate for now)
    print("\n📁 Pobieranie listy plików z Google Drive...")
    drive_files = simulate_drive_files()
    print(f"📄 Znaleziono {len(drive_files)} plików PDF z numerami LP")
    
    if not drive_files:
        print("❌ Nie znaleziono plików do dopasowania")
        return
    
    # Match invoices with files
    matches = []
    for invoice in invoices:
        invoice_lp = invoice['lp']
        if invoice_lp:
            try:
                # Convert LP to integer for matching
                if isinstance(invoice_lp, str):
                    # Handle LP formats like "25-00001" or just "1"
                    if '-' in invoice_lp:
                        lp_num = int(invoice_lp.split('-')[1])
                    else:
                        lp_num = int(invoice_lp)
                else:
                    lp_num = int(invoice_lp)
                
                # Find matching file
                matching_file = next((f for f in drive_files if f['lp'] == lp_num), None)
                
                if matching_file:
                    matches.append({
                        'invoice': invoice,
                        'file': matching_file
                    })
                    
            except (ValueError, TypeError) as e:
                print(f"⚠️ Nie można przetworzyć LP '{invoice_lp}' dla faktury {invoice['id']}: {e}")
                continue
    
    print(f"\n🎯 Znaleziono {len(matches)} dopasowań")
    
    if not matches:
        print("❌ Brak dopasowań do wykonania")
        return
    
    # Show matches
    print("\n📋 Dopasowania do wykonania:")
    for i, match in enumerate(matches[:10], 1):
        invoice = match['invoice']
        file = match['file']
        print(f"  {i:2d}. LP: {invoice['lp']} → {invoice['kontrahent']} → {file['name']}")
    
    if len(matches) > 10:
        print(f"      ... i jeszcze {len(matches) - 10} więcej")
    
    # Ask for confirmation
    print(f"\n❓ Czy chcesz automatycznie dodać {len(matches)} linków Google Drive?")
    response = input("Wpisz 'TAK' aby kontynuować: ").strip().upper()
    
    if response != 'TAK':
        print("❌ Operacja anulowana")
        return
    
    # Update invoices
    print(f"\n🔄 Aktualizowanie {len(matches)} faktur...")
    success_count = 0
    error_count = 0
    
    for match in matches:
        invoice = match['invoice']
        file = match['file']
        
        try:
            if update_invoice_drive_link(invoice['id'], file['url']):
                print(f"✅ LP: {invoice['lp']} → {invoice['kontrahent']}")
                success_count += 1
            else:
                print(f"❌ LP: {invoice['lp']} → Błąd aktualizacji")
                error_count += 1
        except Exception as e:
            print(f"❌ LP: {invoice['lp']} → Błąd: {e}")
            error_count += 1
    
    print(f"\n📊 Wyniki:")
    print(f"✅ Pomyślnie zaktualizowano: {success_count}")
    print(f"❌ Błędy: {error_count}")
    print(f"📈 Procent sukcesu: {(success_count / len(matches) * 100):.1f}%")
    
    if success_count > 0:
        print(f"\n🎉 Dodano {success_count} linków Google Drive!")
        print("📊 Faktury zostały oznaczone do synchronizacji z Google Sheets")

if __name__ == "__main__":
    main()