#!/usr/bin/env python3
"""
Porównuje kwoty faktur w bazie danych z kwotami w CSV
"""

import sys
import os
import csv
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.database_service import get_database_service

def parse_polish_amount(amount_str):
    """Parsuje kwotę w formacie polskim np. '1 400,00 zł'"""
    if not amount_str or amount_str.strip() == '':
        return 0.0
    
    try:
        # Usuń znaki waluty
        cleaned = amount_str.replace('zł', '').replace('PLN', '').strip()
        # Usuń spacje (separatory tysięcy)
        cleaned = cleaned.replace(' ', '').replace('\xa0', '')
        # Zamień przecinek na kropkę
        cleaned = cleaned.replace(',', '.')
        return float(cleaned)
    except ValueError:
        return 0.0

def load_csv_data(csv_path):
    """Ładuje dane z pliku CSV"""
    data = {}
    
    with open(csv_path, 'r', encoding='utf-8', errors='replace') as f:
        # Odczytaj zawartość i usuń znaki NUL
        content = f.read().replace('\x00', '')
        
    # Parsuj CSV z oczyszczonej zawartości
    import io
    csv_file = io.StringIO(content)
    reader = csv.DictReader(csv_file)
    
    for row in reader:
        lp = row.get('L.P.', '').strip()
        if lp and lp.startswith('25-'):  # Tylko prawidłowe LP
            data[lp] = {
                'kontrahent': row.get('Kontrahent', '').strip(),
                'kwota_netto': parse_polish_amount(row.get('kwota netto', '')),
                'vat': parse_polish_amount(row.get('vat', '')),
                'kwota_brutto': parse_polish_amount(row.get('brutto', ''))
            }
    
    return data

def compare_amounts(csv_path):
    """Porównuje kwoty w bazie z kwotami w CSV"""
    db = get_database_service()
    
    # Załaduj dane z CSV
    print(f"📄 Ładowanie danych z CSV...")
    csv_data = load_csv_data(csv_path)
    print(f"✅ Załadowano {len(csv_data)} wierszy z CSV\n")
    
    with db.get_connection() as conn:
        cursor = conn.cursor()
        
        # Pobierz wszystkie faktury z bazy
        cursor.execute("""
            SELECT lp, kontrahent, kwota_netto, vat, kwota_brutto
            FROM faktury 
            WHERE dodane_przez = 'sheets_import'
            ORDER BY lp
        """)
        
        db_invoices = cursor.fetchall()
        
        print("🔍 PORÓWNANIE KWOT CSV vs BAZA DANYCH\n")
        
        differences = []
        matches = 0
        not_in_csv = []
        
        for row in db_invoices:
            lp, kontrahent_db, netto_db, vat_db, brutto_db = row
            
            if lp in csv_data:
                csv_row = csv_data[lp]
                
                # Porównaj kwoty (z tolerancją 0.01 zł dla zaokrągleń)
                netto_db = netto_db or 0
                vat_db = vat_db or 0
                brutto_db = brutto_db or 0
                
                netto_diff = abs(netto_db - csv_row['kwota_netto'])
                vat_diff = abs(vat_db - csv_row['vat'])
                brutto_diff = abs(brutto_db - csv_row['kwota_brutto'])
                
                if netto_diff > 0.01 or vat_diff > 0.01 or brutto_diff > 0.01:
                    differences.append({
                        'lp': lp,
                        'kontrahent': kontrahent_db[:30],
                        'netto_db': netto_db,
                        'netto_csv': csv_row['kwota_netto'],
                        'vat_db': vat_db,
                        'vat_csv': csv_row['vat'],
                        'brutto_db': brutto_db,
                        'brutto_csv': csv_row['kwota_brutto']
                    })
                else:
                    matches += 1
            else:
                not_in_csv.append(lp)
        
        # Wyświetl różnice
        if differences:
            print("❌ FAKTURY Z RÓŻNICAMI W KWOTACH:\n")
            for diff in differences:
                print(f"LP: {diff['lp']} - {diff['kontrahent']}")
                print(f"  Netto:  DB={diff['netto_db']:.2f} zł, CSV={diff['netto_csv']:.2f} zł, Różnica={abs(diff['netto_db']-diff['netto_csv']):.2f} zł")
                print(f"  VAT:    DB={diff['vat_db']:.2f} zł, CSV={diff['vat_csv']:.2f} zł, Różnica={abs(diff['vat_db']-diff['vat_csv']):.2f} zł")
                print(f"  Brutto: DB={diff['brutto_db']:.2f} zł, CSV={diff['brutto_csv']:.2f} zł, Różnica={abs(diff['brutto_db']-diff['brutto_csv']):.2f} zł")
                print()
        
        # Podsumowanie
        print("\n📊 PODSUMOWANIE:")
        print(f"✅ Zgodne kwoty: {matches} faktur")
        print(f"❌ Różnice w kwotach: {len(differences)} faktur")
        print(f"⚠️  Nie znaleziono w CSV: {len(not_in_csv)} faktur")
        
        if not_in_csv:
            print(f"\nFaktury nieznalezione w CSV: {', '.join(not_in_csv[:10])}")
            if len(not_in_csv) > 10:
                print(f"... i {len(not_in_csv) - 10} więcej")
        
        # Oblicz sumy
        print("\n💰 SUMY KONTROLNE:")
        
        # Suma z bazy
        cursor.execute("""
            SELECT SUM(kwota_netto), SUM(vat), SUM(kwota_brutto)
            FROM faktury 
            WHERE dodane_przez = 'sheets_import'
        """)
        db_netto, db_vat, db_brutto = cursor.fetchone()
        
        # Suma z CSV
        csv_netto = sum(row['kwota_netto'] for row in csv_data.values())
        csv_vat = sum(row['vat'] for row in csv_data.values())
        csv_brutto = sum(row['kwota_brutto'] for row in csv_data.values())
        
        print(f"Baza danych:")
        print(f"  Netto:  {db_netto:.2f} zł")
        print(f"  VAT:    {db_vat:.2f} zł")
        print(f"  Brutto: {db_brutto:.2f} zł")
        
        print(f"\nCSV:")
        print(f"  Netto:  {csv_netto:.2f} zł")
        print(f"  VAT:    {csv_vat:.2f} zł")
        print(f"  Brutto: {csv_brutto:.2f} zł")
        
        print(f"\nRóżnice:")
        print(f"  Netto:  {abs(db_netto - csv_netto):.2f} zł")
        print(f"  VAT:    {abs(db_vat - csv_vat):.2f} zł")
        print(f"  Brutto: {abs(db_brutto - csv_brutto):.2f} zł")

if __name__ == "__main__":
    csv_path = "/Users/mafinus/Downloads/Faktury-Rejestr - OCR.csv"
    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
    
    compare_amounts(csv_path)