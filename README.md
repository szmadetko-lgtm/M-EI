# M&E-AI — Military & Economy AI

Edukacyjna aplikacja webowa w Pythonie, korzystająca z publicznych źródeł danych. Projekt nie wymaga płatnych API. Główna aplikacja pozostaje w `app.py` i korzysta z SQLite.

## Uruchomienie lokalne

```bash
pip install -r requirements.txt
python app.py
```

Następnie otwórz `http://localhost:8000`.

## Co zawiera ta wersja

- **Dane państw i obronności:** zagregowane dane publiczne World Bank oraz wybrane serie OWID/SIPRI.
- **Gospodarka:** wskaźniki makroekonomiczne World Bank z rokiem obserwacji.
- **Giełda:** wyszukiwanie spółek przez publiczny endpoint wyszukiwania Yahoo Finance, z katalogiem SEC jako awaryjnym źródłem; dzienne wykresy Stooq/Yahoo Finance; cena zamknięcia i data ostatniej obserwacji.
- **Wzrosty i spadki akcji:** Yahoo Finance public screener dla dziennych zmian. Gdy nie odpowiada, aplikacja pokazuje ograniczony koszyk dużych spółek i oblicza zmianę z ostatnich dostępnych sesji. To nie jest pełny ranking wszystkich spółek.
- **Waluty:** katalog walut z Frankfurter API, wyszukiwanie kodu/nazwy/kraju, kursy historyczne i wykresy. Dane referencyjne z banków centralnych, a nie notowania transakcyjne na żywo.
- **Wzrosty i spadki walut:** porównanie walut względem EUR na podstawie ostatniego dostępnego okresu. Spadek liczby jednostek waluty za 1 EUR oznacza umocnienie tej waluty względem EUR.
- **Jeden asystent M&E-AI:** sam wybiera wyszukiwanie internetowe dla pytań wymagających aktualnych lub szerszych informacji; nie wyświetla użytkownikowi listy linków. Kalkulator obsługuje podstawowe działania arytmetyczne i potęgowanie.
- **Języki:** polski, angielski, niemiecki, hiszpański, chiński, francuski, portugalski, rosyjski, japoński, włoski i arabski. Treść pobrana z internetu jest tłumaczona bezpłatną usługą, jeśli jest dostępna; przy awarii tłumaczenia fragment może pozostać w języku źródła.
- **Profil:** nazwy użytkowników są unikalne bez rozróżniania wielkości liter; można zapisać zdjęcie profilowe. Układ dopasowuje się automatycznie do ekranu, z opcją ręcznego wyboru komputera, telefonu, tabletu lub telewizora.
- **Ikona karty przeglądarki:** wbudowana ikona M&E-AI.

## Logowanie bez zewnętrznych kont

Logowanie działa przez własną nazwę użytkownika i hasło. Aplikacja nie używa Google OAuth, Gmail ani Google Fonts. Nie wysyła automatycznych wiadomości e-mail.

## Źródła i ograniczenia

- World Bank Open Data: `https://data.worldbank.org/`
- Our World in Data: `https://ourworldindata.org/`
- Yahoo Finance: publiczne, nieoficjalnie udokumentowane endpointy używane przez serwis Yahoo Finance. Mogą zostać ograniczone lub zmienione bez zapowiedzi; dlatego aplikacja ma obsługę błędów i źródła awaryjne.
- Stooq: `https://stooq.com/`
- Frankfurter: `https://frankfurter.dev/` — bezpłatne API kursów referencyjnych, bez klucza. API opisuje kursy referencyjne publikowane przez banki centralne, nie notowania w czasie rzeczywistym.
- Tłumaczenie tekstu: bezpłatny endpoint MyMemory; dostępność i limity zależą od usługi.

Dane giełdowe i walutowe mogą być opóźnione, niekompletne lub niedostępne dla części instrumentów. Rankingi wzrostów/spadków pokazują historyczną zmianę ceny, a nie prognozę ani rekomendację kupna lub sprzedaży. Aplikacja nie świadczy doradztwa inwestycyjnego.

## Render

Plik `render.yaml` zachowuje dotychczasową konfigurację usługi. Po podmianie plików w repozytorium GitHub i zatwierdzeniu zmian Render może wykonać wdrożenie. Dla trwałości kont i zdjęć profilowych potrzebny jest trwały dysk SQLite zgodnie z konfiguracją usługi Render.


## Aktualizacja Counter

- Dodano osobną funkcję Counter: zdjęcie jako podgląd, nazwę/model przedmiotu, opis stanu oraz próbę wyznaczenia przedziału na podstawie publicznie znalezionych cen ofertowych.
- Counter nie rozpoznaje automatycznie zawartości zdjęcia. Jeżeli nie znajdzie kilku cen porównawczych, nie zgaduje wartości. Ceny ofertowe nie muszą odpowiadać cenom transakcyjnym.
- Counter nie wycenia broni, amunicji, alkoholu, tytoniu, narkotyków ani leków.
