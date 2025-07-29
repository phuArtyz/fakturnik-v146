#!/usr/bin/env python3
# 📊 Google Sheets Reader Service
# Reads cost data from Google Sheets for billing calculations

import logging
import gspread
import os
import socket
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from oauth2client.service_account import ServiceAccountCredentials

logger = logging.getLogger(__name__)

class GoogleSheetsReader:
    """Service do odczytu danych z Google Sheets dla obliczeń kosztów"""
    
    def __init__(self):
        self.gc = None
        self.sheet = None
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Inicjalizuje połączenie z Google Sheets z timeout i fallback"""
        try:
            # Sprawdź czy plik credentials istnieje
            if not os.path.exists('google-credentials.json'):
                logger.warning("⚠️ Brak google-credentials.json - tryb fallback bez Google Sheets")
                self.gc = None
                self.sheet = None
                return
            
            # Użyj tych samych credentials co google_sheets.py
            scope = ['https://spreadsheets.google.com/feeds',
                    'https://www.googleapis.com/auth/drive']
            
            # Timeout dla połączenia
            import socket
            socket.setdefaulttimeout(10)  # 10 sekund timeout
            
            credentials = ServiceAccountCredentials.from_json_keyfile_name(
                'google-credentials.json', scope)
            
            self.gc = gspread.authorize(credentials)
            
            # Użyj tego samego ID co w config/settings.py
            from config.settings import SPREADSHEET_ID
            self.sheet = self.gc.open_by_key(SPREADSHEET_ID)
            
            logger.info("✅ Połączono z Google Sheets dla odczytu kosztów")
            
        except Exception as e:
            logger.warning(f"⚠️ Google Sheets Reader - tryb fallback bez kosztów: {e}")
            self.gc = None
            self.sheet = None
    
    def get_invoices_for_period(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Pobiera wszystkie faktury z Google Sheets dla danego okresu
        
        Args:
            start_date: Data początku w formacie YYYY-MM-DD
            end_date: Data końca w formacie YYYY-MM-DD
            
        Returns:
            Lista słowników z danymi faktur
        """
        if not self.sheet:
            logger.warning("⚠️ Google Sheets niedostępne - zwracam puste koszty")
            return []
        
        try:
            logger.info(f"📊 Pobieranie faktur z okresu {start_date} do {end_date}")
            
            # Pobierz pierwszy arkusz (zazwyczaj 'Wszystkie faktury')
            worksheet = self.sheet.get_worksheet(0)
            all_records = worksheet.get_all_records()
            
            logger.info(f"📋 Znaleziono {len(all_records)} rekordów w arkuszu")
            
            # Filtruj faktury z okresu
            filtered_invoices = []
            
            for record in all_records:
                invoice_date = self._extract_date_from_record(record)
                if invoice_date and self._date_in_period(invoice_date, start_date, end_date):
                    filtered_invoices.append(record)
            
            logger.info(f"✅ Przefiltrowano {len(filtered_invoices)} faktur z okresu")
            return filtered_invoices
            
        except Exception as e:
            logger.error(f"❌ Błąd pobierania faktur z Google Sheets: {e}")
            return []
    
    def _extract_date_from_record(self, record: Dict) -> Optional[str]:
        """
        Wyciąga datę z rekordu faktury
        
        Próbuje różne nazwy kolumn: 'data_wystawienia', 'Data wystawienia', etc.
        """
        date_fields = ['data_wystawienia', 'Data wystawienia', 'Data', 'data']
        
        for field in date_fields:
            if field in record and record[field]:
                try:
                    # Parsuj datę - może być w różnych formatach
                    date_str = str(record[field])
                    
                    # Próbuj różne formaty
                    date_formats = ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%m/%d/%Y']
                    
                    for fmt in date_formats:
                        try:
                            parsed_date = datetime.strptime(date_str, fmt)
                            return parsed_date.strftime('%Y-%m-%d')
                        except ValueError:
                            continue
                    
                    logger.warning(f"⚠️ Nie można sparsować daty: {date_str}")
                    return None
                    
                except Exception as e:
                    logger.warning(f"⚠️ Błąd parsowania daty z pola {field}: {e}")
                    continue
        
        return None
    
    def _date_in_period(self, invoice_date: str, start_date: str, end_date: str) -> bool:
        """Sprawdza czy data faktury mieści się w okresie"""
        try:
            invoice_dt = datetime.strptime(invoice_date, '%Y-%m-%d')
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            
            return start_dt <= invoice_dt <= end_dt
            
        except Exception as e:
            logger.warning(f"⚠️ Błąd porównania dat: {e}")
            return False
    
    def get_available_periods(self) -> List[str]:
        """
        Zwraca listę dostępnych okresów rozliczeniowych z arkusza
        
        Może być pomocne do automatycznego wykrywania okresów
        """
        if not self.sheet:
            return []
        
        try:
            # Sprawdź czy są osobne arkusze dla okresów
            worksheets = self.sheet.worksheets()
            periods = []
            
            for ws in worksheets:
                title = ws.title
                # Sprawdź czy tytuł wygląda jak okres (np. "15.06-14.07")
                if self._looks_like_period(title):
                    periods.append(title)
            
            logger.info(f"📅 Znalezione okresy w arkuszach: {periods}")
            return periods
            
        except Exception as e:
            logger.error(f"❌ Błąd pobierania dostępnych okresów: {e}")
            return []
    
    def _looks_like_period(self, title: str) -> bool:
        """Sprawdza czy tytuł arkusza wygląda jak okres rozliczeniowy"""
        import re
        
        # Wzorce dla okresów typu "15.06-14.07", "15.06.25-14.07.25"
        patterns = [
            r'\d{2}\.\d{2}-\d{2}\.\d{2}',
            r'\d{2}\.\d{2}\.\d{2}-\d{2}\.\d{2}\.\d{2}'
        ]
        
        for pattern in patterns:
            if re.search(pattern, title):
                return True
        
        return False
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Testuje połączenie z Google Sheets
        
        Returns:
            Dict ze statusem połączenia i podstawowymi info
        """
        if not self.sheet:
            return {
                'connected': False,
                'error': 'Google Sheets niedostępne - tryb fallback bez kosztów',
                'fallback_mode': True
            }
        
        try:
            # Pobierz podstawowe info o arkuszu
            worksheets = self.sheet.worksheets()
            first_worksheet = worksheets[0] if worksheets else None
            
            sample_data = []
            if first_worksheet:
                # Pobierz pierwsze 3 rekordy jako próbkę
                records = first_worksheet.get_all_records()
                sample_data = records[:3] if records else []
            
            return {
                'connected': True,
                'spreadsheet_title': self.sheet.title,
                'worksheet_count': len(worksheets),
                'worksheets': [ws.title for ws in worksheets],
                'sample_records_count': len(sample_data),
                'sample_data': sample_data
            }
            
        except Exception as e:
            return {
                'connected': False,
                'error': f'Błąd testowania połączenia: {str(e)}'
            }

# Global instance
sheets_reader = GoogleSheetsReader()