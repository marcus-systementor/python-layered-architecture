import pytest
from sqlalchemy import event


@pytest.mark.parametrize(
    ("customer_id", "lines"),
    [
        (1, ["Kund 1: Ada", "Order 11: Tangentbord", "Order 12: Mus"]),
        (2, ["Kund 2: Sam", "Order 13: Skärm"]),
        (3, ["Kund 3: Liv", "Inga orders"]),
        (999, ["Kunden saknas"]),
    ],
)
def test_order_lookup_covers_matches_empty_and_missing(customer_id, lines, cli, databases):
    status, output, error = cli("relations.py", customer_id)

    assert (status, output.splitlines(), error) == (0, lines, "")
    assert databases.calls == [("orm_relations_lab", False)]
    assert databases.customer_rows() == {1: "Ada", 2: "Sam"}
    assert databases.customer_rows("orm_relations_lab") == {1: "Ada", 2: "Sam", 3: "Liv"}


@pytest.mark.parametrize(
    ("saved_name", "temporary_name"),
    [
        ("Tidigare sparat namn", "Tillfälligt ORM-namn"),
        ("Tillfälligt ORM-namn", "Tillfälligt ORM-namn 2"),
    ],
)
def test_rollback_demo_sends_update_but_preserves_saved_name(
    saved_name, temporary_name, cli, databases, monkeypatch
):
    assert cli("tasks.py", "rename", 1, saved_name)[0] == 0
    make_engine = databases.make_cli_engine
    updates = []

    def make_recording_engine(*args, **kwargs):
        engine = make_engine(*args, **kwargs)

        @event.listens_for(engine, "after_cursor_execute")
        def record_updates(connection, cursor, statement, params, context, executemany):
            if statement.lstrip().upper().startswith("UPDATE"):
                updates.append(statement)

        return engine

    monkeypatch.setattr("database.make_engine", make_recording_engine)
    status, output, error = cli("rollback_demo.py")

    assert (status, error) == (0, "")
    demo_lines = [
        line for line in output.splitlines()
        if line.startswith(("Före:", "Efter flush:", "Ny session efter rollback:"))
    ]
    assert demo_lines == [
        f"Före: {saved_name}",
        f"Efter flush: {temporary_name}",
        f"Ny session efter rollback: {saved_name}",
    ]
    assert len(updates) == 1
    assert databases.customer_rows() == {1: saved_name, 2: "Sam"}


def test_rollback_demo_uses_the_selected_test_customer(cli, databases):
    assert cli("tasks.py", "create", 9001, "Min testkund")[0] == 0
    before = databases.customer_rows()

    status, output, error = cli("rollback_demo.py", 9001)

    assert (status, error) == (0, "")
    assert output.splitlines() == [
        "Före: Min testkund",
        "Efter flush: Tillfälligt ORM-namn",
        "Ny session efter rollback: Min testkund",
    ]
    assert databases.customer_rows() == before


def test_rollback_demo_explains_when_the_selected_customer_is_missing(cli, databases):
    before = databases.customer_rows()

    assert cli("rollback_demo.py", 9001) == (2, "Kunden saknas", "")
    assert databases.customer_rows() == before
