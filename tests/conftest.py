"""Run the original CLI entry points with local, isolated SQLite databases."""

from pathlib import Path
import runpy
import sys

import pytest
from sqlalchemy import URL, create_engine, event

import database

LAB_ROOT = Path(__file__).resolve().parents[1]


def make_sqlite_engine(path):
    engine = create_engine(URL.create("sqlite", database=str(path)))

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")

    return engine


class TestDatabases:
    def __init__(self, path):
        self.paths = {
            "course_storage": path / "customers.sqlite",
            "orm_relations_lab": path / "relations.sqlite",
        }
        self.calls = []
        self.engines = {
            name: make_sqlite_engine(location) for name, location in self.paths.items()
        }

        for engine in self.engines.values():
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE TABLE customers (customer_id INT PRIMARY KEY, "
                    "name VARCHAR(100) NOT NULL)"
                )
                connection.exec_driver_sql(
                    "INSERT INTO customers VALUES (1, 'Ada'), (2, 'Sam')"
                )

        with self.engines["orm_relations_lab"].begin() as connection:
            connection.exec_driver_sql("INSERT INTO customers VALUES (3, 'Liv')")
            connection.exec_driver_sql(
                "CREATE TABLE orders (order_id INT PRIMARY KEY, "
                "customer_id INT NOT NULL REFERENCES customers(customer_id), "
                "description VARCHAR(100) NOT NULL)"
            )
            # Insert out of order so that the CLI has to sort the relation.
            connection.exec_driver_sql(
                "INSERT INTO orders VALUES (12, 1, 'Mus'), "
                "(13, 2, 'Skärm'), (11, 1, 'Tangentbord')"
            )

    def make_cli_engine(self, database="course_storage", echo=False):
        self.calls.append((database, echo))
        # Record the flag without adding SQLAlchemy's stdout handler to pytest's capture.
        return make_sqlite_engine(self.paths[database])

    def customer_rows(self, database="course_storage"):
        with self.engines[database].connect() as connection:
            result = connection.exec_driver_sql(
                "SELECT customer_id, name FROM customers ORDER BY customer_id"
            )
            return dict(result.tuples().all())

    def fail_after_write(self, operation):
        with self.engines["course_storage"].begin() as connection:
            # SQLite FAIL aborts the statement but keeps changes it already made.
            # The application must roll back for the original row state to survive.
            connection.exec_driver_sql(
                f"CREATE TRIGGER reject_write AFTER {operation} ON customers "
                "BEGIN SELECT RAISE(FAIL, 'test write failure'); END"
            )


@pytest.fixture
def databases(tmp_path, monkeypatch):
    databases = TestDatabases(tmp_path)
    monkeypatch.setattr(database, "make_engine", databases.make_cli_engine)
    try:
        yield databases
    finally:
        for engine in databases.engines.values():
            engine.dispose()


@pytest.fixture
def cli(databases, monkeypatch, capsys):
    def run(script, *args):
        path = LAB_ROOT / script
        monkeypatch.setattr(sys, "argv", [str(path), *map(str, args)])
        try:
            runpy.run_path(str(path), run_name="__main__")
        except SystemExit as error:
            exit_code = error.code
        else:
            exit_code = 0

        captured = capsys.readouterr()
        return exit_code, captured.out.strip(), captured.err.strip()

    return run
