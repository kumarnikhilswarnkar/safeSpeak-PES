"""Prepare the database of the online demo: migrations, sample rules, demo accounts and a few
synthetic complaints. Runs at every start and returns quickly when nothing is missing, because
a free host starts the container again after each quiet period.

DEMO_PASSWORD   demo accounts that may be shown to visitors
STAFF_PASSWORD  administrator, Dean and Director accounts (keep it private)
Existing accounts, passwords and complaints are never changed.
"""
import os
import subprocess
import sys
import time

import psycopg
from alembic.config import Config
from alembic.script import ScriptDirectory

PRIVATE_ACCOUNTS = {"demo.admin", "demo.higher", "demo.director"}
MIN_PASSWORD = 10
SAMPLE_COMPLAINTS = [
    ("demo.student", "The projector in classroom 204 has not been working for two weeks."),
    ("demo.student", "The hostel mess food is stale and the warden has not responded to our complaint for a week."),
    ("demo.student", "My internal marks for the last test are not updated on the portal."),
    ("demo.teaching", "The library does not have enough copies of the prescribed textbook."),
    ("demo.student", "There is some issue, please check."),
]


def connect() -> psycopg.Connection:
    url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
    for _ in range(30):
        try:
            return psycopg.connect(url, connect_timeout=10)
        except psycopg.Error as exc:  # never print the URL: it contains the password
            print(f"waiting for the database ({type(exc).__name__})", flush=True)
            time.sleep(3)
    sys.exit("The database is not reachable. Check DATABASE_URL and that the database is running.")


def state() -> tuple[str | None, int, int]:
    """(schema revision, number of users, number of complaints)"""
    with connect() as conn:
        if conn.execute("SELECT to_regclass('public.alembic_version')").fetchone()[0] is None:
            return None, 0, 0
        revision = conn.execute("SELECT version_num FROM alembic_version").fetchone()
        users = conn.execute("SELECT count(*) FROM users").fetchone()[0]
        complaints = conn.execute("SELECT count(*) FROM complaints").fetchone()[0]
        return revision[0] if revision else None, users, complaints


def seed_accounts() -> None:
    passwords = {True: os.environ.get("STAFF_PASSWORD", "").strip(), False: os.environ.get("DEMO_PASSWORD", "").strip()}
    if min(map(len, passwords.values())) < MIN_PASSWORD:
        sys.exit(f"DEMO_PASSWORD and STAFF_PASSWORD must each have at least {MIN_PASSWORD} characters.")
    os.environ["DEMO_CREDENTIALS_FILE"] = os.devnull  # do not write passwords to a file
    from seed import demo_users

    everyone = demo_users.DEMO_USERS
    for private, password in passwords.items():
        os.environ["DEMO_PASSWORD"] = password
        demo_users.DEMO_USERS = [u for u in everyone if (u.local_part in PRIVATE_ACCOUNTS) == private]
        if demo_users.seed(reset_passwords=False) != 0:
            sys.exit("The demo accounts could not be created.")


def seed_complaints() -> None:
    from sqlalchemy import select

    from app.core.config import get_settings
    from app.db.session import create_db_engine, create_session_factory
    from app.models import User
    from app.services import complaint_service
    from app.services.triage_service import load_triage_model

    settings = get_settings()
    model = load_triage_model(settings)
    engine = create_db_engine(settings.database_url)
    with create_session_factory(engine)() as db:
        for local_part, text in SAMPLE_COMPLAINTS:
            user = db.scalar(select(User).where(User.email == f"{local_part}@{settings.email_domains[0]}"))
            complaint_service.submit(db, settings, model, user, text)
    engine.dispose()
    print(f"Added {len(SAMPLE_COMPLAINTS)} synthetic complaints.")


def main() -> None:
    revision, users, complaints = state()
    if revision != ScriptDirectory.from_config(Config("alembic.ini")).get_current_head():
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
    if users == 0:
        seed_accounts()
    if complaints == 0:
        seed_complaints()
    print("Database ready.", flush=True)


if __name__ == "__main__":
    main()
