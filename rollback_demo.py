import argparse

from sqlalchemy.orm import Session

from database import make_engine
from main import read_customer
from models import Customer


def demonstrate_rollback(engine, customer_id=1):
    before = read_customer(engine, customer_id)
    if before is None:
        raise LookupError("Kunden saknas")
    print("Före:", before["name"])

    temporary_name = "Tillfälligt ORM-namn"
    if before["name"] == temporary_name:
        temporary_name = "Tillfälligt ORM-namn 2"

    # Hämta objektet i skrivsessionen så att den följer ändringen av namnet.
    with Session(engine) as session:
        customer = session.get(Customer, customer_id)
        customer.rename(temporary_name)
        session.flush()  # Skickar UPDATE i den pågående transaktionen.
        print("Efter flush:", customer.name)
        session.rollback()  # Ångrar uppdateringen som skickades vid flush.

    # En ny session läser från databasen efter att den gamla transaktionen har avslutats.
    after = read_customer(engine, customer_id)
    print("Ny session efter rollback:", after["name"])
    return before, after


def main():
    parser = argparse.ArgumentParser(description="Visa flush och rollback med en egen testkund")
    parser.add_argument(
        "customer_id", type=int, nargs="?", default=1,
        help="ID för testkunden du vill prova demon med",
    )
    args = parser.parse_args()
    engine = make_engine(echo=True)
    try:
        demonstrate_rollback(engine, args.customer_id)
    except LookupError as error:
        print(error)
        raise SystemExit(2) from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
