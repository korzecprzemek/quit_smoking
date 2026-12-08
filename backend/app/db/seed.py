"""Mission catalogue. `seed_catalog` is idempotent: it upserts by `code`, so editing
this file and restarting the app is enough to retune texts and rewards."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mission import MissionDefinition

# (code, category, title, description, duration_minutes)
DAILY = [
    (
        "daily_water",
        "self_care",
        "Szklanka wody",
        "Wypij powoli szklankę wody. Zajmij ręce i usta czymś innym niż używka.",
        2,
    ),
    (
        "daily_walk",
        "movement",
        "10 minut spaceru",
        "Wyjdź na krótki spacer, najlepiej w innym kierunku niż zwykle.",
        10,
    ),
    (
        "daily_breath_478",
        "breathing",
        "Oddychanie 4-7-8",
        "Wdech przez 4 s, zatrzymanie na 7 s, wydech przez 8 s. Powtórz 4 razy.",
        3,
    ),
    ("daily_squats", "movement", "Seria ćwiczeń", "Zrób 3 serie po 10 przysiadów lub pompek.", 5),
    (
        "daily_call",
        "social",
        "Zadzwoń do bliskiej osoby",
        "Zadzwoń lub napisz do kogoś, kto Cię wspiera, i powiedz, jak Ci idzie.",
        10,
    ),
    (
        "daily_gratitude",
        "mindfulness",
        "Trzy dobre rzeczy",
        "Wypisz trzy rzeczy, które dziś Ci się udały lub za które dziękujesz.",
        5,
    ),
    (
        "daily_stretch",
        "movement",
        "Krótkie rozciąganie",
        "Rozciągnij kark, barki i plecy - po 30 sekund na każdą partię.",
        5,
    ),
    (
        "daily_goal_check",
        "motivation",
        "Sprawdź swój cel",
        "Zajrzyj na pasek postępu celu oszczędnościowego i pomyśl, co kupisz za zaoszczędzone pieniądze.",
        2,
    ),
    (
        "daily_tidy",
        "self_care",
        "Posprzątaj jedno miejsce",
        "Uporządkuj biurko, szufladę albo kąt, w którym zwykle sięgałeś/sięgałaś po używkę.",
        10,
    ),
    (
        "daily_reason",
        "motivation",
        "Przeczytaj swój powód",
        "Przeczytaj na głos, dlaczego rzucasz, i dopisz jeden nowy powód.",
        2,
    ),
    (
        "daily_snack",
        "self_care",
        "Zdrowa przekąska",
        "Zjedz marchewkę, jabłko albo garść orzechów zamiast sięgać po używkę.",
        5,
    ),
    (
        "daily_silence",
        "mindfulness",
        "5 minut ciszy",
        "Usiądź wygodnie, zamknij oczy i skup się tylko na oddechu.",
        5,
    ),
    (
        "daily_trigger_plan",
        "cognitive",
        "Plan na wyzwalacz",
        "Wybierz swój najczęstszy wyzwalacz i zapisz, co zrobisz zamiast sięgania po używkę.",
        5,
    ),
    (
        "daily_game",
        "cognitive",
        "Gra relaksacyjna",
        "Zagraj w jedną z gier w aplikacji, żeby zająć głowę i ręce.",
        5,
    ),
]

SOS = [
    (
        "sos_box_breathing",
        "breathing",
        "Oddychanie pudełkowe",
        "Wdech 4 s, zatrzymanie 4 s, wydech 4 s, zatrzymanie 4 s. Powtórz 5 razy.",
        2,
    ),
    (
        "sos_cold_water",
        "self_care",
        "Zimna woda",
        "Opłucz twarz lub nadgarstki zimną wodą - to szybko wyciszają ciało.",
        1,
    ),
    (
        "sos_ten_minutes",
        "cognitive",
        "Zasada 10 minut",
        "Odłóż decyzję o 10 minut i zajmij się czymś innym. Głód zwykle mija po kilku minutach.",
        10,
    ),
    (
        "sos_walk",
        "movement",
        "Szybki spacer",
        "Wyjdź z miejsca, w którym jesteś, i przejdź się przynajmniej 5 minut.",
        5,
    ),
    (
        "sos_54321",
        "mindfulness",
        "Technika 5-4-3-2-1",
        "Wskaż 5 rzeczy, które widzisz, 4, których dotykasz, 3, które słyszysz, 2, które czujesz, i 1, której smakujesz.",
        3,
    ),
    (
        "sos_game",
        "cognitive",
        "Zajmij ręce grą",
        "Zagraj w grę z aplikacji: oddychanie, bańki albo memory.",
        3,
    ),
]

# (code, title, description, metric, target, tokens)
WEEKLY = [
    (
        "weekly_cravings",
        "Pięć pokonanych głodów",
        "Przetrwaj 5 głodów w tym tygodniu.",
        "cravings_survived",
        5,
        10,
    ),
    (
        "weekly_missions",
        "Dziesięć misji",
        "Wykonaj 10 misji dnia w tym tygodniu.",
        "missions_completed",
        10,
        10,
    ),
    (
        "weekly_declarations",
        "Siedem deklaracji",
        "Złóż codzienną deklarację przez 7 dni w tygodniu.",
        "declarations",
        7,
        15,
    ),
]


def _upsert(db: Session, code: str, **values) -> None:
    row = db.scalar(select(MissionDefinition).where(MissionDefinition.code == code))
    if row is None:
        db.add(MissionDefinition(code=code, **values))
    else:
        for key, value in values.items():
            setattr(row, key, value)


def seed_catalog(db: Session) -> None:
    for code, category, title, description, minutes in DAILY:
        _upsert(
            db,
            code,
            kind="daily",
            category=category,
            title=title,
            description=description,
            duration_minutes=minutes,
            xp_reward=10,
            token_reward=0,
            target=1,
            metric=None,
        )
    for code, category, title, description, minutes in SOS:
        _upsert(
            db,
            code,
            kind="sos",
            category=category,
            title=title,
            description=description,
            duration_minutes=minutes,
            xp_reward=0,
            token_reward=0,
            target=1,
            metric=None,
        )
    for code, title, description, metric, target, tokens in WEEKLY:
        _upsert(
            db,
            code,
            kind="weekly",
            category="challenge",
            title=title,
            description=description,
            duration_minutes=None,
            xp_reward=0,
            token_reward=tokens,
            target=target,
            metric=metric,
        )
    db.commit()
