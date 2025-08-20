#!/usr/bin/env python3
# 📊 API v2 Blueprint - Database-driven endpoints
# Fakturnik v1.3 - Nowe API dla SQLite bazy danych

import logging
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, session, render_template, make_response
import io
import csv

from services.database_service import get_database_service

# Create blueprint
api_v2_bp = Blueprint('api_v2', __name__, url_prefix='/api/v2')

logger = logging.getLogger(__name__)

def get_current_user():
    """Pobiera informacje o aktualnym użytkowniku z g.user (auth_manager)"""
    from flask import g
    user = g.get('user')
    if not user:
        # Fallback to session for backward compatibility
        return {
            'id': session.get('user_id', 1),
            'role': session.get('role', 'admin'),
            'ajent_id': session.get('ajent_id'),
            'username': session.get('username', 'demo_admin'),
            'permissions': session.get('permissions', [])
        }
    
    return {
        'id': user.get('id', user.get('username')),
        'role': user.get('role', 'user'),
        'ajent_id': user.get('ajent_id'),
        'username': user.get('username'),
        'permissions': user.get('permissions', [])
    }

@api_v2_bp.route('/invoices/<int:invoice_id>', methods=['DELETE'])
def delete_invoice(invoice_id):
    """SOFT DELETE - oznacza fakturę jako usuniętą (tylko admin lub właściciel)"""
    try:
        # Check authorization first
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        db_service = get_database_service()
        
        # Sprawdź czy faktura istnieje i czy user może ją usunąć
        with db_service.get_connection() as conn:
            cursor = conn.cursor()
            
            # Pobierz fakturę
            cursor.execute("""
                SELECT id, lp, kontrahent, uploaded_by_user_id, dodane_przez
                FROM faktury 
                WHERE id = ?
            """, (invoice_id,))
            
            invoice = cursor.fetchone()
            
            if not invoice:
                return jsonify({'error': 'Faktura nie istnieje'}), 404
            
            # Sprawdź uprawnienia
            invoice_id_db, lp, kontrahent, owner_id, added_by = invoice
            
            # Admin może usunąć wszystko, user tylko swoje
            if user['role'] != 'admin' and owner_id != user['id']:
                return jsonify({'error': 'Brak uprawnień do usunięcia tej faktury'}), 403
            
            # SOFT DELETE - oznacz jako usuniętą zamiast trwałego usuwania
            from datetime import datetime
            cursor.execute("""
                UPDATE faktury 
                SET deleted_at = ?, deleted_by = ?
                WHERE id = ?
            """, (datetime.now().isoformat(), user['username'], invoice_id))
            conn.commit()
            
            logger.info(f"🗑️ SOFT DELETE - Faktura ID {invoice_id} (LP: {lp}) oznaczona jako usunięta przez {user['username']}")
            
            return jsonify({
                'success': True,
                'message': f'Faktura {lp} została przeniesiona do kosza (można przywrócić)',
                'deleted_invoice': {
                    'id': invoice_id,
                    'lp': lp,
                    'kontrahent': kontrahent
                }
            })
            
    except Exception as e:
        logger.error(f"❌ Błąd usuwania faktury {invoice_id}: {e}")
        return jsonify({'error': f'Błąd usuwania faktury: {str(e)}'}), 500

@api_v2_bp.route('/invoices/<int:invoice_id>/restore', methods=['POST'])
def restore_invoice(invoice_id):
    """Przywraca usuniętą fakturę z kosza (tylko admin)"""
    try:
        # Check authorization
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        
        # Only admin can restore invoices
        if user['role'] != 'admin':
            return jsonify({'error': 'Tylko administrator może przywracać faktury'}), 403
            
        db_service = get_database_service()
        
        with db_service.get_connection() as conn:
            cursor = conn.cursor()
            
            # Sprawdź czy faktura jest usunięta
            cursor.execute("""
                SELECT id, lp, kontrahent, deleted_at, deleted_by
                FROM faktury 
                WHERE id = ? AND deleted_at IS NOT NULL
            """, (invoice_id,))
            
            invoice = cursor.fetchone()
            
            if not invoice:
                return jsonify({'error': 'Faktura nie istnieje lub nie jest usunięta'}), 404
            
            # Przywróć fakturę
            cursor.execute("""
                UPDATE faktury 
                SET deleted_at = NULL, deleted_by = NULL
                WHERE id = ?
            """, (invoice_id,))
            conn.commit()
            
            logger.info(f"♻️ RESTORE - Faktura ID {invoice_id} (LP: {invoice[1]}) przywrócona przez {user['username']}")
            
            return jsonify({
                'success': True,
                'message': f'Faktura {invoice[1]} została przywrócona z kosza',
                'restored_invoice': {
                    'id': invoice_id,
                    'lp': invoice[1],
                    'kontrahent': invoice[2]
                }
            })
            
    except Exception as e:
        logger.error(f"❌ Błąd przywracania faktury {invoice_id}: {e}")
        return jsonify({'error': f'Błąd przywracania faktury: {str(e)}'}), 500

@api_v2_bp.route('/invoices', methods=['GET'])
def get_invoices():
    """Pobiera faktury z filtrowaniem per użytkownik"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        db_service = get_database_service()
        
        # Parse query parameters
        filters = {}
        
        # Category filter (supports comma-separated multi-select)
        if request.args.get('kategoria'):
            kategoria_values = request.args.get('kategoria').split(',')
            filters['kategoria'] = [k.strip() for k in kategoria_values if k.strip()]
        
        # Location filter (supports comma-separated multi-select)
        if request.args.get('lokal'):
            lokal_values = request.args.get('lokal').split(',')
            filters['lokal'] = [l.strip() for l in lokal_values if l.strip()]
        
        # Payment status filter (supports comma-separated multi-select)
        if request.args.get('status_platnosci'):
            status_values = request.args.get('status_platnosci').split(',')
            filters['status_platnosci'] = [s.strip() for s in status_values if s.strip()]
            
        # Document type filter (supports comma-separated multi-select)
        if request.args.get('typ'):
            typ_values = request.args.get('typ').split(',')
            filters['typ'] = [t.strip() for t in typ_values if t.strip()]
            
        # Cost type filter (supports comma-separated multi-select)
        if request.args.get('typ_kosztu'):
            typ_kosztu_values = request.args.get('typ_kosztu').split(',')
            filters['typ_kosztu'] = [t.strip() for t in typ_kosztu_values if t.strip()]
            
        # Verification filter (supports comma-separated multi-select)
        if request.args.get('weryfikacja'):
            weryfikacja_values = request.args.get('weryfikacja').split(',')
            # Convert string values to boolean
            filters['weryfikacja'] = []
            for val in weryfikacja_values:
                val = val.strip()
                if val in ['1', 'true', 'True']:
                    filters['weryfikacja'].append(True)
                elif val in ['0', 'false', 'False']:
                    filters['weryfikacja'].append(False)
                    
        # Special overdue filter (unpaid invoices past due date)
        if request.args.get('_overdue') == 'true':
            filters['_overdue'] = True
            
        # Special high value filter (invoices > 1000 PLN)
        if request.args.get('_high_value') == 'true':
            filters['_high_value'] = True
        
        # Date range filters
        if request.args.get('date_from'):
            filters['date_from'] = request.args.get('date_from')
        if request.args.get('date_to'):
            filters['date_to'] = request.args.get('date_to')
        
        # Search filter
        if request.args.get('search'):
            filters['search'] = request.args.get('search')
        
        # 📄 ADVANCED PAGINATION
        page = max(int(request.args.get('page', 1)), 1)
        per_page = min(int(request.args.get('per_page', 300)), 1000)  # Default 300, max 1000
        offset = (page - 1) * per_page
        
        # Get all invoices first (without pagination for special filtering)
        all_invoices = db_service.get_invoices_for_user(
            user_id=user['id'],
            user_role=user['role'],
            ajent_id=user['ajent_id'],
            filters={k: v for k, v in filters.items() if k not in ['limit', 'offset', '_overdue', '_high_value']},
            user_permissions=user.get('permissions', [])
        )
        
        # 🔍 APPLY SPECIAL FILTERS (post-database filtering)
        if filters.get('_overdue'):
            # Filter for overdue unpaid invoices
            from datetime import datetime, date
            today = date.today()
            
            filtered_invoices = []
            for invoice in all_invoices:
                if (invoice.get('status_platnosci') == 'Nieopłacona' and 
                    invoice.get('termin_platnosci')):
                    try:
                        due_date = datetime.strptime(invoice['termin_platnosci'], '%Y-%m-%d').date()
                        if due_date < today:
                            filtered_invoices.append(invoice)
                    except (ValueError, TypeError):
                        continue
            all_invoices = filtered_invoices
            logger.info(f"⚠️ Applied overdue filter: {len(all_invoices)} overdue invoices")
        
        if filters.get('_high_value'):
            # Filter for high value invoices (> 1000 PLN)
            filtered_invoices = []
            for invoice in all_invoices:
                try:
                    brutto = float(invoice.get('kwota_brutto', 0))
                    if brutto > 1000:
                        filtered_invoices.append(invoice)
                except (ValueError, TypeError):
                    continue
            all_invoices = filtered_invoices
            logger.info(f"💎 Applied high value filter: {len(all_invoices)} high value invoices")
        
        # Now get total count after special filtering
        total_count = len(all_invoices)
        
        # Apply pagination to filtered results
        invoices = all_invoices[offset:offset + per_page]
        
        # 🎨 CUSTOM COLUMN SELECTION
        columns = request.args.get('columns')
        if columns:
            selected_columns = [col.strip() for col in columns.split(',') if col.strip()]
            # Filter data to only include selected columns
            filtered_invoices = []
            for invoice in invoices:
                filtered_invoice = {col: invoice.get(col) for col in selected_columns if col in invoice}
                # Always include 'id' for updates/operations
                if 'id' not in filtered_invoice and 'id' in invoice:
                    filtered_invoice['id'] = invoice['id']
                filtered_invoices.append(filtered_invoice)
            invoices = filtered_invoices
            logger.info(f"🎨 Filtered to {len(selected_columns)} columns: {selected_columns}")
        
        # Calculate pagination info
        total_pages = (total_count + per_page - 1) // per_page  # Ceiling division
        has_next = page < total_pages
        has_prev = page > 1
        
        logger.info(f"📊 API v2: Strona {page}/{total_pages}, {len(invoices)} faktur z {total_count} dla {user['username']}")
        
        return jsonify({
            'success': True,
            'invoices': invoices,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total_count': total_count,
                'total_pages': total_pages,
                'has_next': has_next,
                'has_prev': has_prev,
                'count_on_page': len(invoices)
            },
            'filters_applied': filters,
            'columns_selected': columns.split(',') if columns else 'all',
            'user_context': {
                'role': user['role'],
                'ajent_id': user['ajent_id']
            }
        })
        
    except Exception as e:
        logger.error(f"❌ API v2 invoices error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/invoices/<int:invoice_id>', methods=['GET'])
def get_invoice(invoice_id):
    """Pobiera szczegóły faktury"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        db_service = get_database_service()
        
        # Get single invoice with permission check
        invoices = db_service.get_invoices_for_user(
            user_id=user['id'],
            user_role=user['role'],
            ajent_id=user['ajent_id'],
            filters={'limit': 1},  # Get all to find specific ID
            user_permissions=user.get('permissions', [])
        )
        
        # Find requested invoice
        invoice = None
        for inv in invoices:
            if inv['id'] == invoice_id:
                invoice = inv
                break
        
        if not invoice:
            return jsonify({
                'success': False,
                'error': 'Invoice not found or access denied'
            }), 404
        
        return jsonify({
            'success': True,
            'data': invoice
        })
        
    except Exception as e:
        logger.error(f"❌ API v2 invoice detail error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/invoices/<int:invoice_id>', methods=['PUT'])
def update_invoice(invoice_id):
    """Aktualizuje fakturę (tylko właściciel lub admin)"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        db_service = get_database_service()
        
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        # Update invoice with audit trail
        success = db_service.update_invoice(
            invoice_id=invoice_id,
            updates=data,
            user_id=user['id']
        )
        
        if success:
            logger.info(f"✅ Updated invoice {invoice_id} by user {user['username']}")
            return jsonify({
                'success': True,
                'message': 'Invoice updated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update invoice'
            }), 500
            
    except Exception as e:
        logger.error(f"❌ API v2 update invoice error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/statistics', methods=['GET'])
def get_statistics():
    """Pobiera statystyki dla użytkownika"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        db_service = get_database_service()
        
        # Month filter (YYYY-MM format)
        month = request.args.get('month')
        
        if user['role'] == 'ajent' and user['ajent_id']:
            stats = db_service.get_statistics_for_ajent(
                ajent_id=user['ajent_id'],
                month=month
            )
        else:
            # For non-ajent users, get basic stats from all their invoices
            invoices = db_service.get_invoices_for_user(
                user_id=user['id'],
                user_role=user['role'],
                ajent_id=user['ajent_id'],
                user_permissions=user.get('permissions', [])
            )
            
            # Calculate basic statistics
            stats = {
                'totals': {
                    'total_count': len(invoices),
                    'total_brutto': sum(float(inv.get('kwota_brutto', 0)) for inv in invoices),
                    'total_netto': sum(float(inv.get('kwota_netto', 0)) for inv in invoices),
                    'avg_brutto': 0,
                    'unique_contractors': len(set(inv.get('kontrahent', '') for inv in invoices))
                },
                'by_category': [],
                'by_status': []
            }
            
            if stats['totals']['total_count'] > 0:
                stats['totals']['avg_brutto'] = stats['totals']['total_brutto'] / stats['totals']['total_count']
        
        return jsonify({
            'success': True,
            'data': stats,
            'period': month or 'all_time',
            'user_context': {
                'role': user['role'],
                'ajent_id': user['ajent_id']
            }
        })
        
    except Exception as e:
        logger.error(f"❌ API v2 statistics error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/categories', methods=['GET'])
def get_categories():
    """Pobiera dostępne kategorie"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        from services.system_memory import get_system_memory
        memory = get_system_memory()
        categories = memory.get_kategorie()
        
        return jsonify({
            'success': True,
            'data': categories
        })
        
    except Exception as e:
        logger.error(f"❌ API v2 categories error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/locations', methods=['GET'])
def get_locations():
    """Pobiera dostępne lokalizacje"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        from services.system_memory import get_system_memory
        memory = get_system_memory()
        locations = memory.get_lokale()
        
        return jsonify({
            'success': True,
            'data': locations
        })
        
    except Exception as e:
        logger.error(f"❌ API v2 locations error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/columns', methods=['GET'])
def get_available_columns():
    """Pobiera dostępne kolumny z opisami dla custom view"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        # Definicja wszystkich kolumn z user-friendly nazwami i grupami
        columns = {
            'basic': {
                'group_name': 'Podstawowe',
                'columns': {
                    'lp': {'name': 'LP', 'type': 'text', 'width': '80px'},
                    'typ': {'name': 'Typ dokumentu', 'type': 'text', 'width': '120px'},
                    'kontrahent': {'name': 'Kontrahent', 'type': 'text', 'width': '200px'},
                    'kwota_brutto': {'name': 'Kwota brutto', 'type': 'currency', 'width': '100px'},
                    'status_platnosci': {'name': 'Status płatności', 'type': 'status', 'width': '120px'}
                }
            },
            'dates': {
                'group_name': 'Daty',
                'columns': {
                    'data_wystawienia': {'name': 'Data wystawienia', 'type': 'date', 'width': '110px'},
                    'data_dodania': {'name': 'Data dodania', 'type': 'date', 'width': '110px'},
                    'termin_platnosci': {'name': 'Termin płatności', 'type': 'date', 'width': '110px'}
                }
            },
            'financial': {
                'group_name': 'Finansowe',
                'columns': {
                    'kwota_netto': {'name': 'Kwota netto', 'type': 'currency', 'width': '100px'},
                    'vat': {'name': 'VAT', 'type': 'currency', 'width': '80px'},
                    'currency': {'name': 'Waluta', 'type': 'text', 'width': '60px'},
                    'exchange_rate': {'name': 'Kurs', 'type': 'number', 'width': '70px'}
                }
            },
            'details': {
                'group_name': 'Szczegóły',
                'columns': {
                    'numer_faktury': {'name': 'Numer faktury', 'type': 'text', 'width': '140px'},
                    'przedmiot': {'name': 'Przedmiot', 'type': 'text', 'width': '180px'},
                    'nip': {'name': 'NIP', 'type': 'text', 'width': '100px'},
                    'numer_konta': {'name': 'Numer konta', 'type': 'text', 'width': '150px'}
                }
            },
            'classification': {
                'group_name': 'Klasyfikacja',
                'columns': {
                    'kategoria': {'name': 'Kategoria', 'type': 'text', 'width': '120px'},
                    'lokal': {'name': 'Lokalizacja', 'type': 'text', 'width': '150px'},
                    'typ_kosztu': {'name': 'Typ kosztu', 'type': 'text', 'width': '100px'}
                }
            },
            'system': {
                'group_name': 'Systemowe',
                'columns': {
                    'weryfikacja': {'name': 'Weryfikacja', 'type': 'boolean', 'width': '90px'},
                    'dodane_przez': {'name': 'Dodane przez', 'type': 'text', 'width': '120px'},
                    'created_at': {'name': 'Utworzono', 'type': 'datetime', 'width': '130px'},
                    'updated_at': {'name': 'Zaktualizowano', 'type': 'datetime', 'width': '130px'}
                }
            }
        }
        
        # Domyślne widoki/presets
        presets = {
            'compact': {
                'name': '🔥 Kompaktowy',
                'description': 'Najważniejsze informacje',
                'columns': ['lp', 'kontrahent', 'kwota_brutto', 'status_platnosci', 'data_wystawienia']
            },
            'financial': {
                'name': '💰 Finansowy',
                'description': 'Fokus na kwoty i płatności',
                'columns': ['lp', 'kontrahent', 'kwota_netto', 'vat', 'kwota_brutto', 'status_platnosci', 'termin_platnosci']
            },
            'detailed': {
                'name': '📋 Szczegółowy',
                'description': 'Pełne informacje',
                'columns': ['lp', 'typ', 'kontrahent', 'numer_faktury', 'kwota_brutto', 'status_platnosci', 'kategoria', 'lokal', 'data_wystawienia']
            },
            'accounting': {
                'name': '🧾 Księgowy',
                'description': 'Dla księgowości',
                'columns': ['lp', 'numer_faktury', 'kontrahent', 'nip', 'kwota_netto', 'vat', 'kwota_brutto', 'data_wystawienia', 'kategoria']
            }
        }
        
        return jsonify({
            'success': True,
            'columns': columns,
            'presets': presets,
            'total_columns': sum(len(group['columns']) for group in columns.values())
        })
        
    except Exception as e:
        logger.error(f"❌ API v2 columns error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        db_service = get_database_service()
        
        # Test database connection
        test_lp = db_service.get_next_lp()
        
        return jsonify({
            'success': True,
            'message': 'API v2 is healthy',
            'database': 'connected',
            'next_lp': test_lp,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ API v2 health check error: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'database': 'error'
        }), 500

@api_v2_bp.route('/export', methods=['GET'])
def export_invoices():
    """📊 Export faktur do CSV/Excel z filtrami i custom kolumnami"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        db_service = get_database_service()
        
        # Parse same filters as in /invoices endpoint
        filters = {}
        
        if request.args.get('kategoria'):
            filters['kategoria'] = request.args.get('kategoria')
        if request.args.get('lokal'):
            filters['lokal'] = request.args.get('lokal')
        if request.args.get('status_platnosci'):
            filters['status_platnosci'] = request.args.get('status_platnosci')
        if request.args.get('date_from'):
            filters['date_from'] = request.args.get('date_from')
        if request.args.get('date_to'):
            filters['date_to'] = request.args.get('date_to')
        if request.args.get('search'):
            filters['search'] = request.args.get('search')
        
        # Export format
        export_format = request.args.get('format', 'csv').lower()
        
        # Get ALL matching invoices (no pagination for export)
        invoices = db_service.get_invoices_for_user(
            user_id=user['id'],
            user_role=user['role'],
            ajent_id=user['ajent_id'],
            filters=filters,  # No limit for export
            user_permissions=user.get('permissions', [])
        )
        
        # Custom column selection
        columns = request.args.get('columns')
        selected_columns = None
        column_headers = {}
        
        if columns:
            selected_columns = [col.strip() for col in columns.split(',') if col.strip()]
        else:
            # Default export columns (most important ones)
            selected_columns = [
                'lp', 'typ', 'data_wystawienia', 'numer_faktury', 'kontrahent', 
                'przedmiot', 'kwota_netto', 'vat', 'kwota_brutto', 'status_platnosci',
                'termin_platnosci', 'kategoria', 'lokal', 'nip'
            ]
        
        # User-friendly column headers
        column_headers = {
            'lp': 'LP',
            'typ': 'Typ dokumentu', 
            'data_dodania': 'Data dodania',
            'data_wystawienia': 'Data wystawienia',
            'numer_faktury': 'Numer faktury',
            'kontrahent': 'Kontrahent',
            'przedmiot': 'Przedmiot faktury',
            'kwota_netto': 'Kwota netto (PLN)',
            'vat': 'VAT (PLN)',
            'kwota_brutto': 'Kwota brutto (PLN)',
            'weryfikacja': 'Weryfikacja',
            'status_platnosci': 'Status płatności',
            'termin_platnosci': 'Termin płatności',
            'typ_kosztu': 'Typ kosztu',
            'kategoria': 'Kategoria',
            'lokal': 'Lokalizacja',
            'numer_konta': 'Numer konta',
            'nip': 'NIP',
            'currency': 'Waluta',
            'exchange_rate': 'Kurs wymiany',
            'dodane_przez': 'Dodane przez',
            'created_at': 'Utworzono',
            'updated_at': 'Zaktualizowano'
        }
        
        # Filter invoices to selected columns
        if selected_columns and invoices:
            filtered_invoices = []
            for invoice in invoices:
                filtered_invoice = {col: invoice.get(col, '') for col in selected_columns}
                filtered_invoices.append(filtered_invoice)
            invoices = filtered_invoices
        
        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'faktury_export_{timestamp}.csv'
        
        # Create CSV
        output = io.StringIO()
        
        if invoices:
            writer = csv.DictWriter(
                output,
                fieldnames=selected_columns,
                delimiter=';',  # Excel-friendly
                quoting=csv.QUOTE_ALL
            )
            
            # Write headers (user-friendly names)
            headers_row = {col: column_headers.get(col, col) for col in selected_columns}
            writer.writerow(headers_row)
            
            # Write data
            for invoice in invoices:
                # Format data for export
                row = {}
                for col in selected_columns:
                    value = invoice.get(col, '')
                    
                    # Format specific columns
                    if col in ['kwota_netto', 'vat', 'kwota_brutto', 'exchange_rate']:
                        try:
                            value = f"{float(value):.2f}" if value else "0.00"
                        except:
                            value = str(value)
                    elif col == 'weryfikacja':
                        value = 'Tak' if value else 'Nie'
                    else:
                        value = str(value) if value is not None else ''
                    
                    row[col] = value
                
                writer.writerow(row)
        else:
            # Empty file with headers only
            writer = csv.writer(output, delimiter=';')  
            headers = [column_headers.get(col, col) for col in selected_columns] 
            writer.writerow(headers)
            writer.writerow(['Brak danych spełniających kryteria'])
        
        # Create response
        csv_output = output.getvalue()
        output.close()
        
        response = make_response(csv_output)
        response.headers['Content-Type'] = 'text/csv; charset=utf-8'
        response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        
        logger.info(f"📊 Export: {len(invoices)} faktur, {len(selected_columns)} kolumn dla {user['username']}")
        
        return response
        
    except Exception as e:
        logger.error(f"❌ Export error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/demo', methods=['GET'])
def table_demo():
    """Demo strona pokazująca custom table views"""
    return render_template('table_demo.html')

@api_v2_bp.route('/field-options', methods=['GET'])
def get_field_options():
    """🎨 Pobiera opcje dropdown dla pól edytowalnych"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        from config.settings import STATUS_PLATNOSCI_OPTIONS, TYP_DOKUMENTU_OPTIONS, TYP_KOSZTU_OPTIONS, LOKALE, KATEGORIE
        
        return jsonify({
            'success': True,
            'options': {
                'status_platnosci': STATUS_PLATNOSCI_OPTIONS,
                'typ': TYP_DOKUMENTU_OPTIONS, 
                'typ_kosztu': TYP_KOSZTU_OPTIONS,
                'kategoria': [kat['name'] if isinstance(kat, dict) else kat for kat in KATEGORIE],
                'lokal': [lok['nazwa'] if isinstance(lok, dict) else lok for lok in LOKALE],
                'weryfikacja': [{'value': True, 'label': 'Tak'}, {'value': False, 'label': 'Nie'}]
            }
        })
        
    except Exception as e:
        logger.error(f"❌ Field options error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/invoices/field', methods=['PUT']) 
def update_invoice_field():
    """✏️ Aktualizuje pojedyncze pole faktury (inline edit)"""
    try:
        from flask import g
        user = get_current_user()
        
        # Check if user is authenticated
        if not user or not user.get('id'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
        db_service = get_database_service()
        
        data = request.get_json()
        if not data or 'field' not in data or 'value' not in data or 'invoice_id' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing field, value, or invoice_id'
            }), 400
        
        field_name = data['field']
        new_value = data['value']
        invoice_id = data['invoice_id']
        
        # Validate field name and user permissions
        user_allowed_fields = [
            'status_platnosci', 'typ', 'typ_kosztu', 'kategoria', 'lokal', 
            'kontrahent', 'numer_faktury', 'nip', 'drive_link',
            'kwota_netto', 'vat', 'kwota_brutto', 'data_wystawienia', 'termin_platnosci'
        ]
        
        admin_only_fields = ['weryfikacja']  # Tylko admin może edytować weryfikację
        
        all_allowed_fields = user_allowed_fields + admin_only_fields
        
        if field_name not in all_allowed_fields:
            return jsonify({
                'success': False,
                'error': f'Field {field_name} is not editable'
            }), 400
        
        # Check permissions for sensitive fields
        if field_name in admin_only_fields and 'verify_invoices' not in user.get('permissions', []):
            return jsonify({
                'success': False,
                'error': f'Brak uprawnień do weryfikacji faktur'
            }), 403
        
        # Update invoice with audit trail
        success = db_service.update_invoice(
            invoice_id=invoice_id,
            updates={field_name: new_value},
            user_id=user['id']
        )
        
        if success:
            logger.info(f"✅ Updated {field_name} for invoice {invoice_id} to '{new_value}' by {user['username']}")
            return jsonify({
                'success': True,
                'message': f'Updated {field_name} successfully',
                'field': field_name,
                'value': new_value
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update invoice'
            }), 500
            
    except Exception as e:
        logger.error(f"❌ Field update error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_v2_bp.route('/import/sheets', methods=['POST'])
def import_from_sheets():
    """Jednorazowy import danych z Google Sheets do bazy SQLite"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        
        # Only admin can import
        if user.get('role') != 'admin':
            return jsonify({'error': 'Brak uprawnień - tylko admin może importować dane'}), 403
        
        # Get request parameters
        data = request.get_json() or {}
        start_row = data.get('start_row', 2)  # Skip header row by default
        limit = data.get('limit', None)  # No limit by default
        dry_run = data.get('dry_run', False)  # Preview mode
        
        logger.info(f"🚀 Google Sheets import requested by {user['username']}")
        logger.info(f"Parameters: start_row={start_row}, limit={limit}, dry_run={dry_run}")
        
        from services.google_sheets_importer import get_sheets_importer
        importer = get_sheets_importer()
        
        if dry_run:
            # Preview mode - get sample data without importing
            sheets_data = importer.get_sheets_data()
            
            if not sheets_data:
                return jsonify({
                    'success': False,
                    'error': 'No data retrieved from Google Sheets'
                })
            
            # Parse first few rows for preview
            headers = sheets_data[0] if sheets_data else []
            preview_data = []
            
            for i, row in enumerate(sheets_data[start_row-1:start_row+9]):  # Show 10 rows max
                parsed = importer.parse_sheets_row(row, headers)
                if parsed:
                    preview_data.append({
                        'row_number': start_row + i,
                        'lp': parsed.get('lp', ''),
                        'kontrahent': parsed.get('kontrahent', ''),
                        'kwota_brutto': parsed.get('kwota_brutto', 0),
                        'data_wystawienia': parsed.get('data_wystawienia', ''),
                        'status': 'ready_to_import'
                    })
            
            return jsonify({
                'success': True,
                'dry_run': True,
                'total_rows': len(sheets_data),
                'preview_data': preview_data,
                'headers': headers,
                'message': f'Preview: {len(preview_data)} rows ready for import'
            })
        
        else:
            # Actual import
            result = importer.import_from_sheets(start_row=start_row, limit=limit)
            
            if result['success']:
                logger.info(f"✅ Import completed by {user['username']}: {result['stats']}")
                return jsonify({
                    'success': True,
                    'message': 'Import completed successfully',
                    'stats': result['stats'],
                    'imported_invoices': result.get('imported_invoices', [])
                })
            else:
                logger.error(f"❌ Import failed: {result.get('error', 'Unknown error')}")
                return jsonify({
                    'success': False,
                    'error': result.get('error', 'Import failed'),
                    'stats': result.get('stats', {})
                }), 500
        
    except Exception as e:
        logger.error(f"❌ Sheets import error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_v2_bp.route('/import/sheets/preview', methods=['GET'])  
def preview_sheets_data():
    """Podgląd danych z Google Sheets bez importu"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        
        # Only admin can preview import
        if user.get('role') != 'admin':
            return jsonify({'error': 'Brak uprawnień'}), 403
        
        from services.google_sheets_importer import get_sheets_importer
        importer = get_sheets_importer()
        
        # Get first 20 rows for preview
        sheets_data = importer.get_sheets_data('A1:T20')
        
        if not sheets_data:
            return jsonify({
                'success': False,
                'error': 'No data retrieved from Google Sheets'
            })
        
        return jsonify({
            'success': True,
            'data': sheets_data,
            'total_rows': len(sheets_data),
            'message': f'Retrieved {len(sheets_data)} rows for preview'
        })
        
    except Exception as e:
        logger.error(f"❌ Sheets preview error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/sync-to-sheets', methods=['POST'])
def sync_to_sheets():
    """🔄 Ręczna synchronizacja SQLite → Google Sheets"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        user = get_current_user()
        
        # Check permissions - admin or users with sync permission
        if user.get('role') != 'admin' and 'sync_sheets' not in user.get('permissions', []):
            return jsonify({'error': 'Brak uprawnień do synchronizacji'}), 403
        
        logger.info(f"🔄 Manual sync requested by {user['username']}")
        
        # Import backup service
        from services.backup_service import run_manual_sync
        
        # Run sync
        stats = run_manual_sync()
        
        if stats['synced_success'] > 0 or stats['needs_sync'] == 0:
            logger.info(f"✅ Manual sync completed by {user['username']}: {stats}")
            return jsonify({
                'success': True,
                'message': 'Synchronizacja zakończona pomyślnie',
                'stats': {
                    'checked': stats['total_checked'],
                    'synced': stats['synced_success'],
                    'errors': len(stats['errors']),
                    'duration': f"{stats.get('duration_seconds', 0):.1f}s"
                }
            })
        else:
            logger.warning(f"⚠️ Manual sync partial failure: {stats}")
            return jsonify({
                'success': False,
                'message': 'Synchronizacja zakończona z błędami',
                'stats': {
                    'checked': stats['total_checked'],
                    'synced': stats['synced_success'],
                    'errors': len(stats['errors']),
                    'error_details': stats['errors'][:3]  # First 3 errors
                }
            }), 500
        
    except Exception as e:
        logger.error(f"❌ Manual sync error: {e}")
        return jsonify({
            'success': False,
            'error': f'Błąd synchronizacji: {str(e)}'
        }), 500

# === USER VIEWS ENDPOINTS ===

@api_v2_bp.route('/user/views', methods=['GET'])
def get_user_views():
    """Get all views for the current user"""
    try:
        user = get_current_user()
        user_id = user['username']
        
        db_service = get_database_service()
        views = db_service.get_user_views(user_id)
        
        return jsonify({
            'success': True,
            'views': views
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting user views: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/user/views', methods=['POST'])
def save_user_view():
    """Save a new view for the current user"""
    try:
        user = get_current_user()
        user_id = user['username']
        
        data = request.get_json()
        view_name = data.get('name')
        view_config = data.get('config')
        
        if not view_name or not view_config:
            return jsonify({
                'success': False,
                'error': 'Brak nazwy widoku lub konfiguracji'
            }), 400
        
        db_service = get_database_service()
        success = db_service.save_user_view(user_id, view_name, view_config)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Widok "{view_name}" został zapisany'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Błąd zapisu widoku'
            }), 500
        
    except Exception as e:
        logger.error(f"❌ Error saving user view: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_v2_bp.route('/user/views/<view_name>', methods=['DELETE'])
def delete_user_view(view_name):
    """Delete a user's view"""
    try:
        user = get_current_user()
        user_id = user['username']
        
        db_service = get_database_service()
        success = db_service.delete_user_view(user_id, view_name)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Widok "{view_name}" został usunięty'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Widok nie został znaleziony'
            }), 404
        
    except Exception as e:
        logger.error(f"❌ Error deleting user view: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500