from services.dropzone_manager import dropzone_manager
from config.settings import WORKFLOW_INBOX_FOLDER_ID

# Pobierz wszystkie pliki z inbox
result = dropzone_manager.drive_service.files().list(
    q=f"'{WORKFLOW_INBOX_FOLDER_ID}' in parents",
    fields='files(id,name)',
    supportsAllDrives=True,
    includeItemsFromAllDrives=True
).execute()

files = result.get('files', [])
print(f'📁 Znaleziono {len(files)} plików w inbox')

# Wybierz unikalne pliki do testów
test_files = [
    '11109_08_2025_UP.pdf',
    '18493_08_2025_UL.pdf',  
    'ARTYZ-Sp-z-o-o_1-08-2025_2025-08-01.pdf',
    'DigitalOcean Invoice 2025 Jul (7737843-521835522).pdf'
]

kept_ids = []
for f in files:
    # Zachowaj tylko pliki testowe (pierwsze wystąpienie)
    if f['name'] in test_files and f['name'] not in [files[i]['name'] for i in range(files.index(f)) if i < files.index(f)]:
        kept_ids.append(f['id'])
        print(f"  ✅ Zachowano: {f['name']}")
    else:
        # Usuń duplikaty i inne pliki
        try:
            dropzone_manager.drive_service.files().delete(
                fileId=f['id'],
                supportsAllDrives=True
            ).execute()
            print(f"  🗑️ Usunięto: {f['name']}")
        except:
            print(f"  ❌ Nie udało się usunąć: {f['name']}")

print(f'\n✅ Pozostawiono {len(kept_ids)} plików testowych')
