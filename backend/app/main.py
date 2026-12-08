from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.deps import DbSession
from app.api.routes import (
    admin,
    auth,
    cravings,
    dashboard,
    gamification,
    goal,
    missions,
    onboarding,
    passkeys,
    substances,
    summaries,
    users,
)
from app.core.config import get_settings
from app.core.errors import DomainError
from app.db.seed import seed_catalog
from app.db.session import SessionLocal

DESCRIPTION = """
REST API aplikacji **Puffless**, która pomaga rzucić używki (papierosy, vape, snus, alkohol)
i uczy tego przez grywalizację.

## Jak zacząć
1. `POST /auth/register`, potem `POST /auth/login` - w odpowiedzi dostajesz tokeny JWT.
2. Kliknij **Authorize** (u góry po prawej) i zaloguj się e-mailem oraz hasłem
   (pole `username` = e-mail).
3. `POST /onboarding` - używki, cel, godzina powiadomień.
4. `GET /dashboard` - dane ekranu głównego.

## Zasady grywalizacji
| Aktywność | XP | Dzienny limit |
|---|---|---|
| Codzienna deklaracja | +5 | 1 |
| Wykonana misja dnia | +10 | 3 |
| Przetrwany głód (SOS) | +15 | 5 |
| Tydzień abstynencji bez wpadki | +20 | - |
| Refleksja po wpadce | +5 | 1 |

* **Poziom** rośnie z XP: poziom *n* zaczyna się od `50·n·(n-1)` XP (0, 100, 300, 600, ...).
* **Passa**: dzień się liczy, gdy złożysz deklarację lub wykonasz misję dnia. **Wpadka passy
  nie przerywa.** Pominięty dzień chroni *zamrożenie* (kupowane za żetony); bez niego passa
  przepada, ale przez 24 h można ją **naprawić** wykonaniem 2 misji dnia.
* **Żetony** dostajesz za odznaki (kamienie milowe) i misje tygodniowe.
* **Wpadka** zeruje *tylko* licznik abstynencji danej używki - rekord, poziom, odznaki,
  oszczędności i passa zostają.

## Konwencje
* Daty i godziny w ISO 8601 z strefą czasową; serwer zwraca UTC.
* „Dzień” (passa, misje, limity XP) liczony jest w strefie czasowej użytkownika.
* Błędy mają postać `{"detail": "...", "code": "..."}`.
* Stan zależny od czasu (passa, misje, odznaki) jest aktualizowany leniwie przy zapytaniach,
  dlatego także niektóre `GET` zapisują dane.
"""

TAGS = [
    {"name": "Autoryzacja", "description": "Rejestracja, logowanie i odświeżanie tokenów (JWT)."},
    {"name": "Konto", "description": "Profil i ustawienia zalogowanego użytkownika."},
    {"name": "Onboarding", "description": "Jednorazowa konfiguracja początkowa."},
    {"name": "Używki", "description": "Odstawiane używki, ich liczniki i rejestr wpadek."},
    {"name": "Cel oszczędnościowy", "description": "Opcjonalny cel, np. „słuchawki - 400 zł”."},
    {"name": "Ekran główny", "description": "Zbiorcze dane dashboardu."},
    {"name": "SOS i dziennik głodów", "description": "Przycisk SOS i prywatny dziennik."},
    {"name": "Misje", "description": "Misje dnia (losowe) i misje tygodniowe."},
    {
        "name": "Grywalizacja",
        "description": "Deklaracja dzienna, passa, XP, poziomy, żetony i odznaki.",
    },
    {"name": "Podsumowania", "description": "Podsumowanie tygodnia."},
    {"name": "System", "description": "Diagnostyka."},
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    if get_settings().seed_on_startup:
        with SessionLocal() as db:
            seed_catalog(db)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Puffless API",
        version="0.1.0",
        description=DESCRIPTION,
        openapi_tags=TAGS,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,  # tokens travel in the Authorization header, not cookies
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError):
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code},
            headers=headers,
        )

    for module in (
        admin,
        auth,
        users,
        onboarding,
        passkeys,
        substances,
        goal,
        dashboard,
        cravings,
        missions,
        gamification,
        summaries,
    ):
        app.include_router(module.router)

    @app.get("/health", tags=["System"], summary="Stan serwisu i bazy danych")
    def health(db: DbSession):
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app


app = create_app()
