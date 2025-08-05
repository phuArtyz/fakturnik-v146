from services.dropzone_manager import dropzone_manager
from config.settings import WORKFLOW_PROCESSING_FOLDER_ID
import time

print('🗑️ Forsowane usuwanie plików z processing...')

result = dropzone_manager.drive_service.files().list(
    q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents and trashed=false",
    fields='files(id,name)',
    supportsAllDrives=True,
    includeItemsFromAllDrives=True
).execute()

files = result.get('files', [])
print(f'📁 Pliki do usunięcia: {len(files)}')

success_count = 0
for f in files:
    try:
        # Force delete using fileId directly
        dropzone_manager.drive_service.files().delete(
            fileId=f['id'],
            supportsAllDrives=True
        ).execute()
        print(f"  ✅ Usunięto: {f['name']}")
        success_count += 1
        time.sleep(0.2)  # Prevent rate limiting
    except Exception as e:
        print(f"  ❌ Błąd: {f['name']}: {str(e)[:100]}...")

print(f'\n✅ Usunięto {success_count} z {len(files)} plików')
