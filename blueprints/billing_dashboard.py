#!/usr/bin/env python3
# 🏢 Billing Dashboard Blueprint - Modern Enterprise Dashboard
# Fakturnik v2.0 - Complete billing system with Context7 & Ref patterns

from flask import Blueprint, render_template, jsonify, request, session, redirect, url_for
import logging
import json
from datetime import datetime
from typing import Dict, List, Any

from services.billing_engine import get_billing_engine
from services.period_manager import get_period_manager
from services.system_memory import get_system_memory

logger = logging.getLogger(__name__)

# Create Blueprint
billing_dashboard_bp = Blueprint('billing_dashboard', __name__)

@billing_dashboard_bp.route('/billing/')
@billing_dashboard_bp.route('/billing/<period_code>')
def dashboard(period_code=None):
    """
    Main billing dashboard - Hybrid UI with KPI cards + data table
    
    Features:
    - KPI cards with trends (Revenue, Costs, Balance, Invoices Due)
    - Agent balance table with actions
    - Period navigation (Previous|Current|Next)
    - Real-time updates and filtering
    """
    # Check authentication and permissions
    from flask import current_app, g
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    
    user_permissions = g.user.get('permissions', [])
    if 'view_sidebar_bilanse' not in user_permissions and 'all' not in user_permissions:
        from flask import flash
        flash('Brak uprawnień do bilansów administracyjnych.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    try:
        logger.info("📊 Loading billing dashboard...")
        
        # Get period manager and current period
        period_manager = get_period_manager()
        
        if not period_code:
            period_code = period_manager.get_current_period()
        
        # Validate period
        period_info = period_manager.get_period_info(period_code)
        if not period_info.get('valid'):
            logger.warning(f"Invalid period {period_code}, using current")
            period_code = period_manager.get_current_period()
            period_info = period_manager.get_period_info(period_code)
        
        # Get period navigation
        navigation = period_manager.get_period_navigation(period_code)
        
        # Get available periods for dropdown
        available_periods = period_manager.get_available_periods(limit=12)
        
        # Get system info
        system_memory = get_system_memory()
        agents = system_memory.get_ajenci()
        total_agents = len(agents)
        
        # Template data
        template_data = {
            'current_period': period_code,
            'period_info': period_info,
            'navigation': navigation,
            'available_periods': available_periods,
            'total_agents': total_agents,
            'page_title': f'Billing Dashboard - {period_code}',
            'current_user': session.get('user_name', 'Admin'),
            'last_updated': datetime.now().isoformat(),
            'dashboard_version': 'v2.0'
        }
        
        logger.info(f"✅ Dashboard loaded for period {period_code} with {total_agents} agents")
        
        return render_template('admin/bilanse_dashboard_new_ui.html', **template_data)
        
    except Exception as e:
        logger.error(f"❌ Error loading billing dashboard: {e}")
        return render_template('error.html', 
                             error="Dashboard loading failed", 
                             message=str(e)), 500


@billing_dashboard_bp.route('/billing/api/kpis/<period_code>')
def get_kpis(period_code):
    """
    Get KPI data for dashboard cards
    
    Returns:
        JSON with total revenue, costs, balance, invoices due + trends
    """
    try:
        logger.info(f"📈 Getting KPIs for period {period_code}")
        
        billing_engine = get_billing_engine()
        period_manager = get_period_manager()
        system_memory = get_system_memory()
        
        # Get all agents
        agents = system_memory.get_ajenci()
        agent_ids = [agent.get('id') for agent in agents if agent.get('id')]
        
        # Initialize totals
        total_revenue = 0.0
        total_costs = 0.0
        total_balance = 0.0
        invoices_due_count = 0
        invoices_due_amount = 0.0
        successful_calculations = 0
        failed_calculations = 0
        
        # Calculate KPIs for all agents
        for agent_id in agent_ids:
            try:
                balance_result = billing_engine.calculate_agent_balance(agent_id, period_code)
                
                if balance_result.get('success'):
                    successful_calculations += 1
                    total_revenue += balance_result.get('total_revenue', 0.0)
                    total_costs += balance_result.get('total_costs', 0.0)
                    total_balance += balance_result.get('current_cumulative', 0.0)
                    
                    if balance_result.get('invoice_required', False):
                        invoices_due_count += 1
                        invoices_due_amount += balance_result.get('current_cumulative', 0.0)
                else:
                    failed_calculations += 1
                    logger.warning(f"Failed calculation for agent {agent_id}: {balance_result.get('error')}")
                    
            except Exception as e:
                failed_calculations += 1
                logger.error(f"Error calculating KPIs for agent {agent_id}: {e}")
        
        # Calculate trends (compare with previous period)
        previous_period = period_manager.get_previous_period(period_code)
        trends = {'revenue': 0.0, 'costs': 0.0, 'balance': 0.0, 'invoices': 0.0}
        
        if previous_period:
            try:
                prev_kpis = _calculate_previous_period_kpis(agent_ids, previous_period)
                
                if prev_kpis['total_revenue'] > 0:
                    trends['revenue'] = ((total_revenue - prev_kpis['total_revenue']) / prev_kpis['total_revenue']) * 100
                if prev_kpis['total_costs'] > 0:
                    trends['costs'] = ((total_costs - prev_kpis['total_costs']) / prev_kpis['total_costs']) * 100
                if prev_kpis['total_balance'] != 0:
                    trends['balance'] = ((total_balance - prev_kpis['total_balance']) / abs(prev_kpis['total_balance'])) * 100
                if prev_kpis['invoices_due_amount'] > 0:
                    trends['invoices'] = ((invoices_due_amount - prev_kpis['invoices_due_amount']) / prev_kpis['invoices_due_amount']) * 100
                    
            except Exception as e:
                logger.warning(f"Could not calculate trends: {e}")
        
        # Prepare KPI response
        kpi_data = {
            'success': True,
            'period_code': period_code,
            'kpis': {
                'total_revenue': {
                    'value': round(total_revenue, 2),
                    'formatted': f"{total_revenue:,.2f} zł",
                    'trend': round(trends['revenue'], 1),
                    'trend_direction': 'up' if trends['revenue'] > 0 else 'down' if trends['revenue'] < 0 else 'flat'
                },
                'total_costs': {
                    'value': round(total_costs, 2),
                    'formatted': f"{total_costs:,.2f} zł",
                    'trend': round(trends['costs'], 1),
                    'trend_direction': 'up' if trends['costs'] > 0 else 'down' if trends['costs'] < 0 else 'flat'
                },
                'total_balance': {
                    'value': round(total_balance, 2),
                    'formatted': f"{total_balance:,.2f} zł",
                    'trend': round(trends['balance'], 1),
                    'trend_direction': 'up' if trends['balance'] > 0 else 'down' if trends['balance'] < 0 else 'flat',
                    'status': 'positive' if total_balance > 0 else 'negative' if total_balance < 0 else 'neutral'
                },
                'invoices_due': {
                    'count': invoices_due_count,
                    'amount': round(invoices_due_amount, 2),
                    'formatted': f"{invoices_due_count} agents ({invoices_due_amount:,.2f} zł)",
                    'trend': round(trends['invoices'], 1),
                    'trend_direction': 'up' if trends['invoices'] > 0 else 'down' if trends['invoices'] < 0 else 'flat'
                }
            },
            'metadata': {
                'total_agents': len(agent_ids),
                'successful_calculations': successful_calculations,
                'failed_calculations': failed_calculations,
                'calculation_success_rate': round((successful_calculations / len(agent_ids)) * 100, 1) if agent_ids else 0,
                'previous_period': previous_period,
                'calculated_at': datetime.now().isoformat()
            }
        }
        
        logger.info(f"✅ KPIs calculated: Revenue={total_revenue:.2f}, Costs={total_costs:.2f}, "
                   f"Balance={total_balance:.2f}, InvoicesDue={invoices_due_count}")
        
        return jsonify(kpi_data)
        
    except Exception as e:
        logger.error(f"❌ Error calculating KPIs for period {period_code}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'period_code': period_code
        }), 500


@billing_dashboard_bp.route('/billing/api/agent-balances/<period_code>')
def get_agent_balances(period_code):
    """
    Get agent balance data for the data table
    
    Query parameters:
    - search: Filter by agent name
    - sort: Sort field (agent_name, revenue, costs, balance, etc.)
    - order: Sort order (asc, desc)
    - limit: Number of records per page
    - offset: Pagination offset
    
    Returns:
        JSON with agent balance data and pagination info
    """
    try:
        logger.info(f"📋 Getting agent balances for period {period_code}")
        
        # Get query parameters
        search = request.args.get('search', '').strip()
        sort_field = request.args.get('sort', 'agent_name')
        sort_order = request.args.get('order', 'asc')
        limit = min(int(request.args.get('limit', 25)), 100)  # Max 100 records
        offset = int(request.args.get('offset', 0))
        
        billing_engine = get_billing_engine()
        system_memory = get_system_memory()
        
        # Get all agents
        agents = system_memory.get_ajenci()
        agent_balances = []
        
        # Calculate balances for all agents
        for agent in agents:
            agent_id = agent.get('id')
            if not agent_id:
                continue
            
            try:
                balance_result = billing_engine.calculate_agent_balance(agent_id, period_code)
                
                if balance_result.get('success'):
                    agent_info = balance_result.get('agent_info', {})
                    agent_name = agent_info.get('agent_full_name', f"Agent {agent_id}")
                    
                    # Apply search filter
                    if search and search.lower() not in agent_name.lower():
                        continue
                    
                    agent_balances.append({
                        'agent_id': agent_id,
                        'agent_name': agent_name,
                        'city': agent_info.get('city', ''),
                        'total_rooms': agent_info.get('total_rooms', 0),
                        'business_units': agent_info.get('business_units', 0),
                        'total_revenue': balance_result.get('total_revenue', 0.0),
                        'agent_share': balance_result.get('agent_share', 0.0),
                        'total_costs': balance_result.get('total_costs', 0.0),
                        'monthly_balance': balance_result.get('monthly_balance', 0.0),
                        'previous_cumulative': balance_result.get('previous_cumulative', 0.0),
                        'current_cumulative': balance_result.get('current_cumulative', 0.0),
                        'invoice_required': balance_result.get('invoice_required', False),
                        'revenue_per_room': balance_result.get('revenue_per_room', 0.0),
                        'cost_per_room': balance_result.get('cost_per_room', 0.0),
                        'profit_margin_percent': balance_result.get('profit_margin_percent', 0.0),
                        'last_calculated': balance_result.get('calculated_at', datetime.now().isoformat())
                    })
                else:
                    # Add failed calculation entry
                    agent_name = f"{agent.get('firstName', '')} {agent.get('lastName', '')}".strip() or f"Agent {agent_id}"
                    
                    if not search or search.lower() in agent_name.lower():
                        agent_balances.append({
                            'agent_id': agent_id,
                            'agent_name': agent_name,
                            'city': agent.get('city', ''),
                            'error': balance_result.get('error', 'Calculation failed'),
                            'has_error': True
                        })
                        
            except Exception as e:
                logger.error(f"Error processing agent {agent_id}: {e}")
                continue
        
        # Sort results
        reverse_sort = sort_order.lower() == 'desc'
        
        if sort_field == 'agent_name':
            agent_balances.sort(key=lambda x: x.get('agent_name', ''), reverse=reverse_sort)
        elif sort_field == 'total_revenue':
            agent_balances.sort(key=lambda x: x.get('total_revenue', 0), reverse=reverse_sort)
        elif sort_field == 'total_costs':
            agent_balances.sort(key=lambda x: x.get('total_costs', 0), reverse=reverse_sort)
        elif sort_field == 'monthly_balance':
            agent_balances.sort(key=lambda x: x.get('monthly_balance', 0), reverse=reverse_sort)
        elif sort_field == 'current_cumulative':
            agent_balances.sort(key=lambda x: x.get('current_cumulative', 0), reverse=reverse_sort)
        elif sort_field == 'city':
            agent_balances.sort(key=lambda x: x.get('city', ''), reverse=reverse_sort)
        elif sort_field == 'total_rooms':
            agent_balances.sort(key=lambda x: x.get('total_rooms', 0), reverse=reverse_sort)
        
        # Apply pagination
        total_records = len(agent_balances)
        paginated_balances = agent_balances[offset:offset + limit]
        
        # Calculate summary stats
        successful_records = [b for b in agent_balances if not b.get('has_error', False)]
        total_revenue_sum = sum(b.get('agent_share', 0) for b in successful_records)
        total_costs_sum = sum(b.get('total_costs', 0) for b in successful_records)
        total_balance_sum = sum(b.get('current_cumulative', 0) for b in successful_records)
        invoices_required = sum(1 for b in successful_records if b.get('invoice_required', False))
        
        response_data = {
            'success': True,
            'period_code': period_code,
            'data': paginated_balances,
            'pagination': {
                'total_records': total_records,
                'limit': limit,
                'offset': offset,
                'has_next': offset + limit < total_records,
                'has_previous': offset > 0,
                'pages': (total_records + limit - 1) // limit,
                'current_page': (offset // limit) + 1
            },
            'filters': {
                'search': search,
                'sort_field': sort_field,
                'sort_order': sort_order
            },
            'summary': {
                'total_agents': len(agents),
                'successful_calculations': len(successful_records),
                'failed_calculations': total_records - len(successful_records),
                'total_revenue': round(total_revenue_sum, 2),
                'total_costs': round(total_costs_sum, 2),
                'total_balance': round(total_balance_sum, 2),
                'invoices_required': invoices_required
            },
            'generated_at': datetime.now().isoformat()
        }
        
        logger.info(f"✅ Agent balances retrieved: {total_records} total, {len(paginated_balances)} returned")
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"❌ Error getting agent balances for period {period_code}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'period_code': period_code
        }), 500


@billing_dashboard_bp.route('/billing/api/actions/recalculate/<int:agent_id>/<period_code>', methods=['POST'])
def recalculate_agent(agent_id, period_code):
    """
    Recalculate balance for single agent (force recalculate)
    
    Returns:
        JSON with recalculation result
    """
    try:
        logger.info(f"🔄 Recalculating balance for agent {agent_id}, period {period_code}")
        
        billing_engine = get_billing_engine()
        result = billing_engine.calculate_agent_balance(agent_id, period_code, force_recalculate=True)
        
        if result.get('success'):
            logger.info(f"✅ Agent {agent_id} recalculated successfully")
            return jsonify({
                'success': True,
                'agent_id': agent_id,
                'period_code': period_code,
                'balance_data': {
                    'monthly_balance': result.get('monthly_balance', 0.0),
                    'current_cumulative': result.get('current_cumulative', 0.0),
                    'invoice_required': result.get('invoice_required', False)
                },
                'message': 'Agent balance recalculated successfully',
                'calculation_time_ms': result.get('calculation_time_ms', 0)
            })
        else:
            logger.error(f"❌ Failed to recalculate agent {agent_id}: {result.get('error')}")
            return jsonify({
                'success': False,
                'error': result.get('error', 'Recalculation failed'),
                'agent_id': agent_id,
                'period_code': period_code
            }), 500
            
    except Exception as e:
        logger.error(f"❌ Error recalculating agent {agent_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'agent_id': agent_id,
            'period_code': period_code
        }), 500


@billing_dashboard_bp.route('/billing/api/actions/recalculate-period/<period_code>', methods=['POST'])
def recalculate_period(period_code):
    """
    Batch recalculate all agents for a period
    
    Returns:
        JSON with batch recalculation results
    """
    try:
        logger.info(f"🏢 Batch recalculating period {period_code}")
        
        billing_engine = get_billing_engine()
        result = billing_engine.calculate_period_balances(period_code)
        
        if result.get('success'):
            logger.info(f"✅ Period {period_code} batch recalculation completed: "
                       f"{result.get('successful', 0)} success, {result.get('failed', 0)} failed")
            
            return jsonify({
                'success': True,
                'period_code': period_code,
                'results': {
                    'total_agents': result.get('total_agents', 0),
                    'successful': result.get('successful', 0),
                    'failed': result.get('failed', 0),
                    'success_rate': round((result.get('successful', 0) / max(result.get('total_agents', 1), 1)) * 100, 1)
                },
                'errors': result.get('errors', []),
                'message': f"Recalculated {result.get('successful', 0)} agents successfully",
                'completed_at': datetime.now().isoformat()
            })
        else:
            logger.error(f"❌ Failed batch recalculation for period {period_code}: {result.get('error')}")
            return jsonify({
                'success': False,
                'error': result.get('error', 'Batch recalculation failed'),
                'period_code': period_code
            }), 500
            
    except Exception as e:
        logger.error(f"❌ Error batch recalculating period {period_code}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'period_code': period_code
        }), 500


@billing_dashboard_bp.route('/billing/api/export/<period_code>')
def export_data(period_code):
    """
    Export billing data for period
    
    Query parameters:
    - format: csv, json, excel (default: csv)
    
    Returns:
        File download or JSON data
    """
    try:
        logger.info(f"📤 Exporting billing data for period {period_code}")
        
        export_format = request.args.get('format', 'csv').lower()
        
        # Get agent balance data (without pagination)
        billing_engine = get_billing_engine()
        system_memory = get_system_memory()
        agents = system_memory.get_ajenci()
        
        export_data = []
        
        for agent in agents:
            agent_id = agent.get('id')
            if not agent_id:
                continue
            
            try:
                balance_result = billing_engine.calculate_agent_balance(agent_id, period_code)
                
                if balance_result.get('success'):
                    agent_info = balance_result.get('agent_info', {})
                    
                    export_data.append({
                        'Agent ID': agent_id,
                        'Agent Name': agent_info.get('agent_full_name', f"Agent {agent_id}"),
                        'City': agent_info.get('city', ''),
                        'Total Rooms': agent_info.get('total_rooms', 0),
                        'Business Units': agent_info.get('business_units', 0),
                        'Total Revenue': balance_result.get('total_revenue', 0.0),
                        'Agent Share (52%)': balance_result.get('agent_share', 0.0),
                        'Total Costs': balance_result.get('total_costs', 0.0),
                        'Monthly Balance': balance_result.get('monthly_balance', 0.0),
                        'Previous Cumulative': balance_result.get('previous_cumulative', 0.0),
                        'Current Cumulative': balance_result.get('current_cumulative', 0.0),
                        'Invoice Required': balance_result.get('invoice_required', False),
                        'Revenue per Room': balance_result.get('revenue_per_room', 0.0),
                        'Cost per Room': balance_result.get('cost_per_room', 0.0),
                        'Profit Margin %': balance_result.get('profit_margin_percent', 0.0)
                    })
            except Exception as e:
                logger.warning(f"Could not export data for agent {agent_id}: {e}")
                continue
        
        # Return JSON format
        if export_format == 'json':
            return jsonify({
                'success': True,
                'period_code': period_code,
                'export_format': 'json',
                'data': export_data,
                'total_records': len(export_data),
                'exported_at': datetime.now().isoformat()
            })
        
        # For CSV/Excel, we'd implement file generation here
        # For now, return JSON with export info
        return jsonify({
            'success': True,
            'period_code': period_code,
            'export_format': export_format,
            'message': f'Export prepared: {len(export_data)} records',
            'download_url': f'/billing/api/download-export/{period_code}?format={export_format}',
            'total_records': len(export_data),
            'prepared_at': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error exporting data for period {period_code}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'period_code': period_code
        }), 500


def _calculate_previous_period_kpis(agent_ids: List[int], previous_period: str) -> Dict[str, float]:
    """
    Helper function to calculate KPIs for previous period (for trend calculation)
    """
    try:
        billing_engine = get_billing_engine()
        
        prev_revenue = 0.0
        prev_costs = 0.0
        prev_balance = 0.0
        prev_invoices_amount = 0.0
        
        for agent_id in agent_ids:
            try:
                balance_result = billing_engine.calculate_agent_balance(agent_id, previous_period)
                
                if balance_result.get('success'):
                    prev_revenue += balance_result.get('total_revenue', 0.0)
                    prev_costs += balance_result.get('total_costs', 0.0)
                    prev_balance += balance_result.get('current_cumulative', 0.0)
                    
                    if balance_result.get('invoice_required', False):
                        prev_invoices_amount += balance_result.get('current_cumulative', 0.0)
                        
            except Exception:
                continue
        
        return {
            'total_revenue': prev_revenue,
            'total_costs': prev_costs,
            'total_balance': prev_balance,
            'invoices_due_amount': prev_invoices_amount
        }
        
    except Exception as e:
        logger.warning(f"Could not calculate previous period KPIs: {e}")
        return {
            'total_revenue': 0.0,
            'total_costs': 0.0,
            'total_balance': 0.0,
            'invoices_due_amount': 0.0
        }