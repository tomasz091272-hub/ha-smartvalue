# SmartValue dla Home Assistant (tylko odczyt)

Mała integracja pokazująca w Home Assistant dane falownika widocznego w aplikacji **SmartValue** (chmura ValueClouds, protokół 6422).

- Tylko odczytuje dane. Nie ma żadnej funkcji zmiany ustawień falownika.
- Łączy się wyłącznie z `https://api.valueclouds.com`. Nie łączy się z modułem WiFi falownika.
- Login i hasło wpisuje się w Home Assistant. Do chmury trafia skrót hasła, tak jak w aplikacji.

## Instalacja

1. HACS: dodaj to repozytorium jako własne, kategoria **Integration**, i pobierz integrację.
2. Uruchom ponownie Home Assistant.
3. Ustawienia → Urządzenia i usługi → Dodaj integrację → **SmartValue**.
4. Wpisz login i hasło z aplikacji oraz PN i SN urządzenia (widoczne w szczegółach urządzenia). Kod 6422 i adres 4 są wpisane domyślnie.

Projekt nieoficjalny, niezwiązany z firmą Eybond.
