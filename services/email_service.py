# services/email_service.py
# SendGrid Email Service for Saldeo Integration
# Created: 19 lipca 2025

import os
import base64
import logging
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
from config.settings import (
    SENDGRID_API_KEY, SENDGRID_FROM_EMAIL, SENDGRID_FROM_NAME,
    SALDEO_EMAIL, SALDEO_PIN
)

logger = logging.getLogger(__name__)

def send_to_saldeo(pdf_path, invoice_data):
    """Wysyła fakturę do Saldeo przez email"""
    try:
        # Określ typ dokumentu zgodnie z nową specyfikacją Saldeo
        doc_type = "{FK}"  # Faktura kosztowa - default
        
        # Rozpoznaj typ dokumentu
        typ_dok = invoice_data.get('typ_dokumentu', invoice_data.get('typ', 'Faktura'))
        
        if typ_dok == 'Rachunek':
            doc_type = "{RK}"  # Rachunek kadrowy
        elif typ_dok == 'Proforma':
            doc_type = "{PF}"  # Proforma
        elif typ_dok == 'Korekta':
            doc_type = "{KR}"  # Korekta
        else:
            doc_type = "{FK}"  # Faktura - domyślnie
        
        # Data dla Saldeo (MM/YYYY)
        data_wystawienia = invoice_data.get('data_wystawienia', '')
        if data_wystawienia:
            try:
                date_obj = datetime.strptime(data_wystawienia, '%Y-%m-%d')
                month_year = date_obj.strftime('%m/%Y')
            except:
                month_year = datetime.now().strftime('%m/%Y')
        else:
            month_year = datetime.now().strftime('%m/%Y')
        
        # Formatuj temat według wymagań Saldeo:
        # Format: (mm/rrrr) (PIN) {nazwaskrócona}
        # Przykład: (07/2025) (1707) {FK}
        subject = f"({month_year}) ({SALDEO_PIN}) {doc_type}"
        
        # Przygotuj email
        message = Mail(
            from_email=(SENDGRID_FROM_EMAIL, SENDGRID_FROM_NAME),
            to_emails=SALDEO_EMAIL,
            subject=subject,
            html_content="<p>Automatyczne przesłanie dokumentu z systemu faktur.</p>"
        )
        
        # Dodaj załącznik PDF
        with open(pdf_path, 'rb') as f:
            pdf_data = f.read()
            encoded_pdf = base64.b64encode(pdf_data).decode()
        
        attachment = Attachment(
            FileContent(encoded_pdf),
            FileName(os.path.basename(pdf_path)),
            FileType('application/pdf'),
            Disposition('attachment')
        )
        message.attachment = attachment
        
        # Wyślij z timeout
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        sg.timeout = 30  # 30 second timeout
        response = sg.send(message)
        
        logger.info(f"✅ Email do Saldeo wysłany: {subject}")
        return True, f"Wysłano do Saldeo: {subject}"
        
    except Exception as e:
        logger.error(f"❌ Błąd wysyłki do Saldeo: {str(e)}")
        return False, f"Błąd wysyłki: {str(e)}"

def send_email(to_email, subject, html_content, attachments=None):
    """Uniwersalna funkcja wysyłki emaili"""
    try:
        message = Mail(
            from_email=(SENDGRID_FROM_EMAIL, SENDGRID_FROM_NAME),
            to_emails=to_email,
            subject=subject,
            html_content=html_content
        )
        
        if attachments:
            for attachment in attachments:
                message.add_attachment(attachment)
        
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        sg.timeout = 30  # 30 second timeout
        response = sg.send(message)
        
        logger.info(f"✅ Email wysłany do: {to_email}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Błąd wysyłki email: {str(e)}")
        return False