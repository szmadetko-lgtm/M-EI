# M-AI — Military-AI (wersja bez płatnych kluczy)

Edukacyjna aplikacja internetowa w Pythonie. Nie wymaga płatnych kluczy API ani płatnych usług.

## Uruchomienie lokalne

```bash
python app.py
```

Aplikacja uruchamia serwer na porcie `8000` (lub na porcie przekazanym przez środowisko `PORT`).

## Źródła i funkcje

- **Państwa i gospodarka:** World Bank Indicators API. Wskaźniki pobierane są jako najnowsze dostępne obserwacje; aplikacja pokazuje rok danych.
- **Wydatki wojskowe:** World Bank / SIPRI. Jeśli World Bank nie zwróci danych, aplikacja próbuje skorzystać z otwartego pliku CSV Our World in Data / SIPRI.
- **Wydatki jako % PKB:** World Bank / SIPRI, z awaryjną serią Our World in Data / SIPRI.
- **Personel wojskowy:** seria IISS dostępna przez World Bank oraz alternatywna seria Correlates of War udostępniana przez Our World in Data. Aplikacja wybiera nowszy rok, jeśli alternatywna seria ma obserwację; źródło i rok są wyświetlane obok wartości. Definicje serii różnią się, więc wartości należy porównywać ostrożnie. Seria Correlates of War sięga 2022 r.; nie jest stanem bieżącym.
- **Giełda:** wyszukiwarka spółek z katalogu SEC; historia dziennych notowań ze Stooq, z awaryjnym źródłem Yahoo Finance. Wykres ma daty na osi poziomej, wartości na osi pionowej i podpowiedź po najechaniu na punkt. Dane nie są gwarantowanymi notowaniami na żywo.
- **Wyszukiwarka internetowa:** bezpłatne źródła DuckDuckGo i Bing RSS są odpytywane równolegle, z krótkim limitem czasu. Aplikacja pokazuje krótką odpowiedź z fragmentów wyników, a pod nią linki do stron źródłowych. To podsumowanie fragmentów, nie pełna analiza artykułów ani odpowiedź wygenerowana przez duży model AI.
- **Konta i historia:** lokalna baza SQLite.

## Ważne ograniczenia

- Zewnętrzne, bezpłatne źródła mogą ograniczać automatyczne zapytania lub czasowo nie odpowiadać. W takiej sytuacji aplikacja pokazuje brak danych albo komunikat o problemie — nie wpisuje fikcyjnych wartości.
- Różne wskaźniki mogą pochodzić z różnych lat. Rok jest wyświetlany przy wartości.
- Publiczne dane o wydatkach i personelu są danymi zagregowanymi. Nie opisują gotowości, rozmieszczenia ani zdolności operacyjnych.
- Darmowy hosting może usuwać plik SQLite po ponownym wdrożeniu lub restarcie, jeśli nie ma skonfigurowanego trwałego dysku.

## Wdrożenie na Render

Wgraj do repozytorium pliki `app.py`, `render.yaml`, `requirements.txt` i `README.md`. Render powinien wykonać ponowne wdrożenie. Nie są wymagane żadne nowe zmienne środowiskowe ani płatne klucze.
