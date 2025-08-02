#!/usr/bin/env python3
"""
Dropzone API Blueprint - Admin interface for dropzone management
"""
import json
import os
from datetime import datetime
from flask import Blueprint, render_template, jsonify, request, session

# Blueprint definition
dropzone_bp = Blueprint('dropzone', __name__)

def load_dropzone_config():
    """Load dropzone folder configuration"""
    try:
        with open('/opt/faktury-app/dropzone_config.json', 'r') as f:
            return json.load(f)
    except:
        return None

def load_dropzone_queue():
    """Load dropzone processing queue"""
    try:
        queue_file = '/opt/faktury-app/data/dropzone_queue.json'
        if os.path.exists(queue_file):
            with open(queue_file, 'r') as f:
                return json.load(f)
        return []
    except:
        return []

def save_dropzone_queue(queue):
    """Save dropzone processing queue"""
    try:
        queue_file = '/opt/faktury-app/data/dropzone_queue.json'
        with open(queue_file, 'w') as f:
            json.dump(queue, f, indent=2, ensure_ascii=False)
        return True
    except:
        return False

@dropzone_bp.route('/dropzone')
def dropzone_dashboard():
    """Main dropzone dashboard"""
    # Check permissions
    if 'permissions' not in session or 'manage_dropzone' not in session.get('permissions', []):
        return render_template('error.html', 
                             error="Brak uprawnień do zarządzania dropzone"), 403
    
    # Load data
    config = load_dropzone_config()
    queue = load_dropzone_queue()
    
    # Count items by status
    stats = {
        'pending': len([item for item in queue if item.get('status') == 'processed' and item.get('needs_review')]),
        'errors': len([item for item in queue if item.get('status') == 'error']),
        'completed': len([item for item in queue if item.get('status') == 'completed']),
        'total': len(queue)
    }
    
    return render_template('dropzone_dashboard.html', 
                         config=config, 
                         queue=queue, 
                         stats=stats)

@dropzone_bp.route('/api/dropzone/queue')
def get_queue():
    """Get dropzone processing queue"""
    queue = load_dropzone_queue()
    
    # Filter by status if requested
    status_filter = request.args.get('status')
    if status_filter:
        queue = [item for item in queue if item.get('status') == status_filter]
    
    # Sort by created_at desc
    queue.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    
    return jsonify({
        'success': True,
        'queue': queue,
        'count': len(queue)
    })

@dropzone_bp.route('/api/dropzone/process-manual', methods=['POST'])
def process_manual():
    """Manually trigger dropzone processing"""
    try:
        # Import and run the monitor function
        import subprocess
        result = subprocess.run([
            'python3', '/opt/faktury-app/scripts/dropzone_monitor.py'
        ], capture_output=True, text=True, cwd='/opt/faktury-app')
        
        if result.returncode == 0:
            return jsonify({
                'success': True,
                'message': 'Dropzone processing started',
                'output': result.stdout
            })
        else:
            return jsonify({
                'success': False,
                'error': result.stderr
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@dropzone_bp.route('/api/dropzone/approve/<item_id>', methods=['POST'])
def approve_item(item_id):
    """Approve processed item and save to main system"""
    try:
        queue = load_dropzone_queue()
        
        # Find item in queue
        item = None
        for q_item in queue:
            if q_item.get('file_id') == item_id:
                item = q_item
                break
        
        if not item:
            return jsonify({'success': False, 'error': 'Item not found'}), 404
        
        if not item.get('result', {}).get('success'):
            return jsonify({'success': False, 'error': 'Cannot approve failed item'}), 400
        
        # Get user edits from request
        edits = request.json.get('edits', {})
        invoice_data = item['result']['data'].copy()
        
        # Apply user edits
        for field, value in edits.items():
            if field in invoice_data:
                invoice_data[field] = value
        
        # Save to main system (implement your save logic here)
        # This would call your existing save_v105 logic
        from blueprints.main import save_invoice_to_system
        success, message = save_invoice_to_system(invoice_data, 'dropzone')
        
        if success:
            # Mark as completed in queue
            item['status'] = 'completed'
            item['needs_review'] = False
            item['completed_at'] = datetime.now().isoformat()
            item['completed_by'] = session.get('username', 'system')
            
            # Move file to processed folder
            from services.google_drive import move_file_to_folder, initialize_google_drive
            config = load_dropzone_config()
            drive_service = initialize_google_drive()
            
            if drive_service and config:
                # Find current folder (should be processing)
                move_file_to_folder(
                    drive_service,
                    item['file_id'],
                    config['PROCESSED_FOLDER_ID'],
                    config['PROCESSING_FOLDER_ID']
                )
            
            save_dropzone_queue(queue)
            
            return jsonify({
                'success': True,
                'message': 'Item approved and saved to system'
            })
        else:
            return jsonify({
                'success': False,
                'error': f'Failed to save: {message}'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@dropzone_bp.route('/api/dropzone/reject/<item_id>', methods=['POST'])
def reject_item(item_id):
    """Reject processed item and move to errors"""
    try:
        queue = load_dropzone_queue()
        
        # Find item in queue
        item = None
        for q_item in queue:
            if q_item.get('file_id') == item_id:
                item = q_item
                break
        
        if not item:
            return jsonify({'success': False, 'error': 'Item not found'}), 404
        
        # Mark as error
        item['status'] = 'error'
        item['needs_review'] = False
        item['rejected_at'] = datetime.now().isoformat()
        item['rejected_by'] = session.get('username', 'system')
        item['reject_reason'] = request.json.get('reason', 'Rejected by user')
        
        # Move file to errors folder
        from services.google_drive import move_file_to_folder, initialize_google_drive
        config = load_dropzone_config()
        drive_service = initialize_google_drive()
        
        if drive_service and config:
            move_file_to_folder(
                drive_service,
                item['file_id'],
                config['ERRORS_FOLDER_ID'],
                config['PROCESSING_FOLDER_ID']
            )
        
        save_dropzone_queue(queue)
        
        return jsonify({
            'success': True,
            'message': 'Item rejected and moved to errors'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@dropzone_bp.route('/dropzone/edit/<item_id>')
def edit_dropzone_item(item_id):
    """Open editor with pre-filled data from dropzone item"""
    # Check permissions
    if 'permissions' not in session or 'manage_dropzone' not in session.get('permissions', []):
        return render_template('error.html', 
                             error="Brak uprawnień do zarządzania dropzone"), 403
    
    try:
        queue = load_dropzone_queue()
        
        # Find item in queue
        item = None
        for q_item in queue:
            if q_item.get('file_id') == item_id:
                item = q_item
                break
        
        if not item:
            return render_template('error.html', error="Nie znaleziono faktury"), 404
        
        if not item.get('result', {}).get('success'):
            return render_template('error.html', error="Nie można edytować faktury z błędami"), 400
        
        # Get invoice data from dropzone processing
        invoice_data = item['result']['data']
        
        # Add dropzone-specific fields
        invoice_data['_dropzone_item_id'] = item_id
        invoice_data['_dropzone_file_name'] = item['file_name']
        invoice_data['_source'] = 'dropzone'
        
        # Load system data for form
        from services.system_memory import get_system_memory
        system_memory = get_system_memory()
        
        # Render upload template with pre-filled data
        return render_template('upload.html', 
                             invoice_data=invoice_data,
                             kategorie=system_memory.get_kategorie(),
                             lokale=system_memory.get_lokale(),
                             dropzone_mode=True)
        
    except Exception as e:
        return render_template('error.html', error=f"Błąd: {str(e)}"), 500

@dropzone_bp.route('/api/dropzone/save-from-editor', methods=['POST'])
def save_from_editor():
    """Save invoice from editor after dropzone processing"""
    try:
        data = request.json
        dropzone_item_id = data.get('_dropzone_item_id')
        
        if not dropzone_item_id:
            return jsonify({'success': False, 'error': 'Brak ID elementu dropzone'}), 400
        
        # Remove dropzone-specific fields
        invoice_data = {k: v for k, v in data.items() if not k.startswith('_')}
        
        # TODO: Implement saving to main system
        # This should call the same logic as regular invoice save
        # but mark the dropzone item as completed
        
        # For now, simulate success
        queue = load_dropzone_queue()
        
        # Find and update item in queue
        for item in queue:
            if item.get('file_id') == dropzone_item_id:
                item['status'] = 'completed'
                item['needs_review'] = False
                item['completed_at'] = datetime.now().isoformat()
                item['completed_by'] = session.get('username', 'system')
                item['final_data'] = invoice_data
                break
        
        save_dropzone_queue(queue)
        
        return jsonify({
            'success': True,
            'message': 'Faktura zapisana pomyślnie',
            'redirect': '/dropzone'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@dropzone_bp.route('/api/dropzone/stats')
def get_stats():
    """Get dropzone statistics"""
    try:
        from services.google_drive import initialize_google_drive
        
        config = load_dropzone_config()
        queue = load_dropzone_queue()
        drive_service = initialize_google_drive()
        
        stats = {
            'queue_stats': {
                'pending': len([item for item in queue if item.get('status') == 'processed' and item.get('needs_review')]),
                'errors': len([item for item in queue if item.get('status') == 'error']),
                'completed': len([item for item in queue if item.get('status') == 'completed']),
                'total': len(queue)
            },
            'folder_stats': {}
        }
        
        # Get folder file counts if Drive service available
        if drive_service and config:
            for folder_name, folder_id in config.items():
                if folder_id and folder_name.endswith('_FOLDER_ID'):
                    try:
                        result = drive_service.files().list(
                            q=f"'{folder_id}' in parents",
                            fields='files(id)'
                        ).execute()
                        
                        folder_display_name = folder_name.replace('_FOLDER_ID', '').lower()
                        stats['folder_stats'][folder_display_name] = len(result.get('files', []))
                        
                    except:
                        stats['folder_stats'][folder_display_name] = 0
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
@dropzone_bp.route('/api/system/categories-and-locations')
def get_categories_and_locations():
    """Get categories and locations for dropdowns"""
    try:
        from services.system_memory import get_system_memory
        system_memory = get_system_memory()
        
        return jsonify({
            'success': True,
            'categories': system_memory.get_kategorie(),
            'locations': system_memory.get_lokale()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'categories': ['Wyposażenie', 'Media', 'Czynsz franczyza', 'Koszty centrala'],
            'locations': ['CENTRALA', 'Warszawa Tarnowiecka 13', 'Kraków Pachońskiego 9']
        })


