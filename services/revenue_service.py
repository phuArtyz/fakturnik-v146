#!/usr/bin/env python3
# 💰 Revenue Service - SQLite-only Revenue Management
# Fakturnik v1.3 - Complete rewrite from scratch

import csv
import sqlite3
import os
import re
import uuid
import hashlib
from datetime import datetime, timedelta
import pytz
from typing import Dict, List, Optional, Any, Tuple
import logging

from services.system_memory import get_system_memory

logger = logging.getLogger(__name__)

class RevenueService:
    """Complete rewrite - SQLite-only revenue management service"""
    
    def __init__(self, db_path: str = 'data/fakturnik.db'):
        self.db_path = db_path
        self.system_memory = get_system_memory()
    
    def parse_csv_revenues(self, csv_file_path: str, period: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse CSV file and extract revenues per company ID
        
        Args:
            csv_file_path: Path to CSV file with revenues
            period: Billing period like "15.07.25-14.08.25" (auto-detected if None)
            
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
            
            # Calculate actual date range from invoices for calendar month filtering
            actual_date_range = self._calculate_actual_date_range(all_dates)
            
            # Map CSV IDs to business units
            mapping_result = self._map_csv_to_business_units(csv_totals.keys())
            
            # Calculate total invoices from CSV
            total_invoices_in_csv = sum(totals['invoice_count'] for totals in csv_totals.values())
            
            # 🔐 Generate content hash for duplicate detection
            content_hash = self._calculate_csv_content_hash(csv_file_path)
            
            # 📅 Extract unique dates from CSV for date overlap detection
            unique_dates = self._extract_unique_dates_from_csv(csv_file_path)
            
            logger.info(f"✅ CSV parsed: {total_rows} rows, {len(csv_totals)} company IDs, {total_invoices_in_csv} total invoices")
            logger.info(f"📅 Actual invoice date range: {actual_date_range}")
            logger.info(f"🔐 Content hash: {content_hash[:8]}...")
            logger.info(f"📅 Unique dates found: {len(unique_dates)} days - {sorted(unique_dates)[:5]}...")
            
            return {
                'success': True,
                'period': period,
                'csv_totals': csv_totals,
                'mapping': mapping_result['mapping'],
                'missing_ids': mapping_result['missing_ids'],
                'total_rows': total_rows,
                'total_invoices_in_csv': total_invoices_in_csv,
                'invalid_rows': invalid_rows,
                'parsed_date': datetime.now().isoformat(),
                'partial_data': len(mapping_result['missing_ids']) > 0,  # Flag indicating partial data
                'actual_date_range': actual_date_range,  # Real invoice date range for calendar filtering
                'content_hash': content_hash,  # For duplicate detection
                'unique_dates': sorted(list(unique_dates))  # For date overlap detection
            }
            
        except Exception as e:
            logger.error(f"❌ CSV parsing error: {e}")
            return {
                'success': False,
                'error': str(e),
                'period': period
            }
    
    def _extract_unique_dates_from_csv(self, csv_file_path: str) -> set:
        """
        Extract unique invoice dates from CSV file for overlap detection
        
        Args:
            csv_file_path: Path to CSV file
            
        Returns:
            Set of unique dates as strings (YYYY-MM-DD format)
        """
        unique_dates = set()
        
        try:
            with open(csv_file_path, 'r', encoding='utf-8') as file:
                # Skip BOM if present
                content = file.read()
                if content.startswith('\ufeff'):
                    content = content[1:]
                
                csv_reader = csv.DictReader(content.splitlines(), delimiter=';')
                
                for row in csv_reader:
                    date_str = row.get('Data wystawienia', '').strip()
                    if not date_str:
                        continue
                    
                    # Try to parse date and normalize to YYYY-MM-DD
                    try:
                        for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%d.%m.%y', '%d-%m-%Y', '%Y/%m/%d']:
                            try:
                                dt = datetime.strptime(date_str, fmt)
                                normalized_date = dt.strftime('%Y-%m-%d')
                                unique_dates.add(normalized_date)
                                break
                            except ValueError:
                                continue
                    except:
                        continue
            
            return unique_dates
            
        except Exception as e:
            logger.warning(f"Error extracting dates from CSV: {e}")
            return set()
    
    def _check_date_overlaps_in_database(self, csv_dates: set, cursor) -> Dict[str, Any]:
        """
        Check for overlapping dates with existing revenue entries in database
        
        Args:
            csv_dates: Set of dates from CSV (YYYY-MM-DD format)  
            cursor: SQLite database cursor
            
        Returns:
            Dict with overlap information or None if no overlaps
        """
        try:
            if not csv_dates:
                return None
            
            # Get all existing revenue entries with their periods
            cursor.execute("""
                SELECT DISTINCT period FROM revenue_entries
                ORDER BY period DESC
            """)
            
            existing_periods = [row[0] for row in cursor.fetchall()]
            overlapping_dates = []
            overlapping_periods = []
            
            # For each existing period, extract its dates and check for overlaps
            for period in existing_periods:
                try:
                    # Parse period format like "1.08.25-25.08.25" or "15.07.25-14.08.25"
                    start_part, end_part = period.split('-')
                    
                    # Handle both old format "1-25.08.25" and new format "1.08.25-25.08.25"
                    if '.' in start_part:
                        # New format: "1.08.25-25.08.25"
                        start_day, start_month, start_year = start_part.split('.')
                        end_day, end_month, end_year = end_part.split('.')
                    else:
                        # Old format: "1-25.08.25" - start day only, assume same month as end
                        start_day = start_part
                        end_day, end_month, end_year = end_part.split('.')
                        start_month = end_month  # Same month
                        start_year = end_year    # Same year
                    
                    # Convert to full year format
                    start_full_year = f"20{start_year}" if len(start_year) == 2 else start_year
                    end_full_year = f"20{end_year}" if len(end_year) == 2 else end_year
                    
                    # Create start and end dates 
                    start_date = datetime(int(start_full_year), int(start_month), int(start_day))
                    end_date = datetime(int(end_full_year), int(end_month), int(end_day))
                    
                    # Generate all dates in this period's range
                    period_dates = set()
                    current_date = start_date
                    while current_date <= end_date:
                        period_dates.add(current_date.strftime('%Y-%m-%d'))
                        current_date += timedelta(days=1)
                    
                    # Check for overlap with CSV dates
                    overlap = csv_dates.intersection(period_dates)
                    if overlap:
                        overlapping_dates.extend(list(overlap))
                        overlapping_periods.append(period)
                        
                except Exception as e:
                    logger.warning(f"Error parsing period {period}: {e}")
                    continue
            
            if overlapping_dates:
                # Remove duplicates and sort
                overlapping_dates = sorted(list(set(overlapping_dates)))
                overlapping_periods = list(set(overlapping_periods))
                
                return {
                    'overlapping_dates': overlapping_dates,
                    'existing_periods': overlapping_periods,
                    'overlap_count': len(overlapping_dates)
                }
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error checking date overlaps: {e}")
            return None
    
    def _calculate_csv_content_hash(self, csv_file_path: str) -> str:
        """
        Calculate MD5 hash of CSV content for duplicate detection
        
        Args:
            csv_file_path: Path to CSV file
            
        Returns:
            MD5 hash string
        """
        try:
            hash_md5 = hashlib.md5()
            
            with open(csv_file_path, 'rb') as f:
                # Read file in chunks to handle large files
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            
            return hash_md5.hexdigest()
            
        except Exception as e:
            logger.warning(f"Error calculating content hash: {e}")
            return f"error_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    def _detect_billing_period(self, dates: List[str]) -> str:
        """
        Auto-detect actual date range from invoice dates
        Now returns real date range instead of billing period format
        
        Args:
            dates: List of date strings from CSV
            
        Returns:
            Period string like "1-14.07.25" (actual date range from CSV)
        """
        try:
            # Parse all dates to datetime objects
            parsed_dates = []
            for date_str in dates:
                try:
                    # Try different date formats
                    for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%d.%m.%y', '%d-%m-%Y', '%Y/%m/%d']:
                        try:
                            dt = datetime.strptime(date_str.strip(), fmt)
                            parsed_dates.append(dt)
                            break
                        except ValueError:
                            continue
                except:
                    continue
            
            if not parsed_dates:
                # Fallback to current month period (traditional format as backup)
                now = datetime.now()
                return self._format_period_for_month(now.year, now.month)
            
            # Find min and max dates to create actual range
            min_date = min(parsed_dates)
            max_date = max(parsed_dates)
            
            # Format as actual date range (user requested format like "1.07.25-14.07.25")
            # If dates span multiple months/years, show full range
            if min_date.year == max_date.year and min_date.month == max_date.month:
                # Same month: "1.07.25-14.07.25" 
                period_str = f"{min_date.day}.{min_date.month:02d}.{str(min_date.year)[2:]}-{max_date.day}.{max_date.month:02d}.{str(max_date.year)[2:]}"
            elif min_date.year == max_date.year:
                # Same year, different months: "28.06-14.07.25"
                period_str = f"{min_date.day}.{min_date.month:02d}-{max_date.day}.{max_date.month:02d}.{str(max_date.year)[2:]}"
            else:
                # Different years: "28.12.24-14.01.25"
                period_str = f"{min_date.day}.{min_date.month:02d}.{str(min_date.year)[2:]}-{max_date.day}.{max_date.month:02d}.{str(max_date.year)[2:]}"
            
            logger.info(f"📅 Detected actual invoice date range: {period_str} (from {len(parsed_dates)} invoices)")
            return period_str
            
        except Exception as e:
            logger.warning(f"Error detecting period: {e}")
            # Fallback to current month billing period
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
    
    def _calculate_actual_date_range(self, dates: List[str]) -> Dict[str, str]:
        """
        Calculate actual min/max dates from invoice data
        
        Args:
            dates: List of date strings from CSV invoices
            
        Returns:
            Dict with min_date, max_date, dominant_month
        """
        try:
            parsed_dates = []
            
            for date_str in dates:
                if not date_str:
                    continue
                    
                try:
                    # Try different date formats
                    for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%d.%m.%y', '%d-%m-%Y', '%Y/%m/%d']:
                        try:
                            dt = datetime.strptime(date_str.strip(), fmt)
                            parsed_dates.append(dt)
                            break
                        except ValueError:
                            continue
                except:
                    continue
            
            if not parsed_dates:
                return {'min_date': None, 'max_date': None, 'dominant_month': None}
            
            min_date = min(parsed_dates)
            max_date = max(parsed_dates)
            
            # Determine dominant month (where most invoices fall)
            from collections import Counter
            month_counts = Counter(f"{d.year}-{d.month:02d}" for d in parsed_dates)
            dominant_month = month_counts.most_common(1)[0][0] if month_counts else None
            
            result = {
                'min_date': min_date.strftime('%Y-%m-%d'),
                'max_date': max_date.strftime('%Y-%m-%d'),
                'dominant_month': dominant_month,
                'total_invoices': len(parsed_dates)
            }
            
            logger.info(f"📊 Date range analysis: {result}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error calculating date range: {e}")
            return {'min_date': None, 'max_date': None, 'dominant_month': None}
    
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
        Map CSV company IDs to business units from SQLite database
        
        Returns:
            Dict with mapping and missing IDs
        """
        mapping = {}
        missing_ids = []
        
        try:
            # Get all business units with agent info from SQLite
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT bu.csv_id, bu.id as business_unit_id, bu.name as company_name, 
                       bu.nip, bu.agent_id,
                       a.first_name, a.last_name
                FROM business_units bu
                JOIN agents a ON bu.agent_id = a.id
                WHERE bu.csv_id IS NOT NULL AND bu.csv_id != ''
                ORDER BY bu.csv_id
            """)
            
            # Create lookup: csvId -> business_unit_info
            csvid_lookup = {}
            for row in cursor.fetchall():
                csv_id = str(row['csv_id']).strip()
                if csv_id:
                    csvid_lookup[csv_id] = {
                        'business_unit_id': row['business_unit_id'],
                        'agent_id': row['agent_id'],
                        'agent_name': f"{row['first_name']} {row['last_name']}".strip(),
                        'company_name': row['company_name'] or '',
                        'nip': row['nip'] or ''
                    }
            
            conn.close()
            
            # Map CSV IDs
            for csv_id in csv_company_ids:
                csv_id_str = str(csv_id).strip()
                if csv_id_str in csvid_lookup:
                    mapping[csv_id_str] = csvid_lookup[csv_id_str]
                else:
                    missing_ids.append(csv_id_str)
            
            logger.info(f"🔗 SQLite Mapping: {len(mapping)} found, {len(missing_ids)} missing")
            
        except Exception as e:
            logger.error(f"❌ SQLite mapping error: {e}")
            # Fallback to system_memory if database fails
            logger.info("Falling back to system_memory...")
            agents = get_system_memory().get_ajenci()
            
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
            
            for csv_id in csv_company_ids:
                csv_id_str = str(csv_id).strip()
                if csv_id_str in csvid_lookup:
                    mapping[csv_id_str] = csvid_lookup[csv_id_str]
                else:
                    missing_ids.append(csv_id_str)
        
        return {
            'mapping': mapping,
            'missing_ids': missing_ids
        }
    
    def save_revenue_entries(self, parse_result: Dict[str, Any], imported_by: str = 'admin', filename: str = 'upload.csv') -> Dict[str, Any]:
        """
        Save parsed revenues directly to SQLite database
        
        Args:
            parse_result: Result from parse_csv_revenues
            imported_by: User who imported the data
            filename: Original filename for duplicate detection
            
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
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # ✅ SMART DUPLICATE DETECTION - Check by content hash and overlapping data
            period = parse_result['period']
            total_amount = sum(totals['total_amount'] for totals in parse_result.get('csv_totals', {}).values())
            content_hash = parse_result.get('content_hash')
            
            # Check 1: Exact same content (same hash)
            if content_hash:
                cursor.execute("""
                    SELECT session_id, filename, import_date 
                    FROM revenue_import_sessions 
                    WHERE notes LIKE ? 
                    ORDER BY import_date DESC LIMIT 1
                """, (f'%hash:{content_hash}%',))
                
                exact_duplicate = cursor.fetchone()
                if exact_duplicate:
                    conn.close()
                    return {
                        'success': False, 
                        'error': f'DUPLIKAT WYKRYTY: Identyczna zawartość CSV została już zaimportowana ({exact_duplicate[1]} - {exact_duplicate[2]})',
                        'duplicate_detected': True,
                        'duplicate_type': 'exact_content',
                        'existing_session': exact_duplicate[0]
                    }
            
            # Check 2: Overlapping dates with existing data
            csv_dates = parse_result.get('unique_dates', [])
            if csv_dates:
                # Get existing periods and check for date overlaps
                existing_overlaps = self._check_date_overlaps_in_database(csv_dates, cursor)
                
                if existing_overlaps:
                    overlap_count = len(existing_overlaps['overlapping_dates'])
                    total_dates = len(csv_dates)
                    overlap_percentage = (overlap_count / total_dates) * 100
                    
                    # If more than 20% of dates overlap, likely problematic
                    if overlap_percentage > 20:
                        conn.close()
                        return {
                            'success': False, 
                            'error': f'NAKŁADAJĄCE SIĘ DATY: {overlap_count} z {total_dates} dni już istnieje w bazie ({overlap_percentage:.1f}%). ' +
                                   f'Przykładowe nakładające się daty: {", ".join(existing_overlaps["overlapping_dates"][:3])}. ' +
                                   f'Istniejące okresy: {", ".join(existing_overlaps["existing_periods"])}',
                            'duplicate_detected': True,
                            'duplicate_type': 'overlapping_dates',
                            'overlap_percentage': overlap_percentage,
                            'overlapping_dates': existing_overlaps['overlapping_dates'][:10],  # Show first 10
                            'existing_periods': existing_overlaps['existing_periods']
                        }
            
            # Create import session
            session_id = str(uuid.uuid4())
            
            # ✅ TIMEZONE FIX - Use Polish timezone
            polish_tz = pytz.timezone('Europe/Warsaw')
            polish_time = datetime.now(polish_tz).strftime('%Y-%m-%d %H:%M:%S')
            
            # Prepare actual date range info for session
            actual_date_range = parse_result.get('actual_date_range', {})
            date_range_notes = ""
            if actual_date_range.get('dominant_month'):
                date_range_notes = f"Dominant month: {actual_date_range['dominant_month']}, Range: {actual_date_range.get('min_date', 'N/A')} to {actual_date_range.get('max_date', 'N/A')}"
            
            # Enhanced notes with content hash for future duplicate detection
            enhanced_notes = f'Imported {len(parse_result.get("csv_totals", {}))} companies. {date_range_notes} hash:{content_hash}'
            
            cursor.execute("""
                INSERT INTO revenue_import_sessions (
                    session_id, filename, period, total_rows, valid_rows, 
                    invalid_rows, total_amount, imported_by, status, notes, import_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                filename,
                parse_result['period'],
                parse_result.get('total_rows', 0),
                len(parse_result.get('csv_totals', {})),
                len(parse_result.get('invalid_rows', [])),
                total_amount,
                imported_by,
                'completed',
                enhanced_notes,
                polish_time
            ))
            
            # Save revenue entries
            added_count = 0
            
            for csv_id, totals in parse_result['csv_totals'].items():
                mapping_info = parse_result['mapping'].get(csv_id)
                if not mapping_info:
                    continue
                
                entry_id = str(uuid.uuid4())
                
                # Check for existing entries and update if new data has higher amounts
                cursor.execute("""
                    SELECT id, total_amount, invoice_count FROM revenue_entries 
                    WHERE period = ? AND agent_id = ? AND csv_company_id = ?
                """, (period, mapping_info['agent_id'], csv_id))
                
                existing_entry = cursor.fetchone()
                new_amount = totals['total_amount']
                new_count = totals['invoice_count']
                
                if existing_entry:
                    existing_id, existing_amount, existing_count = existing_entry
                    # ALWAYS ADD new amounts to existing ones (SUM instead of REPLACE)
                    summed_amount = existing_amount + new_amount
                    summed_count = existing_count + new_count
                    
                    cursor.execute("""
                        UPDATE revenue_entries 
                        SET total_amount = ?, invoice_count = ?, 
                            description = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (summed_amount, summed_count, 
                          f"Revenue import from CSV for {mapping_info['company_name']} (dodano {new_count} faktur)", 
                          existing_id))
                    
                    # Update revenue breakdown with summed amount
                    cursor.execute("DELETE FROM revenue_breakdown WHERE revenue_entry_id = ?", (existing_id,))
                    breakdown = self.calculate_revenue_breakdown(summed_amount)
                    
                    for breakdown_type, amount in breakdown.items():
                        percentage = {'agent_share': 52.0, 'marketing_share': 10.0, 'company_margin': 38.0}[breakdown_type]
                        cursor.execute("""
                            INSERT INTO revenue_breakdown (
                                revenue_entry_id, breakdown_type, amount, percentage
                            ) VALUES (?, ?, ?, ?)
                        """, (existing_id, breakdown_type, amount, percentage))
                    
                    logger.info(f"📈 Added to existing entry for agent {mapping_info['agent_id']}, CSV ID {csv_id}: {existing_amount:.2f} + {new_amount:.2f} = {summed_amount:.2f} zł")
                    added_count += 1
                    continue
                
                cursor.execute("""
                    INSERT INTO revenue_entries (
                        entry_id, period, agent_id, csv_company_id, business_unit_id,
                        revenue_type, total_amount, invoice_count, description,
                        imported_by, import_session_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry_id,
                    period,
                    mapping_info['agent_id'],
                    csv_id,
                    mapping_info['business_unit_id'],
                    'subscriptions',  # Default revenue type
                    totals['total_amount'],
                    totals['invoice_count'],
                    f"Revenue import from CSV for {mapping_info['company_name']}",
                    imported_by,
                    session_id
                ))
                
                # Save revenue breakdown (52%/10%/38%)
                entry_row_id = cursor.lastrowid
                breakdown = self.calculate_revenue_breakdown(totals['total_amount'])
                
                for breakdown_type, amount in breakdown.items():
                    percentage = {'agent_share': 52.0, 'marketing_share': 10.0, 'company_margin': 38.0}[breakdown_type]
                    
                    cursor.execute("""
                        INSERT INTO revenue_breakdown (
                            revenue_entry_id, breakdown_type, amount, percentage
                        ) VALUES (?, ?, ?, ?)
                    """, (entry_row_id, breakdown_type, amount, percentage))
                
                added_count += 1
            
            conn.commit()
            conn.close()
            
            # Calculate total invoices processed
            total_invoices_saved = sum(totals['invoice_count'] for totals in parse_result['csv_totals'].values())
            
            logger.info(f"💾 Saved {added_count} revenue entries for period {period} ({total_invoices_saved} total invoices) - Polish time: {polish_time}")
            
            return {
                'success': True,
                'added_entries': added_count,
                'total_invoices_saved': total_invoices_saved,
                'period': period,
                'session_id': session_id,
                'polish_import_time': polish_time
            }
            
        except Exception as e:
            logger.error(f"❌ Save revenue entries error: {e}")
            return {'success': False, 'error': str(e)}
    
    
    def get_revenue_summary(self, period: Optional[str] = None) -> Dict[str, Any]:
        """
        Get revenue summary for period or all periods from SQLite
        
        Args:
            period: Specific period or None for all
            
        Returns:
            Summary data
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build query with optional period filter
            base_query = """
                SELECT re.agent_id, re.period, SUM(re.total_amount) as total_amount,
                       COUNT(re.id) as entries_count, SUM(re.invoice_count) as invoice_count
                FROM revenue_entries re
            """
            
            if period:
                cursor.execute(base_query + " WHERE re.period = ? GROUP BY re.agent_id, re.period", (period,))
            else:
                cursor.execute(base_query + " GROUP BY re.agent_id, re.period")
            
            # Group by agent
            summary = {}
            total_revenue = 0.0
            
            for row in cursor.fetchall():
                agent_id = row[0]
                period_key = row[1]
                amount = row[2]
                entries_count = row[3]
                invoice_count = row[4]
                
                if agent_id not in summary:
                    summary[agent_id] = {
                        'periods': {},
                        'total_amount': 0.0,
                        'total_invoices': 0
                    }
                
                summary[agent_id]['periods'][period_key] = {
                    'amount': amount,
                    'invoices': invoice_count,
                    'entries_count': entries_count
                }
                
                summary[agent_id]['total_amount'] += amount
                summary[agent_id]['total_invoices'] += invoice_count
                total_revenue += amount
            
            conn.close()
            
            return {
                'success': True,
                'period': period,
                'summary': summary,
                'total_revenue': round(total_revenue, 2),
                'agents_count': len(summary)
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
    
    def get_revenue_with_breakdown_grouped(self, period: str) -> Dict[str, Any]:
        """
        Get revenue data grouped by agent with expandable structure (like import)
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get revenue entries with agent info
            cursor.execute("""
                SELECT re.csv_company_id, re.business_unit_id, re.total_amount, 
                       re.invoice_count, re.agent_id, bu.name as company_name,
                       a.first_name, a.last_name
                FROM revenue_entries re
                JOIN business_units bu ON re.business_unit_id = bu.id
                JOIN agents a ON re.agent_id = a.id
                WHERE re.period = ?
                ORDER BY re.total_amount DESC
            """, (period,))
            
            # Group by agent
            agents_dict = {}
            total_amount = 0.0
            
            for row in cursor.fetchall():
                csv_id = row[0]
                business_unit_id = row[1]
                amount = row[2]
                invoice_count = row[3]
                agent_id = row[4]
                company_name = row[5]
                first_name = row[6]
                last_name = row[7]
                
                agent_name = f"{first_name} {last_name}".strip()
                
                # Group by agent
                if agent_name not in agents_dict:
                    agents_dict[agent_name] = {
                        'agent_name': agent_name,
                        'agent_id': agent_id,
                        'companies': [],
                        'total_amount': 0.0,
                        'total_invoices': 0
                    }
                
                # Add company to agent
                breakdown = self.calculate_revenue_breakdown(amount)
                agents_dict[agent_name]['companies'].append({
                    'csv_id': csv_id,
                    'company_name': company_name,
                    'amount': amount,
                    'invoice_count': invoice_count,
                    'breakdown': breakdown
                })
                
                agents_dict[agent_name]['total_amount'] += amount
                agents_dict[agent_name]['total_invoices'] += invoice_count
                total_amount += amount
            
            conn.close()
            
            # Convert to list and sort by amount
            agents_list = list(agents_dict.values())
            agents_list.sort(key=lambda x: x['total_amount'], reverse=True)
            
            return {
                'success': True,
                'period': period,
                'agents': agents_list,
                'total_amount': round(total_amount, 2),
                'total_breakdown': self.calculate_revenue_breakdown(total_amount)
            }
            
        except Exception as e:
            logger.error(f"❌ Revenue grouped breakdown error: {e}")
            return {'success': False, 'error': str(e)}

    def get_revenue_with_breakdown(self, period: str) -> Dict[str, Any]:
        """
        Get revenue data with breakdown calculations directly from SQLite
        
        Args:
            period: Billing period like "15.07.25-14.08.25"
            
        Returns:
            Data formatted for table display with breakdown columns
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get revenue entries with breakdown for period
            cursor.execute("""
                SELECT re.csv_company_id, re.business_unit_id, re.total_amount, 
                       re.invoice_count, rb.breakdown_type, rb.amount,
                       re.agent_id
                FROM revenue_entries re
                LEFT JOIN revenue_breakdown rb ON re.id = rb.revenue_entry_id
                WHERE re.period = ?
                ORDER BY re.total_amount DESC
            """, (period,))
            
            # Group by CSV company ID
            companies = {}
            
            for row in cursor.fetchall():
                csv_id = row[0]
                business_unit_id = row[1]
                total_amount = row[2]
                invoice_count = row[3]
                breakdown_type = row[4]
                breakdown_amount = row[5]
                agent_id = row[6]
                
                if csv_id not in companies:
                    # Get company info from system memory
                    mapping_info = self._get_business_unit_info(business_unit_id)
                    
                    companies[csv_id] = {
                        'csv_id': csv_id,
                        'company_name': mapping_info.get('company_name', 'Nieznana firma'),
                        'agent_name': mapping_info.get('agent_name', 'Nieprzypisany'),
                        'total_amount': total_amount,
                        'invoice_count': invoice_count,
                        'breakdown': {},
                        'category': 'Przychód z subskrypcji',
                        'agent_id': agent_id
                    }
                
                # Add breakdown amount
                if breakdown_type and breakdown_amount is not None:
                    companies[csv_id]['breakdown'][breakdown_type] = breakdown_amount
            
            conn.close()
            
            # Convert to list and calculate totals
            companies_list = list(companies.values())
            total_amount = sum(c['total_amount'] for c in companies_list)
            
            return {
                'success': True,
                'period': period,
                'companies': companies_list,
                'total_amount': round(total_amount, 2),
                'total_breakdown': self.calculate_revenue_breakdown(total_amount)
            }
            
        except Exception as e:
            logger.error(f"❌ Revenue breakdown error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _get_business_unit_info(self, business_unit_id: int) -> Dict[str, str]:
        """Get business unit info from SQLite database"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT bu.name, bu.nip, a.first_name, a.last_name
                FROM business_units bu
                JOIN agents a ON bu.agent_id = a.id
                WHERE bu.id = ?
            """, (business_unit_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'company_name': row['name'] or '',
                    'agent_name': f"{row['first_name']} {row['last_name']}".strip(),
                    'agent_first_name': row['first_name'] or '',
                    'agent_last_name': row['last_name'] or '',
                    'nip': row['nip'] or ''
                }
            
            return {'company_name': 'Nieznana firma', 'agent_name': '', 'nip': ''}
            
        except Exception as e:
            logger.warning(f"Error getting business unit info from SQLite: {e}")
            return {'company_name': 'Nieznana firma', 'agent_name': '', 'nip': ''}
    
    def get_revenues_for_csv_id(self, csv_id: str, period: str) -> Dict[str, Any]:
        """
        Get revenues for specific CSV ID from SQLite database
        
        Args:
            csv_id: Company ID from CSV
            period: Period like "15.07.25-14.08.25"
            
        Returns:
            Dict with revenue data for business unit
        """
        try:
            logger.info(f"📊 Getting revenues for CSV ID {csv_id}, period {period}")
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get revenue entry with breakdown
            cursor.execute("""
                SELECT re.total_amount, re.invoice_count, re.revenue_type,
                       rb.breakdown_type, rb.amount
                FROM revenue_entries re
                LEFT JOIN revenue_breakdown rb ON re.id = rb.revenue_entry_id
                WHERE re.csv_company_id = ? AND re.period = ?
            """, (csv_id, period))
            
            rows = cursor.fetchall()
            conn.close()
            
            if not rows:
                logger.info(f"📝 No revenues found for CSV ID {csv_id} in period {period}")
                return {
                    "total_amount": 0.0,
                    "revenue_breakdown": {},
                    "entries_count": 0,
                    "csv_id": csv_id,
                    "period": period
                }
            
            # Process results
            total_amount = rows[0][0] if rows else 0.0
            invoice_count = rows[0][1] if rows else 0
            revenue_type = rows[0][2] if rows else 'subscriptions'
            
            # Build breakdown from SQL results
            revenue_breakdown = {}
            for row in rows:
                if row[3]:  # breakdown_type
                    revenue_breakdown[row[3]] = row[4]  # amount
            
            result = {
                "total_amount": round(total_amount, 2),
                "revenue_breakdown": revenue_breakdown,
                "entries_count": 1 if total_amount > 0 else 0,
                "invoice_count": invoice_count,
                "revenue_type": revenue_type,
                "csv_id": csv_id,
                "period": period
            }
            
            logger.info(f"💰 CSV ID {csv_id}: {total_amount} zł")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error getting revenues for CSV ID {csv_id}: {e}")
            return {
                "total_amount": 0.0,
                "revenue_breakdown": {},
                "entries_count": 0,
                "csv_id": csv_id,
                "period": period,
                "error": str(e)
            }
    def get_available_periods(self) -> List[str]:
        """Get all periods that have revenue data from SQLite"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT DISTINCT period 
                FROM revenue_entries 
                WHERE period IS NOT NULL AND period != ''
                ORDER BY period DESC
            """)
            
            periods = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            return periods
            
        except Exception as e:
            logger.error(f"❌ Error getting periods: {e}")
            return []
    
    def filter_revenue_for_calendar_month(self, period_data: Dict[str, Any], billing_period: str, year: str, month: str) -> Dict[str, Any]:
        """
        Filter billing period revenue data for specific calendar month
        
        Uses import session analysis to determine which revenue belongs to which month
        based on actual import patterns and amounts.
        
        Args:
            period_data: Full billing period revenue data
            billing_period: Billing period string like "15.07.25-14.08.25"
            year: Calendar year like "2025"
            month: Calendar month like "07"
            
        Returns:
            Filtered revenue data for the specific calendar month
        """
        try:
            if not period_data.get('success') or not period_data.get('agents'):
                return period_data
            
            # Parse billing period
            start_part, end_part = billing_period.split('-')
            start_day, start_month, start_year = start_part.split('.')
            end_day, end_month, end_year = end_part.split('.')
            
            start_full_year = f"20{start_year}" if len(start_year) == 2 else start_year
            end_full_year = f"20{end_year}" if len(end_year) == 2 else end_year
            
            # If billing period is entirely within one month, return full data
            if start_month == end_month and start_year == end_year:
                return period_data
            
            # For cross-month periods, analyze import sessions to determine month distribution
            month_allocation = self._analyze_import_sessions_for_month(billing_period, year, month)
            
            if month_allocation['allocation_ratio'] == 0.0:
                # This month gets no data
                logger.info(f"📊 Calendar month {year}-{month}: no allocation (ratio=0)")
                return self._create_zero_revenue_result(period_data, f"{year}-{month}", billing_period)
            elif month_allocation['allocation_ratio'] == 1.0:
                # This month gets all data
                logger.info(f"📊 Calendar month {year}-{month}: full allocation (ratio=1)")
                return period_data
            else:
                # Partial allocation - scale down amounts
                logger.info(f"📊 Calendar month {year}-{month}: partial allocation (ratio={month_allocation['allocation_ratio']})")
                return self._scale_revenue_data(period_data, month_allocation['allocation_ratio'], f"{year}-{month}", billing_period)
                
        except Exception as e:
            logger.error(f"❌ Error filtering revenue for calendar month {year}-{month}: {e}")
            return period_data  # Return original data on error
    
    def _analyze_import_sessions_for_month(self, billing_period: str, year: str, month: str) -> Dict[str, Any]:
        """
        Analyze import sessions to determine what portion of revenue belongs to specific month
        
        Logic:
        - July (07): Gets allocation from first/larger import sessions
        - August (08): Gets allocation from second/smaller import sessions
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get all import sessions for this period, ordered by import date
            cursor.execute("""
                SELECT session_id, total_amount, import_date, notes
                FROM revenue_import_sessions 
                WHERE period = ?
                ORDER BY import_date ASC
            """, (billing_period,))
            
            sessions = cursor.fetchall()
            conn.close()
            
            if not sessions:
                return {'allocation_ratio': 0.0, 'reason': 'No import sessions found'}
            
            # For now, simple heuristic based on import order and amounts:
            # July (07) = first import (usually larger, 15-31.07 range)
            # August (08) = second import (usually smaller, 01-14.08 range)
            
            if month == "07":  # July
                if len(sessions) >= 1:
                    first_session = sessions[0]
                    first_amount = float(first_session[1])
                    
                    if len(sessions) == 1:
                        # Only one session - July gets it all
                        return {'allocation_ratio': 1.0, 'reason': 'Single session - July gets all'}
                    else:
                        # Multiple sessions - July gets proportion of first session
                        total_amount = sum(float(s[1]) for s in sessions)
                        ratio = first_amount / total_amount if total_amount > 0 else 0.0
                        return {'allocation_ratio': ratio, 'reason': f'July gets first session: {first_amount}/{total_amount}'}
                else:
                    return {'allocation_ratio': 0.0, 'reason': 'No sessions for July'}
                    
            elif month == "08":  # August
                if len(sessions) >= 2:
                    # Multiple sessions - August gets everything except first session
                    first_amount = float(sessions[0][1])
                    total_amount = sum(float(s[1]) for s in sessions)
                    august_amount = total_amount - first_amount
                    ratio = august_amount / total_amount if total_amount > 0 else 0.0
                    return {'allocation_ratio': ratio, 'reason': f'August gets non-first sessions: {august_amount}/{total_amount}'}
                else:
                    # Only one session - August gets nothing (it belongs to July)
                    return {'allocation_ratio': 0.0, 'reason': 'Single session belongs to July'}
            
            return {'allocation_ratio': 0.0, 'reason': f'Unknown month {month}'}
            
        except Exception as e:
            logger.error(f"❌ Error analyzing import sessions: {e}")
            return {'allocation_ratio': 1.0, 'reason': 'Error - returning full data'}
    
    def _create_zero_revenue_result(self, template_data: Dict[str, Any], period: str, original_period: str) -> Dict[str, Any]:
        """Create zero revenue result with same structure as template"""
        zero_agents = []
        for agent in template_data.get('agents', []):
            zero_agent = {
                'agent_name': agent['agent_name'],
                'agent_id': agent['agent_id'],
                'companies': [],
                'total_amount': 0.0,
                'total_invoices': 0
            }
            zero_agents.append(zero_agent)
        
        return {
            'success': True,
            'period': period,
            'agents': zero_agents,
            'total_amount': 0.0,
            'total_breakdown': {
                'agent_share': 0.0,
                'marketing_share': 0.0,
                'company_margin': 0.0
            },
            'calendar_month_filter': True,
            'original_period': original_period
        }
    
    def _scale_revenue_data(self, data: Dict[str, Any], ratio: float, period: str, original_period: str) -> Dict[str, Any]:
        """Scale revenue data by given ratio"""
        scaled_agents = []
        
        for agent in data.get('agents', []):
            scaled_companies = []
            for company in agent.get('companies', []):
                scaled_companies.append({
                    'csv_id': company['csv_id'],
                    'company_name': company['company_name'],
                    'amount': company['amount'] * ratio,
                    'invoice_count': int(company['invoice_count'] * ratio),  # Approximate
                    'breakdown': {
                        k: v * ratio for k, v in company.get('breakdown', {}).items()
                    }
                })
            
            scaled_agents.append({
                'agent_name': agent['agent_name'],
                'agent_id': agent['agent_id'],
                'companies': scaled_companies,
                'total_amount': agent['total_amount'] * ratio,
                'total_invoices': int(agent['total_invoices'] * ratio)
            })
        
        return {
            'success': True,
            'period': period,
            'agents': scaled_agents,
            'total_amount': data['total_amount'] * ratio,
            'total_breakdown': {
                k: v * ratio for k, v in data.get('total_breakdown', {}).items()
            },
            'calendar_month_filter': True,
            'original_period': original_period,
            'scaling_ratio': ratio
        }
    
    def aggregate_calendar_month_data(self, billing_periods: List[str], year: str, month: str) -> Dict[str, Any]:
        """
        Aggregate revenue data from multiple billing periods for a single calendar month
        
        Args:
            billing_periods: List of billing period strings that overlap with the calendar month
            year: Calendar year like "2025"
            month: Calendar month like "07"
            
        Returns:
            Aggregated revenue data for the calendar month
        """
        try:
            logger.info(f"📊 Aggregating {len(billing_periods)} periods for calendar month {year}-{month}: {billing_periods}")
            
            # Collect filtered data from each period
            aggregated_agents = {}
            total_amount = 0.0
            total_breakdown = {'agent_share': 0.0, 'marketing_share': 0.0, 'company_margin': 0.0}
            
            for period in billing_periods:
                # Get data for this billing period
                period_data = self.get_revenue_with_breakdown_grouped(period)
                
                if not period_data.get('success'):
                    logger.warning(f"⚠️ Failed to get data for period {period}")
                    continue
                
                # Filter for the specific calendar month
                filtered_data = self.filter_revenue_for_calendar_month(period_data, period, year, month)
                
                if not filtered_data.get('success'):
                    logger.warning(f"⚠️ Failed to filter data for period {period}, month {year}-{month}")
                    continue
                
                # Aggregate amounts
                period_total = filtered_data.get('total_amount', 0.0)
                total_amount += period_total
                
                period_breakdown = filtered_data.get('total_breakdown', {})
                for key, value in period_breakdown.items():
                    total_breakdown[key] = total_breakdown.get(key, 0.0) + value
                
                # Aggregate agents data
                for agent_data in filtered_data.get('agents', []):
                    agent_name = agent_data['agent_name']
                    
                    if agent_name not in aggregated_agents:
                        aggregated_agents[agent_name] = {
                            'agent_name': agent_name,
                            'agent_id': agent_data['agent_id'],
                            'companies': [],
                            'total_amount': 0.0,
                            'total_invoices': 0
                        }
                    
                    # Aggregate this agent's data
                    aggregated_agents[agent_name]['total_amount'] += agent_data.get('total_amount', 0.0)
                    aggregated_agents[agent_name]['total_invoices'] += agent_data.get('total_invoices', 0)
                    
                    # Merge companies (with potential duplicates)
                    for company in agent_data.get('companies', []):
                        # Check if company already exists (by csv_id)
                        existing_company = None
                        for existing in aggregated_agents[agent_name]['companies']:
                            if existing['csv_id'] == company['csv_id']:
                                existing_company = existing
                                break
                        
                        if existing_company:
                            # Merge with existing company
                            existing_company['amount'] += company['amount']
                            existing_company['invoice_count'] += company['invoice_count']
                            for key, value in company.get('breakdown', {}).items():
                                existing_company['breakdown'][key] = existing_company['breakdown'].get(key, 0.0) + value
                        else:
                            # Add new company
                            aggregated_agents[agent_name]['companies'].append(company.copy())
                
                logger.info(f"📊 Period {period} contributed {period_total:.2f} zł to {year}-{month}")
            
            # Convert aggregated agents dict to list and sort
            agents_list = list(aggregated_agents.values())
            agents_list.sort(key=lambda x: x['total_amount'], reverse=True)
            
            result = {
                'success': True,
                'period': f"{year}-{month}",
                'agents': agents_list,
                'total_amount': round(total_amount, 2),
                'total_breakdown': {k: round(v, 2) for k, v in total_breakdown.items()},
                'calendar_month_aggregation': True,
                'source_periods': billing_periods,
                'periods_count': len(billing_periods)
            }
            
            logger.info(f"✅ Calendar month {year}-{month}: Aggregated {total_amount:.2f} zł from {len(billing_periods)} periods")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error aggregating calendar month data: {e}")
            return {'success': False, 'error': str(e)}
    
    def clear_period_data(self, period: str, imported_by: str = 'admin') -> bool:
        """
        Clear all revenue data for a specific period from SQLite
        
        Args:
            period: Period to clear
            imported_by: User making the change
            
        Returns:
            bool: Success status
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Delete revenue entries (cascade will handle breakdown)
            cursor.execute("DELETE FROM revenue_entries WHERE period = ?", (period,))
            deleted_entries = cursor.rowcount
            
            # Delete import sessions
            cursor.execute("DELETE FROM revenue_import_sessions WHERE period = ?", (period,))
            deleted_sessions = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            logger.info(f"🗑️ Cleared period {period}: {deleted_entries} entries, {deleted_sessions} sessions")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error clearing period {period}: {e}")
            return False


# Singleton instance
_revenue_service = None

def get_revenue_service() -> RevenueService:
    """Get singleton instance of RevenueService"""
    global _revenue_service
    if _revenue_service is None:
        _revenue_service = RevenueService()
    return _revenue_service