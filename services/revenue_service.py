#!/usr/bin/env python3
# 💰 Revenue Service - CSV Import & Business Unit Mapping
# Fakturnik v1.3 - Monthly Billing System

import csv
import json
import os
import re
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import logging

from services.system_memory_wrapper import get_system_memory

logger = logging.getLogger(__name__)

class RevenueService:
    """Service do importu przychodów z CSV i mapowania na business units"""
    
    def __init__(self, revenue_file: str = './revenue_entries.json'):
        self.revenue_file = revenue_file
        self.system_memory = get_system_memory()
    
    def parse_csv_revenues(self, csv_file_path: str, period: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse CSV file and extract revenues per company ID
        
        Args:
            csv_file_path: Path to CSV file with revenues
            period: Billing period like "15.06.25-14.07.25" (auto-detected if None)
            
        Returns:
            Dict with totals, mapping, and validation results
        """
        try:
            logger.info(f"🔍 Parsing CSV revenues: {csv_file_path}")
            
            # Parse CSV and group by ID firmy
            csv_totals = {}
            total_rows = 0
            invalid_rows = []
            all_dates = []  # To collect dates for period detection
            
            with open(csv_file_path, 'r', encoding='utf-8') as file:
                # Skip BOM if present
                content = file.read()
                if content.startswith('\ufeff'):
                    content = content[1:]
                
                csv_reader = csv.DictReader(content.splitlines(), delimiter=';')
                
                for row_num, row in enumerate(csv_reader, 1):
                    total_rows += 1
                    
                    try:
                        # Extract key fields
                        company_id = row.get('ID firmy', '').strip()
                        netto_str = row.get('Wartość netto', '').strip()
                        date_str = row.get('Data wystawienia', '').strip()
                        
                        # Validate required fields
                        if not company_id or not netto_str:
                            invalid_rows.append({
                                'row': row_num,
                                'reason': f'Missing ID firmy or Wartość netto',
                                'data': row
                            })
                            continue
                        
                        # Collect dates for period detection
                        if date_str:
                            all_dates.append(date_str)
                        
                        # Parse amount (110,00 zł -> 110.00)
                        netto_amount = self._parse_amount(netto_str)
                        if netto_amount is None:
                            invalid_rows.append({
                                'row': row_num,
                                'reason': f'Invalid amount format: {netto_str}',
                                'data': row
                            })
                            continue
                        
                        # Sum amounts per company ID
                        if company_id not in csv_totals:
                            csv_totals[company_id] = {
                                'total_amount': 0.0,
                                'invoice_count': 0,
                                'first_date': date_str,
                                'last_date': date_str
                            }
                        
                        csv_totals[company_id]['total_amount'] += netto_amount
                        csv_totals[company_id]['invoice_count'] += 1
                        
                    except Exception as e:
                        invalid_rows.append({
                            'row': row_num,
                            'reason': f'Processing error: {str(e)}',
                            'data': row
                        })
            
            # Auto-detect period if not provided
            if not period and all_dates:
                period = self._detect_billing_period(all_dates)
                logger.info(f"📅 Auto-detected period: {period}")
            
            # Map CSV IDs to business units
            mapping_result = self._map_csv_to_business_units(csv_totals.keys())
            
            logger.info(f"✅ CSV parsed: {total_rows} rows, {len(csv_totals)} company IDs")
            
            return {
                'success': True,
                'period': period,
                'csv_totals': csv_totals,
                'mapping': mapping_result['mapping'],
                'missing_ids': mapping_result['missing_ids'],
                'total_rows': total_rows,
                'invalid_rows': invalid_rows,
                'parsed_date': datetime.now().isoformat(),
                'partial_data': len(mapping_result['missing_ids']) > 0  # Flag indicating partial data
            }
            
        except Exception as e:
            logger.error(f"❌ CSV parsing error: {e}")
            return {
                'success': False,
                'error': str(e),
                'period': period
            }
    
    def _detect_billing_period(self, dates: List[str]) -> str:
        """
        Auto-detect billing period from invoice dates
        Billing periods are from 15th to 14th of next month
        
        Args:
            dates: List of date strings from CSV
            
        Returns:
            Period string like "15.06.25-14.07.25"
        """
        try:
            # Parse all dates to datetime objects
            parsed_dates = []
            for date_str in dates:
                try:
                    # Try different date formats
                    for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%d-%m-%Y', '%Y/%m/%d']:
                        try:
                            dt = datetime.strptime(date_str.strip(), fmt)
                            parsed_dates.append(dt)
                            break
                        except ValueError:
                            continue
                except:
                    continue
            
            if not parsed_dates:
                # Fallback to current month period
                now = datetime.now()
                return self._format_period_for_month(now.year, now.month)
            
            # Find the most common month
            from collections import Counter
            month_counts = Counter((d.year, d.month) for d in parsed_dates)
            most_common_year, most_common_month = month_counts.most_common(1)[0][0]
            
            # Determine which billing period these dates belong to
            # If most dates are before 15th, it's previous month's period
            # If most dates are after 15th, it's current month's period
            dates_in_month = [d for d in parsed_dates if d.year == most_common_year and d.month == most_common_month]
            avg_day = sum(d.day for d in dates_in_month) / len(dates_in_month) if dates_in_month else 15
            
            if avg_day < 15:
                # Dates are in first half - belongs to previous month's period
                if most_common_month == 1:
                    period_year = most_common_year - 1
                    period_month = 12
                else:
                    period_year = most_common_year
                    period_month = most_common_month - 1
            else:
                # Dates are in second half - belongs to current month's period
                period_year = most_common_year
                period_month = most_common_month
            
            return self._format_period_for_month(period_year, period_month)
            
        except Exception as e:
            logger.warning(f"Error detecting period: {e}")
            # Fallback to current month
            now = datetime.now()
            return self._format_period_for_month(now.year, now.month)
    
    def _format_period_for_month(self, year: int, month: int) -> str:
        """Format period string for given year/month"""
        # Period starts on 15th of given month
        start_date = datetime(year, month, 15)
        
        # Period ends on 14th of next month
        if month == 12:
            end_date = datetime(year + 1, 1, 14)
        else:
            end_date = datetime(year, month + 1, 14)
        
        # Format as "15.06.25-14.07.25"
        return f"{start_date.strftime('%d.%m.%y')}-{end_date.strftime('%d.%m.%y')}"
    
    def _parse_amount(self, amount_str: str) -> Optional[float]:
        """
        Parse amount string to float
        Examples: "110,00 zł" -> 110.00, "1 234,56 zł" -> 1234.56
        """
        try:
            # Remove currency and extra spaces
            clean_str = re.sub(r'\s*zł\s*', '', amount_str).strip()
            # Replace comma with dot for decimal
            clean_str = clean_str.replace(',', '.')
            # Remove spaces (thousand separators)
            clean_str = clean_str.replace(' ', '')
            
            return float(clean_str)
        except:
            return None
    
    def _map_csv_to_business_units(self, csv_company_ids: List[str]) -> Dict[str, Any]:
        """
        Map CSV company IDs to business units from system_memory
        
        Returns:
            Dict with mapping and missing IDs
        """
        mapping = {}
        missing_ids = []
        
        # Get all agents and their business units
        agents = self.system_memory.get_ajenci()
        
        # Create lookup: csvId -> business_unit_info
        csvid_lookup = {}
        for agent in agents:
            for business_unit in agent.get('businessUnits', []):
                csv_id = str(business_unit.get('csvId', '')).strip()
                if csv_id:
                    csvid_lookup[csv_id] = {
                        'business_unit_id': business_unit.get('id'),
                        'agent_id': agent.get('id'),
                        'agent_name': f"{agent.get('firstName', '')} {agent.get('lastName', '')}".strip(),
                        'company_name': business_unit.get('name', ''),
                        'nip': business_unit.get('nip', '')
                    }
        
        # Map CSV IDs
        for csv_id in csv_company_ids:
            csv_id_str = str(csv_id).strip()
            if csv_id_str in csvid_lookup:
                mapping[csv_id_str] = csvid_lookup[csv_id_str]
            else:
                missing_ids.append(csv_id_str)
        
        logger.info(f"🔗 Mapping: {len(mapping)} found, {len(missing_ids)} missing")
        
        return {
            'mapping': mapping,
            'missing_ids': missing_ids
        }
    
    def save_revenue_entries(self, parse_result: Dict[str, Any], imported_by: str = 'admin') -> Dict[str, Any]:
        """
        Save parsed revenues to revenue_entries.json
        
        Args:
            parse_result: Result from parse_csv_revenues
            imported_by: User who imported the data
            
        Returns:
            Dict with save result
        """
        try:
            if not parse_result.get('success'):
                return {'success': False, 'error': 'Invalid parse result'}
            
            if parse_result.get('missing_ids'):
                return {
                    'success': False, 
                    'error': 'Cannot save with missing company IDs',
                    'missing_ids': parse_result['missing_ids']
                }
            
            # Load existing revenue entries
            revenue_data = self._load_revenue_entries()
            
            # Create new entries
            new_entries = []
            period = parse_result['period']
            
            for csv_id, totals in parse_result['csv_totals'].items():
                mapping_info = parse_result['mapping'].get(csv_id)
                if not mapping_info:
                    continue
                
                entry = {
                    'id': str(uuid.uuid4()),
                    'period': period,
                    'csv_company_id': csv_id,
                    'business_unit_id': mapping_info['business_unit_id'],
                    'agent_id': mapping_info['agent_id'],
                    'total_amount': totals['total_amount'],
                    'invoice_count': totals['invoice_count'],
                    'category': 'Revenue Import',  # Could be expanded later
                    'imported_date': datetime.now().isoformat(),
                    'imported_by': imported_by
                }
                new_entries.append(entry)
            
            # Add to existing entries (check for duplicates by period + business_unit_id)
            existing_keys = {
                f"{e['period']}_{e['business_unit_id']}" 
                for e in revenue_data['entries']
            }
            
            added_count = 0
            for entry in new_entries:
                entry_key = f"{entry['period']}_{entry['business_unit_id']}"
                if entry_key not in existing_keys:
                    revenue_data['entries'].append(entry)
                    added_count += 1
            
            # Save updated data
            revenue_data['last_updated'] = datetime.now().isoformat()
            self._save_revenue_entries(revenue_data)
            
            logger.info(f"💾 Saved {added_count} revenue entries for period {period}")
            
            return {
                'success': True,
                'added_entries': added_count,
                'total_entries': len(revenue_data['entries']),
                'period': period
            }
            
        except Exception as e:
            logger.error(f"❌ Save revenue entries error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _load_revenue_entries(self) -> Dict[str, Any]:
        """Load revenue entries from JSON file"""
        if os.path.exists(self.revenue_file):
            try:
                with open(self.revenue_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Error loading revenue entries: {e}")
        
        # Return default structure
        return {
            'version': '1.0',
            'last_updated': datetime.now().isoformat(),
            'entries': []
        }
    
    def _save_revenue_entries(self, data: Dict[str, Any]) -> None:
        """Save revenue entries to JSON file"""
        with open(self.revenue_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def get_revenue_summary(self, period: Optional[str] = None) -> Dict[str, Any]:
        """
        Get revenue summary for period or all periods
        
        Args:
            period: Specific period or None for all
            
        Returns:
            Summary data
        """
        try:
            revenue_data = self._load_revenue_entries()
            entries = revenue_data.get('entries', [])
            
            if period:
                entries = [e for e in entries if e.get('period') == period]
            
            # Group by agent and business unit
            summary = {}
            total_revenue = 0.0
            
            for entry in entries:
                agent_id = entry.get('agent_id')
                period_key = entry.get('period')
                amount = entry.get('total_amount', 0.0)
                
                if agent_id not in summary:
                    summary[agent_id] = {
                        'periods': {},
                        'total_amount': 0.0,
                        'total_invoices': 0
                    }
                
                if period_key not in summary[agent_id]['periods']:
                    summary[agent_id]['periods'][period_key] = {
                        'amount': 0.0,
                        'invoices': 0,
                        'business_units': []
                    }
                
                summary[agent_id]['periods'][period_key]['amount'] += amount
                summary[agent_id]['periods'][period_key]['invoices'] += entry.get('invoice_count', 0)
                summary[agent_id]['periods'][period_key]['business_units'].append({
                    'business_unit_id': entry.get('business_unit_id'),
                    'csv_company_id': entry.get('csv_company_id'),
                    'amount': amount
                })
                
                summary[agent_id]['total_amount'] += amount
                summary[agent_id]['total_invoices'] += entry.get('invoice_count', 0)
                total_revenue += amount
            
            return {
                'success': True,
                'period': period,
                'summary': summary,
                'total_revenue': total_revenue,
                'total_entries': len(entries)
            }
            
        except Exception as e:
            logger.error(f"❌ Revenue summary error: {e}")
            return {'success': False, 'error': str(e)}
    
    def calculate_revenue_breakdown(self, total_amount: float) -> Dict[str, float]:
        """
        Calculate revenue breakdown: 52% agent, 10% marketing, 38% company margin
        
        Args:
            total_amount: Total revenue amount
            
        Returns:
            Dict with breakdown amounts
        """
        return {
            'agent_share': round(total_amount * 0.52, 2),      # 52%
            'marketing_share': round(total_amount * 0.10, 2),  # 10%
            'company_margin': round(total_amount * 0.38, 2)    # 38%
        }
    
    def get_revenue_with_breakdown(self, period: str) -> Dict[str, Any]:
        """
        Get revenue data with breakdown calculations for display table
        
        Args:
            period: Billing period like "15.06.25-14.07.25"
            
        Returns:
            Data formatted for table display with breakdown columns
        """
        try:
            revenue_data = self._load_revenue_entries()
            entries = [e for e in revenue_data.get('entries', []) if e.get('period') == period]
            
            if not entries:
                return {
                    'success': True,
                    'period': period,
                    'companies': [],
                    'total_amount': 0.0,
                    'total_breakdown': self.calculate_revenue_breakdown(0.0)
                }
            
            # If no saved entries, try to get from current parse session
            if not entries and hasattr(self, '_last_parse_result'):
                parse_result = self._last_parse_result
                if parse_result and parse_result.get('period') == period:
                    # Build companies from parse result
                    companies = {}
                    for csv_id, totals in parse_result.get('csv_totals', {}).items():
                        if csv_id in parse_result.get('mapping', {}):
                            mapping_info = parse_result['mapping'][csv_id]
                            companies[csv_id] = {
                                'csv_id': csv_id,
                                'company_name': mapping_info.get('company_name', 'Nieznana firma'),
                                'total_amount': totals.get('total_amount', 0.0),
                                'invoice_count': totals.get('invoice_count', 0)
                            }
                else:
                    companies = {}
            else:
                # Group by business unit (company)
                companies = {}
                for entry in entries:
                    business_unit_id = entry.get('business_unit_id')
                    csv_id = entry.get('csv_company_id')
                    amount = entry.get('total_amount', 0.0)
                    
                    # Get company info from mapping
                    mapping_info = self._get_business_unit_info(business_unit_id)
                    
                    if csv_id not in companies:
                        companies[csv_id] = {
                            'csv_id': csv_id,
                            'company_name': mapping_info.get('company_name', 'Nieznana firma'),
                            'total_amount': 0.0,
                            'invoice_count': 0
                        }
                    
                    companies[csv_id]['total_amount'] += amount
                    companies[csv_id]['invoice_count'] += entry.get('invoice_count', 0)
            
            # Add breakdown calculations
            companies_list = []
            total_amount = 0.0
            
            for company_data in companies.values():
                amount = company_data['total_amount']
                breakdown = self.calculate_revenue_breakdown(amount)
                
                companies_list.append({
                    **company_data,
                    'breakdown': breakdown,
                    'category': 'Przychód z subskrypcji'  # All revenues are subscription revenues
                })
                
                total_amount += amount
            
            # Sort by total amount descending
            companies_list.sort(key=lambda x: x['total_amount'], reverse=True)
            
            return {
                'success': True,
                'period': period,
                'companies': companies_list,
                'total_amount': total_amount,
                'total_breakdown': self.calculate_revenue_breakdown(total_amount)
            }
            
        except Exception as e:
            logger.error(f"❌ Revenue breakdown error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _get_business_unit_info(self, business_unit_id: int) -> Dict[str, str]:
        """Get business unit info from system memory"""
        try:
            agents = self.system_memory.get_ajenci()
            
            for agent in agents:
                for business_unit in agent.get('businessUnits', []):
                    if business_unit.get('id') == business_unit_id:
                        return {
                            'company_name': business_unit.get('name', ''),
                            'agent_name': f"{agent.get('firstName', '')} {agent.get('lastName', '')}".strip(),
                            'agent_first_name': agent.get('firstName', ''),
                            'agent_last_name': agent.get('lastName', ''),
                            'nip': business_unit.get('nip', '')
                        }
            
            return {'company_name': 'Nieznana firma', 'agent_name': '', 'nip': ''}
            
        except Exception as e:
            logger.warning(f"Error getting business unit info: {e}")
            return {'company_name': 'Nieznana firma', 'agent_name': '', 'nip': ''}
    
    def get_revenues_for_csv_id(self, csv_id: str, period: str) -> Dict[str, Any]:
        """
        Pobiera przychody dla konkretnego CSV ID w danym okresie
        
        Args:
            csv_id: ID firmy z CSV
            period: Okres w formacie "15.06.25-14.07.25"
            
        Returns:
            Dict z przychodami dla business unit
        """
        try:
            logger.info(f"📊 Pobieranie przychodów CSV ID {csv_id} za {period}")
            
            if not os.path.exists(self.revenue_file):
                logger.warning(f"⚠️ Brak pliku przychodów: {self.revenue_file}")
                return {
                    "total_amount": 0.0,
                    "revenue_breakdown": {},
                    "entries_count": 0,
                    "csv_id": csv_id,
                    "period": period
                }
            
            # Załaduj entries
            with open(self.revenue_file, 'r', encoding='utf-8') as f:
                revenue_data = json.load(f)
            
            entries = revenue_data.get('entries', [])
            
            # Filtruj entries dla CSV ID + period
            matching_entries = [
                entry for entry in entries
                if entry.get('csv_company_id') == csv_id and entry.get('period') == period
            ]
            
            if not matching_entries:
                logger.info(f"📝 Brak przychodów dla CSV ID {csv_id} w okresie {period}")
                return {
                    "total_amount": 0.0,
                    "revenue_breakdown": {},
                    "entries_count": 0,
                    "csv_id": csv_id,
                    "period": period
                }
            
            # Oblicz sumy per kategoria
            total_amount = 0.0
            revenue_breakdown = {}
            
            for entry in matching_entries:
                amount = entry.get('amount', 0.0)
                category = entry.get('category', 'Inne')
                
                total_amount += amount
                
                if category not in revenue_breakdown:
                    revenue_breakdown[category] = {
                        'amount': 0.0,
                        'entries': 0
                    }
                
                revenue_breakdown[category]['amount'] += amount
                revenue_breakdown[category]['entries'] += 1
            
            result = {
                "total_amount": round(total_amount, 2),
                "revenue_breakdown": revenue_breakdown,
                "entries_count": len(matching_entries),
                "csv_id": csv_id,
                "period": period
            }
            
            logger.info(f"💰 CSV ID {csv_id}: {total_amount} zł z {len(matching_entries)} wpisów")
            return result
            
        except Exception as e:
            logger.error(f"❌ Błąd pobierania przychodów dla CSV ID {csv_id}: {e}")
            return {
                "total_amount": 0.0,
                "revenue_breakdown": {},
                "entries_count": 0,
                "csv_id": csv_id,
                "period": period,
                "error": str(e)
            }


# Singleton instance
_revenue_service = None

def get_revenue_service() -> RevenueService:
    """Get singleton instance of RevenueService"""
    global _revenue_service
    if _revenue_service is None:
        _revenue_service = RevenueService()
    return _revenue_service