# M-AI — Military-AI (wersja bezpłatna)

Edukacyjny panel łączący publiczne dane o państwach, gospodarce i obronności, wyszukiwanie spółek, wykresy historyczne oraz wyszukiwarkę internetową. Aplikacja nie wymaga płatnych kluczy API.

## Źródła i ograniczenia
- **Państwa i gospodarka:** World Bank Open Data API (`https://api.worldbank.org/v2/country`).
- **Wydatki wojskowe:** World Bank WDI, dane pochodzące z bazy SIPRI; rok obserwacji jest wyświetlany w panelu.
- **Personel wojskowy:** World Bank WDI / The Military Balance (IISS). Dostępna seria kończy się na 2020 r.; nie należy traktować jej jako aktualnego stanu.
- **Katalog spółek:** publiczny plik SEC Company Tickers Exchange — obejmuje spółki raportujące w USA, nie wszystkie firmy świata.
- **Wykresy:** aplikacja próbuje pobrać dzienną historię ze Stooq, a w razie braku danych z Yahoo Finance. To źródła zewnętrzne, mogą ograniczać zapytania; notowania na żywo nie są gwarantowane.
- **Internet:** DuckDuckGo HTML/Lite, a w razie niepowodzenia Bing RSS. Aplikacja pokazuje linki i krótkie fragmenty wyników; nie jest to odpowiedź generowana przez model AI.

## Część militarna
Panel pokazuje zagregowane dane publiczne: wydatki obronne, udział wydatków w PKB, personel wojskowy (z oznaczeniem roku) i ogólne obszary działalności sił zbrojnych. Nie dopisuje niepotwierdzonych liczb ani nie przedstawia starych obserwacji jako danych bieżących. Brak danych w źródle nie oznacza zera.

## Konta i historia
Rejestracja i logowanie używają PBKDF2-HMAC-SHA256 z losową solą. Historia jest przypisana do konta. Baza działa w SQLite (`mai.sqlite3`).

**Ważne:** bezpłatny hosting Render ma nietrwały system plików. Na darmowym planie konta i historia mogą zniknąć po restarcie lub wdrożeniu. Trwałość wymaga zewnętrznej bazy z darmowym limitem lub hostingu z trwałym dyskiem; dostępność darmowych planów może się zmieniać.

## Wdrożenie
1. Wgraj `app.py`, `render.yaml`, `requirements.txt` i `README.md` do repozytorium GitHub, zastępując stare pliki.
2. Render automatycznie wykona ponowne wdrożenie.
3. Nie dodawaj `MARKETSTACK_API_KEY` ani `BRAVE_API_KEY` — ta wersja ich nie używa.

## Lokalnie
Uruchom `python app.py` i otwórz `http://127.0.0.1:8000`.
