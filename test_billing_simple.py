#!/usr/bin/env python3
# Test billing system without Google Sheets

from flask import Flask, jsonify, render_template, request
import sys
import os
import json

# Add current directory to path  
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__)

@app.route('/admin/bilanse')
def admin_dashboard():
    """Simple admin dashboard"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Test Billing Dashboard</title>
        <style>
            body { font-family: Arial, sans-serif; padding: 20px; }
            button { padding: 10px 20px; margin: 10px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; }
            table { border-collapse: collapse; width: 100%; margin-top: 20px; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #f2f2f2; }
            .amount { text-align: right; font-weight: bold; }
            .positive { color: green; }
            .negative { color: red; }
        </style>
    </head>
    <body>
        <h1>🧪 Test Billing Dashboard</h1>
        <div>
            <input type="text" id="period" value="15.06.25-14.07.25" placeholder="Period">
            <button onclick="calculateAll()">Calculate Balances</button>
        </div>
        
        <div id="results"></div>
        
        <script>
        function calculateAll() {
            const period = document.getElementById('period').value;
            fetch(`/api/test/calculate-all/${period}`)
                .then(response => response.json())
                .then(data => {
                    displayResults(data);
                })
                .catch(error => {
                    document.getElementById('results').innerHTML = `<p style="color: red;">Error: ${error.message}</p>`;
                });
        }
        
        function displayResults(data) {
            if (!data.success) {
                document.getElementById('results').innerHTML = `<p style="color: red;">Error: ${data.error}</p>`;
                return;
            }
            
            let html = `
                <h3>Results for ${data.period}</h3>
                <p>Agents processed: ${data.agents.length}</p>
                <table>
                    <thead>
                        <tr>
                            <th>Agent</th>
                            <th>Business Units</th>
                            <th>Billing Mode</th>
                            <th>Revenues</th>
                            <th>Costs</th>
                            <th>Balance</th>
                        </tr>
                    </thead>
                    <tbody>
            `;
            
            data.agents.forEach(agent => {
                const balanceClass = agent.balance > 0 ? 'positive' : agent.balance < 0 ? 'negative' : '';
                html += `
                    <tr>
                        <td>${agent.name}</td>
                        <td>${agent.business_units}</td>
                        <td>${agent.billing_mode}</td>
                        <td class="amount">${agent.revenues.toFixed(2)} zł</td>
                        <td class="amount">${agent.costs.toFixed(2)} zł</td>
                        <td class="amount ${balanceClass}">${agent.balance.toFixed(2)} zł</td>
                    </tr>
                `;
            });
            
            html += '</tbody></table>';
            document.getElementById('results').innerHTML = html;
        }
        </script>
    </body>
    </html>
    '''

@app.route('/api/test/calculate-all/<period>')
def calculate_all_simple(period):
    """Simple billing calculation without Google Sheets"""
    try:
        from services.system_memory import get_system_memory
        memory = get_system_memory()
        ajenci = memory.get_ajenci()
        
        results = []
        
        for agent in ajenci:
            if not agent.get('active', True):
                continue
                
            # Mock calculation - dla testu
            business_units = len(agent.get('businessUnits', []))
            mock_revenues = business_units * 5000  # 5000 per business unit
            mock_costs = business_units * 2000     # 2000 per business unit
            balance = mock_revenues - mock_costs
            
            results.append({
                'name': f"{agent['firstName']} {agent['lastName']}",
                'business_units': business_units,
                'billing_mode': agent.get('billingMode', 'separate'),
                'revenues': mock_revenues,
                'costs': mock_costs,
                'balance': balance
            })
        
        return jsonify({
            'success': True,
            'period': period,
            'agents': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("🧪 Starting simple billing test server on port 5009...")
    app.run(host='0.0.0.0', port=5009, debug=True)