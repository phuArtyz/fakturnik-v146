#!/usr/bin/env python3
# Quick API test for billing system

import requests
import json

BASE_URL = "http://localhost:5007"

def test_billing_status():
    """Test billing status endpoint"""
    url = f"{BASE_URL}/api/admin/bilanse/status/15.06.25-14.07.25"
    try:
        response = requests.get(url)
        print(f"Status endpoint: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Status test failed: {e}")
        return False

def test_agent_balance():
    """Test single agent balance calculation"""
    agent_id = 113  # Aleksandra Łozińska
    period = "15.06.25-14.07.25"
    url = f"{BASE_URL}/api/bilanse/monthly/{agent_id}/period/{period}"
    
    try:
        response = requests.get(url)
        print(f"Agent balance endpoint: {response.status_code}")
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Agent balance test failed: {e}")
        return False

def test_calculate_all():
    """Test calculate all balances endpoint"""
    period = "15.06.25-14.07.25"
    url = f"{BASE_URL}/api/admin/bilanse/calculate-all/{period}"
    
    try:
        response = requests.get(url)
        print(f"Calculate all endpoint: {response.status_code}")
        data = response.json()
        print(f"Response summary: {data.get('summary', {})}")
        return response.status_code == 200
    except Exception as e:
        print(f"Calculate all test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Billing API endpoints...")
    
    print("\n1. Testing billing status...")
    test_billing_status()
    
    print("\n2. Testing single agent balance...")
    test_agent_balance()
    
    print("\n3. Testing calculate all balances...")
    test_calculate_all()
    
    print("\n✅ Tests completed!")