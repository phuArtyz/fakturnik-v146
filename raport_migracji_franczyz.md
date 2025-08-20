# 📊 RAPORT ANALIZY FRANCZYZ ARTYZ

**Data:** 2025-08-17  
**Status obecny:** 21 ajentów w systemie, 38 franczyz w panelu Artyz

## 🎯 GŁÓWNE WNIOSKI

### ✅ DOPASOWANIA ZNALEZIONE
Franczyzy, które już są w systemie jako ajenci:

| Franczyza (Panel Artyz) | Agent (System) | Status |
|---|---|---|
| Weronika Bury | Weronika Bury | ✅ Identyczna |
| Saxofonova Marta Kijek | Marta Kijek | ✅ Dopasowanie |
| DyluSound Marcin Dylus | Magdalena Dylus | ⚠️ Różne imiona |
| Szkoła Muzyki Adam Pęczyński | Adam Pęczyński TEST | ✅ Dopasowanie |
| Szkoła Muzyki Agata Porczak | Agata Porczak | ✅ Dopasowanie |
| Szkoła Muzyki Aleksandra Wrotyńska | Aleksandra Wrotyńska | ✅ Dopasowanie |
| Szkoła Muzyki Aleksandra Łozińska | Aleksandra Łozińska | ✅ Dopasowanie |
| Szkoła Muzyki Alicja Podgórska-Baran | Alicja Podgórska - Baran | ✅ Dopasowanie |
| Studio Muzyki APvJ Anna Pankowska | Anna Pankowska vel Jankowska | ✅ Dopasowanie |
| Szkoła Muzyki Julia Anuszewska | Julia Anuszewska | ✅ Dopasowanie |
| Szkoła Muzyki Katarzyna Starosta | Katarzyna Starosta | ✅ Dopasowanie |
| Soprano Klaudia Kosik | Klaudia Kosik | ✅ Dopasowanie |
| Szkoła Muzyki Mateusz Głogowski | Mateusz Głogowski | ✅ Dopasowanie |
| Szkoła Muzyki Piotr Sikora | Piotr Sikora | ✅ Dopasowanie |
| Szkoła Muzyki Sara Kwiecień | Sara Kwiecień | ✅ Dopasowanie |
| Szkoła Muzyki Zuzanna Kosek-Giłka | Zuzanna Kosek-Giłka | ✅ Dopasowanie |

### 🆕 NOWI AJENCI DO DODANIA
Franczyzy, których nie ma w systemie:

1. **Artyz sp z o.o.** (Szczecin, Pomorzany) - 508016288
2. **EUROMUSIC Ryszard Wiercimak** (Szczecin, Centrum) - 727778660
3. **Liam Lech Furdyna Piano Studio** (Warszawa, Praga Południe) - 579072975
4. **Szkoła Muzyki Gabriela Kalinowska** (Zabrze) - 111222333
5. **Szkoła Muzyki Jana Dolgert** (Warszawa) - 570397899
6. **Szkoła Muzyki Julia Chętka** (Gdańsk, Wrzeszcz) - 797515013
7. **Szkoła Muzyki Magdalena Białecka** (Olsztyn) - 515570998
8. **Szkoła Muzyki Magdalena Dylus** (Katowice) - 511565144
9. **Szkoła Muzyki Małgorzata Starosta** (Poznań, Wilda) - 533187074
10. **Szkoła Muzyki Paulina Boreczko-Bura** (Białystok) - 507105807
11. **Szkoła Muzyki Simona Monte** (Wrocław) - 724751249
12. **Szkoła Muzyki Wioletta Liber** (Kraków, Bieńczyce) - 734151082
13. **Wioletta Wiercimak** (Szczecin, Centrum) - 727778660

### ⚠️ PROBLEMATYCZNE WPISY
Franczyzy z niepełnymi lub podejrzanymi danymi:

1. **Noigi Tara** - telefon: 123123123 (fałszywy)
2. **Szkoła Muzyki Kosik Klaudia** - telefon: 123123123 (fałszywy) 
3. **ZŁY Artyz Marta Gargała** - oznaczona jako "ZŁA"
4. **Cztery Pory Roku / Piąta Pora Roku** - możliwe duplikaty

### 🔍 DUPLIKATY LOKALIZACJI
Adam Pęczyński ma 2 lokalizacje:
- Bydgoszcz, Wschód (Fordońska 199)
- Bydgoszcz, Jary (Huzarska 6a)

## 📋 PLAN MIGRACJI

### FAZA 1: Uzupełnienie danych istniejących ajentów
Dla **16 dopasowanych ajentów** dodać:
- ✉️ Adres e-mail
- 📞 Numer telefonu  
- 🏠 Zaktualizowany adres

### FAZA 2: Dodanie nowych ajentów
Utworzyć **13 nowych ajentów** z pełnymi danymi:
- Imię i nazwisko
- E-mail i telefon
- Business unit z adresem
- Lokalizacja z odpowiedną liczbą sal

### FAZA 3: Weryfikacja i czyszczenie
- ❌ Pominąć wpisy z telefonami 123123123
- ❌ Pominąć wpisy oznaczone jako "ZŁE"
- ✅ Sprawdzić duplikaty lokalizacji

## 🔧 IMPLEMENTACJA

### Opcja A: Automatyczna migracja
```python
# Skrypt automatycznej migracji z walidacją
python3 migrate_franczyzy.py --dry-run  # Test
python3 migrate_franczyzy.py --execute  # Wykonanie
```

### Opcja B: Migracja manualna
1. Export danych do CSV
2. Przegląd i korekta przez użytkownika
3. Import zatwierdzonych danych

## ⚡ REKOMENDACJA

Sugeruję **Opcję A** z etapowością:
1. **Test run** - sprawdzenie bez zmian
2. **Uzupełnienie istniejących** - aktualizacja e-maili i telefonów
3. **Dodanie nowych** - po weryfikacji przez użytkownika
4. **Walidacja końcowa** - sprawdzenie spójności

Czy chcesz żebym przygotował skrypt migracji?