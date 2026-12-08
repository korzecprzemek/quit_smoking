# Puffless – backend

REST API w **FastAPI** + **SQLAlchemy 2** + **PostgreSQL** (migracje: Alembic).
Frontend (`../frontend`) korzysta z tego API przez proxy Vite (`/api` → `127.0.0.1:8000`).

## Dokumentacja API

Po uruchomieniu serwera:

| Adres | Co to |
|---|---|
| <http://localhost:8000/docs> | Swagger UI – można testować zapytania (przycisk **Authorize**) |
| <http://localhost:8000/redoc> | ReDoc – czytelna dokumentacja |
| <http://localhost:8000/openapi.json> | schemat OpenAPI 3.1 |
| [`docs/openapi.json`](docs/openapi.json) | zapisana kopia schematu (do wersjonowania) |

Kopię schematu odświeża się poleceniem `uv run python -m app.export_openapi`.

## Uruchomienie

### Docker (najprościej)

Z katalogu głównego repozytorium:

```powershell
docker compose up --build
```

Startuje PostgreSQL oraz API na porcie 8000 (migracje wykonują się same).

### Lokalnie

Wymagane: [uv](https://docs.astral.sh/uv/) i działający PostgreSQL (np. `docker compose up db`).

```powershell
cd backend
uv sync
Copy-Item .env.example .env        # ustaw SECRET_KEY
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

### Testy i lint

```powershell
uv run pytest        # 74 testy, SQLite w pamięci, zegar sterowany z testów
uv run ruff check .
```

## Szybki przegląd użycia

1. `POST /auth/register` → `POST /auth/login` (tokeny JWT) lub w Swaggerze **Authorize**
   (pole `username` = e-mail).
2. `POST /onboarding` – używki, cel oszczędnościowy, godzina powiadomień, strefa czasowa.
3. `GET /dashboard` – wszystko, czego potrzebuje ekran główny.
4. Dzień z aplikacją: `POST /declarations`, `GET /missions/today`, `POST /missions/{id}/complete`.
5. SOS: `POST /cravings` → `POST /cravings/{id}/survive`; wpadka: `POST /substances/{id}/relapses`.
6. Koniec tygodnia: `GET /summaries/weekly`.

Akcje (deklaracja, misja, głód, wpadka) zwracają obiekt `reward`: przyznane XP i żetony, poziom,
informację o awansie, **nowe odznaki** i aktualny stan passy – frontend może od razu pokazać
animację nagrody bez dodatkowych zapytań.

## Architektura

```
app/
  main.py        aplikacja, opis i tagi Swaggera, obsługa błędów, CORS
  core/          konfiguracja (.env), JWT + Argon2, błędy domenowe
  db/            engine/sesja, typ UTCDateTime, seed katalogu misji
  models/        tabele SQLAlchemy
  schemas/       modele Pydantic (żądania/odpowiedzi = dokumentacja Swaggera)
  services/      logika biznesowa (bez HTTP)
  api/           routery, zależności (auth, zegar), presentery ORM → schemat
alembic/         migracje
tests/           testy API end-to-end
```

Wszystkie liczby grywalizacji (kwoty XP, limity, ceny, progi) są w jednym miejscu:
[`app/services/rules.py`](app/services/rules.py), a katalog odznak w
[`app/services/badges.py`](app/services/badges.py). Katalog misji (treści, nagrody) jest w
[`app/db/seed.py`](app/db/seed.py) i odświeża się przy starcie aplikacji.

### Model danych

`users` (konto + stan XP/żetonów/passy) · `substances` (używki: data rzucenia, zużycie, cena, powód,
liczniki) · `relapses` · `cravings` (SOS + prywatny dziennik) · `mission_definitions` /
`user_missions` · `daily_declarations` · `xp_events` i `token_transactions` (księgi – służą też do
dziennych limitów) · `user_badges` · `streak_events` · `savings_goals`.

Wszystkie zasoby są przypisane do użytkownika; cudzy zasób zwraca `404`, tak samo jak nieistniejący.

## Zasady biznesowe i przyjęte założenia

Wymagania zostawiały kilka miejsc do interpretacji – poniżej, co zostało przyjęte (łatwo zmienić
w `rules.py`):

* **Stan zależny od czasu liczy się leniwie**, przy zapytaniach (bez schedulera): zamrażanie/utrata
  passy, XP za pełne tygodnie, misje na dziś, odznaki. Dlatego niektóre `GET` zapisują dane.
* **„Dzień”** (passa, misje, limity XP, podsumowania) liczony jest w strefie czasowej użytkownika.
* **Wpadka** zeruje tylko `abstinence_started_at` danej używki. Rekord, XP/poziom, odznaki, passa
  i *zaoszczędzone pieniądze* zostają (oszczędności to suma wszystkich okresów abstynencji).
  Okres kończy się dokładnie w chwili wpadki, a zdarzenie można wpisać z datą wsteczną.
* **Passa**: dzień się liczy, gdy użytkownik złoży deklarację *lub* wykona misję dnia.
  Wpadka jej nie przerywa.
  * *Zamrożenie* (30 żetonów, maks. 2) zużywa się automatycznie za każdy pominięty dzień, ale
    tylko jeśli wystarcza na cały brak – inaczej nie przepada.
  * *Naprawa*: po utracie passy z powodu **jednego** pominiętego dnia przez 24 h (do końca
    następnego dnia) wykonanie **2 misji dnia** przywraca passę (utracona długość + dziś).
* **XP** (limity dzienne): deklaracja +5 (1×), misja +10 (3×), przetrwany głód +15 (5×),
  tydzień abstynencji +20 (za każdy pełny tydzień każdej używki), refleksja po wpadce +5 (1×;
  kwota nie była podana w wymaganiach).
* **Poziom** *n* zaczyna się od `50·n·(n−1)` XP.
* **Żetony** dają odznaki (kamienie milowe) i misje tygodniowe; wydaje się je na zamrożenia.
  Wysokości nagród są propozycją.
* **Misje**: 3 losowe dziennie, 3 tygodniowe z automatycznym postępem; ćwiczenia SOS losowane
  z osobnej puli. Treści w katalogu są po polsku.
* **Cena** w używce to cena **jednej dawki** (np. paczka 25 zł / 20 szt. = 1,25 zł).
* Cel oszczędnościowy liczy postęp **od momentu założenia** (nie zalicza wcześniejszych oszczędności).
* Godzina powiadomień jest tylko zapisywana – wysyłka powiadomień nie jest częścią backendu.

## Czego jeszcze nie ma

* Wysyłki powiadomień.
* Unieważniania tokenów (wylogowanie po stronie serwera), limitowania prób logowania,
  weryfikacji adresu e-mail i resetu hasła.
* Wdrożenia/CI (GitHub Actions) – wymagane w harmonogramie projektu, ale poza zakresem tego etapu.
* Migracje zostały sprawdzone na SQLite i jako SQL dla PostgreSQL (tryb offline); pełny przebieg
  na żywym Postgresie uruchomi `docker compose up --build`.
