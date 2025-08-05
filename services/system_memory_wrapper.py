#\!/usr/bin/env python3
"""
Wrapper dla stopniowej migracji z JSON na DB
"""
import os
from services.system_memory_db import SystemMemoryDB

# Sprawdź czy używamy nowej bazy
USE_DATABASE = os.environ.get('USE_DATABASE', 'true').lower() == 'true'

if USE_DATABASE:
    # Używaj bazy danych
    from services.system_memory_db import system_memory_db as system_memory
    print("🗄️ SystemMemory: Using DATABASE version")
else:
    # Używaj starego JSON
    from services.system_memory import system_memory
    print("📄 SystemMemory: Using JSON version")

# Export dla kompatybilności
__all__ = ['system_memory']

# Funkcja pomocnicza dla kompatybilności
def get_system_memory():
    """Pobierz instancję system memory"""
    return system_memory

# Funkcja reload dla kompatybilności
def reload_system_memory():
    """Placeholder - w bazie danych nie trzeba reload"""
    print("🔄 reload_system_memory called - data already in database")
    return True
