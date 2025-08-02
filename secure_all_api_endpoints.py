#!/usr/bin/env python3
"""
Mass security fix - add authorization to all API endpoints
Secure all unprotected routes in api_v2.py and other blueprints
"""

import re
import os

def add_auth_check_to_endpoint(file_path, function_name, route_line_num):
    """Add authorization check to a specific endpoint"""
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Find the function definition
    func_start = None
    for i, line in enumerate(lines):
        if f'def {function_name}(' in line:
            func_start = i
            break
    
    if func_start is None:
        print(f"❌ Function {function_name} not found")
        return False
    
    # Check if already has auth check
    for i in range(func_start, min(func_start + 10, len(lines))):
        if 'g.get(\'user\')' in lines[i] or 'Brak autoryzacji' in lines[i]:
            print(f"✅ {function_name} already secured")
            return False
    
    # Find where to insert auth check (after try: or start of function)
    insert_pos = func_start + 1
    
    # Skip docstring and try statement
    while insert_pos < len(lines) and (lines[insert_pos].strip().startswith('"""') or 
                                       lines[insert_pos].strip().startswith('try:') or
                                       lines[insert_pos].strip() == ''):
        insert_pos += 1
        if 'try:' in lines[insert_pos - 1]:
            break
    
    # Add auth check
    indent = '        '  # 8 spaces for inside try block
    auth_code = [
        f"{indent}from flask import g\n",
        f"{indent}if not g.get('user'):\n",
        f"{indent}    return jsonify({{'error': 'Brak autoryzacji'}}), 401\n",
        f"{indent}    \n"
    ]
    
    # Insert the auth code
    for i, code_line in enumerate(auth_code):
        lines.insert(insert_pos + i, code_line)
    
    # Write back to file
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)
    
    print(f"🔐 Secured {function_name}")
    return True

def find_unsecured_endpoints(file_path):
    """Find all API endpoints that need securing"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find all route decorators and their functions
    route_pattern = r'@\w+_bp\.route\([\'"]([^\'"]+)[\'"].*?\)\s*\ndef\s+(\w+)\('
    matches = re.findall(route_pattern, content, re.MULTILINE | re.DOTALL)
    
    endpoints_to_secure = []
    
    for route, func_name in matches:
        # Skip health check and demo endpoints
        if func_name in ['health_check', 'table_demo']:
            continue
            
        # Check if function has auth check
        func_pattern = rf'def {func_name}\(.*?\):'
        func_match = re.search(func_pattern, content)
        if func_match:
            func_start = func_match.start()
            # Look for auth check in next 500 characters
            func_snippet = content[func_start:func_start + 500]
            
            if "g.get('user')" not in func_snippet and "Brak autoryzacji" not in func_snippet:
                endpoints_to_secure.append((route, func_name))
    
    return endpoints_to_secure

def secure_api_file(file_path):
    """Secure all endpoints in a file"""
    print(f"\n🔍 Analyzing {file_path}")
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return
    
    unsecured = find_unsecured_endpoints(file_path)
    
    if not unsecured:
        print("✅ All endpoints already secured")
        return
    
    print(f"🚨 Found {len(unsecured)} unsecured endpoints:")
    for route, func in unsecured:
        print(f"   - {route} ({func})")
    
    # Add auth to each endpoint
    secured_count = 0
    for route, func_name in unsecured:
        if add_auth_check_to_endpoint(file_path, func_name, 0):
            secured_count += 1
    
    print(f"🔐 Secured {secured_count} endpoints in {file_path}")

def main():
    """Main security patching function"""
    print("🛡️ MASS API SECURITY PATCH")
    print("=" * 50)
    
    # Files to secure
    files_to_secure = [
        'blueprints/api_v2.py',
        'blueprints/ajenci.py', 
        'blueprints/admin_bilanse.py',
        'blueprints/bilanse_indywidualne.py',
        'blueprints/przychody.py',
        'blueprints/lokale.py',
        'blueprints/baza_ai.py'
    ]
    
    total_secured = 0
    
    for file_path in files_to_secure:
        if os.path.exists(file_path):
            secure_api_file(file_path)
        else:
            print(f"⚠️ File not found: {file_path}")
    
    print(f"\n🎉 Security patch completed!")
    print("📋 Remember to test all endpoints after this change")

if __name__ == '__main__':
    main()