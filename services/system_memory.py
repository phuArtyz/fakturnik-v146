import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)

class SystemMemory:
    """Centralna pamięć systemu - JEDEN punkt prawdy"""
    
    def __init__(self, memory_file: str = './system_memory.json'):
        self.memory_file = memory_file
        print(f"🎯 SystemMemory: Inicjalizacja z plikiem {memory_file}")
        self.memory = self._load_or_create_memory()
        print(f"✅ SystemMemory: Załadowano {len(self.memory.get('business_data', {}).get('kategorie', []))} kategorii")
    
    def _load_or_create_memory(self) -> Dict:
        """Ładuje pamięć lub tworzy nową z defaults"""
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Błąd ładowania pamięci: {e}")
                return self._create_default_memory()
        else:
            return self._create_default_memory()
    
    def _create_default_memory(self) -> Dict:
        """Tworzy domyślną strukturę pamięci"""
        print("🆕 SystemMemory: Tworzenie nowej pamięci systemu...")
        default_memory = {
            "version": "1.10",
            "last_updated": datetime.now().isoformat(),
            "business_data": {
                "kategorie": [
                    "Wyposażenie", "Czynsz franczyza", "Media",
                    "Koszty centrala", "Wynagrodzenia", "Instrumenty",
                    "Akcesoria muzyczne", "Instrumenty rytmika", "ZUS", "PIT"
                ],
                "lokale": [
                    "CENTRALA",
                    "Bydgoszcz, Huzarska 6a", "Bydgoszcz, Fordońska 199",
                    "Katowice, Czerwińskiego 6",
                    "Łódź, Wieniawskiego 40", "Łódź, Krzemieniecka 2",
                    "Zgierz, Łódzka 13",
                    "Poznań, Langiewicza 23", "Poznań, Piękna 51", "Poznań, Serbska 11",
                    "Szczecin, Felczaka 20", "Szczecin, Miodowa 191", 
                    "Szczecin, Mieszka I 62", "Szczecin, Wierzyńskiego 7a",
                    "Warszawa, Tarnowiecka 13", "Warszawa, Bacha 2",
                    "Legionowo, Kościuszki 114",
                    "Kraków, Pachońskiego 9", "Kraków, Os. Złotej Jesieni 7",
                    "Gdańsk, Chrobrego 76",
                    "Radom, Kazimierza Kelles-Krauza 34C",
                    "Częstochowa, Obrońców Poczty Gdańskiej 8",
                    "Zabrze, Wolności 197"
                ],
                "typy_kosztow": ["Stały", "Zmienny"],
                "statusy_platnosci": ["Nieopłacona", "Opłacona", "Częściowo opłacona", "Anulowana"],
                "typy_dokumentow": ["Faktura", "Proforma", "Korekta", "Rachunek", "Paragon"]
            },
            "kontrahenci": {},
            "parser_patterns": {},
            "bank_accounts": {},
            "statistics": {
                "total_invoices": 0,
                "total_contractors": 0,
                "last_lp": "25-00000",
                "learning_improvements": 0
            }
        }
        
        # Spróbuj zapisać od razu
        try:
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(default_memory, f, ensure_ascii=False, indent=2)
            print(f"✅ SystemMemory: Utworzono nowy plik {self.memory_file}")
        except Exception as e:
            print(f"⚠️ SystemMemory: Nie można zapisać pliku: {e}")
        
        return default_memory
    
    def save_memory(self):
        """Zapisuje pamięć do pliku z backup"""
        try:
            # Backup jeśli plik istnieje
            if os.path.exists(self.memory_file):
                backup_file = f"{self.memory_file}.backup"
                os.rename(self.memory_file, backup_file)
            
            # Zapisz nową wersję
            self.memory["last_updated"] = datetime.now().isoformat()
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, ensure_ascii=False, indent=2)
                
            logger.info("✅ Pamięć systemu zapisana")
            return True
            
        except Exception as e:
            logger.error(f"❌ Błąd zapisu pamięci: {e}")
            return False
    
    # === BUSINESS DATA METHODS ===
    
    def get_kategorie(self) -> List[dict]:
        """Zwraca listę kategorii jako obiektów z polami name i billingType"""
        kategorie = self.memory["business_data"]["kategorie"]
        
        # Migracja ze starego formatu string na nowy format obiektów
        if kategorie and isinstance(kategorie[0], str):
            self._migrate_kategorie_to_objects()
            kategorie = self.memory["business_data"]["kategorie"]
            
        return kategorie
    
    def _migrate_kategorie_to_objects(self):
        """Migruje kategorie ze string array na array obiektów"""
        old_kategorie = self.memory["business_data"]["kategorie"]
        
        # Domyślne mapowanie typów bilansu i mnożników
        default_billing_types = {
            "Czynsz franczyza": {"billingType": "Ajent", "multiplier": 1.15},
            "Media": {"billingType": "Ajent", "multiplier": 1.0}, 
            "Koszty centrala": {"billingType": "Ajent", "multiplier": 1.0},
            "Wynagrodzenia": {"billingType": "Ajent", "multiplier": 1.0},
            "ZUS": {"billingType": "Ajent", "multiplier": 1.0},
            "PIT": {"billingType": "Ajent", "multiplier": 1.0},
            "Bilansowe": {"billingType": "Ajent", "multiplier": 1.0},
            "Prowizje": {"billingType": "Ajent", "multiplier": 1.0},
            "Wyposażenie": {"billingType": "Remont", "multiplier": 1.0},
            "Instrumenty": {"billingType": "Remont", "multiplier": 1.0},
            "Akcesoria muzyczne": {"billingType": "Remont", "multiplier": 1.0}, 
            "Instrumenty rytmika": {"billingType": "Remont", "multiplier": 1.0},
            "Inne": {"billingType": "Brak", "multiplier": 1.0}
        }
        
        new_kategorie = []
        for kategoria in old_kategorie:
            defaults = default_billing_types.get(kategoria, {"billingType": "Brak", "multiplier": 1.0})
            new_kategorie.append({
                "name": kategoria,
                "billingType": defaults["billingType"],
                "multiplier": defaults["multiplier"]
            })
        
        self.memory["business_data"]["kategorie"] = new_kategorie
        self.save_memory()
        print(f"🔄 Migracja kategorii: {len(new_kategorie)} kategorii przekonwertowane na nowy format")
    
    def add_kategoria(self, nazwa: str, billing_type: str = "Brak", multiplier: float = 1.0) -> bool:
        """Dodaje nową kategorię"""
        kategorie = self.get_kategorie()  # Automatyczna migracja jeśli potrzebna
        
        # Sprawdź czy kategoria już istnieje
        for kat in kategorie:
            if kat["name"] == nazwa:
                return False
        
        # Dodaj nową kategorię
        self.memory["business_data"]["kategorie"].append({
            "name": nazwa,
            "billingType": billing_type,
            "multiplier": multiplier
        })
        return self.save_memory()
    
    def remove_kategoria(self, nazwa: str) -> bool:
        """Usuwa kategorię"""
        kategorie = self.get_kategorie()  # Automatyczna migracja jeśli potrzebna
        
        original_count = len(kategorie)
        self.memory["business_data"]["kategorie"] = [
            kat for kat in kategorie if kat["name"] != nazwa
        ]
        
        if len(self.memory["business_data"]["kategorie"]) < original_count:
            return self.save_memory()
        return False
    
    def update_kategoria(self, nazwa: str, billing_type: str, multiplier: float = 1.0) -> bool:
        """Aktualizuje typ bilansu kategorii"""
        kategorie = self.get_kategorie()
        
        for kat in kategorie:
            if kat["name"] == nazwa:
                kat["billingType"] = billing_type
                kat["multiplier"] = multiplier
                return self.save_memory()
        return False
    
    def get_lokale(self) -> List[dict]:
        """Zwraca listę lokali z informacjami o salach"""
        lokale = self.memory["business_data"]["lokale"]
        
        # Ensure we return structured format
        structured_lokale = []
        for lokal in lokale:
            if isinstance(lokal, str):
                # Old format - convert to new
                structured_lokale.append({
                    'nazwa': lokal,
                    'sale': 1,  # Default
                    'notatki': ''
                })
            else:
                # Already structured
                structured_lokale.append(lokal)
        
        return structured_lokale
    
    def add_lokal(self, lokal_data) -> bool:
        """Dodaje nowy lokal - obsługuje zarówno dict jak i string"""
        try:
            # Handle both old format (string) and new format (dict)
            if isinstance(lokal_data, str):
                # Old format - just add string to list
                if lokal_data not in self.memory["business_data"]["lokale"]:
                    self.memory["business_data"]["lokale"].append(lokal_data)
                    return self.save_memory()
                return False
            else:
                # New format - add dict with structured data
                self.memory["business_data"]["lokale"].append(lokal_data)
                return self.save_memory()
        except Exception as e:
            logger.error(f"❌ Błąd dodawania lokalu: {e}")
            return False
    
    def update_lokale(self, lokale_list: List[dict]) -> bool:
        """Aktualizuje całą listę lokali"""
        try:
            self.memory["business_data"]["lokale"] = lokale_list
            return self.save_memory()
        except Exception as e:
            logger.error(f"❌ Błąd aktualizacji lokali: {e}")
            return False
    
    
    def remove_lokal(self, nazwa: str) -> bool:
        """Usuwa lokal"""
        if nazwa in self.memory["business_data"]["lokale"]:
            self.memory["business_data"]["lokale"].remove(nazwa)
            return self.save_memory()
        return False
    
    # === AJENCI METHODS ===
    
    def get_ajenci(self) -> List[Dict]:
        """Zwraca listę ajentów"""
        return self.memory.get("ajenci", [])
    
    def get_ajent(self, ajent_id: int) -> Optional[Dict]:
        """Pobiera ajenta po ID"""
        for ajent in self.memory.get("ajenci", []):
            if ajent.get("id") == ajent_id:
                return ajent
        return None
    
    def add_ajent(self, ajent_data: Dict) -> bool:
        """Dodaje nowego ajenta"""
        if "ajenci" not in self.memory:
            self.memory["ajenci"] = []
        
        # Generate ID
        max_id = max([a.get("id", 0) for a in self.memory["ajenci"]], default=100)
        ajent_data["id"] = max_id + 1
        
        self.memory["ajenci"].append(ajent_data)
        return self.save_memory()
    
    def update_ajent(self, ajent_id: int, ajent_data: Dict) -> bool:
        """Aktualizuje ajenta"""
        for i, ajent in enumerate(self.memory.get("ajenci", [])):
            if ajent.get("id") == ajent_id:
                ajent_data["id"] = ajent_id  # Preserve ID
                self.memory["ajenci"][i] = ajent_data
                return self.save_memory()
        return False
    
    def remove_ajent(self, ajent_id: int) -> bool:
        """Usuwa ajenta"""
        original_count = len(self.memory.get("ajenci", []))
        self.memory["ajenci"] = [a for a in self.memory.get("ajenci", []) if a.get("id") != ajent_id]
        
        if len(self.memory["ajenci"]) < original_count:
            return self.save_memory()
        return False
    
    # === KONTRAHENCI METHODS ===
    
    def get_kontrahent(self, key: str) -> Optional[Dict]:
        """Pobiera dane kontrahenta"""
        return self.memory["kontrahenci"].get(key)
    
    def save_kontrahent(self, key: str, data: Dict) -> bool:
        """Zapisuje/aktualizuje kontrahenta"""
        self.memory["kontrahenci"][key] = data
        self.memory["statistics"]["total_contractors"] = len(self.memory["kontrahenci"])
        return self.save_memory()
    
    def get_kontrahent_suggestions(self, text: str) -> List[Dict]:
        """Zwraca sugestie kontrahentów na podstawie tekstu"""
        suggestions = []
        text_lower = text.lower()
        
        for key, kontrahent in self.memory["kontrahenci"].items():
            nazwa_lower = kontrahent.get("nazwa", "").lower()
            if text_lower in nazwa_lower or nazwa_lower in text_lower:
                suggestions.append({
                    "key": key,
                    "nazwa": kontrahent["nazwa"],
                    "kategoria": kontrahent.get("domyslna_kategoria"),
                    "typ_kosztu": kontrahent.get("domyslny_typ_kosztu"),
                    "lokal": kontrahent.get("domyslny_lokal")
                })
        
        return suggestions[:5]  # Max 5 sugestii
    
    # === PARSER PATTERNS ===
    
    def save_successful_pattern(self, doc_type: str, field: str, pattern: str):
        """Zapisuje udany pattern parsera"""
        if doc_type not in self.memory["parser_patterns"]:
            self.memory["parser_patterns"][doc_type] = {}
        
        self.memory["parser_patterns"][doc_type][field] = pattern
        self.memory["statistics"]["learning_improvements"] += 1
        self.save_memory()
    
    # === BANK ACCOUNTS ===
    
    def get_bank_account(self, person: str) -> Optional[str]:
        """Pobiera numer konta osoby"""
        return self.memory["bank_accounts"].get(person)
    
    def save_bank_account(self, person: str, account: str) -> bool:
        """Zapisuje numer konta"""
        self.memory["bank_accounts"][person] = account
        return self.save_memory()
    
    # === STATISTICS ===
    
    def increment_invoice_count(self):
        """Zwiększa licznik faktur"""
        self.memory["statistics"]["total_invoices"] += 1
        self.save_memory()
    
    def update_last_lp(self, lp: str):
        """Aktualizuje ostatni numer LP"""
        self.memory["statistics"]["last_lp"] = lp
        self.save_memory()
    
    # === PROFORMA CACHE METHODS ===
    
    def get_proforma_cache(self) -> List[Dict]:
        """Zwraca cache proform z statusem 'Opłacona'"""
        if "proforma_cache" not in self.memory:
            self.memory["proforma_cache"] = []
        return self.memory["proforma_cache"]
    
    def add_proforma_to_cache(self, proforma_data: Dict) -> bool:
        """Dodaje proformę do cache"""
        try:
            cache = self.get_proforma_cache()
            
            # Sprawdź czy proforma już istnieje (po LP)
            for existing in cache:
                if existing.get("lp") == proforma_data.get("lp"):
                    logger.info(f"🔄 Aktualizuję istniejącą proformę w cache: {proforma_data.get('lp')}")
                    existing.update(proforma_data)
                    return self.save_memory()
            
            # Dodaj nową proformę
            cache.append(proforma_data)
            logger.info(f"✅ Dodano proformę do cache: {proforma_data.get('lp')}")
            return self.save_memory()
            
        except Exception as e:
            logger.error(f"❌ Błąd dodawania proformy do cache: {e}")
            return False
    
    def update_proforma_status_in_cache(self, lp: str, status: str) -> bool:
        """Aktualizuje status proformy w cache"""
        try:
            cache = self.get_proforma_cache()
            
            for proforma in cache:
                if proforma.get("lp") == lp:
                    proforma["status"] = status
                    proforma["last_updated"] = datetime.now().isoformat()
                    logger.info(f"✅ Zaktualizowano status proformy {lp} na '{status}'")
                    return self.save_memory()
            
            logger.warning(f"⚠️ Nie znaleziono proformy {lp} w cache")
            return False
            
        except Exception as e:
            logger.error(f"❌ Błąd aktualizacji statusu proformy: {e}")
            return False
    
    def find_proforma_by_pattern(self, kontrahent: str, kwota: float, tolerance: float = 0.05) -> Optional[Dict]:
        """Wyszukuje proformę w cache po kontrahentcie i kwocie"""
        try:
            cache = self.get_proforma_cache()
            
            for proforma in cache:
                # Sprawdź tylko proformy z statusem "Opłacona" lub "Aktywna"
                if proforma.get("status") not in ["Opłacona", "Aktywna"]:
                    continue
                
                # Sprawdź kontrahenta (podobieństwo)
                proforma_kontrahent = proforma.get("kontrahent", "").lower()
                if (kontrahent.lower() in proforma_kontrahent or 
                    proforma_kontrahent in kontrahent.lower()):
                    
                    # Sprawdź kwotę z tolerancją
                    proforma_kwota = float(proforma.get("brutto", 0))
                    if abs(proforma_kwota - kwota) <= (kwota * tolerance):
                        logger.info(f"✅ Znaleziono proformę w cache: {proforma.get('lp')}")
                        return proforma
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Błąd wyszukiwania proformy w cache: {e}")
            return None
    
    def find_proforma_by_reference(self, reference_number: str) -> Optional[Dict]:
        """Wyszukuje proformę w cache po numerze referencyjnym"""
        try:
            cache = self.get_proforma_cache()
            
            for proforma in cache:
                proforma_number = proforma.get("numer_faktury", "")
                
                # Sprawdź różne warianty dopasowania numeru
                if (reference_number in proforma_number or 
                    proforma_number.endswith(reference_number) or
                    reference_number.replace('/', '').replace('-', '') in 
                    proforma_number.replace('/', '').replace('-', '')):
                    
                    logger.info(f"✅ Znaleziono proformę po numerze: {proforma.get('lp')}")
                    return proforma
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Błąd wyszukiwania proformy po numerze: {e}")
            return None
    
    def remove_proforma_from_cache(self, lp: str) -> bool:
        """Usuwa proformę z cache"""
        try:
            cache = self.get_proforma_cache()
            original_count = len(cache)
            
            self.memory["proforma_cache"] = [p for p in cache if p.get("lp") != lp]
            
            if len(self.memory["proforma_cache"]) < original_count:
                logger.info(f"✅ Usunięto proformę {lp} z cache")
                return self.save_memory()
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Błąd usuwania proformy z cache: {e}")
            return False
    
    def sync_proforma_cache_from_sheets(self, sheets_data: List[Dict]) -> bool:
        """Synchronizuje cache proform z danymi z Google Sheets"""
        try:
            # Wyczyść obecny cache
            self.memory["proforma_cache"] = []
            
            proformy_count = 0
            for row_data in sheets_data:
                if row_data.get("typ") == "Proforma" and row_data.get("status") == "Opłacona":
                    self.memory["proforma_cache"].append({
                        "lp": row_data.get("lp"),
                        "numer_faktury": row_data.get("numer_faktury"),
                        "kontrahent": row_data.get("kontrahent"),
                        "brutto": float(row_data.get("brutto", 0)),
                        "netto": float(row_data.get("netto", 0)),
                        "status": row_data.get("status"),
                        "data_wystawienia": row_data.get("data_wystawienia"),
                        "nip": row_data.get("nip"),
                        "last_updated": datetime.now().isoformat(),
                        "source": "google_sheets_sync"
                    })
                    proformy_count += 1
            
            logger.info(f"✅ Zsynchronizowano {proformy_count} proform z Google Sheets")
            return self.save_memory()
            
        except Exception as e:
            logger.error(f"❌ Błąd synchronizacji cache proform: {e}")
            return False

# Singleton instance
_system_memory = None

def get_system_memory(force_reload: bool = False) -> SystemMemory:
    """Zwraca singleton SystemMemory"""
    global _system_memory
    if _system_memory is None or force_reload:
        _system_memory = SystemMemory()
    return _system_memory

def reload_system_memory():
    """Przeładowuje SystemMemory z dysku"""
    return get_system_memory(force_reload=True)

# Global instance for easy access
system_memory = get_system_memory()
