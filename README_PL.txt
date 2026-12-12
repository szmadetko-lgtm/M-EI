MILITARY INTELLIGENCE AI — publikacja w internecie
==================================================

Ta paczka jest przygotowana do wdrożenia jako publiczna strona na Render.
Po wdrożeniu otrzymasz adres w rodzaju:
https://military-intelligence-ai.onrender.com

CO ZNAJDUJE SIĘ W PACZCE
- app.py       — aplikacja strony i API
- render.yaml  — ustawienia wdrożenia na Render

JAK OPUBLIKOWAĆ STRONĘ
1. Zapisz/rozpakuj tę paczkę na komputerze.
2. Utwórz repozytorium na GitHub i wgraj do niego app.py oraz render.yaml.
   Repozytorium może być prywatne.
3. Zaloguj się do Render i wybierz New + -> Blueprint.
4. Połącz konto GitHub i wybierz repozytorium z tymi dwoma plikami.
5. Render odczyta render.yaml. Zatwierdź utworzenie usługi.
6. Poczekaj, aż wdrożenie zakończy się statusem Live.
7. Otwórz adres .onrender.com pokazany w panelu Render.

WAŻNE
- PyCharm nie będzie potrzebny do działania opublikowanej strony.
- Serwer musi być hostowany przez Render; samo wgranie plików na GitHub
  nie uruchamia strony.
- Plan bezpłatny może usypiać usługę po okresie bezczynności, więc pierwsze
  wejście po przerwie może potrwać dłużej. Warunki planów mogą się zmieniać.
- World Bank API wymaga połączenia z internetem. Gdy API nie odpowiada,
  część statystyk może być chwilowo niedostępna.
- Czat w obecnym kodzie jest prostym demonstracyjnym asystentem opartym
  na regułach i danych World Bank, a nie pełnym modelem generatywnym AI.
- Nie wpisuj haseł ani kluczy API do kodu i nie wysyłaj ich na czacie.

DANE I OGRANICZENIA
Aplikacja pokazuje publiczne wskaźniki gospodarcze i demograficzne z World Bank.
Nie zawiera szczegółowego katalogu liczebności konkretnych typów uzbrojenia.
