#!/usr/bin/env python3
# Simple server test without Google Sheets dependencies

from flask import Flask, jsonify
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)

@app.route('/test')
def test():
    return jsonify({'status': 'OK', 'message': 'Simple server works'})

@app.route('/api/test/billing')
def test_billing():
    """Simple billing test without Google Sheets"""
    try:
        from services.system_memory import get_system_memory
        memory = get_system_memory()
        ajenci = memory.get_ajenci()
        
        return jsonify({
            'success': True,
            'agents_count': len(ajenci),
            'test': 'Basic billing structure works'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("🧪 Starting simple test server...")
    app.run(host='0.0.0.0', port=5008, debug=True)