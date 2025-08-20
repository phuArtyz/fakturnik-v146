#!/usr/bin/env python3
# 🤖 Baza AI Blueprint - Universal parser management and AI training interface
# Access to fakturnik.json, kontrahenci corrections, category overrides

from flask import Blueprint, render_template, jsonify, request
import json
import logging
from datetime import datetime
import os

# Create blueprint
baza_ai_bp = Blueprint('baza_ai', __name__)

logger = logging.getLogger(__name__)

# File paths
FAKTURNIK_JSON = 'fakturnik.json'
KONTRAHENCI_JSON = 'kontrahenci_baza.json'
PARSER_LEARNING_JSON = 'parser_learning.json'

@baza_ai_bp.route('/baza-ai')
def baza_ai_dashboard():
    """Main AI database dashboard"""
    try:
        from flask import g
        if not g.get('user'):
            from flask import redirect, url_for
            return redirect(url_for('auth.login'))
            
        # Load AI database stats
        stats = get_ai_database_stats()
        
        return render_template('ai/dashboard_new_ui.html', stats=stats)
        
    except Exception as e:
        logger.error(f"❌ Błąd ładowania Bazy AI: {e}")
        return render_template('error.html', 
                             error_title="Błąd Bazy AI",
                             error_message=str(e))

@baza_ai_bp.route('/api/baza-ai/kontrahenci')
def get_kontrahenci():
    """Get all contractors from universal parser"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        kontrahenci = load_kontrahenci()
        
        # Convert to list with search/filter capabilities
        result = []
        for key, data in kontrahenci.items():
            # Extract NIP from key (nip_XXXXXXX format)
            nip = data.get('nip', key.replace('nip_', '') if key.startswith('nip_') else key)
            
            result.append({
                'nip': nip,
                'nazwa': data.get('kontrahent', data.get('nazwa', '')),  # Production uses 'kontrahent'
                'kategoria': data.get('kategoria', ''),
                'kategoria_override': data.get('kategoria_override'),
                'frequency': data.get('count', data.get('frequency', 0)),
                'last_seen': data.get('last_used', data.get('last_seen', '')),
                'confidence': data.get('confidence', 1.0),
                'needs_review': data.get('needs_review', False)
            })
        
        # Sort by frequency (most used first)
        result.sort(key=lambda x: x['frequency'], reverse=True)
        
        return jsonify({
            'success': True,
            'kontrahenci': result,
            'total': len(result)
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania kontrahentów: {e}")
        return jsonify({'error': str(e)}), 500

@baza_ai_bp.route('/api/baza-ai/kontrahent/<nip>', methods=['PUT'])
def update_kontrahent(nip):
    """Update contractor data (category override, etc.)"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        kontrahenci = load_kontrahenci()
        
        if nip not in kontrahenci:
            return jsonify({'error': f'Kontrahent {nip} nie znaleziony'}), 404
        
        # Update fields
        if 'kategoria_override' in data:
            kontrahenci[nip]['kategoria_override'] = data['kategoria_override']
            kontrahenci[nip]['override_date'] = datetime.now().isoformat()
            kontrahenci[nip]['needs_review'] = False
        
        if 'nazwa' in data:
            kontrahenci[nip]['nazwa'] = data['nazwa']
        
        # Save changes
        save_kontrahenci(kontrahenci)
        
        logger.info(f"✅ Zaktualizowano kontrahenta {nip}")
        
        return jsonify({
            'success': True,
            'message': f'Kontrahent {nip} zaktualizowany'
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd aktualizacji kontrahenta {nip}: {e}")
        return jsonify({'error': str(e)}), 500

@baza_ai_bp.route('/api/baza-ai/parser/stats')
def get_parser_stats():
    """Get universal parser statistics"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        stats = get_ai_database_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania statystyk parsera: {e}")
        return jsonify({'error': str(e)}), 500

@baza_ai_bp.route('/api/baza-ai/parser/retrain', methods=['POST'])
def retrain_parser():
    """Trigger parser retraining (placeholder for future ML integration)"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        retrain_type = data.get('type', 'full')  # full, categories, contractors
        
        # For now, just log the request
        logger.info(f"🤖 Parser retrain requested: {retrain_type}")
        
        # TODO: Implement actual retraining logic
        
        return jsonify({
            'success': True,
            'message': f'Parser retrain ({retrain_type}) scheduled',
            'estimated_time': '5-10 minutes'
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd retrainingu parsera: {e}")
        return jsonify({'error': str(e)}), 500

@baza_ai_bp.route('/api/baza-ai/search')
def search_ai_data():
    """Search through AI database"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        query = request.args.get('q', '').lower()
        search_type = request.args.get('type', 'all')  # all, nip, nazwa, kategoria
        
        if len(query) < 2:
            return jsonify({'error': 'Query too short (minimum 2 characters)'}), 400
        
        kontrahenci = load_kontrahenci()
        results = []
        
        for nip, data in kontrahenci.items():
            match = False
            
            if search_type in ['all', 'nip'] and query in nip.lower():
                match = True
            elif search_type in ['all', 'nazwa'] and query in data.get('nazwa', '').lower():
                match = True
            elif search_type in ['all', 'kategoria'] and query in data.get('kategoria', '').lower():
                match = True
            
            if match:
                results.append({
                    'nip': nip,
                    'nazwa': data.get('nazwa', ''),
                    'kategoria': data.get('kategoria', ''),
                    'kategoria_override': data.get('kategoria_override'),
                    'frequency': data.get('frequency', 0),
                    'last_seen': data.get('last_seen', '')
                })
        
        # Sort by relevance (frequency)
        results.sort(key=lambda x: x['frequency'], reverse=True)
        
        return jsonify({
            'success': True,
            'query': query,
            'results': results[:50],  # Limit to 50 results
            'total_found': len(results)
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd wyszukiwania: {e}")
        return jsonify({'error': str(e)}), 500

# Helper functions
def load_kontrahenci():
    """Load contractors database"""
    if os.path.exists(FAKTURNIK_JSON):
        try:
            with open(FAKTURNIK_JSON, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # If data has 'kontrahenci' key, use it; otherwise use root data
                if 'kontrahenci' in data:
                    return data['kontrahenci']
                else:
                    # Direct root structure from production
                    return data
        except:
            pass
    return {}

def save_kontrahenci(kontrahenci):
    """Save contractors database"""
    # Load full fakturnik.json
    data = {'kontrahenci': {}}
    if os.path.exists(FAKTURNIK_JSON):
        try:
            with open(FAKTURNIK_JSON, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except:
            pass
    
    # Update kontrahenci section
    data['kontrahenci'] = kontrahenci
    data['last_updated'] = datetime.now().isoformat()
    
    # Save back
    with open(FAKTURNIK_JSON, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_ai_database_stats():
    """Get comprehensive AI database statistics"""
    kontrahenci = load_kontrahenci()
    
    # Basic stats
    total_contractors = len(kontrahenci)
    
    # Category distribution
    categories = {}
    overrides_count = 0
    needs_review_count = 0
    
    for nip, data in kontrahenci.items():
        cat = data.get('kategoria', 'Nieznana')
        categories[cat] = categories.get(cat, 0) + 1
        
        if data.get('kategoria_override'):
            overrides_count += 1
        
        if data.get('needs_review'):
            needs_review_count += 1
    
    # Most frequent contractors
    frequent_contractors = sorted(
        [(nip, data) for nip, data in kontrahenci.items()],
        key=lambda x: x[1].get('frequency', 0),
        reverse=True
    )[:10]
    
    return {
        'total_contractors': total_contractors,
        'categories': categories,
        'overrides_count': overrides_count,
        'needs_review_count': needs_review_count,
        'frequent_contractors': [
            {
                'nip': nip,
                'nazwa': data.get('nazwa', ''),
                'frequency': data.get('frequency', 0),
                'kategoria': data.get('kategoria', '')
            }
            for nip, data in frequent_contractors
        ],
        'file_size': os.path.getsize(FAKTURNIK_JSON) if os.path.exists(FAKTURNIK_JSON) else 0,
        'last_updated': datetime.now().isoformat()
    }