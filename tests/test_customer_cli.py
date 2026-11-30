import pytest
from sqlalchemy.exc import IntegrityError

INITIAL_CUSTOMERS = {1: "Ada", 2: "Sam"}


def test_read_existing_default_and_missing_customer(cli):
    assert cli("main.py") == (0, "{'customer_id': 1, 'name': 'Ada'}", "")
    assert cli("main.py", 2) == (0, "{'customer_id': 2, 'name': 'Sam'}", "")
    assert cli("main.py", 999) == (0, "Kunden saknas", "")


@pytest.mark.parametrize(
    ("script", "args", "database_name"),
    [
        ("main.py", (1, "--sql"), "course_storage"),
        ("tasks.py", ("rename", 1, "Ada ORM", "--sql"), "course_storage"),
        ("relations.py", (1, "--sql"), "orm_relations_lab"),
    ],
)
def test_sql_flag_reaches_engine(script, args, database_name, cli, databases):
    status, _, _ = cli(script, *args)
    assert status == 0
    assert databases.calls == [(database_name, True)]


@pytest.mark.parametrize(
    ("script", "args", "message"),
    [
        ("main.py", ("abc",), "abc"),
        ("tasks.py", ("create", 9000), "Ange namnet inom citattecken"),
        ("tasks.py", ("rename", 1), "Ange namnet inom citattecken"),
        ("tasks.py", ("update", 1, "Ada"), "update"),
    ],
)
def test_invalid_arguments_are_rejected_before_connection(
    script, args, message, cli, databases
):
    status, stdout, stderr = cli(script, *args)
    assert (status, stdout) == (2, "")
    assert message in stderr
    assert databases.calls == []


@pytest.mark.parametrize("name", ["Ada ORM", "N" * 100, 'O\'Neil – "Åsa"'])
@pytest.mark.parametrize("action", ["create", "rename"])
def test_writes_normalized_name_and_commits(action, name, cli, databases):
    customer_id = 9000 if action == "create" else 1
    expected = {"customer_id": customer_id, "name": name}

    assert cli("tasks.py", action, customer_id, f"  {name}  ") == (
        0,
        f"Ny läsning: {expected}",
        "",
    )
    assert cli("main.py", customer_id) == (0, str(expected), "")
    assert databases.customer_rows() == {**INITIAL_CUSTOMERS, customer_id: name}


@pytest.mark.parametrize("action", ["create", "rename"])
@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("", "Namn måste anges"),
        ("   ", "Namn måste anges"),
        ("N" * 101, "Namnet får ha högst 100 tecken"),
    ],
)
def test_invalid_name_changes_no_rows(action, name, message, cli, databases):
    customer_id = 9000 if action == "create" else 1

    assert cli("tasks.py", action, customer_id, name) == (2, message, "")
    assert databases.customer_rows() == INITIAL_CUSTOMERS


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("create", 8999, "För låg"), "Använd bara din egen testpost med ID 9000 eller högre"),
        (("delete", 8999), "Använd bara din egen testpost med ID 9000 eller högre"),
        (("delete", 1), "Använd bara din egen testpost med ID 9000 eller högre"),
        (("rename", 999, "Finns inte"), "Kunden saknas"),
        (("delete", 9000), "Kunden saknas"),
    ],
)
def test_unavailable_operations_change_no_rows(args, message, cli, databases):
    assert cli("tasks.py", *args) == (2, message, "")
    assert databases.customer_rows() == INITIAL_CUSTOMERS


def test_duplicate_create_preserves_original_row(cli, databases):
    assert cli("tasks.py", "create", 9001, "Min testkund")[0] == 0
    assert cli("tasks.py", "create", 9001, "Ny kund") == (
        2,
        "Kunden finns redan",
        "",
    )
    assert databases.customer_rows() == {**INITIAL_CUSTOMERS, 9001: "Min testkund"}


def test_delete_removes_only_selected_test_customer(cli, databases):
    assert cli("tasks.py", "create", 9000, "Första kunden")[0] == 0
    assert cli("tasks.py", "create", 9001, "Andra kunden")[0] == 0

    assert cli("tasks.py", "delete", 9000) == (0, "Ny läsning: None", "")
    assert cli("main.py", 9000) == (0, "Kunden saknas", "")
    assert databases.customer_rows() == {**INITIAL_CUSTOMERS, 9001: "Andra kunden"}


@pytest.mark.parametrize(
    ("operation", "args"),
    [
        ("INSERT", ("create", 9001, "Tillfällig")),
        ("UPDATE", ("rename", 1, "Tillfällig")),
        ("DELETE", ("delete", 9001)),
    ],
)
def test_write_is_rolled_back_when_database_rejects_it(operation, args, cli, databases):
    assert cli("tasks.py", "create", 9000, "Oberoende kund")[0] == 0
    if operation == "DELETE":
        assert cli("tasks.py", "create", 9001, "Kund att bevara")[0] == 0
    before = databases.customer_rows()
    databases.fail_after_write(operation)

    with pytest.raises(IntegrityError, match="test write failure"):
        cli("tasks.py", *args)

    assert databases.customer_rows() == before
