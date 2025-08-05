#!/usr/bin/env python3
# 📍 Lokale Blueprint - Location management with room counts
# Manages all locations and their room assignments

from flask import Blueprint, render_template, jsonify, request
import logging
from datetime import datetime
from services.system_memory_wrapper import get_system_memory

# Create blueprint
lokale_bp = Blueprint('lokale', __name__)

logger = logging.getLogger(__name__)

@lokale_bp.route('/lokale')
def lokale_page():
    """Main lokale management page"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        memory = get_system_memory()
        lokale = memory.get_lokale()
        
        logger.info(f"✅ Ładowanie strony lokali - znaleziono {len(lokale)} lokali")
        logger.info(f"🔍 Pierwsze 3 lokale: {lokale[:3] if lokale else 'BRAK'}")
        
        return render_template('main/lokale.html', lokale=lokale)
        
    except Exception as e:
        logger.error(f"❌ Błąd ładowania lokali: {e}")
        return render_template('error.html', 
                             error_title="Błąd lokali",
                             error_message=str(e))

@lokale_bp.route('/api/lokale')
def get_lokale():
    """Get all lokale with room counts"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        memory = get_system_memory()
        lokale_list = memory.get_lokale()
        
        # Convert to structured format
        lokale = []
        for lokal in lokale_list:
            if isinstance(lokal, str):
                # Old format - just name
                lokale.append({
                    'nazwa': lokal,
                    'sale': 1,  # Default
                    'notatki': ''
                })
            else:
                # New format - object with details
                lokale.append({
                    'nazwa': lokal.get('nazwa', lokal.get('name', '')),
                    'sale': lokal.get('sale', lokal.get('roomCount', 1)),
                    'notatki': lokal.get('notatki', lokal.get('notes', ''))
                })
        
        return jsonify({
            'success': True,
            'lokale': lokale,
            'total': len(lokale)
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania lokali: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/lokale', methods=['POST'])
def add_lokal():
    """Add new lokal with room count"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        nazwa = data.get('nazwa', '').strip()
        sale = data.get('sale', 1)
        notatki = data.get('notatki', '').strip()
        
        if not nazwa:
            return jsonify({'error': 'Nazwa lokalu jest wymagana'}), 400
        
        if not isinstance(sale, int) or sale < 1:
            return jsonify({'error': 'Liczba sal musi być liczbą większą od 0'}), 400
        
        memory = get_system_memory()
        
        # Check if lokal already exists
        existing_lokale = memory.get_lokale()
        for lokal in existing_lokale:
            existing_name = lokal if isinstance(lokal, str) else lokal.get('nazwa', lokal.get('name', ''))
            if existing_name == nazwa:
                return jsonify({'error': f'Lokal "{nazwa}" już istnieje'}), 400
        
        # Add new lokal
        new_lokal = {
            'nazwa': nazwa,
            'sale': sale,
            'notatki': notatki,
            'created_date': datetime.now().isoformat()
        }
        
        # Add to system memory
        success = memory.add_lokal(new_lokal)
        
        if success:
            logger.info(f"✅ Dodano lokal: {nazwa} ({sale} sal)")
            return jsonify({
                'success': True,
                'message': f'Lokal "{nazwa}" został dodany'
            })
        else:
            return jsonify({'error': 'Błąd dodawania lokalu'}), 500
        
    except Exception as e:
        logger.error(f"❌ Błąd dodawania lokalu: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/lokale/<nazwa>', methods=['PUT'])
def update_lokal(nazwa):
    """Update existing lokal"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        new_nazwa = data.get('nazwa', '').strip()
        sale = data.get('sale', 1)
        notatki = data.get('notatki', '').strip()
        
        if not new_nazwa:
            return jsonify({'error': 'Nazwa lokalu jest wymagana'}), 400
        
        if not isinstance(sale, int) or sale < 1:
            return jsonify({'error': 'Liczba sal musi być liczbą większą od 0'}), 400
        
        memory = get_system_memory()
        
        # Find and update lokal
        lokale_list = memory.get_lokale()
        updated = False
        
        for i, lokal in enumerate(lokale_list):
            existing_name = lokal if isinstance(lokal, str) else lokal.get('nazwa', lokal.get('name', ''))
            
            if existing_name == nazwa:
                # Update lokal
                updated_lokal = {
                    'nazwa': new_nazwa,
                    'sale': sale,
                    'notatki': notatki,
                    'updated_date': datetime.now().isoformat()
                }
                
                # If it was just a string, preserve any existing data
                if isinstance(lokal, dict):
                    updated_lokal.update({
                        'created_date': lokal.get('created_date', datetime.now().isoformat())
                    })
                
                lokale_list[i] = updated_lokal
                updated = True
                break
        
        if not updated:
            return jsonify({'error': f'Lokal "{nazwa}" nie znaleziony'}), 404
        
        # Save changes
        success = memory.update_lokale(lokale_list)
        
        if success:
            logger.info(f"✅ Zaktualizowano lokal: {nazwa} -> {new_nazwa} ({sale} sal)")
            return jsonify({
                'success': True,
                'message': f'Lokal "{new_nazwa}" został zaktualizowany'
            })
        else:
            return jsonify({'error': 'Błąd aktualizacji lokalu'}), 500
        
    except Exception as e:
        logger.error(f"❌ Błąd aktualizacji lokalu {nazwa}: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/lokale/<nazwa>', methods=['DELETE'])
def delete_lokal(nazwa):
    """Delete lokal"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        memory = get_system_memory()
        
        # Check if lokal is assigned to any agent
        ajenci = memory.get_ajenci()
        assigned_agents = []
        
        for agent in ajenci:
            if agent.get('lokale') and nazwa in agent['lokale']:
                assigned_agents.append(f"{agent['firstName']} {agent['lastName']}")
        
        if assigned_agents:
            return jsonify({
                'error': f'Nie można usunąć lokalu "{nazwa}" - jest przypisany do ajentów: {", ".join(assigned_agents)}'
            }), 400
        
        # Remove lokal
        lokale_list = memory.get_lokale()
        original_count = len(lokale_list)
        
        lokale_list = [
            lokal for lokal in lokale_list
            if (lokal if isinstance(lokal, str) else lokal.get('nazwa', lokal.get('name', ''))) != nazwa
        ]
        
        if len(lokale_list) == original_count:
            return jsonify({'error': f'Lokal "{nazwa}" nie znaleziony'}), 404
        
        # Save changes
        success = memory.update_lokale(lokale_list)
        
        if success:
            logger.info(f"✅ Usunięto lokal: {nazwa}")
            return jsonify({
                'success': True,
                'message': f'Lokal "{nazwa}" został usunięty'
            })
        else:
            return jsonify({'error': 'Błąd usuwania lokalu'}), 500
        
    except Exception as e:
        logger.error(f"❌ Błąd usuwania lokalu {nazwa}: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/ajenci')
def get_ajenci_for_lokale():
    """Get all agents for lokale assignment display"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        memory = get_system_memory()
        ajenci = memory.get_ajenci()
        
        # Return simplified agent data for lokale page
        agents_data = []
        for agent in ajenci:
            agents_data.append({
                'id': agent.get('id'),
                'firstName': agent.get('firstName', ''),
                'lastName': agent.get('lastName', ''),
                'city': agent.get('city', ''),
                'active': agent.get('active', True),
                'lokale': agent.get('lokale', [])
            })
        
        return jsonify({
            'success': True,
            'ajenci': agents_data
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania ajentów: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/lokale/stats')
def get_lokale_stats():
    """Get comprehensive lokale statistics"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        memory = get_system_memory()
        lokale_list = memory.get_lokale()
        ajenci = memory.get_ajenci()
        
        # Calculate stats
        total_lokale = len(lokale_list)
        total_sale = 0
        
        for lokal in lokale_list:
            if isinstance(lokal, str):
                total_sale += 1
            else:
                total_sale += lokal.get('sale', lokal.get('roomCount', 1))
        
        # Count assigned lokale
        assigned_lokale_set = set()
        for agent in ajenci:
            if agent.get('lokale'):
                for lokal_name in agent['lokale']:
                    assigned_lokale_set.add(lokal_name)
        
        avg_sale_per_lokal = total_sale / total_lokale if total_lokale > 0 else 0
        
        return jsonify({
            'success': True,
            'stats': {
                'total_lokale': total_lokale,
                'total_sale': total_sale,
                'avg_sale_per_lokal': round(avg_sale_per_lokal, 1),
                'assigned_lokale': len(assigned_lokale_set),
                'unassigned_lokale': total_lokale - len(assigned_lokale_set),
                'assignment_percentage': round((len(assigned_lokale_set) / total_lokale * 100), 1) if total_lokale > 0 else 0
            }
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania statystyk lokali: {e}")
        return jsonify({'error': str(e)}), 500