# ZNALEZIONE ENDPOINTY API

## Tabela Zaawansowana
- **Endpoint**: `/api/v2/invoices` (nie `/api/tabela-zaawansowana/dane`)
- **Plik JS**: `static/js/tabela_zaawansowana.js`
- **Linia**: 120 - `fetch(/api/v2/invoices?${params.toString()})`
- **Blueprint**: `blueprints/api_v2.py`

## Problem z kwotami
Aplikacja używa `/api/v2/invoices` endpoint z api_v2.py blueprint.
Trzeba sprawdzić jak ten endpoint zwraca dane i czy formatuje kwoty.

## Lokalizacja w kodzie:
```javascript
// static/js/tabela_zaawansowana.js:120
const response = await fetch(`/api/v2/invoices?${params.toString()}`, {
    method: 'GET',
    credentials: 'same-origin',
    headers: {
        'Content-Type': 'application/json',
    }
});
```

## Następne kroki:
1. Sprawdź blueprints/api_v2.py endpoint `/api/v2/invoices`
2. Zobacz jak formatuje kwoty z bazy SQLite
3. Popraw formatowanie jeśli potrzeba