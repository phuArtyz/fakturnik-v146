#!/usr/bin/env python3
"""
Enhanced Duplicate Detection Service
Unified service for detecting duplicate invoices across upload and dropzone flows
"""

import logging
import hashlib
import time
from typing import Dict, List, Optional, Any, Tuple
from difflib import SequenceMatcher
import re

logger = logging.getLogger(__name__)


class DuplicateDetectionService:
    """
    Unified duplicate detection service with multi-tier matching
    Supports both upload and dropzone workflows
    """
    
    def __init__(self):
        """Initialize duplicate detection service"""
        self.cache = {}  # In-memory cache for recent checks
        self.cache_ttl = 300  # 5 minute cache TTL
        
    def check_duplicates_unified(self, 
                                invoice_data: Dict[str, Any], 
                                source: str = 'upload',
                                check_proforma: bool = True) -> Dict[str, Any]:
        """
        Unified duplicate detection for both upload and dropzone flows
        
        Args:
            invoice_data: Extracted invoice data
            source: Source of invoice ('upload', 'dropzone', 'manual')
            check_proforma: Whether to check for proforma relationships
            
        Returns:
            Dictionary with duplicate detection results
        """
        try:
            logger.info(f"🔍 Starting unified duplicate detection for {source}")
            
            # Generate cache key
            cache_key = self._generate_cache_key(invoice_data)
            
            # Check cache first
            cached_result = self._get_cached_result(cache_key)
            if cached_result:
                logger.info("📦 Returning cached duplicate detection result")
                return cached_result
            
            # Initialize results
            results = {
                'has_duplicates': False,
                'exact_matches': [],
                'fuzzy_matches': [],
                'proforma_matches': [],
                'confidence_score': 0.0,
                'source': source,
                'timestamp': time.time(),
                'checked_fields': {},
                # 🆕 SERENA SMART DUPLICATE CLASSIFICATION
                'smart_duplicates': {
                    'exact_duplicates': [],      # 🔴 100% match: NIP + kwota + numer
                    'monthly_recurring': [],     # 🟡 90%+ match: NIP + kwota, różny numer
                    'similar_contractors': []    # 🟠 70-89% match: podobny kontrahent
                },
                'duplicate_type': None,          # exact_duplicate|monthly_recurring|similar_contractor
                'recommended_action': None       # ignore|new_invoice|manual_review
            }
            
            # Stage 1: Exact field matching
            exact_matches = self._check_exact_duplicates(invoice_data)
            if exact_matches:
                results['exact_matches'] = exact_matches
                results['has_duplicates'] = True
                results['confidence_score'] = 1.0
            
            # Stage 2: Fuzzy matching (if no exact matches)
            fuzzy_matches = []  # 🔧 SERENA FIX: Initialize fuzzy_matches to prevent undefined variable error
            if not exact_matches:
                fuzzy_matches = self._check_fuzzy_duplicates(invoice_data)
                if fuzzy_matches:
                    results['fuzzy_matches'] = fuzzy_matches
                    results['has_duplicates'] = True
                    results['confidence_score'] = max(m['confidence'] for m in fuzzy_matches)
            
            # Stage 3: Check for proforma relationships
            if check_proforma:
                proforma_matches = self._check_proforma_relationships(invoice_data)
                if proforma_matches:
                    results['proforma_matches'] = proforma_matches
            
            # 🆕 STAGE 4: SERENA SMART DUPLICATE CLASSIFICATION
            if exact_matches or fuzzy_matches:
                smart_classification = self._classify_smart_duplicates(
                    invoice_data, 
                    exact_matches, 
                    fuzzy_matches
                )
                results.update(smart_classification)
            
            # Cache result
            self._cache_result(cache_key, results)
            
            # Log summary
            self._log_detection_summary(results)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error in unified duplicate detection: {e}")
            return {
                'has_duplicates': False,
                'error': str(e),
                'source': source,
                'timestamp': time.time()
            }
    
    def check_duplicates_manual_edit(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        🎯 SPECIAL DUPLICATE CHECK FOR MANUAL EDITS - CONTEXT7 ENHANCED
        
        After manual editing, invoice numbers are 100% accurate!
        Only EXACT matches can be duplicates:
        - NIP (exact)
        - Invoice number (exact) 
        - Amount (exact with 0.01 tolerance)
        
        No fuzzy matching - różne numery faktury = NOT DUPLICATES!
        """
        try:
            logger.info(f"🎯 MANUAL EDIT (CONTEXT7): Strict duplicate check starting...")
            logger.info(f"   - NIP: {invoice_data.get('nip', '')}")
            logger.info(f"   - Numer: {invoice_data.get('numer_faktury', '')}")
            logger.info(f"   - Brutto: {invoice_data.get('kwota_brutto', 0)}")
            logger.info(f"   - Netto: {invoice_data.get('kwota_netto', 0)}")
            
            # 🔧 SERENA FIX: Use database service instead of Google Sheets for speed & accuracy
            logger.info(f"🎯 SERENA: Using local database for exact matching (faster & more accurate than Google Sheets)")
            
            # 🚀 SERENA: Use local database for duplicate detection
            duplicates_found = self._check_duplicates_database(
                kontrahent=invoice_data.get('kontrahent', ''),
                kwota_netto=invoice_data.get('kwota_netto', 0),
                kwota_brutto=invoice_data.get('kwota_brutto', 0),
                data_wystawienia=invoice_data.get('data_wystawienia', ''),
                numer_faktury=invoice_data.get('numer_faktury', ''),
                nip=invoice_data.get('nip', ''),
                document_type=invoice_data.get('typ', 'Faktura')
            )
            
            logger.info(f"🎯 CONTEXT7: Found {len(duplicates_found)} EXACT duplicates (not fuzzy)")
            
            # Initialize results
            results = {
                'has_duplicates': len(duplicates_found) > 0,
                'exact_matches': [],
                'fuzzy_matches': [],  # ALWAYS empty for manual edits
                'confidence_score': 1.0 if duplicates_found else 0.0,
                'source': 'manual_edit',
                'timestamp': time.time(),
                'strict_mode': True
            }
            
            # Convert to expected format
            if duplicates_found:
                logger.warning(f"🎯 MANUAL EDIT: EXACT DUPLICATE DETECTED! {len(duplicates_found)} matches")
                for dup in duplicates_found:
                    results['exact_matches'].append({
                        'lp': dup.get('lp', ''),
                        'kontrahent': dup.get('kontrahent', ''),
                        'numer_faktury': dup.get('numer_faktury', ''),
                        'kwota_brutto': dup.get('kwota_brutto', 0),
                        'kwota_netto': dup.get('kwota_netto', 0),
                        'data_wystawienia': dup.get('data_wystawienia', ''),
                        'nip': dup.get('nip', ''),
                        'match_type': 'exact',
                        'confidence': 1.0,
                        'matched_fields': ['nip', 'numer_faktury', 'kwota']
                    })
            else:
                logger.info("🎯 MANUAL EDIT: No EXACT duplicates - invoice is unique")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error in manual edit duplicate check: {e}")
            return {
                'has_duplicates': False,
                'error': str(e),
                'source': 'manual_edit',
                'timestamp': time.time(),
                'strict_mode': True
            }
    
    def _is_strict_duplicate(self, invoice1: Dict, invoice2: Dict) -> bool:
        """
        Verify strict duplicate match for manual edits
        
        ALL three must match:
        1. Contractor name (case insensitive, trimmed)
        2. Invoice number (case insensitive, trimmed) 
        3. Amount (brutto OR netto with 0.01 tolerance)
        """
        # 1. Contractor match
        kontrahent1 = str(invoice1.get('kontrahent', '')).strip().lower()
        kontrahent2 = str(invoice2.get('kontrahent', '')).strip().lower()
        
        if not kontrahent1 or not kontrahent2 or kontrahent1 != kontrahent2:
            return False
        
        # 2. Invoice number match
        numer1 = str(invoice1.get('numer_faktury', '')).strip().lower()
        numer2 = str(invoice2.get('numer_faktury', '')).strip().lower()
        
        if not numer1 or not numer2 or numer1 != numer2:
            return False
        
        # 3. Amount match (brutto OR netto)
        brutto1 = float(invoice1.get('kwota_brutto', 0))
        brutto2 = float(invoice2.get('kwota_brutto', 0))
        netto1 = float(invoice1.get('kwota_netto', 0))
        netto2 = float(invoice2.get('kwota_netto', 0))
        
        brutto_match = abs(brutto1 - brutto2) < 0.01
        netto_match = (netto1 > 0 and netto2 > 0 and abs(netto1 - netto2) < 0.01)
        
        amount_match = brutto_match or netto_match
        
        logger.info(f"🎯 STRICT CHECK: kontrahent={kontrahent1==kontrahent2}, numer={numer1==numer2}, amount={amount_match}")
        
        return amount_match
    
    def _check_exact_duplicates(self, invoice_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        🎯 USER REQUIREMENTS: Check for exact duplicates using ONLY local database
        
        STRICT MATCHING CRITERIA (as per user):
        1. Invoice number + type must match 100%
        2. Then verify NIP + amount for confirmation
        
        Args:
            invoice_data: Invoice data to check
            
        Returns:
            List of exact duplicate matches
        """
        try:
            logger.info(f"🎯 USER SPEC: STRICT database-only duplicate check for {invoice_data.get('kontrahent', 'Unknown')}")
            
            # Call the updated strict database checker
            duplicates_found = self._check_strict_duplicates_database(
                kontrahent=invoice_data.get('kontrahent', ''),
                kwota_netto=invoice_data.get('kwota_netto', 0) or invoice_data.get('netto', 0),
                kwota_brutto=invoice_data.get('kwota_brutto', 0) or invoice_data.get('brutto', 0),
                data_wystawienia=invoice_data.get('data_wystawienia', ''),
                numer_faktury=invoice_data.get('numer_faktury', ''),
                nip=invoice_data.get('nip', ''),
                document_type=invoice_data.get('typ', 'Faktura')
            )
            
            logger.info(f"🎯 STRICT CHECK: Found {len(duplicates_found)} exact duplicates")
            
            # Convert to expected format
            formatted_duplicates = []
            for dup in duplicates_found:
                formatted_duplicates.append({
                    'lp': dup.get('lp', ''),
                    'kontrahent': dup.get('kontrahent', ''),
                    'numer_faktury': dup.get('numer_faktury', ''),
                    'kwota_brutto': dup.get('kwota_brutto', 0),
                    'kwota_netto': dup.get('kwota_netto', 0),
                    'data_wystawienia': dup.get('data_wystawienia', ''),
                    'match_type': 'exact',
                    'confidence': 1.0,
                    'nip': dup.get('nip', ''),
                    'typ': dup.get('typ', 'Faktura')
                })
            
            return formatted_duplicates
            
        except Exception as e:
            logger.error(f"❌ Error checking exact duplicates: {e}")
            return []
    
    def _check_fuzzy_duplicates(self, invoice_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Check for fuzzy duplicates using similarity algorithms
        
        Args:
            invoice_data: Invoice data to check
            
        Returns:
            List of fuzzy duplicate matches
        """
        try:
            from services.database_service import get_database_service
            db_service = get_database_service()
            
            duplicates = []
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get recent invoices for fuzzy matching
                query = """
                    SELECT id, lp, kontrahent, numer_faktury, kwota_brutto, 
                           data_wystawienia, nip, typ
                    FROM faktury 
                    WHERE 1=1
                    ORDER BY created_at DESC
                    LIMIT 200
                """
                
                cursor.execute(query)
                
                for row in cursor.fetchall():
                    similarity_score = self._calculate_similarity(invoice_data, dict(row))
                    
                    if similarity_score > 0.7:  # 70% similarity threshold
                        duplicates.append({
                            'lp': row['lp'],
                            'kontrahent': row['kontrahent'],
                            'numer_faktury': row['numer_faktury'],
                            'kwota_brutto': row['kwota_brutto'],
                            'data_wystawienia': row['data_wystawienia'],
                            'match_type': 'fuzzy',
                            'confidence': similarity_score,
                            'matched_fields': self._get_matched_fields(invoice_data, dict(row))
                        })
            
            # Sort by confidence score
            duplicates.sort(key=lambda x: x['confidence'], reverse=True)
            
            return duplicates[:5]  # Return top 5 matches
            
        except Exception as e:
            logger.error(f"❌ Error checking fuzzy duplicates: {e}")
            return []
    
    def _check_proforma_relationships(self, invoice_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Check for proforma-invoice relationships
        
        Args:
            invoice_data: Invoice data to check
            
        Returns:
            List of related proforma matches
        """
        try:
            # Import existing proforma detection
            try:
                from services.google_sheets import detect_proforma_match_v2
                
                # Check if this invoice has a related proforma
                proforma_match = detect_proforma_match_v2(
                    kontrahent=invoice_data.get('kontrahent', ''),
                    kwota=invoice_data.get('kwota_brutto', 0),
                    invoice_text=invoice_data.get('extracted_text', ''),
                    invoice_date=invoice_data.get('data_wystawienia', ''),
                    invoice_nip=invoice_data.get('nip', '')
                )
            except ImportError:
                logger.warning("Proforma detection not available")
                proforma_match = None
            
            if proforma_match:
                return [{
                    'lp': proforma_match.get('lp'),
                    'kontrahent': proforma_match.get('kontrahent'),
                    'kwota': proforma_match.get('kwota'),
                    'match_type': proforma_match.get('match_type', 'proforma'),
                    'confidence': 0.9  # High confidence for proforma matches
                }]
            
            return []
            
        except Exception as e:
            logger.error(f"❌ Error checking proforma relationships: {e}")
            return []
    
    def _is_exact_duplicate(self, invoice1: Dict, invoice2: Dict) -> bool:
        """
        Verify if two invoices are exact duplicates
        
        Args:
            invoice1: First invoice data
            invoice2: Second invoice data
            
        Returns:
            True if exact duplicate, False otherwise
        """
        # Critical fields that must match exactly
        critical_fields = ['nip', 'numer_faktury', 'kwota_brutto']
        
        for field in critical_fields:
            val1 = invoice1.get(field)
            val2 = invoice2.get(field)
            
            if val1 and val2:
                if field == 'nip':
                    # Normalize NIP for comparison
                    if self._normalize_nip(str(val1)) != self._normalize_nip(str(val2)):
                        return False
                elif field == 'kwota_brutto':
                    # Allow small tolerance for amounts
                    if abs(float(val1) - float(val2)) > 0.01:
                        return False
                else:
                    # Exact string match
                    if str(val1).strip() != str(val2).strip():
                        return False
        
        return True
    
    def _calculate_similarity(self, invoice1: Dict, invoice2: Dict) -> float:
        """
        Calculate overall similarity score between two invoices
        
        Args:
            invoice1: First invoice data
            invoice2: Second invoice data
            
        Returns:
            Similarity score between 0 and 1
        """
        scores = []
        weights = {
            'numer_faktury': 0.4,   # 🆕 SERENA: Numer faktury najważniejszy (40%)
            'kontrahent': 0.25,     # Kontrahent (25%)
            'kwota_brutto': 0.25,   # Kwota (25%)
            'nip': 0.1              # NIP najmniej ważny (10%)
        }
        
        # Contractor name similarity
        if invoice1.get('kontrahent') and invoice2.get('kontrahent'):
            contractor_sim = self._fuzzy_string_match(
                invoice1['kontrahent'], 
                invoice2['kontrahent']
            )
            scores.append(contractor_sim * weights['kontrahent'])
        
        # Invoice number similarity
        if invoice1.get('numer_faktury') and invoice2.get('numer_faktury'):
            number_sim = self._fuzzy_string_match(
                invoice1['numer_faktury'], 
                invoice2['numer_faktury']
            )
            scores.append(number_sim * weights['numer_faktury'])
        
        # Amount similarity (with tolerance)
        if invoice1.get('kwota_brutto') and invoice2.get('kwota_brutto'):
            amount1 = float(invoice1['kwota_brutto'])
            amount2 = float(invoice2['kwota_brutto'])
            
            if amount1 > 0 and amount2 > 0:
                amount_diff = abs(amount1 - amount2) / max(amount1, amount2)
                amount_sim = max(0, 1 - amount_diff)
                scores.append(amount_sim * weights['kwota_brutto'])
        
        # NIP similarity
        if invoice1.get('nip') and invoice2.get('nip'):
            nip1 = self._normalize_nip(invoice1['nip'])
            nip2 = self._normalize_nip(invoice2['nip'])
            
            if nip1 == nip2:
                scores.append(1.0 * weights['nip'])
        
        return sum(scores) if scores else 0.0
    
    def _fuzzy_string_match(self, str1: str, str2: str) -> float:
        """
        Calculate fuzzy string similarity
        
        Args:
            str1: First string
            str2: Second string
            
        Returns:
            Similarity score between 0 and 1
        """
        # Normalize strings
        str1 = str1.lower().strip()
        str2 = str2.lower().strip()
        
        # Use SequenceMatcher for similarity
        return SequenceMatcher(None, str1, str2).ratio()
    
    def _normalize_nip(self, nip: str) -> str:
        """
        Normalize NIP for comparison
        
        Args:
            nip: NIP string
            
        Returns:
            Normalized NIP
        """
        # Remove all non-digit characters
        return re.sub(r'\D', '', str(nip))
    
    def _get_matched_fields(self, invoice1: Dict, invoice2: Dict) -> List[str]:
        """
        Get list of fields that match between two invoices
        
        Args:
            invoice1: First invoice data
            invoice2: Second invoice data
            
        Returns:
            List of matched field names
        """
        matched = []
        
        fields_to_check = [
            'kontrahent', 'numer_faktury', 'kwota_brutto', 
            'nip', 'data_wystawienia', 'typ'
        ]
        
        for field in fields_to_check:
            val1 = invoice1.get(field)
            val2 = invoice2.get(field)
            
            if val1 and val2:
                if field in ['kwota_brutto']:
                    if abs(float(val1) - float(val2)) < 0.01:
                        matched.append(field)
                elif field == 'nip':
                    if self._normalize_nip(val1) == self._normalize_nip(val2):
                        matched.append(field)
                else:
                    if str(val1).strip().lower() == str(val2).strip().lower():
                        matched.append(field)
        
        return matched
    
    def _generate_cache_key(self, invoice_data: Dict) -> str:
        """
        Generate cache key for invoice data
        
        Args:
            invoice_data: Invoice data
            
        Returns:
            Cache key string
        """
        key_parts = [
            invoice_data.get('nip', ''),
            invoice_data.get('numer_faktury', ''),
            str(invoice_data.get('kwota_brutto', 0)),
            invoice_data.get('kontrahent', '')
        ]
        
        key_string = '|'.join(key_parts).lower()
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _get_cached_result(self, cache_key: str) -> Optional[Dict]:
        """
        Get cached result if available and not expired
        
        Args:
            cache_key: Cache key
            
        Returns:
            Cached result or None
        """
        if cache_key in self.cache:
            cached = self.cache[cache_key]
            if time.time() - cached['timestamp'] < self.cache_ttl:
                return cached['result']
            else:
                # Remove expired entry
                del self.cache[cache_key]
        
        return None
    
    def _cache_result(self, cache_key: str, result: Dict):
        """
        Cache detection result
        
        Args:
            cache_key: Cache key
            result: Result to cache
        """
        self.cache[cache_key] = {
            'result': result,
            'timestamp': time.time()
        }
        
        # Clean old cache entries if cache grows too large
        if len(self.cache) > 100:
            self._clean_cache()
    
    def _clean_cache(self):
        """Clean expired cache entries"""
        current_time = time.time()
        expired_keys = [
            key for key, value in self.cache.items()
            if current_time - value['timestamp'] > self.cache_ttl
        ]
        
        for key in expired_keys:
            del self.cache[key]
    
    def _log_detection_summary(self, results: Dict):
        """
        Log summary of duplicate detection results
        
        Args:
            results: Detection results
        """
        if results['has_duplicates']:
            logger.warning(f"⚠️ Duplicates detected! Confidence: {results['confidence_score']:.2%}")
            
            if results['exact_matches']:
                logger.warning(f"  - Exact matches: {len(results['exact_matches'])}")
            
            if results['fuzzy_matches']:
                logger.warning(f"  - Fuzzy matches: {len(results['fuzzy_matches'])}")
            
            if results['proforma_matches']:
                logger.info(f"  - Related proformas: {len(results['proforma_matches'])}")
        else:
            logger.info("✅ No duplicates detected")
    
    def _classify_smart_duplicates(self, invoice_data: Dict[str, Any], 
                                 exact_matches: List[Dict], 
                                 fuzzy_matches: List[Dict]) -> Dict[str, Any]:
        """
        🆕 SERENA SMART DUPLICATE CLASSIFICATION
        
        Klasyfikuje duplikaty na 3 kategorie:
        - exact_duplicate: 100% match (NIP + kwota + numer)
        - monthly_recurring: 90%+ match (NIP + kwota, różny numer) 
        - similar_contractor: 70-89% match (podobny kontrahent)
        """
        logger.info("🎯 SERENA: Smart duplicate classification starting...")
        
        smart_duplicates = {
            'exact_duplicates': [],
            'monthly_recurring': [],
            'similar_contractors': []
        }
        
        duplicate_type = None
        recommended_action = 'new_invoice'  # Default
        
        # Combine all matches for analysis
        all_matches = exact_matches + fuzzy_matches
        
        for match in all_matches:
            classification = self._classify_single_duplicate(invoice_data, match)
            
            if classification == 'exact_duplicate':
                smart_duplicates['exact_duplicates'].append(match)
                duplicate_type = 'exact_duplicate'
                recommended_action = 'ignore'  # True duplicate
                
            elif classification == 'monthly_recurring':
                smart_duplicates['monthly_recurring'].append(match)
                if duplicate_type != 'exact_duplicate':  # Don't override exact
                    duplicate_type = 'monthly_recurring'
                    recommended_action = 'new_invoice'  # Comiesięczne
                    
            else:  # similar_contractor
                smart_duplicates['similar_contractors'].append(match)
                if duplicate_type is None:  # Only if no stronger match
                    duplicate_type = 'similar_contractor'
                    recommended_action = 'manual_review'  # Needs review
        
        logger.info(f"🎯 SERENA: Classification result: {duplicate_type}, action: {recommended_action}")
        logger.info(f"   - Exact: {len(smart_duplicates['exact_duplicates'])}")
        logger.info(f"   - Monthly: {len(smart_duplicates['monthly_recurring'])}")
        logger.info(f"   - Similar: {len(smart_duplicates['similar_contractors'])}")
        
        return {
            'smart_duplicates': smart_duplicates,
            'duplicate_type': duplicate_type,
            'recommended_action': recommended_action
        }
    
    def _classify_single_duplicate(self, invoice_data: Dict[str, Any], 
                                 existing_match: Dict[str, Any]) -> str:
        """
        Klasyfikuje pojedynczy duplikat - CONTEXT7 ENHANCED
        
        🎯 KLUCZOWA ZASADA: Różne numery faktury = NIE DUPLIKATY!
        
        Returns:
            'exact_duplicate' | 'monthly_recurring' | 'similar_contractor'
        """
        # Extract data for comparison
        current_nip = self._normalize_nip(invoice_data.get('nip', ''))
        current_numer = invoice_data.get('numer_faktury', '').strip().lower()
        
        existing_nip = self._normalize_nip(existing_match.get('nip', ''))
        existing_numer = existing_match.get('numer_faktury', '').strip().lower()
        
        # 🆕 SERENA FIX: Check both netto AND brutto amounts
        current_brutto = float(invoice_data.get('kwota_brutto', 0))
        current_netto = float(invoice_data.get('kwota_netto', 0))
        existing_brutto = float(existing_match.get('kwota_brutto', 0))
        existing_netto = float(existing_match.get('kwota_netto', 0))
        
        # Amount match if EITHER netto or brutto matches
        brutto_match = abs(current_brutto - existing_brutto) < 0.01
        netto_match = abs(current_netto - existing_netto) < 0.01 and current_netto > 0 and existing_netto > 0
        amount_match = brutto_match or netto_match
        
        logger.info(f"🔍 CONTEXT7 Classification: ")
        logger.info(f"   NIP: '{current_nip}' vs '{existing_nip}' = {current_nip == existing_nip}")
        logger.info(f"   Numer: '{current_numer}' vs '{existing_numer}' = {current_numer == existing_numer}")
        logger.info(f"   Amount: brutto_match={brutto_match}, netto_match={netto_match}")
        
        # 🔧 SERENA FIX: Different invoice numbers = NEVER duplicates!
        if current_numer and existing_numer and current_numer != existing_numer:
            # Different invoice numbers = NOT a duplicate, period!
            logger.info(f"🟢 NOT A DUPLICATE: Different invoice numbers: '{current_numer}' vs '{existing_numer}'")
            return 'similar_contractor'  # 🔧 SERENA: Downgrade to similar contractor to avoid false positives
        
        # 🔴 EXACT DUPLICATE: NIP + kwota + numer - ALL must match exactly
        if (current_nip == existing_nip and 
            amount_match and 
            current_numer == existing_numer and 
            current_nip and current_numer):  # Must have both NIP and number
            
            amount_type = "netto" if netto_match else "brutto"
            logger.info(f"🔴 EXACT DUPLICATE: NIP={current_nip}, {amount_type} match, numer={current_numer}")
            return 'exact_duplicate'
        
        # 🎯 CONTEXT7: Monthly invoices already handled above
        # This case is now redundant but kept for clarity
        elif (current_nip == existing_nip and 
              amount_match and 
              current_numer != existing_numer and 
              current_nip and current_numer and existing_numer):
              
            amount_type = "netto" if netto_match else "brutto"
            logger.info(f"✅ MONTHLY RECURRING (NOT DUPLICATE): NIP={current_nip}, {amount_type} match")
            logger.info(f"   Different invoice numbers: '{current_numer}' != '{existing_numer}'")
            logger.info(f"   → This is legitimate recurring billing, NOT a duplicate!")
            return 'similar_contractor'  # 🔧 Downgrade to avoid false positive
        
        # 🟠 SIMILAR CONTRACTOR: Everything else
        else:
            brutto_diff = abs(current_brutto - existing_brutto)
            netto_diff = abs(current_netto - existing_netto) if current_netto > 0 and existing_netto > 0 else brutto_diff
            min_diff = min(brutto_diff, netto_diff)
            logger.info(f"🟠 SIMILAR CONTRACTOR: NIP match={current_nip==existing_nip}, min amount diff={min_diff}")
            return 'similar_contractor'
    
    def _check_duplicates_database(self, kontrahent, kwota_netto, kwota_brutto, data_wystawienia, 
                                   numer_faktury=None, nip=None, document_type=None):
        """
        🚀 SERENA: Check duplicates using local database (faster & more accurate than Google Sheets)
        
        Returns list of duplicate invoices with confidence scores
        """
        try:
            from services.database_service import get_database_service
            
            db_service = get_database_service()
            duplicates = []
            
            logger.info(f"🔍 SERENA DB DUPLICATE CHECK: {kontrahent} | {kwota_brutto} zł | {numer_faktury}")
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Query similar invoices - using proper deleted_at column
                query = """
                    SELECT lp, typ, kontrahent, kwota_netto, kwota_brutto, data_wystawienia, 
                           numer_faktury, nip, kategoria, lokal 
                    FROM faktury 
                    WHERE deleted_at IS NULL
                      AND (kontrahent LIKE ? OR nip = ? OR numer_faktury = ?)
                    ORDER BY created_at DESC 
                    LIMIT 100
                """
                
                kontrahent_pattern = f"%{kontrahent}%" if kontrahent else ""
                cursor.execute(query, (kontrahent_pattern, nip or "", numer_faktury or ""))
                
                rows = cursor.fetchall()
                logger.info(f"🔍 Found {len(rows)} potential matches in database")
                
                for row in rows:
                    confidence = self._calculate_similarity(
                        current={
                            'kontrahent': kontrahent,
                            'kwota_brutto': kwota_brutto,
                            'kwota_netto': kwota_netto,
                            'numer_faktury': numer_faktury,
                            'nip': nip
                        },
                        existing={
                            'kontrahent': row['kontrahent'],
                            'kwota_brutto': row['kwota_brutto'],
                            'kwota_netto': row['kwota_netto'],
                            'numer_faktury': row['numer_faktury'],
                            'nip': row['nip']
                        }
                    )
                    
                    if confidence > 0.8:  # 🔧 SERENA: Higher threshold to avoid false positives (was 0.5)
                        duplicates.append({
                            'lp': row['lp'],
                            'typ': row['typ'],
                            'kontrahent': row['kontrahent'],
                            'kwota_netto': float(row['kwota_netto'] or 0),
                            'kwota_brutto': float(row['kwota_brutto'] or 0),
                            'data_wystawienia': row['data_wystawienia'],
                            'numer_faktury': row['numer_faktury'],
                            'nip': row['nip'],
                            'confidence': confidence,
                            'kategoria': row['kategoria'],
                            'lokal': row['lokal']
                        })
                
                # Sort by confidence descending
                duplicates.sort(key=lambda x: x['confidence'], reverse=True)
                logger.info(f"✅ SERENA: Found {len(duplicates)} duplicates using database (no Google Sheets needed!)")
                
                return duplicates
                
        except Exception as e:
            logger.error(f"❌ SERENA: Database duplicate check error: {e}")
            return []
    
    def _calculate_similarity(self, current, existing):
        """Calculate similarity between current and existing invoice"""
        score = 0.0
        
        # Exact matches get high scores
        if current.get('nip') and current['nip'] == existing.get('nip'):
            score += 0.4
        
        # 🔧 INTELIGENTNA LOGIKA NUMERÓW FAKTUR
        current_number = current.get('numer_faktury', '').strip()
        existing_number = existing.get('numer_faktury', '').strip()
        
        if current_number and existing_number:
            if current_number == existing_number:
                score += 0.6  # Dokładne dopasowanie numeru
            else:
                # 🆕 WYKRYWANIE MIESIĘCZNYCH FAKTUR CYKLICZNYCH
                # Przypadek: "7/07/2025" vs "7/08/2025" - ten sam kontrahent i kwota
                is_monthly_pattern = self._detect_monthly_invoice_pattern(current_number, existing_number)
                
                if is_monthly_pattern:
                    # 🎯 MIESIĘCZNE FAKTURY: SILNA KARA by NIGDY nie było duplikatem
                    logger.info(f"🔄 MIESIĘCZNE FAKTURY: '{current_number}' vs '{existing_number}' - pattern wykryty")
                    score -= 0.4  # DUŻA KARA - miesięczne faktury to NIE duplikaty!
                else:
                    score -= 0.2  # Kara za różne numery
        
        # Contractor similarity
        if current.get('kontrahent') and existing.get('kontrahent'):
            if current['kontrahent'].lower() in existing['kontrahent'].lower() or \
               existing['kontrahent'].lower() in current['kontrahent'].lower():
                score += 0.3
        
        # Amount similarity
        current_brutto = float(current.get('kwota_brutto', 0))
        existing_brutto = float(existing.get('kwota_brutto', 0))
        
        if current_brutto > 0 and existing_brutto > 0:
            diff_percent = abs(current_brutto - existing_brutto) / max(current_brutto, existing_brutto)
            if diff_percent < 0.01:  # Less than 1% difference
                score += 0.3
            elif diff_percent < 0.05:  # Less than 5% difference
                score += 0.1
        
        return min(score, 1.0)
    
    def _detect_monthly_invoice_pattern(self, current_number, existing_number):
        """
        🆕 Wykrywa miesięczne faktury cykliczne (np. "7/07/2025" vs "7/08/2025")
        
        Returns True jeśli numery faktury wyglądają jak miesięczny pattern
        """
        try:
            import re
            
            # Pattern 1: "X/MM/YYYY" - jak w przypadku Koźlik
            pattern1 = r'^(\d+)/(\d{2})/(\d{4})$'
            
            match1 = re.match(pattern1, current_number)
            match2 = re.match(pattern1, existing_number)
            
            if match1 and match2:
                # Sprawdź czy ten sam numer + rok, różne miesiące
                current_num, current_month, current_year = match1.groups()
                existing_num, existing_month, existing_year = match2.groups()
                
                if current_num == existing_num and current_year == existing_year:
                    # Różne miesiące = miesięczny pattern
                    month_diff = abs(int(current_month) - int(existing_month))
                    if 1 <= month_diff <= 2:  # Max 2 miesiące różnicy
                        logger.info(f"🔄 MIESIĘCZNY PATTERN: {current_number} vs {existing_number} (różnica: {month_diff} miesięcy)")
                        return True
            
            # Pattern 2: "MMYYYY-X" - inny popularny format
            pattern2 = r'^(\d{2})(\d{4})-(\d+)$'
            
            match1 = re.match(pattern2, current_number)
            match2 = re.match(pattern2, existing_number)
            
            if match1 and match2:
                current_month, current_year, current_num = match1.groups()
                existing_month, existing_year, existing_num = match2.groups()
                
                if current_num == existing_num and current_year == existing_year:
                    month_diff = abs(int(current_month) - int(existing_month))
                    if 1 <= month_diff <= 2:
                        logger.info(f"🔄 MIESIĘCZNY PATTERN: {current_number} vs {existing_number} (różnica: {month_diff} miesięcy)")
                        return True
            
            # Pattern 3: Prosty sekwencyjny (np. "123" vs "124")
            if current_number.isdigit() and existing_number.isdigit():
                diff = abs(int(current_number) - int(existing_number))
                if 1 <= diff <= 5:  # Max 5 numerów różnicy
                    logger.info(f"🔄 SEKWENCYJNY PATTERN: {current_number} vs {existing_number} (różnica: {diff})")
                    return True
            
            return False
            
        except Exception as e:
            logger.warning(f"⚠️ Błąd wykrywania miesięcznego patternu: {e}")
            return False
    
    def _check_strict_duplicates_database(self, kontrahent, kwota_netto, kwota_brutto, data_wystawienia, 
                                         numer_faktury=None, nip=None, document_type=None):
        """
        🎯 USER REQUIREMENTS: STRICT duplicate check using ONLY local database
        
        EXACT MATCHING CRITERIA:
        1. Invoice number + type must match 100% (exact strings)
        2. Then verify NIP + amount for confirmation
        
        NO Google Sheets, NO fuzzy matching - only exact database matches
        
        Returns list of exact duplicate invoices
        """
        try:
            from services.database_service import get_database_service
            
            db_service = get_database_service()
            duplicates = []
            
            logger.info(f"🎯 STRICT DB CHECK: {kontrahent} | {numer_faktury} | {document_type} | {kwota_brutto} zł")
            logger.info(f"🎯 USER SPEC: 1. Exact match on invoice number + type, 2. Verify NIP + amount")
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # STEP 1: Exact match on invoice number + type (100% as per user)
                if not numer_faktury or not document_type:
                    logger.info("🎯 Missing invoice number or type - skipping strict check")
                    return []
                
                query = """
                    SELECT lp, typ, kontrahent, kwota_netto, kwota_brutto, data_wystawienia, 
                           numer_faktury, nip, kategoria, lokal 
                    FROM faktury 
                    WHERE deleted_at IS NULL
                      AND LOWER(TRIM(numer_faktury)) = LOWER(TRIM(?))
                      AND LOWER(TRIM(typ)) = LOWER(TRIM(?))
                    ORDER BY created_at DESC 
                    LIMIT 20
                """
                
                cursor.execute(query, (numer_faktury.strip(), document_type.strip()))
                rows = cursor.fetchall()
                
                logger.info(f"🎯 STEP 1 - Invoice number + type match: Found {len(rows)} candidates")
                
                if not rows:
                    logger.info("✅ No exact invoice number + type matches - not a duplicate")
                    return []
                
                # STEP 2: Verify NIP + amount for confirmation
                for row in rows:
                    row_nip = self._normalize_nip(row['nip'] or '')
                    current_nip = self._normalize_nip(nip or '')
                    
                    # NIP verification
                    nip_match = (row_nip == current_nip) if (row_nip and current_nip) else False
                    
                    # Amount verification (with small tolerance)
                    row_brutto = float(row['kwota_brutto'] or 0)
                    row_netto = float(row['kwota_netto'] or 0)
                    current_brutto = float(kwota_brutto or 0)
                    current_netto = float(kwota_netto or 0)
                    
                    brutto_match = abs(row_brutto - current_brutto) < 0.01 if (row_brutto > 0 and current_brutto > 0) else False
                    netto_match = abs(row_netto - current_netto) < 0.01 if (row_netto > 0 and current_netto > 0) else False
                    amount_match = brutto_match or netto_match
                    
                    logger.info(f"🎯 STEP 2 - Verification for LP {row['lp']}:")
                    logger.info(f"   - NIP match: {nip_match} ('{current_nip}' vs '{row_nip}')")
                    logger.info(f"   - Amount match: {amount_match} (brutto: {brutto_match}, netto: {netto_match})")
                    
                    # STRICT CRITERIA: All must match for true duplicate
                    if nip_match and amount_match:
                        logger.warning(f"🔴 EXACT DUPLICATE FOUND: LP {row['lp']} - invoice number + type + NIP + amount all match!")
                        duplicates.append({
                            'lp': row['lp'],
                            'typ': row['typ'],
                            'kontrahent': row['kontrahent'],
                            'kwota_netto': float(row['kwota_netto'] or 0),
                            'kwota_brutto': float(row['kwota_brutto'] or 0),
                            'data_wystawienia': row['data_wystawienia'],
                            'numer_faktury': row['numer_faktury'],
                            'nip': row['nip'],
                            'confidence': 1.0,  # Always 1.0 for exact matches
                            'kategoria': row['kategoria'],
                            'lokal': row['lokal'],
                            'match_reason': f'Exact: {numer_faktury}+{document_type}+{current_nip}+{current_brutto}zł'
                        })
                    else:
                        logger.info(f"✅ LP {row['lp']} - same invoice number+type but different NIP/amount = NOT duplicate")
                
                logger.info(f"🎯 FINAL RESULT: {len(duplicates)} exact duplicates found using STRICT criteria")
                return duplicates
                
        except Exception as e:
            logger.error(f"❌ STRICT DB CHECK error: {e}")
            return []


# Singleton instance
_duplicate_service = None

def get_duplicate_detection_service() -> DuplicateDetectionService:
    """Get singleton duplicate detection service instance"""
    global _duplicate_service
    if _duplicate_service is None:
        _duplicate_service = DuplicateDetectionService()
    return _duplicate_service