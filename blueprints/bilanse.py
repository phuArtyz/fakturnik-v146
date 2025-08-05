#!/usr/bin/env python3
# 📊 Bilanse Blueprint - Monthly billing calculations
# Handles cost calculations and monthly balance generation

from flask import Blueprint, render_template, jsonify, request
import logging
from datetime import datetime
from services.cost_service import cost_service
from services.monthly_balance_calculator import monthly_calculator
from services.system_memory_wrapper import get_system_memory

# Create blueprint
bilanse_bp = Blueprint('bilanse', __name__)

logger = logging.getLogger(__name__)

@bilanse_bp.route('/bilanse')
def bilanse_page():
    """Strona główna bilansów miesięcznych"""
    memory = get_system_memory()
    ajenci = memory.get_ajenci()
    return render_template('bilanse/index.html', ajenci=ajenci)

@bilanse_bp.route('/bilanse/test')
def test_cost_service():
    """Strona testowa Cost Service"""
    memory = get_system_memory()
    ajenci = memory.get_ajenci()
    return render_template('bilanse/test.html', ajenci=ajenci)

# === API ENDPOINTS ===

@bilanse_bp.route('/api/bilanse/agent/<int:agent_id>/period/<period>')
def get_agent_costs(agent_id, period):
    """
    API endpoint do pobierania kosztów ajenta za okres
    
    Args:
        agent_id: ID ajenta
        period: Okres w formacie "15.06.25-14.07.25"
    """
    try:
        logger.info(f"🧮 Pobieranie kosztów dla ajenta {agent_id}, okres {period}")
        
        costs_data = cost_service.get_agent_costs_for_period(agent_id, period)
        
        if 'error' in costs_data:
            return jsonify({'error': costs_data['error']}), 400
        
        return jsonify({
            'success': True,
            'data': costs_data
        })
        
    except Exception as e:
        error_msg = f"Błąd pobierania kosztów: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@bilanse_bp.route('/api/bilanse/test-sheets')
def test_sheets_connection():
    """Testuje połączenie z Google Sheets"""
    try:
        from services.google_sheets_reader import sheets_reader
        
        test_result = sheets_reader.test_connection()
        
        return jsonify({
            'success': True,
            'connection_test': test_result
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f"Błąd testowania połączenia: {str(e)}"
        }), 500

@bilanse_bp.route('/api/bilanse/categories')
def get_agent_categories():
    """Zwraca kategorie z billingType = 'Ajent'"""
    try:
        memory = get_system_memory()
        all_categories = memory.get_kategorie()
        
        agent_categories = []
        for cat in all_categories:
            if isinstance(cat, dict) and cat.get('billingType') == 'Ajent':
                agent_categories.append({
                    'name': cat['name'],
                    'billingType': cat['billingType'],
                    'multiplier': cat.get('multiplier', 1.0)
                })
        
        return jsonify({
            'success': True,
            'categories': agent_categories,
            'count': len(agent_categories)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f"Błąd pobierania kategorii: {str(e)}"
        }), 500

@bilanse_bp.route('/api/bilanse/periods')
def get_available_periods():
    """Zwraca dostępne okresy rozliczeniowe z Google Sheets"""
    try:
        from services.google_sheets_reader import sheets_reader
        
        periods = sheets_reader.get_available_periods()
        
        return jsonify({
            'success': True,
            'periods': periods,
            'count': len(periods)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f"Błąd pobierania okresów: {str(e)}"
        }), 500

@bilanse_bp.route('/api/bilanse/calculate-all/<period>')
def calculate_all_agents_for_period(period):
    """
    Oblicza koszty dla wszystkich ajentów w danym okresie
    
    Args:
        period: Okres w formacie "15.06.25-14.07.25"
    """
    try:
        logger.info(f"🧮 Obliczanie kosztów dla wszystkich ajentów, okres {period}")
        
        memory = get_system_memory()
        all_agents = memory.get_ajenci()
        
        results = []
        
        for agent in all_agents:
            if not agent.get('active', True):
                continue  # Pomiń nieaktywnych ajentów
            
            agent_id = agent.get('id')
            costs_data = cost_service.get_agent_costs_for_period(agent_id, period)
            
            if 'error' not in costs_data:
                results.append(costs_data)
            else:
                logger.warning(f"⚠️ Błąd obliczania kosztów dla ajenta {agent_id}: {costs_data['error']}")
        
        # Posortuj wyniki według total_costs (malejąco)
        results.sort(key=lambda x: x.get('total_costs', 0), reverse=True)
        
        total_all_costs = sum(result.get('total_costs', 0) for result in results)
        
        return jsonify({
            'success': True,
            'period': period,
            'agents_processed': len(results),
            'total_costs_all_agents': round(total_all_costs, 2),
            'calculation_date': datetime.now().isoformat(),
            'results': results
        })
        
    except Exception as e:
        error_msg = f"Błąd obliczania kosztów dla wszystkich ajentów: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@bilanse_bp.route('/api/bilanse/monthly/<int:agent_id>/period/<period>')
def calculate_monthly_balance(agent_id, period):
    """
    API endpoint do obliczania miesięcznego bilansu ajenta
    
    Args:
        agent_id: ID ajenta
        period: Okres w formacie "15.06.25-14.07.25"
    """
    try:
        logger.info(f"🧮 Obliczanie miesięcznego bilansu dla ajenta {agent_id}, okres {period}")
        
        balance_data = monthly_calculator.calculate_agent_balance(agent_id, period)
        
        if 'error' in balance_data:
            return jsonify({'error': balance_data['error']}), 400
        
        return jsonify({
            'success': True,
            'data': balance_data
        })
        
    except Exception as e:
        error_msg = f"Błąd obliczania miesięcznego bilansu: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@bilanse_bp.route('/api/bilanse/save-balance', methods=['POST'])
def save_monthly_balance():
    """Zapisuje obliczony bilans miesięczny"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Brak danych bilansu'}), 400
        
        # Zapisz każdy bilans z tablicy
        saved_count = 0
        for balance in data.get('balances', []):
            if monthly_calculator.save_monthly_balance(balance):
                saved_count += 1
        
        return jsonify({
            'success': True,
            'message': f'Zapisano {saved_count} bilansów',
            'saved_count': saved_count
        })
        
    except Exception as e:
        error_msg = f"Błąd zapisu bilansu: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@bilanse_bp.route('/api/bilanse/period/<period>')
def get_balances_for_period(period):
    """Zwraca wszystkie bilanse za okres"""
    try:
        balances = monthly_calculator.get_balances_for_period(period)
        
        return jsonify({
            'success': True,
            'period': period,
            'balances': balances,
            'count': len(balances)
        })
        
    except Exception as e:
        error_msg = f"Błąd pobierania bilansów za okres: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500