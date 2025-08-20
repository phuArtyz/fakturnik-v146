#!/usr/bin/env python3
"""
Skrypt aktualizacji nazw kategorii na produkcji
v1.46 - Zmiana "Czynsz franczyza" -> "Czynsz za lokal"
"""

import sqlite3
import sys
import os

def update_production_categories():
    """Aktualizuje nazwy kategorii w bazie produkcyjnej"""
    
    db_path = "/opt/faktury-app/data/fakturnik.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Baza danych nie znaleziona: {db_path}")
        return False
    
    try:
        # Połączenie z bazą
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. Sprawdź obecny stan
        cursor.execute("SELECT kategoria, COUNT(*) FROM faktury WHERE kategoria LIKE '%czynsz%' GROUP BY kategoria")
        before_results = cursor.fetchall()
        
        print("📊 Stan przed aktualizacją:")
        for row in before_results:
            print(f"   {row[0]}: {row[1]} faktur")
        
        # 2. Aktualizuj kategorie w faktury
        cursor.execute('UPDATE faktury SET kategoria = "Czynsz za lokal" WHERE kategoria = "Czynsz franczyza"')
        updated_rows = cursor.rowcount
        
        # 3. Sprawdź stan po aktualizacji
        cursor.execute("SELECT kategoria, COUNT(*) FROM faktury WHERE kategoria LIKE '%czynsz%' GROUP BY kategoria")
        after_results = cursor.fetchall()
        
        # 4. Zapisz zmiany
        conn.commit()
        conn.close()
        
        print(f"\n✅ Zaktualizowano {updated_rows} faktur")
        print("📊 Stan po aktualizacji:")
        for row in after_results:
            print(f"   {row[0]}: {row[1]} faktur")
        
        return True
        
    except Exception as e:
        print(f"❌ Błąd podczas aktualizacji: {e}")
        return False

def clear_billing_cache():
    """Wyczyść cache bilansów"""
    try:
        # Import lokalny dla produkcji
        sys.path.append('/opt/faktury-app')
        from services.billing_service_v2 import get_billing_service_v2
        
        billing = get_billing_service_v2()
        result = billing.clear_cache()
        
        if result:
            print("✅ Cache bilansów wyczyszczony")
        else:
            print("⚠️ Problem z czyszczeniem cache")
            
        return result
        
    except Exception as e:
        print(f"❌ Błąd czyszczenia cache: {e}")
        return False

def main():
    """Główna funkcja skryptu"""
    print("🚀 Aktualizacja nazw kategorii na produkcji v1.46")
    print("=" * 50)
    
    # 1. Aktualizacja bazy danych
    print("\n1️⃣ Aktualizacja bazy danych...")
    if not update_production_categories():
        print("❌ Aktualizacja nie powiodła się!")
        sys.exit(1)
    
    # 2. Czyszczenie cache
    print("\n2️⃣ Czyszczenie cache bilansów...")
    if not clear_billing_cache():
        print("⚠️ Cache nie został wyczyszczony - może wymagać restartu aplikacji")
    
    print("\n✅ Aktualizacja zakończona pomyślnie!")
    print("\n📝 Następne kroki:")
    print("   1. Sprawdź czy nowy kod został wdrożony (billing_service_v2.py)")
    print("   2. Zrestartuj aplikację jeśli cache nie został wyczyszczony")
    print("   3. Przetestuj bilanse w interfejsie")

if __name__ == "__main__":
    main()