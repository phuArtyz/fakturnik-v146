"""
AI Service for Fakturnik v1.5 with OpenAI Integration
Smart suggestions, duplicate detection, field validation, and text analysis
"""
import json
import logging
import os
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, date
from decimal import Decimal
import re

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from sqlalchemy.orm import Session
from ..models.invoice import Invoice, InvoiceType, PaymentStatus, Currency
from ..models.support_models import Category, Agent, Location

logger = logging.getLogger(__name__)

class AIService:
    """AI-powered invoice processing and suggestions with OpenAI integration"""
    
    def __init__(self, db_session: Session = None):
        self.db = db_session
        self.openai_client = None
        self._setup_openai()
    
    def _setup_openai(self):
        """Setup OpenAI client for text analysis"""
        if OPENAI_AVAILABLE and os.getenv("OPENAI_API_KEY"):
            try:
                self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
                logger.info("✅ OpenAI client initialized for AI analysis")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
        else:
            logger.warning("OpenAI not available - using fallback AI analysis")
    
    def suggest_invoice_fields(self, ocr_text: str, existing_data: Dict = None) -> Dict[str, Any]:
        """
        Analyze OCR text and suggest invoice field values
        Uses pattern matching and database learning
        """
        suggestions = {}
        confidence_scores = {}
        
        # Clean and normalize OCR text
        text = self._clean_ocr_text(ocr_text)
        
        # Extract invoice number
        invoice_number = self._extract_invoice_number(text)
        if invoice_number:
            suggestions['invoice_number'] = invoice_number
            confidence_scores['invoice_number'] = 0.9
        
        # Extract contractor information
        contractor_info = self._extract_contractor_info(text)
        suggestions.update(contractor_info['suggestions'])
        confidence_scores.update(contractor_info['confidence'])
        
        # Extract financial amounts
        financial_data = self._extract_financial_amounts(text)
        suggestions.update(financial_data['suggestions'])
        confidence_scores.update(financial_data['confidence'])
        
        # Extract dates
        dates = self._extract_dates(text)
        suggestions.update(dates['suggestions'])
        confidence_scores.update(dates['confidence'])
        
        # Suggest category based on content and learning
        category_suggestion = self._suggest_category(text)
        if category_suggestion:
            suggestions['category_id'] = category_suggestion['id']
            confidence_scores['category'] = category_suggestion['confidence']
        
        # Validate financial consistency
        if all(key in suggestions for key in ['amount_net', 'amount_vat', 'amount_gross']):
            validation = self._validate_financial_calculation(
                suggestions['amount_net'],
                suggestions['amount_vat'], 
                suggestions['amount_gross']
            )
            suggestions['financial_validation'] = validation
        
        return {
            'suggestions': suggestions,
            'confidence_scores': confidence_scores,
            'processed_at': datetime.utcnow().isoformat(),
            'ocr_length': len(text)
        }
    
    async def analyze_invoice_text(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Analyze invoice text using OpenAI for better field extraction
        
        Args:
            text: Extracted text from OCR
            
        Returns:
            Dict with AI analysis results
        """
        if not self.openai_client:
            return self._fallback_text_analysis(text)
        
        try:
            # Prompt for Polish invoice analysis
            system_prompt = """Jesteś ekspertem w analizie polskich faktur. Analizuj tekst faktury i wyodrębnij strukturalne dane.

Zwróć TYLKO JSON w formacie:
{
    "fields": {
        "invoice_number": "numer faktury lub null",
        "contractor_name": "nazwa kontrahenta lub null", 
        "contractor_nip": "NIP kontrahenta lub null",
        "issue_date": "data wystawienia YYYY-MM-DD lub null",
        "due_date": "termin płatności YYYY-MM-DD lub null",
        "amount_net": "kwota netto jako liczba lub null",
        "amount_vat": "kwota VAT jako liczba lub null", 
        "amount_gross": "kwota brutto jako liczba lub null",
        "currency": "waluta (PLN/EUR/USD) lub null",
        "description": "opis usług/towarów lub null",
        "bank_account": "numer konta lub null"
    },
    "suggestions": {
        "category_hints": ["lista słów kluczowych do kategoryzacji"],
        "payment_urgency": "low/medium/high",
        "data_quality": "poor/good/excellent"
    },
    "confidence": 85,
    "metadata": {
        "text_length": 1234,
        "language": "pl",
        "document_type": "invoice"
    }
}

Jeśli nie możesz znaleźć pola, ustaw na null. Zwróć tylko poprawny JSON."""

            response = await self.openai_client.chat.completions.acreate(
                model="gpt-4o-mini",  # Faster and cheaper model for text analysis
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Przeanalizuj ten tekst faktury:\n\n{text[:3000]}"}  # Limit text length
                ],
                max_tokens=800,
                temperature=0.1
            )
            
            content = response.choices[0].message.content
            
            try:
                analysis_result = json.loads(content)
                
                # Clean and validate the result
                cleaned_result = self._clean_ai_analysis(analysis_result)
                
                logger.info(f"✅ OpenAI analysis completed with confidence: {cleaned_result.get('confidence', 0)}")
                return cleaned_result
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse OpenAI analysis JSON: {e}")
                return self._fallback_text_analysis(text)
                
        except Exception as e:
            logger.error(f"OpenAI text analysis failed: {e}")
            return self._fallback_text_analysis(text)
    
    def _clean_ai_analysis(self, analysis: Dict) -> Dict[str, Any]:
        """Clean and validate AI analysis result"""
        cleaned = {
            "fields": {},
            "suggestions": {},
            "confidence": analysis.get("confidence", 70),
            "metadata": analysis.get("metadata", {})
        }
        
        # Clean fields
        fields = analysis.get("fields", {})
        for key, value in fields.items():
            if value is not None and str(value).strip():
                # Clean numeric values
                if key in ['amount_net', 'amount_vat', 'amount_gross']:
                    try:
                        cleaned_value = str(value).replace(',', '.').replace(' ', '').replace('zł', '').replace('PLN', '')
                        cleaned["fields"][key] = float(cleaned_value)
                    except (ValueError, TypeError):
                        pass
                else:
                    cleaned["fields"][key] = str(value).strip()
        
        # Clean suggestions
        suggestions = analysis.get("suggestions", {})
        if "category_hints" in suggestions and isinstance(suggestions["category_hints"], list):
            cleaned["suggestions"]["category_hints"] = [str(hint).strip() for hint in suggestions["category_hints"][:5]]
        
        if "payment_urgency" in suggestions:
            urgency = str(suggestions["payment_urgency"]).lower()
            if urgency in ["low", "medium", "high"]:
                cleaned["suggestions"]["payment_urgency"] = urgency
        
        return cleaned
    
    def _fallback_text_analysis(self, text: str) -> Dict[str, Any]:
        """Fallback text analysis using pattern matching"""
        logger.info("Using fallback AI analysis (pattern matching)")
        
        # Use existing pattern matching methods
        suggestions = self.suggest_invoice_fields(text)
        
        return {
            "fields": suggestions.get("suggestions", {}),
            "suggestions": {
                "category_hints": ["biuro", "usługi"],
                "payment_urgency": "medium",
                "data_quality": "good"
            },
            "confidence": 60,
            "metadata": {
                "method": "pattern_matching",
                "text_length": len(text),
                "fallback": True
            }
        }
    
    def detect_duplicates(self, invoice_data: Dict) -> List[Dict]:
        """
        Detect potential duplicate invoices using multiple criteria
        Returns list of potential duplicates with similarity scores
        """
        potential_duplicates = []
        
        # Query similar invoices based on different criteria
        queries = []
        
        # 1. Exact invoice number match
        if 'invoice_number' in invoice_data:
            exact_match = self.db.query(Invoice).filter(
                Invoice.invoice_number == invoice_data['invoice_number'],
                Invoice.is_deleted == False
            ).first()
            if exact_match:
                potential_duplicates.append({
                    'invoice_id': str(exact_match.id),
                    'match_type': 'exact_invoice_number',
                    'similarity_score': 1.0,
                    'invoice_number': exact_match.invoice_number,
                    'contractor': exact_match.contractor_name,
                    'amount': float(exact_match.amount_gross),
                    'issue_date': exact_match.issue_date.isoformat()
                })
        
        # 2. Similar contractor + amount + date range
        if all(key in invoice_data for key in ['contractor_name', 'amount_gross', 'issue_date']):
            similar_invoices = self._find_similar_invoices(
                invoice_data['contractor_name'],
                invoice_data['amount_gross'],
                invoice_data['issue_date']
            )
            
            for invoice, similarity in similar_invoices:
                potential_duplicates.append({
                    'invoice_id': str(invoice.id),
                    'match_type': 'similar_content',
                    'similarity_score': similarity,
                    'invoice_number': invoice.invoice_number,
                    'contractor': invoice.contractor_name,
                    'amount': float(invoice.amount_gross),
                    'issue_date': invoice.issue_date.isoformat()
                })
        
        # Remove exact duplicates and sort by similarity score
        seen_ids = set()
        unique_duplicates = []
        for dup in sorted(potential_duplicates, key=lambda x: x['similarity_score'], reverse=True):
            if dup['invoice_id'] not in seen_ids:
                unique_duplicates.append(dup)
                seen_ids.add(dup['invoice_id'])
        
        return unique_duplicates[:10]  # Return top 10 matches
    
    def learn_from_correction(self, original_suggestion: Dict, corrected_data: Dict, category_id: str = None):
        """
        Learn from user corrections to improve future suggestions
        Updates category keywords and AI confidence scores
        """
        try:
            if category_id:
                category = self.db.query(Category).filter(Category.id == category_id).first()
                if category:
                    # Extract keywords from corrected data
                    keywords = self._extract_learning_keywords(corrected_data)
                    
                    # Update category keywords
                    existing_keywords = json.loads(category.keywords or '{}')
                    for keyword in keywords:
                        existing_keywords[keyword] = existing_keywords.get(keyword, 0) + 1
                    
                    category.keywords = json.dumps(existing_keywords)
                    
                    # Update AI confidence based on accuracy
                    accuracy = self._calculate_suggestion_accuracy(original_suggestion, corrected_data)
                    if category.ai_confidence:
                        category.ai_confidence = (category.ai_confidence + accuracy) / 2
                    else:
                        category.ai_confidence = accuracy
                    
                    self.db.commit()
                    logger.info(f"Updated learning data for category {category.name}")
                    
        except Exception as e:
            logger.error(f"Failed to learn from correction: {e}")
            self.db.rollback()
    
    def _clean_ocr_text(self, text: str) -> str:
        """Clean and normalize OCR text"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Fix common OCR errors
        replacements = {
            'O': '0',  # Common OCR mistake in numbers
            'l': '1',  # Common OCR mistake in numbers
            'S': '5',  # Common OCR mistake in numbers
        }
        
        # Apply replacements only in numeric contexts
        text = re.sub(r'(\d+)[Ol](\d+)', lambda m: m.group(0).replace('O', '0').replace('l', '1'), text)
        
        return text
    
    def _extract_invoice_number(self, text: str) -> Optional[str]:
        """Extract invoice number using patterns"""
        patterns = [
            r'(?:Invoice|Faktura|Nr\.?)\s*:?\s*([A-Z0-9/\-]+)',
            r'([A-Z]{1,3}[/\-]?\d{1,4}[/\-]?\d{2,4})',
            r'(\d{1,4}[/\-]\d{2,4})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_contractor_info(self, text: str) -> Dict:
        """Extract contractor name and NIP"""
        suggestions = {}
        confidence = {}
        
        # Extract NIP (Polish tax number)
        nip_patterns = [
            r'NIP:?\s*(\d{3}[- ]?\d{3}[- ]?\d{2}[- ]?\d{2})',
            r'(\d{3}[- ]?\d{3}[- ]?\d{2}[- ]?\d{2})',
        ]
        
        for pattern in nip_patterns:
            match = re.search(pattern, text)
            if match:
                nip = re.sub(r'[- ]', '', match.group(1))
                if len(nip) == 10:
                    suggestions['contractor_nip'] = nip
                    confidence['contractor_nip'] = 0.85
                    break
        
        # Extract company name (heuristic approach)
        lines = text.split('\n')
        for i, line in enumerate(lines):
            line = line.strip()
            if len(line) > 10 and not re.search(r'\d{2,}', line):
                # Likely company name if it's not too short and doesn't contain many numbers
                if any(keyword in line.lower() for keyword in ['sp.', 'ltd', 'gmbh', 'sa', 'spółka']):
                    suggestions['contractor_name'] = line
                    confidence['contractor_name'] = 0.7
                    break
        
        return {'suggestions': suggestions, 'confidence': confidence}
    
    def _extract_financial_amounts(self, text: str) -> Dict:
        """Extract financial amounts"""
        suggestions = {}
        confidence = {}
        
        # Common patterns for amounts in Polish invoices
        amount_patterns = [
            r'Netto:?\s*([0-9,.\s]+)',
            r'VAT:?\s*([0-9,.\s]+)',
            r'Brutto:?\s*([0-9,.\s]+)',
            r'Do zapłaty:?\s*([0-9,.\s]+)',
            r'(\d{1,6}[,.]?\d{0,2})\s*zł',
        ]
        
        amounts = []
        for pattern in amount_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    # Normalize amount format
                    amount_str = re.sub(r'[^\d,.]', '', match)
                    amount_str = amount_str.replace(',', '.')
                    amount = float(amount_str)
                    if 1 <= amount <= 1000000:  # Reasonable range
                        amounts.append(amount)
                except ValueError:
                    continue
        
        # Assign amounts based on typical invoice structure
        if amounts:
            amounts.sort(reverse=True)
            
            if len(amounts) >= 3:
                suggestions['amount_gross'] = Decimal(str(amounts[0]))
                suggestions['amount_net'] = Decimal(str(amounts[1]))
                suggestions['amount_vat'] = Decimal(str(amounts[2]))
                confidence.update({
                    'amount_gross': 0.8,
                    'amount_net': 0.7,
                    'amount_vat': 0.7
                })
            elif len(amounts) >= 1:
                suggestions['amount_gross'] = Decimal(str(amounts[0]))
                confidence['amount_gross'] = 0.6
        
        return {'suggestions': suggestions, 'confidence': confidence}
    
    def _extract_dates(self, text: str) -> Dict:
        """Extract issue date and due date"""
        suggestions = {}
        confidence = {}
        
        date_patterns = [
            r'(\d{1,2})[./\-](\d{1,2})[./\-](\d{4})',
            r'(\d{4})[./\-](\d{1,2})[./\-](\d{1,2})',
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    # Try different date formats
                    if len(match[2]) == 4:  # DD/MM/YYYY or MM/DD/YYYY
                        day, month, year = int(match[0]), int(match[1]), int(match[2])
                    else:  # YYYY/MM/DD
                        year, month, day = int(match[0]), int(match[1]), int(match[2])
                    
                    if 1 <= month <= 12 and 1 <= day <= 31 and 2020 <= year <= 2030:
                        dates.append(date(year, month, day))
                except (ValueError, TypeError):
                    continue
        
        if dates:
            # Usually the first date is issue date
            suggestions['issue_date'] = dates[0]
            confidence['issue_date'] = 0.8
            
            # If multiple dates, second might be due date
            if len(dates) > 1:
                suggestions['due_date'] = dates[1] 
                confidence['due_date'] = 0.7
        
        return {'suggestions': suggestions, 'confidence': confidence}
    
    def _suggest_category(self, text: str) -> Optional[Dict]:
        """Suggest category based on keywords and learning"""
        categories = self.db.query(Category).filter(Category.is_active == True).all()
        
        best_match = None
        best_score = 0
        
        text_lower = text.lower()
        
        for category in categories:
            score = 0
            
            # Check keywords from learning
            if category.keywords:
                try:
                    keywords = json.loads(category.keywords)
                    for keyword, frequency in keywords.items():
                        if keyword.lower() in text_lower:
                            score += frequency * 0.1
                except json.JSONDecodeError:
                    continue
            
            # Basic keyword matching
            category_keywords = {
                'media': ['prąd', 'gaz', 'woda', 'energia', 'pge', 'enea'],
                'biuro': ['biuro', 'office', 'wynajem', 'czynsz'],
                'transport': ['paliwo', 'fuel', 'transport', 'uber', 'taxi'],
                'IT': ['hosting', 'domain', 'software', 'licencja'],
            }
            
            category_name_lower = category.name.lower()
            if category_name_lower in category_keywords:
                for keyword in category_keywords[category_name_lower]:
                    if keyword in text_lower:
                        score += 1
            
            if score > best_score:
                best_score = score
                best_match = {
                    'id': str(category.id),
                    'name': category.name,
                    'confidence': min(score / 10, 1.0)
                }
        
        return best_match if best_score > 0.5 else None
    
    def _validate_financial_calculation(self, net: Decimal, vat: Decimal, gross: Decimal) -> Dict:
        """Validate financial calculation consistency"""
        try:
            calculated_gross = net + vat
            difference = abs(calculated_gross - gross)
            
            return {
                'is_valid': difference < Decimal('0.01'),
                'calculated_gross': float(calculated_gross),
                'difference': float(difference),
                'suggested_correction': float(calculated_gross) if difference >= Decimal('0.01') else None
            }
        except Exception as e:
            return {
                'is_valid': False,
                'error': str(e)
            }
    
    def _find_similar_invoices(self, contractor: str, amount: Decimal, issue_date: date, days_range: int = 30) -> List[Tuple[Invoice, float]]:
        """Find similar invoices within date range"""
        from datetime import timedelta
        
        start_date = issue_date - timedelta(days=days_range)
        end_date = issue_date + timedelta(days=days_range)
        
        similar_invoices = self.db.query(Invoice).filter(
            Invoice.contractor_name.ilike(f'%{contractor}%'),
            Invoice.amount_gross.between(amount * Decimal('0.9'), amount * Decimal('1.1')),
            Invoice.issue_date.between(start_date, end_date),
            Invoice.is_deleted == False
        ).all()
        
        results = []
        for invoice in similar_invoices:
            # Calculate similarity score
            name_similarity = self._calculate_string_similarity(contractor, invoice.contractor_name)
            amount_similarity = 1 - abs(float(amount - invoice.amount_gross)) / float(amount)
            date_diff = abs((issue_date - invoice.issue_date).days)
            date_similarity = max(0, 1 - date_diff / days_range)
            
            overall_similarity = (name_similarity * 0.4 + amount_similarity * 0.4 + date_similarity * 0.2)
            
            if overall_similarity > 0.6:
                results.append((invoice, overall_similarity))
        
        return sorted(results, key=lambda x: x[1], reverse=True)
    
    def _calculate_string_similarity(self, str1: str, str2: str) -> float:
        """Calculate string similarity using simple ratio"""
        if not str1 or not str2:
            return 0.0
        
        str1, str2 = str1.lower().strip(), str2.lower().strip()
        
        if str1 == str2:
            return 1.0
        
        # Simple character-based similarity
        longer = str1 if len(str1) > len(str2) else str2
        shorter = str2 if longer == str1 else str1
        
        matches = sum(c1 == c2 for c1, c2 in zip(longer, shorter))
        return matches / len(longer)
    
    def _extract_learning_keywords(self, invoice_data: Dict) -> List[str]:
        """Extract keywords from corrected invoice data for learning"""
        keywords = []
        
        # Extract keywords from contractor name
        if 'contractor_name' in invoice_data:
            name = invoice_data['contractor_name'].lower()
            # Remove common words and extract meaningful terms
            meaningful_words = [word for word in name.split() 
                             if len(word) > 3 and word not in ['spółka', 'limited', 'company']]
            keywords.extend(meaningful_words)
        
        # Add description keywords if available
        if 'description' in invoice_data:
            description = invoice_data['description'].lower()
            desc_words = [word for word in description.split() if len(word) > 4]
            keywords.extend(desc_words[:5])  # Limit to 5 most relevant
        
        return keywords[:10]  # Return top 10 keywords
    
    def _calculate_suggestion_accuracy(self, original: Dict, corrected: Dict) -> float:
        """Calculate accuracy of original suggestions vs corrected data"""
        total_fields = 0
        correct_fields = 0
        
        for field in ['contractor_name', 'amount_gross', 'invoice_number']:
            if field in original.get('suggestions', {}) and field in corrected:
                total_fields += 1
                if str(original['suggestions'][field]) == str(corrected[field]):
                    correct_fields += 1
        
        return correct_fields / total_fields if total_fields > 0 else 0.5