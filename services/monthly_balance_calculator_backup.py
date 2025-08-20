#!/usr/bin/env python3
# 💰 Monthly Balance Calculator - Core billing logic
# Integrates revenues + costs → generates monthly balances

import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from services.revenue_service import get_revenue_service
from services.system_memory import get_system_memory

logger = logging.getLogger(__name__)

class MonthlyBalanceCalculator:
    """
    Core billing calculator - łączy przychody z kosztami
    Obsługuje billing_mode: separate (osobne faktury) vs consolidated (jedna faktura)
    """
    
    def __init__(self):
        self.memory = get_system_memory()
        self.revenue_service = get_revenue_service()
        self.balances_file = './monthly_balances.json'
        self._load_or_create_balances()
    
    def _load_or_create_balances(self):
        """Ładuje lub tworzy plik z bilansami miesięcznymi"""
        if os.path.exists(self.balances_file):
            try:
                with open(self.balances_file, 'r', encoding='utf-8') as f:
                    self.balances_data = json.load(f)
                logger.info(f"✅ Załadowano {len(self.balances_data.get('balances', []))} bilansów miesięcznych")
            except Exception as e:
                logger.error(f"❌ Błąd ładowania bilansów: {e}")
                self.balances_data = self._create_default_structure()
        else:
            self.balances_data = self._create_default_structure()
    
    def _create_default_structure(self):
        """Tworzy domyślną strukturę pliku bilansów"""
        return {
            "version": "1.0",
            "last_updated": datetime.now().isoformat(),
            "balances": []
        }
    
    def calculate_agent_balance(self, agent_id: int, period: str) -> Dict[str, Any]:
        """
        Główna funkcja - oblicza bilans ajenta za okres
        
        Args:
            agent_id: ID ajenta  
            period: Okres w formacie "15.06.25-14.07.25"
            
        Returns:
            Dict z bilansem ajenta (może być jeden lub więcej w zależności od billing_mode)
        """
        try:
            # Pobierz ajenta
            agent = self.memory.get_ajent(agent_id)
            if not agent:
                return {"error": f"Nie znaleziono ajenta o ID {agent_id}"}
            
            agent_name = f"{agent['firstName']} {agent['lastName']}"
            billing_mode = agent.get('billingMode', 'separate')  # default: separate
            
            logger.info(f"🧮 Obliczam bilans dla {agent_name} (mode: {billing_mode}) za {period}")
            
            # Pobierz business units ajenta
            business_units = agent.get('businessUnits', [])
            if not business_units:
                return {
                    "agent_id": agent_id,
                    "agent_name": agent_name,
                    "period": period,
                    "billing_mode": billing_mode,
                    "balances": [],
                    "total_balance": 0.0,
                    "invoices_to_generate": 0
                }
            
            # Oblicz bilanse per business unit
            business_unit_balances = []
            
            for bu in business_units:
                bu_balance = self._calculate_business_unit_balance(bu, period)
                business_unit_balances.append(bu_balance)
            
            # Zastosuj billing_mode
            result = self._apply_billing_mode(agent, business_unit_balances, period)
            
            logger.info(f"✅ {agent_name}: {result['total_balance']} zł, faktury: {result['invoices_to_generate']}")
            return result
            
        except Exception as e:
            error_msg = f"Błąd obliczania bilansu ajenta {agent_id}: {str(e)}"
            logger.error(f"❌ {error_msg}")
            return {"error": error_msg}
    
    def _calculate_business_unit_balance(self, business_unit: Dict, period: str) -> Dict[str, Any]:
        """
        Oblicza bilans dla pojedynczego business unit
        
        Args:
            business_unit: Dane business unit
            period: Okres rozliczeniowy
            
        Returns:
            Dict z bilansem business unit
        """
        try:
            bu_id = business_unit.get('id')
            bu_name = business_unit.get('name', 'Unknown')
            csv_id = business_unit.get('csvId')
            
            logger.info(f"📊 Business unit: {bu_name} (CSV ID: {csv_id})")
            
            # 1. PRZYCHODY z revenue_service
            revenues = self._get_business_unit_revenues(csv_id, period)
            total_revenues = revenues.get('total_amount', 0.0)
            
            # 2. KOSZTY z cost_service (znajdź ajenta dla tego BU)
            agent_id = self._find_agent_for_business_unit(bu_id)
            costs = self._get_business_unit_costs(agent_id, business_unit, period)
            total_costs = costs.get('total_costs', 0.0)
            
            # 3. BILANS = PRZYCHODY - KOSZTY
            monthly_balance = round(total_revenues - total_costs, 2)
            
            # 4. POPRZEDNIE SALDO (TODO: implement cumulative logic)
            previous_cumulative = self._get_previous_cumulative_balance(bu_id, period)
            cumulative_balance = round(previous_cumulative + monthly_balance, 2)
            
            # 5. CZY GENEROWAĆ FAKTURĘ
            invoice_required = cumulative_balance > 0
            
            result = {
                "business_unit_id": bu_id,
                "business_unit_name": bu_name,
                "csv_id": csv_id,
                "period": period,
                "revenues": revenues,
                "costs": costs,
                "total_revenues": total_revenues,
                "total_costs": total_costs,
                "monthly_balance": monthly_balance,
                "previous_cumulative": previous_cumulative,
                "cumulative_balance": cumulative_balance,
                "invoice_required": invoice_required,
                "calculation_date": datetime.now().isoformat()
            }
            
            logger.info(f"💰 {bu_name}: {total_revenues} - {total_costs} = {monthly_balance} zł (skumulowane: {cumulative_balance})")
            return result
            
        except Exception as e:
            logger.error(f"❌ Błąd obliczania business unit {business_unit.get('name')}: {e}")
            return {
                "business_unit_id": business_unit.get('id'),
                "business_unit_name": business_unit.get('name', 'Unknown'),
                "error": str(e),
                "monthly_balance": 0.0,
                "cumulative_balance": 0.0,
                "invoice_required": False
            }
    
    def _get_business_unit_revenues(self, csv_id: str, period: str) -> Dict[str, Any]:
        """Pobiera przychody dla business unit z revenue_service"""
        try:
            revenues = self.revenue_service.get_revenues_for_csv_id(csv_id, period)
            return revenues
            
        except Exception as e:
            logger.warning(f"⚠️ Brak przychodów dla CSV ID {csv_id}: {e}")
            return {
                "total_amount": 0.0,
                "revenue_breakdown": {},
                "entries_count": 0
            }
    
    def _get_business_unit_costs(self, agent_id: int, business_unit: Dict, period: str) -> Dict[str, Any]:
        """Pobiera koszty dla business unit z cost_service"""
        try:
            # Lazy import - używamy database zamiast Google Sheets
            from services.database_cost_service import database_cost_service
            
            # Użyj database_cost_service do obliczenia kosztów ajenta
            agent_costs = database_cost_service.get_agent_costs_for_period(agent_id, period)
            
            if 'error' in agent_costs:
                logger.warning(f"⚠️ Błąd kosztów dla ajenta {agent_id}: {agent_costs['error']}")
                return {"total_costs": 0.0, "cost_breakdown": {}}
            
            # Znajdź koszty dla tego konkretnego business unit
            bu_id = business_unit.get('id')
            for bu_costs in agent_costs.get('business_units', []):
                if bu_costs.get('business_unit_id') == bu_id:
                    return {
                        "total_costs": bu_costs.get('total_costs', 0.0),
                        "cost_breakdown": bu_costs.get('category_costs', {}),
                        "relevant_invoices": bu_costs.get('relevant_invoices', 0)
                    }
            
            # Jeśli nie znaleziono tego BU w kosztach
            logger.warning(f"⚠️ Brak kosztów dla business unit {bu_id}")
            return {"total_costs": 0.0, "cost_breakdown": {}}
            
        except Exception as e:
            logger.warning(f"⚠️ Błąd pobierania kosztów dla business unit {business_unit.get('name')}: {e}")
            return {"total_costs": 0.0, "cost_breakdown": {}}
    
    def _find_agent_for_business_unit(self, bu_id: str) -> Optional[int]:
        """Znajdź agenta który ma ten business unit"""
        all_agents = self.memory.get_ajenci()
        
        for agent in all_agents:
            for bu in agent.get('businessUnits', []):
                if bu.get('id') == bu_id:
                    return agent.get('id')
        
        return None
    
    def _apply_billing_mode(self, agent: Dict, bu_balances: List[Dict], period: str) -> Dict[str, Any]:
        """
        Stosuje billing_mode:
        - separate: każdy business unit = osobny bilans (osobna faktura)
        - consolidated: wszystkie business units = jeden bilans (jedna faktura)
        """
        agent_id = agent.get('id')
        agent_name = f"{agent['firstName']} {agent['lastName']}"
        billing_mode = agent.get('billingMode', 'separate')
        
        if billing_mode == 'consolidated':
            # CONSOLIDATED: jedna faktura na wszystko
            total_revenues = sum(bu.get('total_revenues', 0) for bu in bu_balances)
            total_costs = sum(bu.get('total_costs', 0) for bu in bu_balances)
            monthly_balance = round(total_revenues - total_costs, 2)
            
            # Skumulowane saldo (suma z wszystkich BU)
            cumulative_balance = sum(bu.get('cumulative_balance', 0) for bu in bu_balances)
            
            consolidated_balance = {
                "billing_id": f"{agent_id}_{period}_consolidated",
                "agent_id": agent_id,
                "agent_name": agent_name,
                "period": period,
                "billing_mode": "consolidated",
                "business_units": [bu.get('business_unit_id') for bu in bu_balances],
                "business_unit_details": bu_balances,
                "total_revenues": total_revenues,
                "total_costs": total_costs,
                "monthly_balance": monthly_balance,
                "cumulative_balance": cumulative_balance,
                "invoice_required": cumulative_balance > 0,
                "calculation_date": datetime.now().isoformat()
            }
            
            return {
                "agent_id": agent_id,
                "agent_name": agent_name,
                "period": period,
                "billing_mode": "consolidated",
                "balances": [consolidated_balance],
                "total_balance": monthly_balance,
                "invoices_to_generate": 1 if cumulative_balance > 0 else 0
            }
        
        else:
            # SEPARATE: każdy business unit = osobna faktura
            separate_balances = []
            invoices_count = 0
            total_balance = 0
            
            for bu_balance in bu_balances:
                billing_entry = {
                    "billing_id": f"{agent_id}_{period}_{bu_balance.get('business_unit_id')}",
                    "agent_id": agent_id,
                    "agent_name": agent_name,
                    "period": period,
                    "billing_mode": "separate",
                    "business_unit_id": bu_balance.get('business_unit_id'),
                    "business_unit_name": bu_balance.get('business_unit_name'),
                    "csv_id": bu_balance.get('csv_id'),
                    "total_revenues": bu_balance.get('total_revenues', 0),
                    "total_costs": bu_balance.get('total_costs', 0),
                    "monthly_balance": bu_balance.get('monthly_balance', 0),
                    "cumulative_balance": bu_balance.get('cumulative_balance', 0),
                    "invoice_required": bu_balance.get('invoice_required', False),
                    "calculation_date": datetime.now().isoformat()
                }
                
                separate_balances.append(billing_entry)
                total_balance += bu_balance.get('monthly_balance', 0)
                
                if bu_balance.get('invoice_required'):
                    invoices_count += 1
            
            return {
                "agent_id": agent_id,
                "agent_name": agent_name,
                "period": period,
                "billing_mode": "separate",
                "balances": separate_balances,
                "total_balance": round(total_balance, 2),
                "invoices_to_generate": invoices_count
            }
    
    def _get_previous_cumulative_balance(self, bu_id: str, current_period: str) -> float:
        """
        Pobiera poprzednie skumulowane saldo dla business unit
        TODO: Implement proper period logic (previous period calculation)
        """
        try:
            # Na razie zwróć 0 - w przyszłości znajdź poprzedni okres
            return 0.0
        except Exception as e:
            logger.warning(f"⚠️ Błąd pobierania poprzedniego salda dla {bu_id}: {e}")
            return 0.0
    
    def save_monthly_balance(self, balance_data: Dict) -> bool:
        """Zapisuje bilans miesięczny do pliku"""
        try:
            # Znajdź i zaktualizuj istniejący bilans lub dodaj nowy
            billing_id = balance_data.get('billing_id')
            
            # Usuń poprzedni bilans o tym ID jeśli istnieje
            self.balances_data['balances'] = [
                b for b in self.balances_data['balances'] 
                if b.get('billing_id') != billing_id
            ]
            
            # Dodaj nowy bilans
            self.balances_data['balances'].append(balance_data)
            self.balances_data['last_updated'] = datetime.now().isoformat()
            
            # Zapisz do pliku
            with open(self.balances_file, 'w', encoding='utf-8') as f:
                json.dump(self.balances_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Zapisano bilans {billing_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Błąd zapisu bilansu: {e}")
            return False
    
    def get_balances_for_period(self, period: str) -> List[Dict]:
        """Zwraca wszystkie bilanse dla okresu"""
        return [
            balance for balance in self.balances_data.get('balances', [])
            if balance.get('period') == period
        ]
    
    def get_agent_balances(self, agent_id: int, period: Optional[str] = None) -> List[Dict]:
        """Zwraca bilanse dla ajenta (opcjonalnie za okres)"""
        balances = [
            balance for balance in self.balances_data.get('balances', [])
            if balance.get('agent_id') == agent_id
        ]
        
        if period:
            balances = [b for b in balances if b.get('period') == period]
        
        return balances

# Global instance
monthly_calculator = MonthlyBalanceCalculator()