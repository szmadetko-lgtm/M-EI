# M-AI — Military-AI

Edukacyjny panel danych państw, gospodarki, giełd i wyszukiwania internetowego.

## Konfiguracja wymaganych kluczy w Render
W Render → usługa M-AI → Environment dodaj:
- `MARKETSTACK_API_KEY` — klucz Marketstack do katalogu spółek i dziennych notowań.
- `BRAVE_API_KEY` — klucz Brave Search API do wyszukiwania internetowego i wyników z kontekstem.

Kluczy nie umieszczaj w GitHubie ani w kodzie. Dodaje się je wyłącznie jako zmienne środowiskowe w Render.

## Zakres danych giełdowych
Dane zależą od giełd objętych planem Marketstack i limitu zapytań. Plan darmowy ma limit 100 zapytań miesięcznie i dane EOD (dzienne), więc nie oznacza notowań na żywo ani wszystkich firm świata. Aplikacja nie generuje brakujących kursów.

## Wyszukiwanie internetowe
Brave Answers generuje odpowiedzi AI na podstawie wyszukiwania internetowego, a Brave Web Search dostarcza osobne linki do źródeł. Jedno zapytanie może wykonać dwa wywołania API i zużywać limit/środki planu. Weryfikuj źródła i daty.

## Konta i historia
Konta są przechowywane w SQLite. Hasła są haszowane PBKDF2-HMAC-SHA256 z losową solą. Nie przechowujemy haseł w postaci jawnej. Historia jest przypisana do konta.

**Ważne dla Render:** system plików darmowej usługi może być nietrwały. Aby zachować konta i historię po ponownym wdrożeniu/restartach, ustaw `MAI_DB_PATH` na ścieżkę podpiętego trwałego dysku lub przenieś bazę do zarządzanej bazy danych. Na darmowym Render lokalne pliki są usuwane przy redeployu, restarcie i usypianiu usługi. Bez trwałej bazy konta i historia mogą więc zniknąć; darmowe usługi webowe Render nie obsługują persistent disks. Przed publicznym użyciem trzeba podłączyć trwałą bazę danych (np. Postgres) i dostosować konfigurację aplikacji.

## Uruchomienie lokalne
`python app.py`

Aplikacja używa standardowej biblioteki Pythona.


## Ograniczenia bezpieczeństwa wyszukiwania
Wyszukiwarka blokuje prośby o instrukcje, zdobywanie lub używanie broni oraz praktyczne treści ułatwiające przemoc.
