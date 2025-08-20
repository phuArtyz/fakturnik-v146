#!/usr/bin/env python3
"""
🧠 Unified Learning System v2.0
Połącza Universal Parser + Kontrahenci AI w jeden system uczenia
Wszystko w jednej bazie wiedzy - system_memory.json
Date: 21 lipca 2025
"""

import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from .system_memory import get_system_memory

logger = logging.getLogger(__name__)

class UnifiedLearningSystem:
    """Zunifikowany system uczenia - Parser + Business Logic"""
    
    def __init__(self):
        self.system_memory = get_system_memory()
    
    @property
    def data(self):
        """Kompatybilność - dostęp do pamięci przez .data"""
        return self.system_memory.memory
        
    def learn_from_invoice_correction(self, 
                                    original_ai_data: Dict, 
                                    user_corrected_data: Dict,
                                    document_text: str,
                                    filename: str) -> Dict:
        """
        🎓 Uczy się z poprawek użytkownika
        Łączy parsing knowledge + business knowledge w jednym miejscu
        """
        try:
            kontrahent = user_corrected_data.get('kontrahent', '').strip()
            nip = user_corrected_data.get('nip', '').strip()
            
            if not kontrahent:
                logger.warning("⚠️ Brak kontrahenta do nauki")
                return {'success': False, 'reason': 'no_kontrahent'}
            
            # Klucz kontrahenta (preferuj NIP, fallback na nazwę)
            kontrahent_key = f"nip_{nip}" if nip else f"name_{kontrahent.lower().replace(' ', '_')}"
            
            # Pobierz lub utwórz wpis kontrahenta
            kontrahenci = self.data.get('kontrahenci', {})
            if kontrahent_key not in kontrahenci:
                kontrahenci[kontrahent_key] = {
                    'name': kontrahent,
                    'nip': nip,
                    'created_at': datetime.now().isoformat(),
                    'learning_history': [],
                    'suggestions': {},
                    'parsing_patterns': {},
                    'confidence_scores': {}
                }
            
            kontrahent_entry = kontrahenci[kontrahent_key]
            
            # === BUSINESS LEARNING ===
            kategoria = user_corrected_data.get('kategoria')
            lokal = user_corrected_data.get('lokal')
            
            if kategoria and kategoria != 'Do ustalenia':
                kontrahent_entry['suggestions']['kategoria'] = kategoria
                kontrahent_entry['confidence_scores']['kategoria'] = min(
                    kontrahent_entry['confidence_scores'].get('kategoria', 0) + 0.1, 1.0
                )
                logger.info(f"📚 Nauczono kategorii: {kontrahent} → {kategoria}")
            
            if lokal and lokal != 'Do ustalenia':
                kontrahent_entry['suggestions']['lokal'] = lokal  
                kontrahent_entry['confidence_scores']['lokal'] = min(
                    kontrahent_entry['confidence_scores'].get('lokal', 0) + 0.1, 1.0
                )
                logger.info(f"📍 Nauczono lokalu: {kontrahent} → {lokal}")
            
            # === PARSING LEARNING ===
            parsing_corrections = self._extract_parsing_corrections(original_ai_data, user_corrected_data)
            if parsing_corrections:
                if 'parsing_patterns' not in kontrahent_entry:
                    kontrahent_entry['parsing_patterns'] = {}
                
                for field, correction in parsing_corrections.items():
                    if field not in kontrahent_entry['parsing_patterns']:
                        kontrahent_entry['parsing_patterns'][field] = []
                    
                    kontrahent_entry['parsing_patterns'][field].append({
                        'original': correction['original'],
                        'corrected': correction['corrected'],  
                        'document_fragment': correction.get('context', ''),
                        'timestamp': datetime.now().isoformat(),
                        'filename': filename
                    })
                    
                    logger.info(f"🔧 Parsing correction: {field} '{correction['original']}' → '{correction['corrected']}'")
            
            # === LEARNING HISTORY ===
            kontrahent_entry['learning_history'].append({
                'timestamp': datetime.now().isoformat(),
                'filename': filename,
                'corrections_count': len(parsing_corrections),
                'business_updates': {
                    'kategoria': kategoria if kategoria != 'Do ustalenia' else None,
                    'lokal': lokal if lokal != 'Do ustalenia' else None
                }
            })
            
            # Aktualizuj timestamp
            kontrahent_entry['last_updated'] = datetime.now().isoformat()
            
            # Zapisz do system memory
            if 'kontrahenci' not in self.data:
                self.data['kontrahenci'] = {}
            self.data['kontrahenci'][kontrahent_key] = kontrahent_entry
            self.system_memory.save()
            
            logger.info(f"🎓 Unified Learning: nauczono {kontrahent} ({len(parsing_corrections)} parsing + business rules)")
            
            return {
                'success': True,
                'kontrahent_key': kontrahent_key,
                'parsing_corrections': len(parsing_corrections),
                'business_updates': {
                    'kategoria': kategoria if kategoria != 'Do ustalenia' else None,
                    'lokal': lokal if lokal != 'Do ustalenia' else None
                }
            }
            
        except Exception as e:
            logger.error(f"❌ Unified learning error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _extract_parsing_corrections(self, original: Dict, corrected: Dict) -> Dict:
        """Wyciąga różnice między AI output a poprawkami użytkownika"""
        corrections = {}
        
        # Pola do sprawdzenia 
        fields_to_check = ['kontrahent', 'nip', 'kwota_netto', 'vat', 'brutto', 
                          'numer_faktury', 'data_wystawienia', 'termin_platnosci']
        
        for field in fields_to_check:
            original_value = original.get(field)
            corrected_value = corrected.get(field)
            
            # Skip if same or empty
            if original_value == corrected_value or not corrected_value:
                continue
                
            # Skip default values
            if corrected_value in ['Do uzupełnienia', 'Do ustalenia', 'NOWY', '']:
                continue
                
            corrections[field] = {
                'original': original_value,
                'corrected': corrected_value,
                'field_type': self._get_field_type(field)
            }
        
        return corrections
    
    def _get_field_type(self, field: str) -> str:
        """Określa typ pola dla lepszego uczenia"""
        if field in ['kwota_netto', 'vat', 'brutto']:
            return 'currency'
        elif field in ['data_wystawienia', 'termin_platnosci']:  
            return 'date'
        elif field == 'nip':
            return 'nip'
        else:
            return 'text'
    
    def get_suggestions_for_kontrahent(self, kontrahent: str, nip: str = None) -> Dict:
        """Pobiera sugestie dla kontrahenta na podstawie wcześniejszego uczenia"""
        kontrahenci = self.data.get('kontrahenci', {})
        
        # Szukaj po NIP, potem po nazwie
        kontrahent_key = None
        if nip:
            kontrahent_key = f"nip_{nip}"
        if not kontrahent_key or kontrahent_key not in kontrahenci:
            kontrahent_key = f"name_{kontrahent.lower().replace(' ', '_')}"
            
        if kontrahent_key not in kontrahenci:
            return {'found': False}
        
        entry = kontrahenci[kontrahent_key]
        suggestions = entry.get('suggestions', {})
        confidence = entry.get('confidence_scores', {})
        
        return {
            'found': True,
            'kontrahent_key': kontrahent_key,
            'suggestions': {
                'kategoria': suggestions.get('kategoria'),
                'lokal': suggestions.get('lokal'),
            },
            'confidence': confidence,
            'last_seen': entry.get('last_updated'),
            'learning_count': len(entry.get('learning_history', []))
        }
    
    def get_learning_stats(self) -> Dict:
        """Zwraca statystyki uczenia dla całego systemu"""
        kontrahenci = self.data.get('kontrahenci', {})
        
        total_kontrahenci = len(kontrahenci)
        total_corrections = 0
        with_kategoria = 0
        with_lokal = 0
        parsing_patterns_count = 0
        
        for entry in kontrahenci.values():
            total_corrections += len(entry.get('learning_history', []))
            if entry.get('suggestions', {}).get('kategoria'):
                with_kategoria += 1
            if entry.get('suggestions', {}).get('lokal'):
                with_lokal += 1
            parsing_patterns_count += sum(len(patterns) for patterns in entry.get('parsing_patterns', {}).values())
        
        return {
            'system_version': '2.0_unified',
            'total_kontrahenci': total_kontrahenci,
            'total_corrections': total_corrections,
            'kontrahenci_with_kategoria': with_kategoria,
            'kontrahenci_with_lokal': with_lokal,
            'parsing_patterns_count': parsing_patterns_count,
            'coverage': {
                'kategoria': round(with_kategoria / total_kontrahenci * 100, 1) if total_kontrahenci > 0 else 0,
                'lokal': round(with_lokal / total_kontrahenci * 100, 1) if total_kontrahenci > 0 else 0
            },
            'last_updated': datetime.now().isoformat()
        }
    
    def get_all_kontrahenci(self) -> List[Dict]:
        """Zwraca wszystkich kontrahentów z pełnymi informacjami dla manage dashboard"""
        kontrahenci = self.data.get('kontrahenci', {})
        
        result = []
        for key, entry in kontrahenci.items():
            result.append({
                'key': key,
                'name': entry.get('name', ''),
                'nip': entry.get('nip', ''),
                'kategoria': entry.get('suggestions', {}).get('kategoria'),
                'lokal': entry.get('suggestions', {}).get('lokal'),
                'confidence_kategoria': entry.get('confidence_scores', {}).get('kategoria', 0),
                'confidence_lokal': entry.get('confidence_scores', {}).get('lokal', 0),
                'learning_count': len(entry.get('learning_history', [])),
                'parsing_patterns': sum(len(p) for p in entry.get('parsing_patterns', {}).values()),
                'last_updated': entry.get('last_updated'),
                'created_at': entry.get('created_at')
            })
        
        # Sortuj po ostatniej aktualizacji
        result.sort(key=lambda x: x.get('last_updated', ''), reverse=True)
        return result

# Globalna instancja
unified_learning = UnifiedLearningSystem()