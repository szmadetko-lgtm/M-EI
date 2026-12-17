# Military and Economy Informations

Edukacyjna aplikacja webowa w Pythonie, korzystająca z publicznych źródeł danych. Projekt nie wymaga płatnych bibliotek Python ani klucza API do podstawowych funkcji. Główna aplikacja pozostaje w `app.py` i korzysta z SQLite.

## Uruchomienie lokalne

```bash
pip install -r requirements.txt
python app.py
```

Następnie otwórz `http://localhost:8000`.

## Co zawiera ta wersja

- **Osobne widoki w jednej stronie:** panel główny, profil państwa, gospodarka, giełda, waluty, Counter, AI Studio, historia i asystent. Nawigacja przełącza widoki bez otwierania osobnych witryn.
- **Okna szczegółów:** wybrana spółka otwiera się w oknie modalnym na stronie. Ustawienia profilu otwierają się ikoną koła zębatego w górnym pasku.
- **Porównanie państw:** dwa pola z podpowiedziami nazw krajów; można wpisać nazwę lub wybrać podpowiedź. Zestawienie obejmuje wskaźniki gospodarcze i zagregowane dane obronne, pokazuje rok obserwacji i jawnie oznacza braki danych. Wskaźniki o wartości 0 nie są pomijane.
- **Gospodarka:** wskaźniki makroekonomiczne World Bank z rokiem obserwacji.
- **Giełda:** wyszukiwanie spółek przez publiczne źródła, dzienne wykresy Stooq/Yahoo Finance z poprawioną skalą osi, czytelnym trendem, datami, podświetleniem punktu pod kursorem i automatycznym dopasowaniem do rozmiaru panelu; cena zamknięcia i data ostatniej obserwacji.
- **Wzrosty i spadki akcji:** Yahoo Finance public screener, a przy jego niedostępności rozszerzony koszyk międzynarodowych spółek. Fallback liczy zmianę między dwiema ostatnimi dostępnymi sesjami. Nie jest to pełny ranking wszystkich spółek świata.
- **Waluty:** katalog walut z Frankfurter API, podpowiedzi podczas wpisywania kodu, nazwy lub kraju, kursy historyczne i wykresy z osiami oraz podpowiedzią daty i kursu po najechaniu na wykres. Dane referencyjne z banków centralnych, a nie notowania transakcyjne na żywo. Waluty i wyszukiwanie spółek są dostępne bez logowania.
- **Counter:** zdjęcie przedmiotu, OCR (odczyt tekstu z etykiet i napisów), opis stanu oraz szukanie cen ofertowych z publicznych wyników. Zapytania obejmują m.in. Allegro, OLX, eBay i Ceneo, o ile wyszukiwarki zwrócą indeksowane wyniki. Nie jest to bezpośrednia integracja z API Allegro. OCR odczytuje widoczne znaki, ale nie rozpoznaje pewnie samego obiektu ani jego stanu. Jeśli nie ma dość porównywalnych cen, Counter nie zgaduje.
- **AI Studio — symulacje:** scenariusze wzrostu PKB, wartości akcji, inflacji/siły nabywczej, zagregowanego budżetu obronnego oraz obrazkowa symulacja aerodynamiki Formuły 1 z regulowaną prędkością i kątem skrzydła. Model F1 jest poglądowy i nie zastępuje obliczeń CFD. Wyniki są obliczeniami opartymi na podanych założeniach, nie prognozami ani rekomendacjami. Symulacje zapisują się w SQLite i są widoczne w przewijanej historii, z przyciskiem ponownego otwarcia.
- **AI Studio — obrazy:** generator korzysta z zewnętrznego, bezpłatnego endpointu obrazu. Usługa może mieć limity, kolejki lub przerwy w działaniu; nie jest częścią hostingu Render i nie ma gwarancji dostępności.
- **Asystent M&E-AI:** wyszukiwanie internetowe dla pytań o aktualne informacje oraz kalkulator. To asystent oparty na istniejących regułach i źródłach danych, nie podłączony do płatnego modelu językowego.
- **Języki:** polski, angielski, niemiecki, hiszpański, chiński, francuski, portugalski, rosyjski, japoński, włoski i arabski. Wybór znajduje się w zakładce Ustawienia oraz w okienku pod ikoną koła zębatego.

## Logowanie i przechowywanie historii

Logowanie działa przez własną nazwę użytkownika i hasło. Aplikacja nie używa Google OAuth, Gmail ani Google Fonts. Symulacje zapisują się w bazie SQLite po stronie serwera, a dodatkowa kopia historii jest przechowywana w pamięci lokalnej przeglądarki tego użytkownika.

**Ważne dla Render Free:** darmowe usługi Render mają efemeryczny system plików. Plik SQLite (a więc konta i historia serwerowa) może zostać utracony po ponownym uruchomieniu, uśpieniu lub wdrożeniu. Historia symulacji ma kopię w localStorage, ale działa ona tylko w tej samej przeglądarce i może zniknąć po wyczyszczeniu jej danych. Trwałe przechowywanie po stronie serwera wymaga zewnętrznej bazy danych lub usługi z trwałym dyskiem. Szczegóły: `https://render.com/docs/free`.

## Źródła i ograniczenia

- World Bank Open Data: `https://data.worldbank.org/`
- Our World in Data: `https://ourworldindata.org/`
- Yahoo Finance: publiczne, nieoficjalnie udokumentowane endpointy; mogą zostać ograniczone lub zmienione.
- Stooq: `https://stooq.com/`
- Frankfurter: `https://frankfurter.dev/` — bezpłatne API kursów referencyjnych.
- Counter: publiczne wyniki wyszukiwarek i indeksowane oferty; wartości mogą pochodzić z cen ofertowych, nie z potwierdzonych transakcji. Czasem wyniki mogą być niekompletne lub zawierać nietrafne porównania.
- OCR: Tesseract.js ładowany z CDN; wymaga połączenia z internetem w przeglądarce.
- Obrazy: zewnętrzna usługa generowania obrazów; bez gwarancji limitów i ciągłej dostępności.

Dane giełdowe i walutowe mogą być opóźnione, niekompletne lub niedostępne dla części instrumentów. Rankingi pokazują historyczną zmianę ceny, a nie prognozę ani rekomendację kupna lub sprzedaży. Aplikacja nie świadczy doradztwa inwestycyjnego.

## Wdrożenie

W Render ustaw Build Command: `pip install -r requirements.txt` oraz Start Command: `python app.py`. Aplikacja używa własnego serwera HTTP w `app.py` (nie jest aplikacją WSGI/Flask dla `gunicorn app:app`).

Plik `render.yaml` zachowuje dotychczasową konfigurację usługi. Aby wdrożyć aktualizację, podmień pliki w repozytorium GitHub i pozwól Render wykonać wdrożenie. Nie mam dostępu do Twojego konta GitHub ani Render, więc nie wdrażam zmian bezpośrednio.
