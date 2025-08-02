#!/usr/bin/env python3
"""
Update search_text field to include amounts for searching
"""

import sqlite3
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def update_search_text():
    """Update search_text field to include amounts"""
    
    db_path = 'data/fakturnik.db'
    
    if not os.path.exists(db_path):
        print(f"❌ Database not found at {db_path}")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all invoices
        cursor.execute("""
            SELECT id, kontrahent, numer_faktury, przedmiot, nip, 
                   kwota_netto, vat, kwota_brutto 
            FROM faktury
        """)
        
        invoices = cursor.fetchall()
        print(f"📊 Found {len(invoices)} invoices to update")
        
        updated = 0
        for invoice in invoices:
            id_, kontrahent, numer_faktury, przedmiot, nip, netto, vat, brutto = invoice
            
            # Generate new search text including amounts
            search_text = ' '.join([
                str(kontrahent or ''),
                str(numer_faktury or ''),
                str(przedmiot or ''),
                str(nip or ''),
                str(netto or ''),
                str(vat or ''),
                str(brutto or '')
            ])
            
            # Update the record
            cursor.execute("""
                UPDATE faktury 
                SET search_text = ? 
                WHERE id = ?
            """, (search_text, id_))
            
            updated += 1
            
            if updated % 10 == 0:
                print(f"✅ Updated {updated} records...")
        
        conn.commit()
        print(f"✅ Successfully updated {updated} invoices with amounts in search_text")
        
        # Test search
        test_amount = "1000"
        cursor.execute("""
            SELECT COUNT(*) FROM faktury 
            WHERE search_text LIKE ? OR 
                  CAST(kwota_netto AS TEXT) LIKE ? OR 
                  CAST(kwota_brutto AS TEXT) LIKE ?
        """, (f"%{test_amount}%", f"%{test_amount}%", f"%{test_amount}%"))
        
        count = cursor.fetchone()[0]
        print(f"🔍 Test search for '{test_amount}': found {count} results")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    update_search_text()