# 🔑 API CONFIGURATION - Fakturnik

## OpenAI API Configuration

### API Key (Aktywny)
```
OPENAI_API_KEY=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
```

### Konfiguracja w .env
```bash
# OpenAI API Configuration
OPENAI_API_KEY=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
```

### Użycie w kodzie
- **Plik**: `services/openai_service.py`
- **Funkcja**: `analyze_invoice_with_ai()`
- **Model**: `gpt-4o-mini` (ekonomiczny, szybki)
- **Fallback**: Mock data jeśli API niedostępne

### Źródło klucza
- Znaleziony w archiwum: `/Users/mafinus/Documents/Fakturnik/Fakturnik aktualny/CLAUDE_INSTRUCTIONS.md`
- Dodany: 2025-08-03
- Status: ✅ Aktywny

### Backup lokalizacje
1. `/Users/mafinus/Documents/Fakturnik/Fakturnik aktualny/.env`
2. `/Users/mafinus/Documents/Fakturnik/Fakturnik aktualny/API_CONFIGURATION.md` (ten plik)
3. Archiwum: `CLAUDE_INSTRUCTIONS.md` (dla przyszłości)

---
*Zapisano: 2025-08-03 - dla przyszłych sesji*