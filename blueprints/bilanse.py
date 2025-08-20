#!/usr/bin/env python3
# 💰 Bilanse Blueprint - Balance Management System  
# Fakturnik v1.45 - Business Unit Level Billing with API

from flask import Blueprint, render_template, jsonify, request, g
from services.billing_service_v2 import get_billing_service_v2
import logging

logger = logging.getLogger(__name__)

# Create blueprint for balance management
bilanse_bp = Blueprint('bilanse', __name__, url_prefix='/bilanse')

# ============================================================================
# MAIN ROUTES
# ============================================================================

@bilanse_bp.route('/')
def bilanse_main():
    """Main balances page - table of all agents with balances"""
    try:
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        billing_service = get_billing_service_v2()
        
        # Get available periods
        periods = billing_service.get_available_periods()
        
        # Get current period or first available
        current_period = billing_service.get_current_billing_period()
        if current_period not in periods and periods:
            current_period = periods[0]
        
        return render_template('bilanse/bilanse.html', 
                             periods=periods,
                             current_period=current_period)
                             
    except Exception as e:
        logger.error(f"❌ Bilanse page error: {e}")
        return render_template('bilanse/bilanse.html', 
                             periods=[],
                             current_period=None,
                             error=str(e))

@bilanse_bp.route('/ajent/<int:agent_id>')
def bilanse_agent_detail(agent_id):
    """Detailed balance view for specific agent"""
    try:
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        billing_service = get_billing_service_v2()
        
        # Get periods and current period
        periods = billing_service.get_available_periods()
        current_period = request.args.get('period')
        
        if not current_period:
            current_period = billing_service.get_current_billing_period()
            if current_period not in periods and periods:
                current_period = periods[0]
        
        return render_template('bilanse/bilanse_detail.html',
                             agent_id=agent_id,
                             periods=periods, 
                             current_period=current_period)
                             
    except Exception as e:
        logger.error(f"❌ Balance detail page error for agent {agent_id}: {e}")
        return render_template('bilanse/bilanse_detail.html',
                             agent_id=agent_id,
                             periods=[],
                             current_period=None,
                             error=str(e))

# ============================================================================
# API ENDPOINTS
# ============================================================================

@bilanse_bp.route('/api/bilanse/periods')
def api_periods():
    """API endpoint for available balance periods"""
    try:
        billing_service = get_billing_service_v2()
        periods = billing_service.get_available_periods()
        current_period = billing_service.get_current_billing_period()
        
        period_options = [{'value': p, 'label': p} for p in periods]
        
        return jsonify({
            'success': True,
            'periods': period_options,
            'current_period': current_period
        })
        
    except Exception as e:
        logger.error(f"❌ Periods API error: {e}")
        return jsonify({'error': str(e)}), 500

@bilanse_bp.route('/api/bilanse/data')
def api_bilanse_data():
    """API endpoint for balance data with period filtering"""
    try:
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        period = request.args.get('period')
        agent_ids = request.args.getlist('agent_ids', type=int)  # Optional filter
        force = request.args.get('force', 'false').lower() == 'true'  # Force recalculation
        
        billing_service = get_billing_service_v2()
        
        if not period:
            # Get current period
            period = billing_service.get_current_billing_period()
        
        # Calculate balances for period
        result = billing_service.calculate_period_balances(period, agent_ids if agent_ids else None, force)
        
        if not result.get('success'):
            return jsonify({'error': result.get('error', 'Unknown error')}), 500
        
        return jsonify({
            'success': True,
            'period': period,
            'agents': result['agents'],
            'summary': result['summary'],
            'calculation_date': result['calculation_date']
        })
        
    except Exception as e:
        logger.error(f"❌ Bilanse API error: {e}")
        return jsonify({'error': str(e)}), 500

@bilanse_bp.route('/api/bilanse/agent/<int:agent_id>')
def api_agent_balance_detail(agent_id):
    """API endpoint for detailed agent balance breakdown"""
    try:
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        period = request.args.get('period')
        billing_service = get_billing_service_v2()
        
        if not period:
            period = billing_service.get_current_billing_period()
        
        # Get detailed balance for agent
        balance_result = billing_service.calculate_agent_balance(agent_id, period)
        
        if 'error' in balance_result:
            return jsonify({'error': balance_result['error']}), 404
        
        return jsonify({
            'success': True,
            'agent_balance': balance_result
        })
        
    except Exception as e:
        logger.error(f"❌ Agent balance detail API error for agent {agent_id}: {e}")
        return jsonify({'error': str(e)}), 500

@bilanse_bp.route('/api/bilanse/summary')
def api_bilanse_summary():
    """API endpoint for balance summary statistics"""
    try:
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        period = request.args.get('period')
        billing_service = get_billing_service_v2()
        
        if not period:
            period = billing_service.get_current_billing_period()
        
        # Get period balances for summary
        result = billing_service.calculate_period_balances(period)
        
        if not result.get('success'):
            return jsonify({'error': result.get('error', 'Unknown error')}), 500
        
        return jsonify({
            'success': True,
            'period': period,
            'summary': result['summary'],
            'agents_count': len(result['agents']),
            'calculation_date': result['calculation_date']
        })
        
    except Exception as e:
        logger.error(f"❌ Bilanse summary API error: {e}")
        return jsonify({'error': str(e)}), 500

@bilanse_bp.route('/api/bilanse/test')
def api_test_calculations():
    """Test endpoint to verify billing calculations work"""
    try:
        # Skip auth for testing
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
        billing_service = get_billing_service_v2()
        
        # Test basic functionality
        current_period = billing_service.get_current_billing_period()
        periods = billing_service.get_available_periods()
        
        # Get agents with business units
        agents = billing_service.get_all_agents_with_business_units()
        active_agents = {aid: agent for aid, agent in agents.items() if agent['active'] and agent['business_units']}
        
        test_results = {
            'current_period': current_period,
            'available_periods': periods,
            'total_agents': len(agents),
            'active_agents_with_business_units': len(active_agents),
            'sample_agent': list(active_agents.values())[0] if active_agents else None
        }
        
        # Test calculation for first agent if available
        if active_agents:
            first_agent_id = list(active_agents.keys())[0]
            if periods:
                test_period = periods[0]
                balance_test = billing_service.calculate_agent_balance(first_agent_id, test_period)
                test_results['sample_calculation'] = balance_test
        
        return jsonify({
            'success': True,
            'test_results': test_results
        })
        
    except Exception as e:
        logger.error(f"❌ Test calculations error: {e}")
        return jsonify({'error': str(e)}), 500