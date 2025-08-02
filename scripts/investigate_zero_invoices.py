#!/usr/bin/env python3
"""
Sprawdza faktury z zerowymi wartościami i próbuje znaleźć prawidłowe dane
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.database_service import get_database_service

def investigate_zero_invoices():
    """Analizuje faktury z zerowymi wartościami"""
    db = get_database_service()
    
    with db.get_connection() as conn:
        cursor = conn.cursor()
        
        print('=== FAKTURY Z ZEROWYMI WARTOŚCIAMI ===')
        cursor.execute("""
            SELECT id, lp, data_wystawienia, kontrahent, przedmiot, 
                   kwota_netto, vat, kwota_brutto, numer_faktury
            FROM faktury 
            WHERE dodane_przez = 'sheets_import' 
            AND kwota_netto = 0 
            AND vat = 0 
            AND kwota_brutto = 0
            ORDER BY lp
        """)
        
        zero_invoices = cursor.fetchall()
        
        print(f'Znaleziono {len(zero_invoices)} faktur z zerowymi wartościami:\n')
        
        for row in zero_invoices:
            print(f'LP: {row[1]}')
            print(f'  Kontrahent: {row[3]}')
            print(f'  Przedmiot: {row[4]}')
            print(f'  Numer faktury: {row[8]}')
            print(f'  Data wystawienia: {row[2]}')
            print()

if __name__ == "__main__":
    investigate_zero_invoices()