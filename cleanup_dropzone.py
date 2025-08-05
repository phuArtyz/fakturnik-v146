from services.dropzone_manager import dropzone_manager
from config.settings import (
    WORKFLOW_INBOX_FOLDER_ID, WORKFLOW_PROCESSING_FOLDER_ID,
    WORKFLOW_PROCESSED_FOLDER_ID, WORKFLOW_ERRORS_FOLDER_ID
)

print('🧹 Czyszczenie folderów dropzone...')

# 1. Przenieś wszystko z processing z powrotem do inbox
result = dropzone_manager.drive_service.files().list(
    q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents",
    fields='files(id,name)',
    supportsAllDrives=True,
    includeItemsFromAllDrives=True
).execute()

processing_files = result.get('files', [])
print(f'\n📁 Pliki w processing: {len(processing_files)}')

for f in processing_files:
    if dropzone_manager.move_file_to_folder(f['id'], WORKFLOW_INBOX_FOLDER_ID):
        print(f"  ✅ {f['name']} -> inbox")
    else:
        print(f"  ❌ Nie udało się przenieść {f['name']}")

# 2. Przenieś wszystko z errors z powrotem do inbox
result = dropzone_manager.drive_service.files().list(
    q=f"'{WORKFLOW_ERRORS_FOLDER_ID}' in parents",
    fields='files(id,name)',
    supportsAllDrives=True,
    includeItemsFromAllDrives=True
).execute()

error_files = result.get('files', [])
print(f'\n📁 Pliki w errors: {len(error_files)}')

for f in error_files:
    if dropzone_manager.move_file_to_folder(f['id'], WORKFLOW_INBOX_FOLDER_ID):
        print(f"  ✅ {f['name']} -> inbox")

# 3. Wyczyść processed folder (usuń wszystko)
result = dropzone_manager.drive_service.files().list(
    q=f"'{WORKFLOW_PROCESSED_FOLDER_ID}' in parents",
    fields='files(id,name)',
    supportsAllDrives=True,
    includeItemsFromAllDrives=True
).execute()

processed_files = result.get('files', [])
print(f'\n📁 Pliki w processed: {len(processed_files)}')

for f in processed_files:
    try:
        dropzone_manager.drive_service.files().delete(
            fileId=f['id'],
            supportsAllDrives=True
        ).execute()
        print(f"  🗑️ Usunięto {f['name']}")
    except:
        print(f"  ❌ Nie udało się usunąć {f['name']}")

print('\n✅ Czyszczenie zakończone\!')
