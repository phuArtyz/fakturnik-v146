#\!/usr/bin/env python3
"""
Migracja wszystkich importów system_memory na wrapper
"""
import os
import re
import subprocess

# Lista plików do migracji
files_to_migrate = [
    'blueprints/main.py',
    'blueprints/admin_bilanse.py',
    'blueprints/bilanse_indywidualne.py',
    'blueprints/agent_history.py',
    'blueprints/editor.py',
    'blueprints/manage.py',
    'blueprints/bilanse.py',
    'blueprints/przychody.py',
    'blueprints/api_v2.py',
    'blueprints/dropzone_api.py',
    'services/google_sheets.py',
    'services/monthly_balance_calculator.py',
    'services/cost_service.py',
    'services/revenue_service.py',
    'config/settings.py'
]

migrated = []
failed = []

for filepath in files_to_migrate:
    if os.path.exists(filepath):
        try:
            # Backup
            backup_path = f"{filepath}.backup-before-db"
            if not os.path.exists(backup_path):
                subprocess.run(["cp", filepath, backup_path])
            
            # Read file
            with open(filepath, 'r') as f:
                content = f.read()
            
            # Replace imports
            original = content
            content = content.replace(
                'from services.system_memory import system_memory, get_system_memory',
                'from services.system_memory_wrapper import system_memory, get_system_memory'
            )
            content = content.replace(
                'from services.system_memory import get_system_memory',
                'from services.system_memory_wrapper import get_system_memory'
            )
            content = content.replace(
                'from services.system_memory import system_memory',
                'from services.system_memory_wrapper import system_memory'
            )
            
            if content != original:
                # Write back
                with open(filepath, 'w') as f:
                    f.write(content)
                migrated.append(filepath)
                print(f"✅ {filepath}")
            else:
                print(f"⏭️  {filepath} - już zmigrowany lub brak importu")
                
        except Exception as e:
            failed.append((filepath, str(e)))
            print(f"❌ {filepath}: {e}")
    else:
        print(f"⚠️  {filepath} - nie istnieje")

print(f"\n📊 PODSUMOWANIE:")
print(f"✅ Zmigrowano: {len(migrated)} plików")
print(f"❌ Błędy: {len(failed)} plików")

if migrated:
    print(f"\n📝 Pliki do commitu:")
    for f in migrated:
        print(f"  - {f}")
