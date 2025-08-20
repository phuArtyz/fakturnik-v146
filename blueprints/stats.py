#!/usr/bin/env python3
# 📊 Stats Blueprint - Statistics System with Revenue Module
# Fakturnik v1.45 - Revenue Subsection Implementation

from flask import Blueprint, render_template, jsonify, request, g
from services.revenue_service import get_revenue_service
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

stats_bp = Blueprint('stats', __name__, url_prefix='/stats')

@stats_bp.route('/przychody')
def revenue_page():
    """Revenue statistics page with saved revenue data"""
    try:
        revenue_service = get_revenue_service()
        
        # Get available periods
        periods = revenue_service.get_available_periods()
        
        # Get current period or first available
        current_period = periods[0] if periods else None
        
        return render_template('stats/przychody.html', 
                             periods=periods,
                             current_period=current_period)
                             
    except Exception as e:
        logger.error(f"❌ Revenue page error: {e}")
        return render_template('stats/przychody.html', 
                             periods=[],
                             current_period=None,
                             error=str(e))

@stats_bp.route('/api/revenue-data')
def api_revenue_data():
    """API endpoint for revenue data with period filtering"""
    try:
        period = request.args.get('period')
        view_type = request.args.get('view_type', 'billing_periods')  # billing_periods or calendar_months
        
        revenue_service = get_revenue_service()
        
        if not period:
            # Get summary for all periods
            result = revenue_service.get_revenue_summary()
        else:
            # Handle calendar month format (2025-07) vs billing period format (15.07.25-14.08.25)
            if view_type == 'calendar_months' and '-' in period and len(period.split('-')) == 2:
                # Convert calendar month to billing period and aggregate from ALL matching periods
                year, month = period.split('-')
                
                # Find ALL billing periods that overlap with this calendar month
                all_periods = revenue_service.get_available_periods()
                matching_periods = []
                
                for bp in all_periods:
                    try:
                        start_part, end_part = bp.split('-')  # "15.07.25", "14.08.25"
                        start_day, start_month, start_year = start_part.split('.')
                        end_day, end_month, end_year = end_part.split('.')
                        
                        start_full_year = f"20{start_year}" if len(start_year) == 2 else start_year
                        end_full_year = f"20{end_year}" if len(end_year) == 2 else end_year
                        
                        # Match by BOTH start and end month (since billing periods can span months)
                        start_match = start_full_year == year and start_month == month
                        end_match = end_full_year == year and end_month == month
                        
                        if start_match or end_match:
                            matching_periods.append(bp)
                    except:
                        continue
                
                if matching_periods:
                    # Aggregate data from ALL matching periods for this calendar month
                    result = revenue_service.aggregate_calendar_month_data(matching_periods, year, month)
                else:
                    result = {'success': False, 'error': f'No data found for {period}'}
            else:
                # Standard billing period format
                result = revenue_service.get_revenue_with_breakdown_grouped(period)
        
        if not result.get('success'):
            return jsonify({'error': result.get('error', 'Unknown error')}), 500
        
        # Data is already grouped by agent, just pass through
        if 'agents' in result:
            return jsonify({
                'success': True,
                'period': period,
                'agents': result['agents'],
                'total_amount': result.get('total_amount', 0),
                'view_type': view_type
            })
        else:
            # Summary format or fallback
            return jsonify(result)
            
    except Exception as e:
        logger.error(f"❌ Revenue API error: {e}")
        return jsonify({'error': str(e)}), 500

@stats_bp.route('/api/periods')
def api_periods():
    """API endpoint for available revenue periods"""
    try:
        view_type = request.args.get('view_type', 'billing_periods')
        revenue_service = get_revenue_service()
        billing_periods = revenue_service.get_available_periods()
        
        if view_type == 'calendar_months':
            # Convert billing periods to calendar months
            calendar_months = []
            months_set = set()
            
            for period in billing_periods:
                # Parse period like "15.07.25-14.08.25"
                try:
                    start_part, end_part = period.split('-')  # "15.07.25", "14.08.25"
                    start_day, start_month, start_year = start_part.split('.')
                    end_day, end_month, end_year = end_part.split('.')
                    
                    # Create calendar month format
                    month_names = {
                        '01': 'Styczeń', '02': 'Luty', '03': 'Marzec', '04': 'Kwiecień',
                        '05': 'Maj', '06': 'Czerwiec', '07': 'Lipiec', '08': 'Sierpień',
                        '09': 'Wrzesień', '10': 'Październik', '11': 'Listopad', '12': 'Grudzień'
                    }
                    
                    # Add BOTH start and end months for periods spanning multiple months
                    # Period "15.07.25-14.08.25" = faktury z lipca i sierpnia
                    
                    start_full_year = f"20{start_year}" if len(start_year) == 2 else start_year
                    end_full_year = f"20{end_year}" if len(end_year) == 2 else end_year
                    
                    # Add start month (July)
                    start_month_name = month_names.get(start_month, start_month)
                    start_calendar_month = f"{start_month_name} {start_full_year}"
                    start_key = f"{start_full_year}-{start_month}"
                    
                    if start_key not in months_set:
                        months_set.add(start_key)
                        calendar_months.append({
                            'value': start_key,  # 2025-07 for API (start month)
                            'label': start_calendar_month,  # "Lipiec 2025" for display
                            'billing_period': period  # Keep original period for mapping back
                        })
                    
                    # Add end month (August) if different from start month
                    if start_month != end_month or start_year != end_year:
                        end_month_name = month_names.get(end_month, end_month)
                        end_calendar_month = f"{end_month_name} {end_full_year}"
                        end_key = f"{end_full_year}-{end_month}"
                        
                        if end_key not in months_set:
                            months_set.add(end_key)
                            calendar_months.append({
                                'value': end_key,  # 2025-08 for API (end month)
                                'label': end_calendar_month,  # "Sierpień 2025" for display
                                'billing_period': period  # Keep original period for mapping back
                            })
                except:
                    continue
            
            # Sort by year-month value
            calendar_months.sort(key=lambda x: x['value'], reverse=True)
            
            return jsonify({
                'success': True,
                'periods': calendar_months,
                'view_type': 'calendar_months'
            })
        else:
            # Return billing periods as-is
            billing_period_options = [{'value': p, 'label': p} for p in billing_periods]
            return jsonify({
                'success': True,
                'periods': billing_period_options,
                'view_type': 'billing_periods'
            })
        
    except Exception as e:
        logger.error(f"❌ Periods API error: {e}")
        return jsonify({'error': str(e)}), 500