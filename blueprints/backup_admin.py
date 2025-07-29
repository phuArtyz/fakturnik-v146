#!/usr/bin/env python3
# 🔧 Backup Admin Blueprint - Manual backup controls
# Fakturnik v1.3 - Admin interface for backup management

import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, render_template_string

from services.backup_service import get_backup_service, run_nightly_backup

# Create blueprint
backup_admin_bp = Blueprint('backup_admin', __name__, url_prefix='/admin/backup')

logger = logging.getLogger(__name__)

@backup_admin_bp.route('/', methods=['GET'])
def backup_dashboard():
    """Admin dashboard for backup management"""
    
    # Simple HTML template for manual backup
    template = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>🔧 Backup Administration</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #1f2937; color: white; }
            .container { max-width: 800px; margin: 0 auto; }
            .btn { padding: 12px 20px; margin: 10px; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; }
            .btn-primary { background: #059669; color: white; }
            .btn-secondary { background: #6b7280; color: white; }
            .btn-danger { background: #dc2626; color: white; }
            .result { margin: 20px 0; padding: 15px; border-radius: 6px; background: #374151; }
            .success { border-left: 4px solid #059669; }
            .error { border-left: 4px solid #dc2626; }
            .warning { border-left: 4px solid #f59e0b; }
            h1 { color: #AFD117; }
            pre { background: #111827; padding: 15px; border-radius: 6px; overflow-x: auto; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🔧 Backup Administration</h1>
            <p>Manual controls for SQLite → Google Sheets synchronization</p>
            
            <div>
                <button class="btn btn-primary" onclick="runBackup(24)">🌙 Run Backup (24h)</button>
                <button class="btn btn-secondary" onclick="runBackup(168)">📅 Run Backup (7 days)</button>
                <button class="btn btn-danger" onclick="runBackup(8760)">🔄 Full Sync (All time)</button>
            </div>
            
            <div>
                <button class="btn btn-secondary" onclick="checkStatus()">📊 Check Status</button>
                <button class="btn btn-secondary" onclick="testConnection()">🔗 Test Connection</button>
            </div>
            
            <div id="result"></div>
        </div>
        
        <script>
            async function runBackup(hours) {
                const resultDiv = document.getElementById('result');
                resultDiv.innerHTML = '<div class="result">⏳ Running backup for last ' + hours + ' hours...</div>';
                
                try {
                    const response = await fetch('/admin/backup/run', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ hours_back: hours })
                    });
                    
                    const data = await response.json();
                    
                    if (data.success) {
                        resultDiv.innerHTML = `
                            <div class="result success">
                                <h3>✅ Backup Successful</h3>
                                <pre>${JSON.stringify(data.stats, null, 2)}</pre>
                            </div>
                        `;
                    } else {
                        resultDiv.innerHTML = `
                            <div class="result error">
                                <h3>❌ Backup Failed</h3>
                                <p>${data.error}</p>
                            </div>
                        `;
                    }
                } catch (error) {
                    resultDiv.innerHTML = `
                        <div class="result error">
                            <h3>❌ Request Failed</h3>
                            <p>${error.message}</p>
                        </div>
                    `;
                }
            }
            
            async function checkStatus() {
                const resultDiv = document.getElementById('result');
                resultDiv.innerHTML = '<div class="result">⏳ Checking status...</div>';
                
                try {
                    const response = await fetch('/admin/backup/status');
                    const data = await response.json();
                    
                    resultDiv.innerHTML = `
                        <div class="result success">
                            <h3>📊 System Status</h3>
                            <pre>${JSON.stringify(data, null, 2)}</pre>
                        </div>
                    `;
                } catch (error) {
                    resultDiv.innerHTML = `
                        <div class="result error">
                            <h3>❌ Status Check Failed</h3>
                            <p>${error.message}</p>
                        </div>
                    `;
                }
            }
            
            async function testConnection() {
                const resultDiv = document.getElementById('result');
                resultDiv.innerHTML = '<div class="result">⏳ Testing connections...</div>';
                
                try {
                    const response = await fetch('/admin/backup/test');
                    const data = await response.json();
                    
                    if (data.success) {
                        resultDiv.innerHTML = `
                            <div class="result success">
                                <h3>✅ Connection Test Passed</h3>
                                <pre>${JSON.stringify(data, null, 2)}</pre>
                            </div>
                        `;
                    } else {
                        resultDiv.innerHTML = `
                            <div class="result error">
                                <h3>❌ Connection Test Failed</h3>
                                <p>${data.error}</p>
                            </div>
                        `;
                    }
                } catch (error) {
                    resultDiv.innerHTML = `
                        <div class="result error">
                            <h3>❌ Test Failed</h3>
                            <p>${error.message}</p>
                        </div>
                    `;
                }
            }
        </script>
    </body>
    </html>
    """
    
    return render_template_string(template)

@backup_admin_bp.route('/run', methods=['POST'])
def run_manual_backup():
    """Manual backup trigger"""
    try:
        data = request.get_json() or {}
        hours_back = data.get('hours_back', 24)
        
        logger.info(f"🔧 Manual backup triggered - {hours_back}h back")
        
        # Run backup
        stats = run_nightly_backup(hours_back=hours_back)
        
        return jsonify({
            'success': True,
            'message': f'Backup completed for {hours_back}h period',
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"❌ Manual backup error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@backup_admin_bp.route('/status', methods=['GET'])
def backup_status():
    """Check backup system status"""
    try:
        from services.database_service import get_database_service
        
        db_service = get_database_service()
        
        # Check unsynced invoices
        with db_service.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM faktury WHERE sheets_synced = 0")
            unsynced_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM faktury")
            total_count = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT lp, kontrahent, updated_at 
                FROM faktury 
                WHERE sheets_synced = 0 
                ORDER BY updated_at DESC 
                LIMIT 5
            """)
            unsynced_recent = [dict(row) for row in cursor.fetchall()]
        
        return jsonify({
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'database': {
                'total_invoices': total_count,
                'unsynced_count': unsynced_count,
                'sync_rate': f"{((total_count - unsynced_count) / total_count * 100):.1f}%" if total_count > 0 else "100%"
            },
            'recent_unsynced': unsynced_recent
        })
        
    except Exception as e:
        logger.error(f"❌ Status check error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@backup_admin_bp.route('/test', methods=['GET'])
def test_connections():
    """Test database and Google Sheets connections"""
    try:
        from services.database_service import get_database_service
        import os
        from config.settings import GOOGLE_CREDENTIALS_PATH
        
        results = {
            'sqlite': False,
            'google_sheets': False,
            'credentials': False
        }
        
        # Test SQLite
        try:
            db_service = get_database_service()
            next_lp = db_service.get_next_lp()
            results['sqlite'] = True
            results['sqlite_next_lp'] = next_lp
        except Exception as e:
            results['sqlite_error'] = str(e)
        
        # Test credentials file
        if os.path.exists(GOOGLE_CREDENTIALS_PATH):
            results['credentials'] = True
        else:
            results['credentials_error'] = 'Credentials file not found'
        
        # Test Google Sheets
        try:
            backup_service = get_backup_service()
            service = backup_service.get_sheets_service()
            results['google_sheets'] = True
        except Exception as e:
            results['google_sheets_error'] = str(e)
        
        success = all([results['sqlite'], results['google_sheets'], results['credentials']])
        
        return jsonify({
            'success': success,
            'timestamp': datetime.now().isoformat(),
            'tests': results
        })
        
    except Exception as e:
        logger.error(f"❌ Connection test error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500