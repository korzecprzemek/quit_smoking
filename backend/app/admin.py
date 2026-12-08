"""Grant/revoke admin for an existing account from a trusted server shell."""

import argparse

from sqlalchemy import select

import app.models  # noqa: F401
from app.db.session import SessionLocal
from app.models.user import User


def main():
    parser = argparse.ArgumentParser(description="Nadaj lub odbierz rolę administratora")
    parser.add_argument("email", help="Adres istniejącego konta")
    parser.add_argument("--revoke", action="store_true", help="Odbierz uprawnienia")
    args = parser.parse_args()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == args.email.strip().lower()))
        if user is None:
            parser.error("Konto nie istnieje. Najpierw zarejestruj je w aplikacji.")
        user.is_admin = not args.revoke
        db.commit()
    print("Odebrano rolę administratora." if args.revoke else "Nadano rolę administratora.")


if __name__ == "__main__":
    main()
