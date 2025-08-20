# 🚀 FAKTURNIK v1.45 - Clean Architecture Edition

## 🎯 OPIS SYSTEMU

Czysta, uporządkowana wersja systemu Fakturnik z architekturą blueprint. System zawiera tylko rzeczywiście używane moduły i komponenty.

## 🔧 KLUCZOWE MODUŁY (DZIAŁAJĄCE)

### ✅ Podstawowe funkcjonalności:
- **📤 Upload faktur** - Główny system upload'u i przetwarzania faktur
- **📁 Dropzone** - Automatyczne przetwarzanie z obserwowanego folderu
- **📊 Tabela zaawansowana** - Zaawansowana tabela z filtrami i eksportem
- **🤖 Baza AI** - System sztucznej inteligencji i parser'a
- **🔐 System autoryzacji** - Pełny system logowania i uprawnień

### 🔄 Moduły do weryfikacji:
- **💰 Bilanse** - System rozliczeń (wymaga sprawdzenia)
- **🏢 Lokale** - Zarządzanie lokalizacjami (wymaga sprawdzenia)

## 📁 STRUKTURA KATALOGÓW

```
Fakturnik-v1.45-clean/
├── app.py                 # Główna aplikacja Flask
├── requirements.txt       # Zależności Python
├── README.md             # Ta dokumentacja
├── config/               # Konfiguracja systemu
│   ├── __init__.py
│   ├── settings.py       # Główne ustawienia
│   └── brand.py          # Branding i kolory
├── auth/                 # System autoryzacji
│   ├── __init__.py
│   ├── auth_manager.py   # Manager autoryzacji
│   └── auth_routes.py    # Routes logowania
├── services/             # Logika biznesowa
│   ├── __init__.py
│   ├── google_drive.py   # Integracja Google Drive
│   ├── google_sheets.py  # Integracja Google Sheets
│   ├── openai_service.py # Integracja OpenAI
│   ├── dropzone_manager.py # Manager dropzone
│   ├── universal_parser.py # Parser AI
│   ├── system_memory.py  # Pamięć systemowa
│   └── ...              # Inne services
├── blueprints/           # Moduły Blueprint
│   ├── __init__.py
│   ├── main.py          # Główne endpointy
│   ├── manage.py        # Panel zarządzania
│   ├── dropzone_api.py  # API Dropzone
│   ├── editor.py        # Edytor faktur
│   ├── tabela_zaawansowana.py # Tabela
│   ├── baza_ai.py       # Dashboard AI
│   └── ...              # Inne blueprinty
├── templates/            # Szablony HTML
│   ├── base.html        # Szablon bazowy
│   ├── upload.html      # Strona upload
│   ├── dashboard.html   # Dashboard
│   ├── auth/            # Szablony auth
│   ├── manage/          # Szablony zarządzania
│   └── ...              # Inne templates
├── static/              # Pliki statyczne
│   ├── style.css        # Style główne
│   ├── script.js        # JavaScript główny
│   ├── css/             # Style CSS
│   ├── js/              # Pliki JavaScript
│   └── ...              # Grafika, fonty
├── processors/          # Procesory dokumentów
│   ├── __init__.py
│   ├── pdf_processor.py # Przetwarzanie PDF
│   ├── invoice_processor.py # Przetwarzanie faktur
│   └── ...              # Inne procesory
├── utils/               # Narzędzia pomocnicze
│   ├── __init__.py
│   ├── file_utils.py    # Narzędzia plikowe
│   └── text_utils.py    # Narzędzia tekstowe
└── data/                # Dane aplikacji
    ├── fakturnik.db     # Baza danych SQLite
    └── users.json       # Plik użytkowników
```

## 🚀 INSTALACJA I URUCHOMIENIE

### 1. Wymagania
```bash
python >= 3.8
pip
```

### 2. Instalacja zależności
```bash
cd Fakturnik-v1.45-clean
pip install -r requirements.txt
```

### 3. Konfiguracja środowiska
- Skopiuj kredencjale Google (google-credentials.json)
- Ustaw zmienne środowiskowe w config/settings.py
- Skonfiguruj OpenAI API key

### 4. Uruchomienie
```bash
python app.py
```

System będzie dostępny na: **http://localhost:5030**

## 🔧 KONFIGURACJA

### Główne pliki konfiguracyjne:
- `config/settings.py` - Ustawienia główne
- `config/brand.py` - Kolory i branding
- `data/users.json` - Użytkownicy systemu

### Kluczowe zmienne środowiskowe:
- `OPENAI_API_KEY` - Klucz API OpenAI
- `GOOGLE_CREDENTIALS` - Ścieżka do kredencjali Google
- `PORT` - Port aplikacji (domyślnie 5030)

## 📊 STAN MODUŁÓW

### ✅ DZIAŁAJĄCE MODUŁY:
1. **Upload System** - Pełni upload i processing faktur
2. **Dropzone Workflow** - Automatyczne przetwarzanie
3. **Advanced Table** - Tabela z filtrami i eksportem
4. **AI Database** - System uczenia i parser
5. **Authentication** - Login/logout/permissions

### ⚠️ MODUŁY DO SPRAWDZENIA:
1. **Billing System** - Wymaga weryfikacji działania
2. **Locations Management** - Status nieznany
3. **Revenue Module** - Wymaga testów

## 🧹 CO ZOSTAŁO USUNIĘTE

- Wszystkie pliki `.backup`
- Duplikaty templates
- Stare wersje plików (z numerami)
- Nieużywane pliki testowe
- Komentarze TODO i stary kod
- Pliki cache (.log, temp)

## 🎯 NASTĘPNE KROKI

1. **Weryfikacja modułów** - Przetestować bilanse i lokale
2. **Testy integracyjne** - Sprawdzić wszystkie workflow
3. **Optymalizacja** - Dalsze oczyszczenie kodu
4. **Dokumentacja** - Rozszerzenie docs

---

**Autor:** SERENA AI Assistant  
**Data utworzenia:** 14 sierpnia 2025  
**Wersja źródłowa:** Fakturnik aktualny (działająca wersja z localhost:5030)  
**Architektura:** Flask + Blueprint + Clean Code