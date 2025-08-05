#!/usr/bin/env python3
# 💰 Cost Service - Google Sheets cost calculation with multipliers
# Handles filtering by period, location, category (billingType='Ajent')
# Applies category multipliers for cost calculation

import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from services.google_sheets_reader import GoogleSheetsReader
from services.system_memory_wrapper import get_system_memory

logger = logging.getLogger(__name__)

class CostService:
    """Service do obliczania kosztów z Google Sheets dla ajentów"""
    
    def __init__(self):
        self.sheets_reader = GoogleSheetsReader()
        self.memory = get_system_memory()
        
    def get_agent_costs_for_period(self, agent_id: int, period: str) -> Dict[str, Any]:
        """
        Oblicza koszty dla ajenta w danym okresie
        
        Args:
            agent_id: ID ajenta
            period: Okres w formacie "15.06.25-14.07.25"
            
        Returns:
            Dict z kosztami dla wszystkich business units ajenta
        """
        try:
            # Pobierz ajenta i jego business units
            agent = self.memory.get_ajent(agent_id)
            if not agent:
                logger.error(f"❌ Nie znaleziono ajenta o ID {agent_id}")
                return {"error": f"Nie znaleziono ajenta o ID {agent_id}"}
            
            logger.info(f"🧮 Obliczam koszty dla ajenta {agent['firstName']} {agent['lastName']} (ID: {agent_id})")
            
            # Parsuj okres na daty
            start_date, end_date = self._parse_period(period)
            if not start_date or not end_date:
                return {"error": f"Nieprawidłowy format okresu: {period}"}
            
            # Pobierz wszystkie faktury z Google Sheets dla okresu
            all_invoices = self.sheets_reader.get_invoices_for_period(start_date, end_date)
            if not all_invoices:
                logger.warning(f"⚠️ Brak faktur w Google Sheets dla okresu {period} - używam zerowych kosztów")
                # Generuj zerowe koszty dla wszystkich business units
                business_unit_costs = []
                for business_unit in agent.get('businessUnits', []):
                    bu_costs = {
                        "business_unit_id": business_unit.get('id'),
                        "name": business_unit.get('name', 'Unknown'),
                        "lokal": business_unit.get('lokal', ''),
                        "room_count": business_unit.get('roomCount', 1.0),
                        "category_costs": {},
                        "total_costs": 0.0,
                        "relevant_invoices": 0
                    }
                    business_unit_costs.append(bu_costs)
                
                return {
                    "agent_id": agent_id,
                    "agent_name": f"{agent['firstName']} {agent['lastName']}",
                    "period": period,
                    "business_units": business_unit_costs,
                    "total_costs": 0.0,
                    "invoices_found": 0,
                    "fallback_mode": True,
                    "calculation_date": datetime.now().isoformat()
                }
            
            # Oblicz koszty dla każdego business unit
            business_unit_costs = []
            total_agent_costs = 0.0
            
            for business_unit in agent.get('businessUnits', []):
                bu_costs = self._calculate_business_unit_costs(
                    business_unit=business_unit,
                    all_invoices=all_invoices,
                    period=period
                )
                business_unit_costs.append(bu_costs)
                total_agent_costs += bu_costs.get('total_costs', 0.0)
            
            result = {
                "agent_id": agent_id,
                "agent_name": f"{agent['firstName']} {agent['lastName']}",
                "period": period,
                "business_units": business_unit_costs,
                "total_costs": round(total_agent_costs, 2),
                "invoices_found": len(all_invoices),
                "calculation_date": datetime.now().isoformat()
            }
            
            logger.info(f"✅ Obliczono koszty dla ajenta {agent_id}: {total_agent_costs} zł")
            return result
            
        except Exception as e:
            error_msg = f"Błąd obliczania kosztów dla ajenta {agent_id}: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return {"error": error_msg}
    
    def _calculate_business_unit_costs(self, business_unit: Dict, all_invoices: List[Dict], period: str) -> Dict[str, Any]:
        """
        Oblicza koszty dla konkretnego business unit
        
        Args:
            business_unit: Business unit data
            all_invoices: Wszystkie faktury z Google Sheets
            period: Okres rozliczeniowy
            
        Returns:
            Dict z kosztami business unit
        """
        try:
            bu_name = business_unit.get('name', 'Unknown')
            bu_lokal = business_unit.get('lokal', '')
            bu_room_count = business_unit.get('roomCount', 1.0)
            
            logger.info(f"📊 Obliczam koszty dla {bu_name} (lokal: {bu_lokal}, sale: {bu_room_count})")
            
            # Pobierz kategorie z billingType = 'Ajent'
            agent_categories = self._get_agent_billing_categories()
            
            # Filtruj faktury dla tego lokalu i kategorii ajentowych
            relevant_invoices = []
            for invoice in all_invoices:
                if self._invoice_matches_business_unit(invoice, business_unit, agent_categories):
                    relevant_invoices.append(invoice)
            
            logger.info(f"🔍 Znaleziono {len(relevant_invoices)} faktur dla {bu_name}")
            
            # Oblicz koszty per kategoria
            category_costs = {}
            total_costs = 0.0
            
            for invoice in relevant_invoices:
                category = invoice.get('kategoria', 'Inne')
                net_amount = self._extract_net_amount(invoice)
                
                # Znajdź mnożnik dla kategorii
                multiplier = self._get_category_multiplier(category)
                
                # Oblicz proporcjonalny koszt
                proportional_cost = self._calculate_proportional_cost(
                    base_amount=net_amount,
                    multiplier=multiplier,
                    bu_room_count=bu_room_count,
                    lokal=bu_lokal
                )
                
                # Dodaj do kategorii
                if category not in category_costs:
                    category_costs[category] = {
                        'base_amount': 0.0,
                        'multiplier': multiplier,
                        'proportional_cost': 0.0,
                        'invoice_count': 0
                    }
                
                category_costs[category]['base_amount'] += net_amount
                category_costs[category]['proportional_cost'] += proportional_cost
                category_costs[category]['invoice_count'] += 1
                total_costs += proportional_cost
            
            result = {
                "business_unit_id": business_unit.get('id'),
                "name": bu_name,
                "lokal": bu_lokal,
                "room_count": bu_room_count,
                "category_costs": category_costs,
                "total_costs": round(total_costs, 2),
                "relevant_invoices": len(relevant_invoices)
            }
            
            logger.info(f"💰 {bu_name}: {total_costs} zł (z {len(relevant_invoices)} faktur)")
            return result
            
        except Exception as e:
            logger.error(f"❌ Błąd obliczania kosztów business unit {business_unit.get('name')}: {e}")
            return {
                "business_unit_id": business_unit.get('id'),
                "name": business_unit.get('name', 'Unknown'),
                "error": str(e),
                "total_costs": 0.0
            }
    
    def _get_agent_billing_categories(self) -> Dict[str, Dict]:
        """Zwraca kategorie z billingType = 'Ajent' z mnożnikami"""
        categories = self.memory.get_kategorie()
        agent_categories = {}
        
        for cat in categories:
            if isinstance(cat, dict) and cat.get('billingType') == 'Ajent':
                agent_categories[cat['name']] = {
                    'multiplier': cat.get('multiplier', 1.0),
                    'billingType': cat['billingType']
                }
        
        logger.info(f"🏷️ Znaleziono {len(agent_categories)} kategorii ajentowych: {list(agent_categories.keys())}")
        return agent_categories
    
    def _get_category_multiplier(self, category_name: str) -> float:
        """Pobiera mnożnik dla kategorii"""
        categories = self.memory.get_kategorie()
        
        for cat in categories:
            if isinstance(cat, dict) and cat.get('name') == category_name:
                return cat.get('multiplier', 1.0)
        
        return 1.0  # Default multiplier
    
    def _invoice_matches_business_unit(self, invoice: Dict, business_unit: Dict, agent_categories: Dict) -> bool:
        """
        Sprawdza czy faktura pasuje do business unit
        
        Kryteria:
        - Kategoria musi być w agent_categories (billingType='Ajent')
        - Lokal musi pasować do business unit
        """
        invoice_category = invoice.get('kategoria', '')
        invoice_lokal = invoice.get('lokal', '')
        
        # Sprawdź kategorię
        if invoice_category not in agent_categories:
            return False
        
        # Sprawdź lokal - prostsze mapowanie
        bu_lokal = business_unit.get('lokal', '')
        
        # Mapowanie lokali (uproszczenie dla testów)
        if 'Mieszka I 62' in bu_lokal and 'Mieszka I 62' in invoice_lokal:
            return True
        if 'Langiewicza 23' in bu_lokal and 'Langiewicza 23' in invoice_lokal:
            return True
        if 'Szczecin' in bu_lokal and 'Szczecin' in invoice_lokal:
            return True
        if 'Poznań' in bu_lokal and 'Poznań' in invoice_lokal:
            return True
        
        # Fallback - jeśli nie ma jasnego mapowania
        return bu_lokal in invoice_lokal or invoice_lokal in bu_lokal
    
    def _calculate_proportional_cost(self, base_amount: float, multiplier: float, 
                                   bu_room_count: float, lokal: str) -> float:
        """
        Oblicza proporcjonalny koszt dla business unit
        
        Args:
            base_amount: Kwota netto z faktury
            multiplier: Mnożnik kategorii (np. 1.15 dla czynszu)
            bu_room_count: Ilość sal business unit
            lokal: Nazwa lokalu (do sprawdzenia czy dzielić na sale)
        """
        # Zastosuj mnożnik
        multiplied_amount = base_amount * multiplier
        
        # Dla niektórych lokali dzielimy proporcjonalnie po salach
        # TODO: Docelowo z Google Sheets pobierać info o całkowitej liczbie sal w lokalu
        total_rooms_in_location = self._get_total_rooms_for_location(lokal)
        
        if total_rooms_in_location > 0:
            proportion = bu_room_count / total_rooms_in_location
            proportional_cost = multiplied_amount * proportion
        else:
            # Jeśli nie wiemy ile sal, cały koszt idzie na business unit
            proportional_cost = multiplied_amount
        
        return round(proportional_cost, 2)
    
    def _get_total_rooms_for_location(self, lokal: str) -> float:
        """
        Pobiera całkowitą liczbę sal w lokalu
        
        Bazuje na sumie roomCount wszystkich business units w tym lokalu
        """
        try:
            total_rooms = 0.0
            all_agents = self.memory.get_ajenci()
            
            for agent in all_agents:
                for bu in agent.get('businessUnits', []):
                    bu_lokal = bu.get('lokal', '')
                    if self._locations_match(lokal, bu_lokal):
                        total_rooms += bu.get('roomCount', 0.0)
            
            logger.info(f"🏢 Lokal '{lokal}': łącznie {total_rooms} sal")
            return total_rooms
            
        except Exception as e:
            logger.error(f"❌ Błąd pobierania liczby sal dla lokalu {lokal}: {e}")
            return 0.0
    
    def _locations_match(self, location1: str, location2: str) -> bool:
        """Sprawdza czy dwa lokale to ten sam lokal"""
        # Uproszczone porównanie - można rozbudować
        return location1 in location2 or location2 in location1
    
    def _extract_net_amount(self, invoice: Dict) -> float:
        """Wyciąga kwotę netto z faktury"""
        try:
            net_str = invoice.get('kwota_netto', '0')
            if isinstance(net_str, str):
                # Usuń waluty i skonwertuj
                net_str = net_str.replace('zł', '').replace(' ', '').replace(',', '.')
            return float(net_str)
        except (ValueError, TypeError):
            logger.warning(f"⚠️ Nie można wyciągnąć kwoty netto z faktury: {invoice}")
            return 0.0
    
    def _parse_period(self, period: str) -> tuple:
        """
        Parsuje okres typu "15.06.25-14.07.25" na daty
        
        Returns:
            tuple: (start_date, end_date) lub (None, None) przy błędzie
        """
        try:
            start_str, end_str = period.split('-')
            
            # Parsuj daty
            start_parts = start_str.split('.')
            end_parts = end_str.split('.')
            
            # Zakładamy format DD.MM.YY
            start_date = f"20{start_parts[2]}-{start_parts[1]}-{start_parts[0]}"
            end_date = f"20{end_parts[2]}-{end_parts[1]}-{end_parts[0]}"
            
            return start_date, end_date
            
        except Exception as e:
            logger.error(f"❌ Błąd parsowania okresu {period}: {e}")
            return None, None

# Global instance
cost_service = CostService()