# M-AI — Military-AI (wersja bezpłatna)

Edukacyjny panel łączący publiczne dane wojskowe, gospodarcze, giełdowe i wyszukiwanie internetowe. Aplikacja używa standardowej biblioteki Pythona; nie wymaga płatnych kluczy API.

## Źródła i ograniczenia
- **Państwa, gospodarka i zagregowane wskaźniki obronne:** World Bank Open Data API. Rok obserwacji jest podawany przy wskaźnikach.
- **Katalog spółek:** publiczny plik SEC Company Tickers Exchange — obejmuje spółki raportujące w USA, nie wszystkie firmy świata.
- **Wykresy:** Stooq — historyczne notowania dzienne, nie notowania na żywo. Nie każdy ticker będzie dostępny.
- **Internet:** DuckDuckGo HTML Search. Aplikacja pokazuje wyniki i fragmenty stron; nie korzysta z płatnego LLM i nie należy przedstawiać jej jako generatywnego AI.

## Część militarna
Zachowano profil państw, wydatki obronne, udział wydatków w PKB, personel wojskowy i ogólne obszary działalności sił zbrojnych. Dane są zagregowane i publiczne. Nie dopisujemy niepotwierdzonych liczb wyposażenia ani nie przedstawiamy szacunków jako faktów. Jeśli w przyszłości dodawane będą ogólne przybliżone liczebności sprzętu, każda pozycja musi mieć źródło, rok, zakres i oznaczenie niepewności.

## Konta i historia
Rejestracja i logowanie używają PBKDF2-HMAC-SHA256 z losową solą. Historia jest przypisana do konta. Baza działa w SQLite (`mai.sqlite3`).

**Ważne:** bezpłatny hosting Render ma nietrwały system plików. Na darmowym planie konta i historia mogą zniknąć po restarcie lub wdrożeniu. Nie istnieje ustawienie kodu, które zagwarantuje trwałość danych na nietrwałym dysku. Trwałość wymaga zewnętrznej bazy z darmowym limitem lub hostingu z trwałym dyskiem; dostępność darmowych planów może się zmieniać.

## Wdrożenie
1. Wgraj `app.py`, `render.yaml`, `requirements.txt` i `README.md` do repozytorium GitHub, zastępując stare pliki.
2. Render automatycznie wykona ponowne wdrożenie.
3. Nie dodawaj `MARKETSTACK_API_KEY` ani `BRAVE_API_KEY` — ta wersja ich nie używa.

## Lokalnie
`python app.py` i otwórz `http://127.0.0.1:8000`.
