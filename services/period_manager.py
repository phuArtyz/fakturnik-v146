#!/usr/bin/env python3
# 📅 Period Manager - Billing period logic and validation
# Fakturnik v2.0 - Complete period management system

import sqlite3
import logging
import re
from datetime import datetime, timedelta, date
from typing import Dict, List, Optional, Tuple, Any
from calendar import monthrange

logger = logging.getLogger(__name__)


class PeriodManager:
    """
    Handles billing period logic, validation, and calculations
    
    Key Features:
    - Period format: "15.07.25-14.08.25" (15th to 14th of next month)
    - Period validation and parsing
    - Current/previous/next period calculations  
    - Period status management (active, closed, archived)
    - SQLite period tracking
    """
    
    def __init__(self, db_path: str = 'data/fakturnik.db'):
        self.db_path = db_path
    
    def get_current_period(self) -> str:
        """
        Get current billing period based on today's date
        
        Business Rule: 
        - Periods run from 15th of one month to 14th of next month
        - If today >= 15th: current month period
        - If today < 15th: previous month period
        
        Returns:
            Current period string like "15.07.25-14.08.25"
        """
        try:
            today = datetime.now().date()
            
            if today.day >= 15:
                # After 15th - current month period
                period_start = today.replace(day=15)
                # Next month, 14th day
                if today.month == 12:
                    period_end = date(today.year + 1, 1, 14)
                else:
                    period_end = date(today.year, today.month + 1, 14)
            else:
                # Before 15th - previous month period
                if today.month == 1:
                    prev_month_start = date(today.year - 1, 12, 15)
                else:
                    prev_month_start = date(today.year, today.month - 1, 15)
                    
                period_start = prev_month_start
                period_end = today.replace(day=14)
            
            current_period = f"{period_start.strftime('%d.%m.%y')}-{period_end.strftime('%d.%m.%y')}"
            logger.debug(f"Current period calculated: {current_period} (based on {today})")
            
            return current_period
            
        except Exception as e:
            logger.error(f"Error calculating current period: {e}")
            # Fallback to July 2025 period
            return "15.07.25-14.08.25"
    
    def get_previous_period(self, current_period: str) -> Optional[str]:
        """
        Calculate previous period from given period
        
        Args:
            current_period: Period like "15.07.25-14.08.25"
            
        Returns:
            Previous period like "15.06.25-14.07.25" or None if error
        """
        try:
            # Parse current period
            start_str, end_str = current_period.split('-')
            start_date = datetime.strptime(start_str, '%d.%m.%y').date()
            
            # Go back one month for start date
            if start_date.month == 1:
                prev_start = start_date.replace(year=start_date.year - 1, month=12)
            else:
                prev_start = start_date.replace(month=start_date.month - 1)
            
            # Previous period end is one day before current start
            prev_end = start_date - timedelta(days=1)
            
            previous_period = f"{prev_start.strftime('%d.%m.%y')}-{prev_end.strftime('%d.%m.%y')}"
            logger.debug(f"Previous period: {current_period} → {previous_period}")
            
            return previous_period
            
        except Exception as e:
            logger.error(f"Error calculating previous period from {current_period}: {e}")
            return None
    
    def get_next_period(self, current_period: str) -> Optional[str]:
        """
        Calculate next period from given period
        
        Args:
            current_period: Period like "15.07.25-14.08.25"
            
        Returns:
            Next period like "15.08.25-14.09.25" or None if error
        """
        try:
            # Parse current period
            start_str, end_str = current_period.split('-')
            start_date = datetime.strptime(start_str, '%d.%m.%y').date()
            
            # Go forward one month for start date
            if start_date.month == 12:
                next_start = start_date.replace(year=start_date.year + 1, month=1)
            else:
                next_start = start_date.replace(month=start_date.month + 1)
            
            # Next period end is one day before following month's start
            if next_start.month == 12:
                next_end = date(next_start.year + 1, 1, 14)
            else:
                next_end = date(next_start.year, next_start.month + 1, 14)
            
            next_period = f"{next_start.strftime('%d.%m.%y')}-{next_end.strftime('%d.%m.%y')}"
            logger.debug(f"Next period: {current_period} → {next_period}")
            
            return next_period
            
        except Exception as e:
            logger.error(f"Error calculating next period from {current_period}: {e}")
            return None
    
    def validate_period(self, period: str) -> Dict[str, Any]:
        """
        Validate period format and business rules
        
        Args:
            period: Period string to validate
            
        Returns:
            Dict with validation results
        """
        try:
            # Check format: DD.MM.YY-DD.MM.YY
            pattern = r'^(\d{2}\.\d{2}\.\d{2})-(\d{2}\.\d{2}\.\d{2})$'
            match = re.match(pattern, period)
            
            if not match:
                return {
                    'valid': False,
                    'error': 'Invalid format. Expected: DD.MM.YY-DD.MM.YY',
                    'period': period
                }
            
            start_str, end_str = match.groups()
            
            try:
                start_date = datetime.strptime(start_str, '%d.%m.%y').date()
                end_date = datetime.strptime(end_str, '%d.%m.%y').date()
            except ValueError as ve:
                return {
                    'valid': False,
                    'error': f'Invalid date values: {ve}',
                    'period': period
                }
            
            # Business rule validations
            errors = []
            warnings = []
            
            # 1. Start should be 15th
            if start_date.day != 15:
                errors.append(f'Start date should be 15th, got {start_date.day}th')
            
            # 2. End should be 14th
            if end_date.day != 14:
                errors.append(f'End date should be 14th, got {end_date.day}th')
            
            # 3. End should be after start
            if end_date <= start_date:
                errors.append('End date must be after start date')
            
            # 4. Should be approximately one month apart
            days_diff = (end_date - start_date).days
            if days_diff < 28 or days_diff > 32:
                warnings.append(f'Period length is {days_diff} days (expected ~30 days)')
            
            # 5. Check if period is logically correct (next month)
            expected_end_year = start_date.year
            expected_end_month = start_date.month + 1
            
            if expected_end_month > 12:
                expected_end_year += 1
                expected_end_month = 1
            
            if end_date.year != expected_end_year or end_date.month != expected_end_month:
                warnings.append('End date is not in the expected next month')
            
            # Determine overall validity
            is_valid = len(errors) == 0
            
            return {
                'valid': is_valid,
                'period': period,
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'days_count': days_diff,
                'errors': errors,
                'warnings': warnings,
                'parsed_dates': {
                    'start': start_date,
                    'end': end_date
                }
            }
            
        except Exception as e:
            return {
                'valid': False,
                'error': f'Validation error: {str(e)}',
                'period': period
            }
    
    def parse_period_dates(self, period: str) -> Tuple[Optional[date], Optional[date]]:
        """
        Parse period string to start and end date objects
        
        Args:
            period: Period string like "15.07.25-14.08.25"
            
        Returns:
            Tuple of (start_date, end_date) or (None, None) if error
        """
        try:
            start_str, end_str = period.split('-')
            start_date = datetime.strptime(start_str, '%d.%m.%y').date()
            end_date = datetime.strptime(end_str, '%d.%m.%y').date()
            return start_date, end_date
            
        except Exception as e:
            logger.error(f"Error parsing period dates from {period}: {e}")
            return None, None
    
    def get_period_info(self, period: str) -> Dict[str, Any]:
        """
        Get comprehensive information about a period
        
        Args:
            period: Period string
            
        Returns:
            Dict with period information
        """
        try:
            validation = self.validate_period(period)
            if not validation['valid']:
                return validation
            
            start_date, end_date = self.parse_period_dates(period)
            if not start_date or not end_date:
                return {'valid': False, 'error': 'Could not parse dates'}
            
            # Additional calculations
            today = date.today()
            period_status = 'future'
            
            if today >= start_date and today <= end_date:
                period_status = 'current'
            elif today > end_date:
                period_status = 'past'
            
            # Days remaining/elapsed
            if period_status == 'current':
                days_elapsed = (today - start_date).days
                days_remaining = (end_date - today).days
                progress_percent = (days_elapsed / validation['days_count']) * 100
            else:
                days_elapsed = validation['days_count'] if period_status == 'past' else 0
                days_remaining = 0 if period_status == 'past' else validation['days_count']
                progress_percent = 100.0 if period_status == 'past' else 0.0
            
            # Month names for display
            start_month_name = start_date.strftime('%B %Y')
            end_month_name = end_date.strftime('%B %Y')
            
            return {
                **validation,
                'status': period_status,
                'days_elapsed': days_elapsed,
                'days_remaining': days_remaining,
                'progress_percent': round(progress_percent, 1),
                'start_month_name': start_month_name,
                'end_month_name': end_month_name,
                'display_name': f"{start_date.strftime('%d %b')} - {end_date.strftime('%d %b %Y')}",
                'is_current': period_status == 'current',
                'is_past': period_status == 'past',
                'is_future': period_status == 'future'
            }
            
        except Exception as e:
            logger.error(f"Error getting period info for {period}: {e}")
            return {
                'valid': False,
                'error': str(e),
                'period': period
            }
    
    def get_available_periods(self, limit: int = 12) -> List[str]:
        """
        Get list of available periods from database
        
        Args:
            limit: Maximum number of periods to return
            
        Returns:
            List of period strings ordered by date (newest first)
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get periods from billing_periods table
            cursor.execute("""
                SELECT period_code, status, start_date, end_date
                FROM billing_periods 
                ORDER BY start_date DESC 
                LIMIT ?
            """, (limit,))
            
            periods = []
            for row in cursor.fetchall():
                period_code = row[0]
                status = row[1]
                start_date = row[2]
                end_date = row[3]
                
                periods.append({
                    'period_code': period_code,
                    'status': status,
                    'start_date': start_date,
                    'end_date': end_date
                })
            
            conn.close()
            
            # Also get periods from revenue_entries and agent_balances
            self._add_periods_from_data(periods, limit)
            
            # Sort by start date (newest first) and deduplicate
            seen_periods = set()
            unique_periods = []
            
            for period_data in periods:
                period_code = period_data['period_code']
                if period_code not in seen_periods:
                    seen_periods.add(period_code)
                    unique_periods.append(period_code)
            
            return unique_periods[:limit]
            
        except Exception as e:
            logger.error(f"Error getting available periods: {e}")
            return [self.get_current_period()]  # Fallback
    
    def _add_periods_from_data(self, periods: List[Dict], limit: int):
        """
        Add periods found in revenue_entries and agent_balances tables
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get periods from revenue_entries
            cursor.execute("""
                SELECT DISTINCT period 
                FROM revenue_entries 
                WHERE period IS NOT NULL 
                ORDER BY period DESC 
                LIMIT ?
            """, (limit,))
            
            for row in cursor.fetchall():
                period_code = row[0]
                if period_code and period_code not in [p['period_code'] for p in periods]:
                    periods.append({
                        'period_code': period_code,
                        'status': 'active',  # Default status
                        'start_date': None,
                        'end_date': None
                    })
            
            # Get periods from agent_balances
            cursor.execute("""
                SELECT DISTINCT period_code 
                FROM agent_balances 
                WHERE period_code IS NOT NULL 
                ORDER BY period_code DESC 
                LIMIT ?
            """, (limit,))
            
            for row in cursor.fetchall():
                period_code = row[0]
                if period_code and period_code not in [p['period_code'] for p in periods]:
                    periods.append({
                        'period_code': period_code,
                        'status': 'active',
                        'start_date': None,
                        'end_date': None
                    })
            
            conn.close()
            
        except Exception as e:
            logger.error(f"Error adding periods from data: {e}")
    
    def create_period(self, period_code: str, status: str = 'active', 
                     notes: str = None) -> Dict[str, Any]:
        """
        Create a new billing period in the database
        
        Args:
            period_code: Period string like "15.07.25-14.08.25"
            status: Period status (active, closed, archived)
            notes: Optional notes
            
        Returns:
            Dict with creation result
        """
        try:
            # Validate period first
            validation = self.validate_period(period_code)
            if not validation['valid']:
                return {
                    'success': False,
                    'error': f"Invalid period: {validation.get('error', 'Unknown error')}",
                    'period_code': period_code
                }
            
            start_date, end_date = self.parse_period_dates(period_code)
            if not start_date or not end_date:
                return {
                    'success': False,
                    'error': 'Could not parse period dates',
                    'period_code': period_code
                }
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insert period
            cursor.execute("""
                INSERT OR IGNORE INTO billing_periods 
                (period_code, start_date, end_date, status, notes)
                VALUES (?, ?, ?, ?, ?)
            """, (period_code, start_date.isoformat(), end_date.isoformat(), status, notes))
            
            if cursor.rowcount > 0:
                period_id = cursor.lastrowid
                conn.commit()
                logger.info(f"✅ Created billing period {period_code} with ID {period_id}")
                result = {
                    'success': True,
                    'period_id': period_id,
                    'period_code': period_code,
                    'status': status,
                    'created': True
                }
            else:
                # Period already exists
                cursor.execute("""
                    SELECT id FROM billing_periods WHERE period_code = ?
                """, (period_code,))
                existing = cursor.fetchone()
                result = {
                    'success': True,
                    'period_id': existing[0] if existing else None,
                    'period_code': period_code,
                    'status': status,
                    'created': False,
                    'message': 'Period already exists'
                }
            
            conn.close()
            return result
            
        except Exception as e:
            logger.error(f"Error creating period {period_code}: {e}")
            return {
                'success': False,
                'error': str(e),
                'period_code': period_code
            }
    
    def close_period(self, period_code: str, notes: str = None) -> Dict[str, Any]:
        """
        Close a billing period (mark as closed)
        
        Args:
            period_code: Period to close
            notes: Optional closing notes
            
        Returns:
            Dict with result
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE billing_periods 
                SET status = 'closed', closed_at = ?, notes = COALESCE(?, notes)
                WHERE period_code = ?
            """, (datetime.now().isoformat(), notes, period_code))
            
            if cursor.rowcount > 0:
                conn.commit()
                logger.info(f"🔒 Closed billing period {period_code}")
                result = {'success': True, 'period_code': period_code, 'status': 'closed'}
            else:
                result = {
                    'success': False, 
                    'error': 'Period not found', 
                    'period_code': period_code
                }
            
            conn.close()
            return result
            
        except Exception as e:
            logger.error(f"Error closing period {period_code}: {e}")
            return {
                'success': False,
                'error': str(e),
                'period_code': period_code
            }
    
    def get_period_navigation(self, current_period: str) -> Dict[str, Any]:
        """
        Get navigation information for period (previous, current, next)
        
        Args:
            current_period: Current period string
            
        Returns:
            Dict with navigation periods
        """
        try:
            previous = self.get_previous_period(current_period)
            next_period = self.get_next_period(current_period)
            current_info = self.get_period_info(current_period)
            
            return {
                'current': {
                    'period_code': current_period,
                    'info': current_info,
                    'is_valid': current_info.get('valid', False)
                },
                'previous': {
                    'period_code': previous,
                    'available': previous is not None,
                    'info': self.get_period_info(previous) if previous else None
                },
                'next': {
                    'period_code': next_period,
                    'available': next_period is not None,
                    'info': self.get_period_info(next_period) if next_period else None
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting period navigation for {current_period}: {e}")
            return {
                'current': {'period_code': current_period, 'is_valid': False},
                'previous': {'available': False},
                'next': {'available': False}
            }


# Singleton instance
_period_manager = None

def get_period_manager() -> PeriodManager:
    """Get singleton instance of PeriodManager"""
    global _period_manager
    if _period_manager is None:
        _period_manager = PeriodManager()
    return _period_manager