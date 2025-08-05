#!/usr/bin/env python3
# 📈 Agent History Blueprint - Full billing history for individual agents
# Separate file for agent history management

from flask import Blueprint, render_template, jsonify, request
import logging
from datetime import datetime, timedelta
from services.monthly_balance_calculator import monthly_calculator
from services.system_memory_wrapper import get_system_memory

# Create blueprint
agent_history_bp = Blueprint('agent_history', __name__)

logger = logging.getLogger(__name__)

@agent_history_bp.route('/agent/<int:agent_id>/history')
def agent_history_page(agent_id):
    """Strona z pełną historią bilansów ajenta"""
    memory = get_system_memory()
    agent = memory.get_ajent(agent_id)
    
    if not agent:
        return render_template('error.html', 
                             error_title="Ajent nie znaleziony",
                             error_message=f"Nie znaleziono ajenta o ID {agent_id}"), 404
    
    return render_template('agent/history.html', 
                         agent=agent,
                         moment=datetime.now())

@agent_history_bp.route('/api/agent/<int:agent_id>/history')
def get_agent_history(agent_id):
    """
    API endpoint - zwraca historię bilansów ajenta
    
    Returns:
        JSON z listą bilansów dla wszystkich okresów
    """
    try:
        memory = get_system_memory()
        agent = memory.get_ajent(agent_id)
        
        if not agent:
            return jsonify({'error': f'Nie znaleziono ajenta o ID {agent_id}'}), 404
        
        # Generate last 12 billing periods
        periods = generate_historical_periods(12)
        
        # Get balances for each period
        history = []
        cumulative_balance = 0.0  # Saldo narastające
        
        for period in reversed(periods):  # Od najstarszego do najnowszego
            # Get balance for period
            balance_data = monthly_calculator.calculate_agent_balance(agent_id, period['value'])
            
            if 'error' not in balance_data:
                monthly_balance = balance_data.get('total_balance', 0)
                cumulative_balance += monthly_balance
                
                # Determine invoice info
                invoice_info = {
                    'amount': 0.0,
                    'date': '',
                    'number': ''
                }
                
                if cumulative_balance > 0:
                    # Mock invoice data - docelowo z agent_invoices.json
                    invoice_info = {
                        'amount': cumulative_balance,
                        'date': get_invoice_date(period['value']),
                        'number': f'FV/{period["value"]}'
                    }
                    # Reset cumulative after invoice
                    cumulative_balance = 0.0
                
                history.append({
                    'period': period['value'],
                    'period_label': period['label'],
                    'monthly_balance': monthly_balance,
                    'cumulative_balance': cumulative_balance,
                    'invoice': invoice_info,
                    'status': cumulative_balance,
                    'revenues': balance_data.get('total_revenues', 0),
                    'costs': balance_data.get('total_costs', 0)
                })
            else:
                # No data for this period
                history.append({
                    'period': period['value'],
                    'period_label': period['label'],
                    'monthly_balance': 0.0,
                    'cumulative_balance': cumulative_balance,
                    'invoice': {'amount': 0.0, 'date': '', 'number': ''},
                    'status': cumulative_balance,
                    'revenues': 0.0,
                    'costs': 0.0
                })
        
        return jsonify({
            'success': True,
            'agent': {
                'id': agent['id'],
                'name': f"{agent['firstName']} {agent['lastName']}",
                'city': agent.get('city', ''),
                'business_units': len(agent.get('businessUnits', []))
            },
            'history': history
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania historii ajenta {agent_id}: {e}")
        return jsonify({'error': str(e)}), 500

def generate_historical_periods(count):
    """Generuje listę okresów rozliczeniowych wstecz"""
    periods = []
    today = datetime.now()
    
    for i in range(count):
        # Calculate period for i months ago
        date = today - timedelta(days=30 * i)
        month = date.month - 1  # Previous month for period
        year = date.year
        
        if month < 1:
            month = 12
            year -= 1
            
        # If before 15th, go one more month back
        if date.day < 15:
            month -= 1
            if month < 1:
                month = 12
                year -= 1
        
        # Calculate end month
        end_month = month + 1
        end_year = year
        
        if end_month > 12:
            end_month = 1
            end_year += 1
        
        # Format period
        period_str = f"15.{month:02d}.{str(year)[-2:]}-14.{end_month:02d}.{str(end_year)[-2:]}"
        
        # Create label - use period format instead of month names
        label = f"15.{month:02d}-14.{end_month:02d}"
        
        periods.append({
            'value': period_str,
            'label': label
        })
    
    return periods

def get_invoice_date(period):
    """Zwraca datę wystawienia faktury dla okresu (ostatni dzień okresu)"""
    # Parse end date from period
    end_part = period.split('-')[1]  # "14.08.25"
    day, month, year = end_part.split('.')
    return f"{day}.{month}.20{year}"