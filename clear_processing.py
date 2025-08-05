from services.dropzone_manager import dropzone_manager
from config.settings import WORKFLOW_PROCESSING_FOLDER_ID

print('🧹 Czyszczenie folderu processing...')

result = dropzone_manager.drive_service.files().list(
    q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents",
    fields='files(id,name)',
    supportsAllDrives=True,
    includeItemsFromAllDrives=True
).execute()

files = result.get('files', [])
print(f'📁 Pliki w processing: {len(files)}')

deleted_count = 0
for f in files:
    try:
        dropzone_manager.drive_service.files().delete(
            fileId=f['id'],
            supportsAllDrives=True
        ).execute()
        print(f"  🗑️ Usunięto: {f['name']}")
        deleted_count += 1
    except Exception as e:
        print(f"  ❌ Błąd: {f['name']}: {e}")

print(f'\n✅ Usunięto {deleted_count} plików z processing')
