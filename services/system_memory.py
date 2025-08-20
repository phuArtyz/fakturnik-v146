import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)

class Lokal:
    """Simple class for location objects with proper __dict__ support"""
    def __init__(self):
        pass

class SystemMemory:
    """Centralna pamięć systemu - JEDEN punkt prawdy"""
    
    def __init__(self, memory_file: str = './system_memory.json'):
        self.memory_file = memory_file
        # print(f"🎯 SystemMemory: Inicjalizacja z plikiem {memory_file}")
        self.memory = self._load_or_create_memory()
        # print(f"✅ SystemMemory: Załadowano {len(self.memory.get('business_data', {}).get('kategorie', []))} kategorii")
    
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
        # print("🆕 SystemMemory: Tworzenie nowej pamięci systemu...")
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
        
        # Ensure we return objects with .nazwa attribute for template compatibility
        structured_lokale = []
        for lokal in lokale:
            if isinstance(lokal, str):
                # Old format - convert to object with .nazwa attribute
                lokal_obj = Lokal()
                lokal_obj.nazwa = lokal
                structured_lokale.append(lokal_obj)
            elif isinstance(lokal, dict) and 'nazwa' in lokal:
                # Dict format - convert to object with all attributes
                lokal_obj = Lokal()
                for key, value in lokal.items():
                    setattr(lokal_obj, key, value)
                structured_lokale.append(lokal_obj)
            else:
                # Already an object - keep as is
                structured_lokale.append(lokal)
        
        return structured_lokale
    
    def get_lokale_hybrid_test(self) -> List[dict]:
        """
        ✅ PRODUCTION: łączy lokale z JSON (CENTRALA) + SQLite (nowe lokale).
        Zachowuje CENTRALA dla kosztów spółkowych, dodaje nowe z bazy locations.
        Rozwiązuje problem synchronizacji między dropdown edytora a listą /lokale.
        """
        logger.info("✅ HYBRID: get_lokale_hybrid - łączenie JSON + SQLite")
        
        # Pobierz CENTRALA i inne stare lokale z JSON
        json_lokale = []
        lokale_from_json = self.memory["business_data"]["lokale"]
        
        for lokal in lokale_from_json:
            lokal_obj = Lokal()
            if isinstance(lokal, str):
                lokal_obj.nazwa = lokal
            elif isinstance(lokal, dict) and 'nazwa' in lokal:
                for key, value in lokal.items():
                    setattr(lokal_obj, key, value)
            else:
                continue
            json_lokale.append(lokal_obj)
        
        # Dodaj lokale z SQLite (ale pomijaj duplikaty)
        try:
            from services.database_service import get_database_service
            db_service = get_database_service()
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT nazwa FROM locations 
                    WHERE status = 'aktywny' AND deleted_at IS NULL
                    ORDER BY miasto, ulica
                """)
                
                json_names = {lokal.nazwa for lokal in json_lokale}
                
                for row in cursor.fetchall():
                    nazwa = row['nazwa']
                    if nazwa not in json_names:  # Pomijaj duplikaty
                        lokal_obj = Lokal()
                        lokal_obj.nazwa = nazwa
                        json_lokale.append(lokal_obj)
                        logger.info(f"➕ HYBRID TEST: Dodano z SQLite: {nazwa}")
                
                logger.info(f"✅ HYBRID TEST: {len(json_lokale)} lokali (JSON+SQLite)")
                return json_lokale
                
        except Exception as e:
            logger.error(f"❌ HYBRID TEST failed, fallback do JSON: {e}")
            return self.get_lokale()  # Fallback na bezpieczny JSON
    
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
    
    def update_lokal(self, nazwa: str, updated_data: dict) -> bool:
        """Aktualizuje pojedynczy lokal na podstawie nazwy"""
        try:
            lokale = self.memory["business_data"]["lokale"]
            
            # Find and update the location
            for i, lokal in enumerate(lokale):
                current_name = ''
                if hasattr(lokal, 'nazwa'):
                    current_name = lokal.nazwa
                elif isinstance(lokal, dict):
                    current_name = lokal.get('nazwa', '')
                else:
                    current_name = str(lokal)
                
                if current_name == nazwa:
                    # Replace with updated data
                    lokale[i] = updated_data
                    return self.save_memory()
            
            logger.warning(f"⚠️ Lokal '{nazwa}' nie znaleziony dla aktualizacji")
            return False
            
        except Exception as e:
            logger.error(f"❌ Błąd aktualizacji lokalu {nazwa}: {e}")
            return False
    
    def remove_lokal(self, nazwa: str) -> bool:
        """Usuwa lokal"""
        if nazwa in self.memory["business_data"]["lokale"]:
            self.memory["business_data"]["lokale"].remove(nazwa)
            return self.save_memory()
        return False
    
    # === AJENCI METHODS ===
    
    def get_ajenci(self) -> List[Dict]:
        """Zwraca listę ajentów z bazy SQLite wraz z business units"""
        try:
            from services.database_service import get_database_service
            db_service = get_database_service()
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get all agents
                cursor.execute("""
                    SELECT id, first_name, last_name, email, city, created_at, updated_at
                    FROM agents
                    ORDER BY first_name, last_name
                """)
                
                agents = []
                for row in cursor.fetchall():
                    agent_id = row['id']
                    
                    # Get business units for this agent
                    cursor.execute("""
                        SELECT id, name, nip, csv_id, location_name, room_count
                        FROM business_units
                        WHERE agent_id = ?
                        ORDER BY name
                    """, (agent_id,))
                    
                    business_units = []
                    total_rooms = 0
                    
                    for bu_row in cursor.fetchall():
                        business_unit = {
                            'id': bu_row['id'],
                            'name': bu_row['name'] if bu_row['name'] else '',
                            'nip': bu_row['nip'] if bu_row['nip'] else '',
                            'csvId': bu_row['csv_id'] if bu_row['csv_id'] else '',
                            'lokal': bu_row['location_name'] if bu_row['location_name'] else '',
                            'roomCount': bu_row['room_count'] if bu_row['room_count'] else 0
                        }
                        business_units.append(business_unit)
                        total_rooms += business_unit['roomCount']
                    
                    agents.append({
                        'id': row['id'],
                        'firstName': row['first_name'] if row['first_name'] else '',
                        'lastName': row['last_name'] if row['last_name'] else '',
                        'email': row['email'] if row['email'] else '',
                        'city': row['city'] if row['city'] else '',
                        'businessUnits': business_units,  # Use camelCase for compatibility
                        'total_rooms': total_rooms,
                        'created_at': row['created_at'] if row['created_at'] else '',
                        'updated_at': row['updated_at'] if row['updated_at'] else ''
                    })
                
                return agents
                
        except Exception as e:
            logger.error(f"❌ Błąd ładowania ajentów z bazy SQLite: {e}")
            # Fallback to memory if database fails
            return self.memory.get("ajenci", [])
    
    def get_ajent(self, ajent_id: int) -> Optional[Dict]:
        """Pobiera ajenta po ID z bazy SQLite"""
        try:
            # Use get_ajenci() which loads from SQLite
            agents = self.get_ajenci()
            for agent in agents:
                if agent.get("id") == ajent_id:
                    return agent
            return None
        except Exception as e:
            logger.error(f"❌ Błąd pobierania ajenta {ajent_id}: {e}")
            return None
    
    def add_ajent(self, ajent_data: Dict) -> bool:
        """Dodaje nowego ajenta do bazy SQLite"""
        try:
            from services.database_service import get_database_service
            db_service = get_database_service()
            
            # Get next available ID
            next_id = self._find_max_agent_id() + 1
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO agents (id, first_name, last_name, email, city, active, billing_mode)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    next_id,
                    ajent_data.get('firstName', ''),
                    ajent_data.get('lastName', ''),
                    ajent_data.get('email', ''),
                    ajent_data.get('city', ''),
                    ajent_data.get('active', True),
                    ajent_data.get('billingMode', 'separate')
                ))
                
                conn.commit()
                
            # Store the generated ID in the original data for return
            ajent_data["id"] = str(next_id)
            
            logger.info(f"✅ Agent added to SQLite: {ajent_data.get('firstName')} {ajent_data.get('lastName')} (ID: {next_id})")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error adding agent to SQLite: {e}")
            return False
    
    def _find_max_agent_id(self) -> int:
        """Safely finds maximum agent ID handling mixed formats from both JSON and database"""
        max_id = 100  # Default starting point
        
        # Check IDs from JSON file
        for agent in self.memory.get("ajenci", []):
            agent_id = agent.get("id", "0")
            max_id = max(max_id, self._extract_numeric_id(agent_id))
        
        # Also check IDs from database to avoid conflicts
        try:
            from services.database_service import get_database_service
            db_service = get_database_service()
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT MAX(id) as max_id FROM agents")
                result = cursor.fetchone()
                if result and result['max_id']:
                    max_id = max(max_id, result['max_id'])
                    
        except Exception as e:
            logger.warning(f"Could not check database for max agent ID: {e}")
        
        return max_id
    
    def _extract_numeric_id(self, agent_id) -> int:
        """Extract numeric value from various agent ID formats"""
        try:
            # Try direct conversion for numeric IDs
            if isinstance(agent_id, int):
                return agent_id
            elif isinstance(agent_id, str):
                # Handle pure numeric strings
                if agent_id.isdigit():
                    return int(agent_id)
                else:
                    # Try to extract numeric parts from string IDs like "agent-001"
                    import re
                    numeric_parts = re.findall(r'\d+', agent_id)
                    if numeric_parts:
                        # Use the last (usually largest) numeric part found
                        return int(numeric_parts[-1])
                    # For IDs like "agent-peczynski" with no numbers, return 0
                    return 0
        except (ValueError, TypeError):
            # Skip any IDs that can't be processed
            logger.warning(f"Skipping unparseable agent ID: {agent_id}")
            return 0
    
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

# Deprecated: Use get_system_memory() instead
# system_memory = get_system_memory()
