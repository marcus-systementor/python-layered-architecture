from getpass import getpass
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine


_ENV_FILE = Path(__file__).with_name(".env")


def make_engine(database="course_storage", echo=False):
    # Läs labbets .env. Redan angivna terminalvariabler gäller före filens värden.
    # Läs lösenordet som det står även om det innehåller text som liknar en variabel.
    load_dotenv(_ENV_FILE, override=False, interpolate=False)

    user = os.getenv("DB_USER") or input("MySQL-användare: ").strip()
    password = os.getenv("DB_PASSWORD")
    if password is None:
        password = getpass("MySQL-lösenord: ")

    # Bygg anslutnings-URL:en från separata värden så att specialtecken hanteras.
    url = URL.create(
        "mysql+mysqlconnector",
        username=user,
        password=password,
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=database,
    )
    return create_engine(url, echo=echo)  # Engine sköter anslutningar åt sessionerna.
