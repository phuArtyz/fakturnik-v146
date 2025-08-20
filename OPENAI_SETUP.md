# OpenAI Integration Setup dla Fakturnik v1.5

## Instalacja i Konfiguracja OpenAI Vision API

### 1. Instalacja pakietów

```bash
pip install openai
pip install Pillow  # dla przetwarzania obrazów
pip install PyMuPDF  # dla obsługi PDF
```

### 2. Konfiguracja API Key

#### Opcja A: Zmienna środowiskowa
```bash
export OPENAI_API_KEY="sk-proj-your-api-key-here"
```

#### Opcja B: Plik .env
Utwórz plik `.env` w głównym katalogu projektu:
```
OPENAI_API_KEY=sk-proj-your-api-key-here
```

### 3. Otrzymanie API Key

1. Idź do [OpenAI Platform](https://platform.openai.com/)
2. Zaloguj się lub utwórz konto
3. Przejdź do sekcji "API Keys"
4. Kliknij "Create new secret key"
5. Skopiuj klucz i zapisz bezpiecznie

### 4. Cennik (orientacyjny)

**GPT-4o-mini** (używany do analizy tekstu):
- Input: $0.15 / 1M tokenów
- Output: $0.60 / 1M tokenów

**GPT-4-Vision-Preview** (używany do OCR):
- Input: $10.00 / 1M tokenów
- Output: $30.00 / 1M tokenów
- Obrazy: $0.00765 na obraz (1024x1024)

**Szacunkowe koszty dla 1000 faktur miesięcznie:**
- OCR (Vision): ~$5-8 USD
- Analiza tekstu: ~$1-2 USD
- **Razem: ~$6-10 USD/miesiąc**

### 5. Zalety OpenAI Vision API vs Tesseract

#### OpenAI Vision API ✅
- **Dokładność**: 95%+ dla polskich faktur
- **Strukturyzacja**: Automatyczne wyodrębnianie pól
- **Język polski**: Natywne wsparcie
- **Pisma ręcznego**: Bardzo dobre rozpoznawanie
- **PDF wielostronicowe**: Pełne wsparcie
- **Zero konfiguracji**: Działa od razu

#### Tesseract ❌
- **Dokładność**: 70-80% dla polskich faktur
- **Wymagana konfiguracja**: Słowniki, trenowanie
- **Pisma ręcznego**: Słabe rozpoznawanie
- **Strukturizacja**: Wymaga dodatkowej logiki
- **Konserwacja**: Wymaga aktualizacji i tuning

### 6. Funkcje dostępne

#### OpenAI OCR Service
```python
from backend.services.openai_ocr_service import OpenAIOCRService

ocr = OpenAIOCRService()
result = ocr.extract_text("faktura.pdf")

# Zwraca:
{
    "engine": "openai-vision",
    "text": "pełny tekst faktury...",
    "confidence": 92,
    "structured_data": {
        "invoice_number": "FV/2025/001",
        "contractor_name": "Example Sp. z o.o.",
        "amount_gross": 1500.00,
        # ... więcej pól
    }
}
```

#### AI Analysis Service
```python
from backend.services.ai_service import AIService

ai = AIService()
analysis = await ai.analyze_invoice_text(extracted_text)

# Zwraca:
{
    "fields": {...},
    "suggestions": {
        "category_hints": ["biuro", "usługi"],
        "payment_urgency": "medium"
    },
    "confidence": 94
}
```

### 7. Fallback System

System automatycznie przełącza się na fallback jeśli:
- Brak OPENAI_API_KEY
- Błąd API OpenAI
- Brak internetu

Fallback używa:
1. Tesseract (jeśli dostępny)
2. Demo mode (dla testów)

### 8. Testowanie

```bash
# Uruchom demo server
python3 demo_server.py

# Sprawdź status OCR
curl http://localhost:8000/api/test/ocr/status

# Test przetwarzania
curl -X POST http://localhost:8000/api/ai/process/complete \
  -F "file=@test_invoice.pdf"
```

### 9. Monitoring użycia

OpenAI Platform udostępnia:
- Dashboard użycia API
- Limity költowmn miesięczne
- Alerty bei przekroczeniu kosztów
- Szczegółowe logi requestów

### 10. Security Best Practices

- **Nigdy nie commituj** API key do repozytorium
- Używaj zmiennych środowiskowych
- Ustaw limity costs na koncie OpenAI
- Regularnie rotuj API keys
- Monitoruj nietypowe użycie

### 11. Problemy i rozwiązania

#### "OpenAI API key not found"
```bash
export OPENAI_API_KEY="your-key-here"
# lub dodaj do ~/.bashrc
```

#### "Rate limit exceeded"
- Zmniejsz liczbę równoczesnych requestów
- Dodaj retry z exponential backoff
- Rozważ upgrade planu OpenAI

#### "Token limit exceeded"
- Ogranicz długość tekstu do 3000 znaków
- Dziel długie dokumenty na strony

### 12. Migracja z Tesseract

1. **Backup obecnych danych**
2. **Zainstaluj OpenAI integration**
3. **Test na próbnych fakturach**
4. **Porównaj jakość wyników**
5. **Stopniowo przełącz produkcję**

### 13. Monitoring jakości

System automatycznie loguje:
- Czas przetwarzania
- Confidence score
- Liczba wyodrębnionych pól
- Błędy i fallbacks

Miesięczne raporty jakości dostępne w dashboard.