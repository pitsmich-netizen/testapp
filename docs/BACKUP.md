# FORMA — pełna kopia zapasowa i przywracanie

Od wersji **0.7.0** (rozszerzone w **0.8.0**) możesz utworzyć plik JSON w **Ustawienia → Konto i dane → Zapisz pełną kopię JSON**. Plik zawiera wszystkie sesje (także rozpoczętą), każdą zapisaną serię, ciężary, powtórzenia, RIR, oznaczenia rozgrzewki, notatki, daty, status audytu 18.11, zmodyfikowane plany i preferencje timera. W 0.8.0 kopia v2 zawiera dodatkowo własne ćwiczenia, kolejność i dni tygodnia oraz indywidualne skoki i mnożniki ciężaru.

**Nie zawiera** haseł, danych logowania, tokenów Supabase ani klucza podpisywania APK.

## Przywracanie na nowym telefonie

1. Zainstaluj podpisany APK FORMA 0.8.0 lub nowszy, jeśli kopiujesz własne ćwiczenia lub harmonogram.
2. Skopiuj plik JSON do telefonu.
3. Otwórz **Ustawienia → Konto i dane → Przywróć kopię JSON**.
4. Sprawdź liczbę sesji i serii na ekranie potwierdzenia, a następnie wybierz **Połącz dane**.
5. Zweryfikuj historię, progres i własne plany.

**Zasady przywracania:** import jest transakcyjny (niepoprawna kopia nie zapisze połowicznych danych). Istniejące sesje o tym samym `cloud_id` są pomijane, z jednym wyjątkiem: startowy import z 18.11.2026 zostaje zastąpiony jego wersją z Twojego pliku, dzięki czemu dodatkowe ręcznie uzupełnione serie nie znikną. Dni planu, harmonogram, własne ćwiczenia, jednostki ciężaru i preferencje zostaną przywrócone z kopii. 0.8.0 czyta również starsze kopie v1. Rozpoczęta sesja z kopii po przywróceniu będzie wstrzymana; jeśli telefon ma już aktywny trening, import pomija drugą aktywną sesję.

**Prywatność:** plik JSON nie jest szyfrowany i zawiera Twoją historię treningową. Przechowuj go w miejscu niedostępnym dla innych. Jeśli przesyłasz go przez chmurę, używaj zaufanego miejsca lub zaszyfrowanego archiwum.

## Supabase

Opcjonalna synchronizacja Supabase przechowuje ukończone treningi, serie, RIR, notatki, oznaczenia rozgrzewek oraz status audytu. Każdy wiersz jest chroniony RLS powiązanym z zalogowanym `auth.uid()`.

**Ważne:** na razie automatyczna synchronizacja Supabase nie obejmuje własnej kolejności ćwiczeń, własnych ćwiczeń, przypisania dni tygodnia, przeliczników objętości, parametrów edytowanego planu i preferencji telefonu. Do **pełnego** przeniesienia danych między urządzeniami użyj pliku JSON. To też zapewnia niezależną kopię offline.

## Pełna kopia w Supabase

W **Ustawienia → Konto i synchronizacja** dostępne są dwie jawne operacje:
- **Zapisz pełną kopię w chmurze** — wysyła aktualny snapshot JSON i zastępuje poprzedni snapshot tego konta.
- **Przywróć kopię z chmury** — najpierw pobiera kopię i pokazuje podgląd; dopiero po potwierdzeniu łączy brakujące sesje oraz odtwarza plany, własne ćwiczenia, przypisania partii, harmonogram i ustawienia.

Pełny snapshot jest przechowywany w oddzielnej tabeli `public.forma_user_state`, chronionej RLS przez `auth.uid()`. Nie zmienia tabel `forma_sessions` ani `forma_sets` i nie ma dostępu do danych Retail QR. Limit kopii w chmurze wynosi 1,5 MB; większe kopie zapisuj do pliku JSON. Operacje są ręczne — zwykła synchronizacja historii nie nadpisuje snapshotu.

## CSV

Eksport CSV pozostaje dostępny do otwierania historii w arkuszu kalkulacyjnym. Zawiera też RIR, notatki i informację o rozgrzewce. CSV jest przeznaczony do analizy, **nie** do odtwarzania całej bazy. Do przywracania używaj JSON.

## Nowe statystyki objętości w 0.8.0

Dla ćwiczenia można ustawić, czy zapisany ciężar oznacza łączny ciężar / stos maszyny (×1), czy ciężar pojedynczej hantli wykonywany oburącz (×2). Objętość to suma `ciężar × powtórzenia × mnożnik` dla serii roboczych; serie rozgrzewkowe pozostają poza objętością. Zmiana mnożnika przelicza również wcześniejsze sesje w statystykach, ale **nie zmienia** zapisanego ciężaru, liczby powtórzeń ani PR. Wartości dla jednorącz i ćwiczeń na nogi mogą wymagać ręcznej kontroli sposobu liczenia.
