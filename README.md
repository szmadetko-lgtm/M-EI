# M-AI — Military-AI

Edukacyjny panel z ogólnymi, publicznymi danymi o państwach.

## Funkcje
- Dynamiczna lista państw i gospodarek pobierana z World Bank API.
- Populacja, PKB, wydatki wojskowe, personel wojskowy i powierzchnia.
- Stolica, region i grupa dochodowa.
- Opcjonalne ustawienie nazwy profilu — formularz nie wyskakuje automatycznie.
- Prosty asystent demonstracyjny M-AI.

Dane mogą być niepełne lub opóźnione. Każda dostępna wartość ma podany rok. Brakujących wartości aplikacja nie zgaduje.

## Uruchomienie lokalne
`python app.py`

## Wdrożenie
Projekt zawiera `render.yaml` dla Render. Aplikacja używa portu z zmiennej środowiskowej `PORT`.
