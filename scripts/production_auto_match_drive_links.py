#!/usr/bin/env python3
"""
Automatyczne dopasowywanie linków Google Drive do faktur - WERSJA PRODUKCYJNA
na podstawie numerów LP w nazwach plików
"""

import sys
import os
import sqlite3
import re
from datetime import datetime

# Add the parent directory to the path so we can import from services
sys.path.append('/opt/faktury-app')

def get_database_path():
    """Get database path"""
    return '/opt/faktury-app/data/fakturnik.db'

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

def get_google_drive_files():
    """Get files from Google Drive using the production service"""
    try:
        from services.google_drive import initialize_google_drive
        
        # Initialize Google Drive
        drive_service = initialize_google_drive()
        if not drive_service:
            print('❌ Nie można połączyć z Google Drive')
            return []
        
        # Get files from Google Drive folder
        folder_id = '1Q8AFqUy2KL4P-w9bAn-d7kUtZ-LuQsIM'
        results = drive_service.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            fields='files(id, name, mimeType)',
            pageSize=1000
        ).execute()
        
        files = results.get('files', [])
        print(f'📁 Znaleziono {len(files)} plików w Google Drive')
        
        # Filter PDF files with LP numbers
        pdf_files = []
        lp_pattern = r'25-(\d+)'
        
        for file in files:
            if file['mimeType'] == 'application/pdf':
                match = re.search(lp_pattern, file['name'])
                if match:
                    lp_number = int(match.group(1))
                    pdf_files.append({
                        'id': file['id'],
                        'name': file['name'],
                        'lp': lp_number,
                        'url': f"https://drive.google.com/file/d/{file['id']}/view"
                    })
        
        print(f'📄 Znaleziono {len(pdf_files)} plików PDF z numerami LP')
        return pdf_files
        
    except Exception as e:
        print(f"❌ Błąd pobierania plików z Google Drive: {e}")
        import traceback
        traceback.print_exc()
        return []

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
    print("🔗 Automatyczne dopasowywanie linków Google Drive - PRODUKCJA")
    print("=" * 60)
    
    # Get invoices without links
    invoices = get_invoices_without_links()
    print(f"📋 Znaleziono {len(invoices)} faktur bez linków Google Drive")
    
    if not invoices:
        print("🎉 Wszystkie faktury mają już linki!")
        return
    
    print("\n📁 Pobieranie listy plików z Google Drive...")
    drive_files = get_google_drive_files()
    
    if not drive_files:
        print("❌ Nie znaleziono plików do dopasowania")
        return
    
    # Match invoices with files
    matches = []
    unmatched_invoices = []
    
    for invoice in invoices:
        invoice_lp = invoice['lp']
        matched = False
        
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
                    matched = True
                    
            except (ValueError, TypeError) as e:
                print(f"⚠️ Nie można przetworzyć LP '{invoice_lp}' dla faktury {invoice['id']}: {e}")
        
        if not matched:
            unmatched_invoices.append(invoice)
    
    print(f"\n🎯 Znaleziono {len(matches)} dopasowań")
    print(f"❌ Nie dopasowano {len(unmatched_invoices)} faktur")
    
    if not matches:
        print("❌ Brak dopasowań do wykonania")
        return
    
    # Show matches
    print(f"\n📋 Dopasowania do wykonania ({len(matches)}):")
    for i, match in enumerate(matches[:15], 1):
        invoice = match['invoice']
        file = match['file']
        print(f"  {i:2d}. LP: {invoice['lp']} → {invoice['kontrahent'][:40]:<40} → {file['name'][:50]}")
    
    if len(matches) > 15:
        print(f"      ... i jeszcze {len(matches) - 15} więcej")
    
    if unmatched_invoices:
        print(f"\n❌ Faktury bez dopasowania ({len(unmatched_invoices)}):")
        for invoice in unmatched_invoices[:10]:
            print(f"  - LP: {invoice['lp']} → {invoice['kontrahent'][:50]}")
        if len(unmatched_invoices) > 10:
            print(f"    ... i jeszcze {len(unmatched_invoices) - 10} więcej")
    
    # Confirm before proceeding
    print(f"\n❓ Czy chcesz automatycznie dodać {len(matches)} linków Google Drive?")
    print("⚠️  UWAGA: To jest środowisko PRODUKCYJNE!")
    print("✅ Wpis 'TAK' potwierdzi operację")
    print("❌ Dowolny inny wpis anuluje operację")
    
    try:
        response = input("\nTwoja odpowiedź: ").strip().upper()
    except EOFError:
        response = ""
    
    if response != 'TAK':
        print("❌ Operacja anulowana")
        return
    
    # Update invoices
    print(f"\n🔄 Aktualizowanie {len(matches)} faktur...")
    success_count = 0
    error_count = 0
    
    for i, match in enumerate(matches, 1):
        invoice = match['invoice']
        file = match['file']
        
        try:
            if update_invoice_drive_link(invoice['id'], file['url']):
                print(f"✅ [{i:2d}/{len(matches)}] LP: {invoice['lp']} → {invoice['kontrahent'][:30]}")
                success_count += 1
            else:
                print(f"❌ [{i:2d}/{len(matches)}] LP: {invoice['lp']} → Błąd aktualizacji")
                error_count += 1
        except Exception as e:
            print(f"❌ [{i:2d}/{len(matches)}] LP: {invoice['lp']} → Błąd: {e}")
            error_count += 1
    
    print(f"\n📊 WYNIKI OPERACJI:")
    print("=" * 30)
    print(f"✅ Pomyślnie zaktualizowano: {success_count}")
    print(f"❌ Błędy: {error_count}")
    print(f"📈 Procent sukcesu: {(success_count / len(matches) * 100):.1f}%")
    print(f"📄 Faktury z linkami: {success_count}")
    print(f"❓ Faktury bez dopasowania: {len(unmatched_invoices)}")
    
    if success_count > 0:
        print(f"\n🎉 SUKCES! Dodano {success_count} linków Google Drive!")
        print("📊 Faktury zostały oznaczone do synchronizacji z Google Sheets")
        print("🔄 Synchronizacja nastąpi automatycznie o 2:00 AM")
    
    print(f"\n📝 Operacja zakończona: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()