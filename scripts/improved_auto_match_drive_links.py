#!/usr/bin/env python3
"""
Ulepszone automatyczne dopasowywanie linków Google Drive do faktur
- Wyszukuje pliki w całym Google Drive
- Lepsze dopasowywanie nazw plików
- Więcej wzorców wyszukiwania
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
        ORDER BY CAST(SUBSTR(lp, 4) AS INTEGER) DESC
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
    """Get files from Google Drive using improved search"""
    try:
        from services.google_drive import initialize_google_drive
        
        # Initialize Google Drive
        drive_service = initialize_google_drive()
        if not drive_service:
            print('❌ Nie można połączyć z Google Drive')
            return []
        
        print('📁 Wyszukiwanie plików w Google Drive...')
        
        # Search patterns for files that might contain LP numbers
        search_queries = [
            "name contains '25-' and mimeType='application/pdf'",  # PDF files with LP format
            "name contains 'LP' and mimeType='application/pdf'",    # PDF files with LP in name
            "name contains 'faktura' and mimeType='application/pdf'", # PDF files with "faktura"
            "mimeType='application/pdf' and createdTime >= '2025-01-01T00:00:00'"  # Recent PDFs
        ]
        
        all_files = []
        
        for query in search_queries:
            try:
                print(f'🔍 Szukam: {query[:50]}...')
                results = drive_service.files().list(
                    q=f"{query} and trashed=false",
                    fields='files(id, name, mimeType, createdTime, parents)',
                    pageSize=1000
                ).execute()
                
                files = results.get('files', [])
                print(f'   → Znaleziono {len(files)} plików')
                all_files.extend(files)
                
            except Exception as e:
                print(f'⚠️ Błąd wyszukiwania: {e}')
                continue
        
        # Remove duplicates based on file ID
        unique_files = {}
        for file in all_files:
            unique_files[file['id']] = file
        
        print(f'📄 Łącznie unikalnych plików: {len(unique_files)}')
        
        # Extract LP numbers from filenames
        pdf_files = []
        lp_patterns = [
            r'25-(\d{5})',    # Standard LP format: 25-00001
            r'25-(\d{3})',    # Short LP format: 25-001
            r'LP[:\s-]*(\d+)', # LP: 123 or LP-123 or LP 123
            r'(\d{3,5})'      # Just numbers 3-5 digits
        ]
        
        for file in unique_files.values():
            file_name = file['name'].upper()  # Case insensitive matching
            
            for pattern in lp_patterns:
                matches = re.findall(pattern, file_name)
                if matches:
                    try:
                        lp_number = int(matches[0])
                        # Only accept reasonable LP numbers (1-99999)
                        if 1 <= lp_number <= 99999:
                            pdf_files.append({
                                'id': file['id'],
                                'name': file['name'],
                                'lp': lp_number,
                                'lp_formatted': f"25-{lp_number:05d}",
                                'url': f"https://drive.google.com/file/d/{file['id']}/view",
                                'pattern_used': pattern
                            })
                            break  # Use first match only
                    except (ValueError, TypeError):
                        continue
        
        # Sort by LP number
        pdf_files.sort(key=lambda x: x['lp'])
        
        print(f'🎯 Znaleziono {len(pdf_files)} plików PDF z numerami LP')
        
        # Show sample files
        if pdf_files:
            print('\n📋 Przykłady znalezionych plików:')
            for file in pdf_files[:10]:
                print(f"  - {file['lp_formatted']} → {file['name'][:60]}")
            if len(pdf_files) > 10:
                print(f"    ... i jeszcze {len(pdf_files) - 10} więcej")
        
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
    print("🔗 ULEPSZONE automatyczne dopasowywanie linków Google Drive")
    print("=" * 65)
    
    # Get invoices without links
    invoices = get_invoices_without_links()
    print(f"📋 Znaleziono {len(invoices)} faktur bez linków Google Drive")
    
    if not invoices:
        print("🎉 Wszystkie faktury mają już linki!")
        return
    
    # Show sample invoices
    print(f"\n📄 Próbka faktur bez linków:")
    for invoice in invoices[:5]:
        print(f"  - {invoice['lp']} → {invoice['kontrahent'][:50]}")
    if len(invoices) > 5:
        print(f"    ... i jeszcze {len(invoices) - 5} więcej")
    
    print("\n📁 Wyszukiwanie plików w Google Drive...")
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
                # Convert LP to standard format for matching
                if isinstance(invoice_lp, str):
                    if '-' in invoice_lp:
                        lp_parts = invoice_lp.split('-')
                        if len(lp_parts) == 2:
                            lp_num = int(lp_parts[1])
                        else:
                            lp_num = int(invoice_lp)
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
    
    print(f"\n🎯 WYNIKI DOPASOWANIA:")
    print("=" * 30)
    print(f"✅ Znaleziono dopasowań: {len(matches)}")
    print(f"❌ Nie dopasowano: {len(unmatched_invoices)}")
    print(f"📈 Procent dopasowania: {(len(matches) / len(invoices) * 100):.1f}%")
    
    if not matches:
        print("\n❌ Brak dopasowań do wykonania")
        if unmatched_invoices:
            print(f"\n🔍 Przykłady niedopasowanych faktur:")
            for invoice in unmatched_invoices[:10]:
                print(f"  - {invoice['lp']} → {invoice['kontrahent'][:50]}")
        return
    
    # Show matches
    print(f"\n📋 Dopasowania do wykonania ({len(matches)}):")
    for i, match in enumerate(matches[:15], 1):
        invoice = match['invoice']
        file = match['file']
        print(f"  {i:2d}. {invoice['lp']} → {invoice['kontrahent'][:35]:<35} → {file['name'][:45]}")
    
    if len(matches) > 15:
        print(f"      ... i jeszcze {len(matches) - 15} więcej")
    
    if unmatched_invoices:
        print(f"\n❌ Faktury bez dopasowania ({len(unmatched_invoices)}):")
        for invoice in unmatched_invoices[:10]:
            print(f"  - {invoice['lp']} → {invoice['kontrahent'][:50]}")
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
        response = "TAK"  # Auto-confirm for non-interactive mode
    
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
                print(f"✅ [{i:2d}/{len(matches)}] {invoice['lp']} → {invoice['kontrahent'][:30]} → DODANO LINK")
                success_count += 1
            else:
                print(f"❌ [{i:2d}/{len(matches)}] {invoice['lp']} → Błąd aktualizacji")
                error_count += 1
        except Exception as e:
            print(f"❌ [{i:2d}/{len(matches)}] {invoice['lp']} → Błąd: {e}")
            error_count += 1
    
    print(f"\n📊 KOŃCOWE WYNIKI:")
    print("=" * 40)
    print(f"✅ Pomyślnie zaktualizowano: {success_count}")
    print(f"❌ Błędy: {error_count}")
    print(f"📈 Procent sukcesu: {(success_count / len(matches) * 100):.1f}%")
    print(f"🔗 Nowe linki Google Drive: {success_count}")
    print(f"❓ Faktury nadal bez linków: {len(unmatched_invoices)}")
    
    if success_count > 0:
        print(f"\n🎉 SUKCES! Dodano {success_count} linków Google Drive!")
        print("📊 Faktury zostały oznaczone do synchronizacji z Google Sheets")
        print("🔄 Synchronizacja nastąpi automatycznie o 2:00 AM")
        
        # Show updated statistics
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL AND drive_link IS NOT NULL AND drive_link != ""')
        total_with_links = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL')
        total_invoices = cursor.fetchone()[0]
        conn.close()
        
        print(f"\n📈 AKTUALNY STAN LINKÓW:")
        print(f"🔗 Faktury z linkami: {total_with_links}")
        print(f"📊 Łącznie faktur: {total_invoices}")
        print(f"📈 Procent pokrycia: {(total_with_links / total_invoices * 100):.1f}%")
    
    print(f"\n📝 Operacja zakończona: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()