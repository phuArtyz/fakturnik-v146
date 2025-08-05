from services.dropzone_manager import dropzone_manager
from config.settings import WORKFLOW_INBOX_FOLDER_ID
import time

print('🧹 Prawdziwe czyszczenie inbox...')

# Pobierz wszystkie pliki z inbox  
result = dropzone_manager.drive_service.files().list(
    q=f"'{WORKFLOW_INBOX_FOLDER_ID}' in parents",
    fields='files(id,name)',
    supportsAllDrives=True,
    includeItemsFromAllDrives=True,
    pageSize=50
).execute()

files = result.get('files', [])
print(f'📁 Znaleziono {len(files)} plików w inbox')

# Zostawmy tylko 3 testowe
keep_files = ['11109_08_2025_UP.pdf', '18493_08_2025_UL.pdf', 'ARTYZ-Sp-z-o-o_1-08-2025_2025-08-01.pdf']
kept_count = 0
deleted_count = 0

for f in files:
    filename = f['name']
    file_id = f['id']
    
    # Sprawdź czy to plik do zachowania
    should_keep = filename in keep_files and kept_count < 3
    
    if should_keep:
        print(f"  ✅ Zachowano: {filename}")
        kept_count += 1
        # Usuń z listy żeby nie zachować duplikatów
        keep_files.remove(filename)
    else:
        try:
            dropzone_manager.drive_service.files().delete(
                fileId=file_id,
                supportsAllDrives=True
            ).execute()
            print(f"  🗑️ Usunięto: {filename}")
            deleted_count += 1
            time.sleep(0.1)  # Delay żeby nie przeciążyć API
        except Exception as e:
            print(f"  ❌ Błąd usuwania {filename}: {e}")

print(f'\n✅ Zachowano: {kept_count}, Usunięto: {deleted_count}')
