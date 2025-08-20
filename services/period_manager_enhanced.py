#!/usr/bin/env python3
"""
Enhanced Period Manager Service - Zarządzanie okresami rozliczeniowymi Artyz
Format: 15.MM.YY-14.MM.YY (np. 15.07.25-14.08.25)
Artyz Billing System v2.0
Created: 2025-08-15
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
import re

logger = logging.getLogger(__name__)

@dataclass
class BillingPeriod:
    """Billing period data class"""
    period_code: str
    start_date: datetime
    end_date: datetime
    year: int
    start_month: int
    end_month: int
    is_current: bool = False
    days_count: int = 0
    
    def __post_init__(self):
        """Calculate days count"""
        self.days_count = (self.end_date - self.start_date).days + 1

class PeriodManagerEnhanced:
    """Enhanced period manager for Artyz billing cycles (15-14 format)"""
    
    def __init__(self):
        logger.info("📅 Enhanced Period Manager initialized")
        self.period_format = r'^(\d{2})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2})$'
    
    # ============================================================================
    # PERIOD GENERATION & VALIDATION
    # ============================================================================
    
    def generate_period_code(self, year: int, month: int) -> str:
        """
        Generate period code for given year and month
        
        Args:
            year: Full year (e.g., 2025)
            month: Month number (1-12)
            
        Returns:
            Period code in format "15.MM.YY-14.MM.YY"
            
        Example:
            generate_period_code(2025, 8) -> "15.07.25-14.08.25"
        """
        # Start date: 15th of previous month
        if month == 1:
            start_month = 12
            start_year = year - 1
            end_year = year
        else:
            start_month = month - 1
            start_year = year
            end_year = year
        
        end_month = month
        
        # Format with 2-digit year
        start_year_short = start_year % 100
        end_year_short = end_year % 100
        
        return f"15.{start_month:02d}.{start_year_short:02d}-14.{end_month:02d}.{end_year_short:02d}"
    
    def parse_period_code(self, period_code: str) -> Optional[BillingPeriod]:
        """
        Parse period code into BillingPeriod object
        
        Args:
            period_code: Period code like "15.07.25-14.08.25"
            
        Returns:
            BillingPeriod object or None if invalid
        """
        match = re.match(self.period_format, period_code)
        if not match:
            logger.warning(f"Invalid period code format: {period_code}")
            return None
        
        try:
            start_day = int(match.group(1))
            start_month = int(match.group(2))
            start_year = int(match.group(3)) + 2000  # Convert YY to YYYY
            end_day = int(match.group(4))
            end_month = int(match.group(5))
            end_year = int(match.group(6)) + 2000
            
            # Validate format
            if start_day != 15 or end_day != 14:
                logger.warning(f"Invalid day format in period: {period_code} (should be 15-14)")
                return None
            
            start_date = datetime(start_year, start_month, start_day)
            end_date = datetime(end_year, end_month, end_day)
            
            # Validate dates
            if start_date >= end_date:
                logger.warning(f"Invalid date range in period: {period_code}")
                return None
            
            return BillingPeriod(
                period_code=period_code,
                start_date=start_date,
                end_date=end_date,
                year=end_year,  # Use end year as primary year
                start_month=start_month,
                end_month=end_month
            )
            
        except ValueError as e:
            logger.error(f"Error parsing period code {period_code}: {e}")
            return None
    
    def validate_period_code(self, period_code: str) -> bool:
        """Validate if period code is correct"""
        return self.parse_period_code(period_code) is not None
    
    # ============================================================================
    # CURRENT PERIOD DETECTION
    # ============================================================================
    
    def get_current_period(self) -> str:
        """
        Get current billing period based on today's date
        
        Logic:
        - If today is 1-14: current month period (15.prev-14.current)
        - If today is 15-31: next month period (15.current-14.next)
        
        Returns:
            Current period code
        """
        today = datetime.now()
        
        if today.day <= 14:
            # We're in the period that ends this month
            return self.generate_period_code(today.year, today.month)
        else:
            # We're in the period that ends next month
            if today.month == 12:
                next_month = 1
                next_year = today.year + 1
            else:
                next_month = today.month + 1
                next_year = today.year
            
            return self.generate_period_code(next_year, next_month)
    
    def is_current_period(self, period_code: str) -> bool:
        """Check if given period is the current one"""
        return period_code == self.get_current_period()
    
    def get_period_status(self, period_code: str) -> str:
        """
        Get period status: 'past', 'current', 'future'
        """
        current_period = self.get_current_period()
        
        if period_code == current_period:
            return 'current'
        elif period_code < current_period:
            return 'past'
        else:
            return 'future'
    
    # ============================================================================
    # PERIOD NAVIGATION
    # ============================================================================
    
    def get_previous_period(self, period_code: str) -> Optional[str]:
        """Get previous billing period"""
        period = self.parse_period_code(period_code)
        if not period:
            return None
        
        # Previous period ends when current period starts
        prev_end = period.start_date - timedelta(days=1)
        
        return self.generate_period_code(prev_end.year, prev_end.month)
    
    def get_next_period(self, period_code: str) -> Optional[str]:
        """Get next billing period"""
        period = self.parse_period_code(period_code)
        if not period:
            return None
        
        # Next period starts when current period ends
        next_start = period.end_date + timedelta(days=1)
        
        return self.generate_period_code(next_start.year, next_start.month)
    
    def get_period_navigation(self, period_code: str) -> Dict[str, Any]:
        """
        Get navigation info for period
        
        Returns:
            {
                'current': period_code,
                'previous': previous_period_code,
                'next': next_period_code,
                'status': 'past'|'current'|'future',
                'can_go_previous': bool,
                'can_go_next': bool
            }
        """
        return {
            'current': period_code,
            'previous': self.get_previous_period(period_code),
            'next': self.get_next_period(period_code),
            'status': self.get_period_status(period_code),
            'can_go_previous': self.get_previous_period(period_code) is not None,
            'can_go_next': self.get_next_period(period_code) is not None
        }
    
    # ============================================================================
    # PERIOD RANGES & QUERIES
    # ============================================================================
    
    def get_available_periods(self, limit: int = 12, center_on_current: bool = True) -> List[Dict[str, Any]]:
        """
        Get list of available periods around current period
        
        Args:
            limit: Maximum number of periods to return
            center_on_current: If True, center the range around current period
            
        Returns:
            List of period info dictionaries
        """
        current_period = self.get_current_period()
        periods = []
        
        if center_on_current:
            # Generate periods around current (e.g., 6 before + current + 5 after)
            before_count = limit // 2
            after_count = limit - before_count - 1
            
            # Generate previous periods
            period_code = current_period
            for _ in range(before_count):
                prev_period = self.get_previous_period(period_code)
                if prev_period:
                    periods.insert(0, prev_period)
                    period_code = prev_period
                else:
                    break
            
            # Add current period
            periods.append(current_period)
            
            # Generate next periods
            period_code = current_period
            for _ in range(after_count):
                next_period = self.get_next_period(period_code)
                if next_period:
                    periods.append(next_period)
                    period_code = next_period
                else:
                    break
        else:
            # Generate periods ending from current backwards
            period_code = current_period
            periods.append(period_code)
            
            for _ in range(limit - 1):
                prev_period = self.get_previous_period(period_code)
                if prev_period:
                    periods.insert(0, prev_period)
                    period_code = prev_period
                else:
                    break
        
        # Convert to detailed info
        detailed_periods = []
        for period_code in periods:
            period = self.parse_period_code(period_code)
            if period:
                detailed_periods.append({
                    'period_code': period_code,
                    'display_name': self.format_period_display_name(period_code),
                    'start_date': period.start_date.strftime('%Y-%m-%d'),
                    'end_date': period.end_date.strftime('%Y-%m-%d'),
                    'days_count': period.days_count,
                    'status': self.get_period_status(period_code),
                    'is_current': period_code == current_period,
                    'year': period.year,
                    'start_month': period.start_month,
                    'end_month': period.end_month
                })
        
        return detailed_periods
    
    def get_periods_for_year(self, year: int) -> List[str]:
        """Get all billing periods for given year"""
        periods = []
        
        for month in range(1, 13):
            period_code = self.generate_period_code(year, month)
            periods.append(period_code)
        
        return periods
    
    def get_invoice_period(self, invoice_date: str) -> str:
        """
        Determine billing period for invoice date
        
        Args:
            invoice_date: Invoice date in YYYY-MM-DD format
            
        Returns:
            Period code that contains this date
        """
        try:
            date_obj = datetime.strptime(invoice_date, '%Y-%m-%d')
            
            # Determine which period this date falls into
            if date_obj.day >= 15:
                # Invoice is from 15th onwards, belongs to period ending next month
                if date_obj.month == 12:
                    period_month = 1
                    period_year = date_obj.year + 1
                else:
                    period_month = date_obj.month + 1
                    period_year = date_obj.year
            else:
                # Invoice is from 1st-14th, belongs to period ending this month
                period_month = date_obj.month
                period_year = date_obj.year
            
            return self.generate_period_code(period_year, period_month)
            
        except ValueError as e:
            logger.error(f"Invalid date format {invoice_date}: {e}")
            return self.get_current_period()  # Fallback to current period
    
    # ============================================================================
    # PERIOD FORMATTING & DISPLAY
    # ============================================================================
    
    def format_period_display_name(self, period_code: str, format_type: str = "full") -> str:
        """
        Format period code for display
        
        Args:
            period_code: Period code like "15.07.25-14.08.25"
            format_type: "full", "short", "months_only"
            
        Returns:
            Formatted display name
        """
        period = self.parse_period_code(period_code)
        if not period:
            return period_code
        
        month_names = [
            "Stycznia", "Lutego", "Marca", "Kwietnia", "Maja", "Czerwca",
            "Lipca", "Sierpnia", "Września", "Października", "Listopada", "Grudnia"
        ]
        
        start_month_name = month_names[period.start_month - 1]
        end_month_name = month_names[period.end_month - 1]
        
        if format_type == "full":
            return f"15 {start_month_name} - 14 {end_month_name} {period.year}"
        elif format_type == "short":
            return f"{start_month_name[:3]} - {end_month_name[:3]} {period.year}"
        elif format_type == "months_only":
            if period.start_month == period.end_month:
                return f"{end_month_name} {period.year}"
            else:
                return f"{start_month_name} - {end_month_name} {period.year}"
        else:
            return period_code
    
    def get_period_info(self, period_code: str) -> Dict[str, Any]:
        """
        Get comprehensive information about period
        
        Returns:
            Dictionary with period details, validation status, etc.
        """
        period = self.parse_period_code(period_code)
        
        if not period:
            return {
                'valid': False,
                'error': 'Invalid period code format',
                'period_code': period_code
            }
        
        # Additional calculations
        today = datetime.now().date()
        period_start = period.start_date.date()
        period_end = period.end_date.date()
        
        # Progress calculation
        if today < period_start:
            progress_percent = 0.0
            days_remaining = (period_start - today).days
            days_elapsed = 0
        elif today > period_end:
            progress_percent = 100.0
            days_remaining = 0
            days_elapsed = period.days_count
        else:
            days_elapsed = (today - period_start).days + 1
            progress_percent = (days_elapsed / period.days_count) * 100
            days_remaining = (period_end - today).days
        
        return {
            'valid': True,
            'period_code': period_code,
            'display_name': self.format_period_display_name(period_code),
            'start_date': period.start_date.strftime('%Y-%m-%d'),
            'end_date': period.end_date.strftime('%Y-%m-%d'),
            'start_month': period.start_month,
            'end_month': period.end_month,
            'year': period.year,
            'days_count': period.days_count,
            'status': self.get_period_status(period_code),
            'is_current': self.is_current_period(period_code),
            'progress_percent': round(progress_percent, 1),
            'days_elapsed': days_elapsed,
            'days_remaining': days_remaining,
            'period_start_datetime': period.start_date,
            'period_end_datetime': period.end_date
        }
    
    # ============================================================================
    # UTILITY METHODS
    # ============================================================================
    
    def compare_periods(self, period1: str, period2: str) -> int:
        """
        Compare two periods
        
        Returns:
            -1 if period1 < period2
             0 if period1 == period2
             1 if period1 > period2
        """
        if period1 == period2:
            return 0
        elif period1 < period2:
            return -1
        else:
            return 1
    
    def get_periods_between(self, start_period: str, end_period: str) -> List[str]:
        """Get all periods between start and end (inclusive)"""
        periods = []
        current = start_period
        
        while current and self.compare_periods(current, end_period) <= 0:
            periods.append(current)
            if current == end_period:
                break
            current = self.get_next_period(current)
            
            # Safety check to prevent infinite loops
            if len(periods) > 100:
                logger.warning("Too many periods requested, breaking loop")
                break
        
        return periods

# ============================================================================
# SERVICE INSTANCE
# ============================================================================

_period_manager_enhanced = None

def get_period_manager_enhanced() -> PeriodManagerEnhanced:
    """Get singleton instance of Enhanced Period Manager"""
    global _period_manager_enhanced
    if _period_manager_enhanced is None:
        _period_manager_enhanced = PeriodManagerEnhanced()
    return _period_manager_enhanced