import os
from unittest.mock import patch

import database


def test_mysql_engine_loads_dotenv_and_respects_shell_environment(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DB_USER=lab_user\n"
        "DB_PASSWORD='fake@pw#${DEMO}'\n"
        "DB_HOST=file-db.example\n"
        "DB_PORT=3307\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(database, "_ENV_FILE", env_file)
    monkeypatch.setattr(database, "create_engine", lambda url, echo: (url, echo))

    with patch.dict(os.environ, {"DB_HOST": "shell-db.example"}, clear=True):
        url, echo = database.make_engine(database="orm_relations_lab", echo=True)

    assert url.drivername == "mysql+mysqlconnector"
    assert url.username == "lab_user"
    assert url.password == "fake@pw#${DEMO}"
    assert (url.host, url.port, url.database) == (
        "shell-db.example", 3307, "orm_relations_lab"
    )
    assert echo is True


def test_empty_password_in_dotenv_is_used_without_prompt(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("DB_USER=lab_user\nDB_PASSWORD=''\n", encoding="utf-8")
    monkeypatch.setattr(database, "_ENV_FILE", env_file)
    monkeypatch.setattr(database, "create_engine", lambda url, echo: url)

    def unexpected_prompt(_):
        raise AssertionError("A configured empty MySQL password must not prompt")

    monkeypatch.setattr(database, "getpass", unexpected_prompt)
    with patch.dict(os.environ, {}, clear=True):
        url = database.make_engine()

    assert url.password == ""
    assert (url.host, url.port, url.database) == ("127.0.0.1", 3306, "course_storage")
