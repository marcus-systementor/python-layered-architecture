import argparse

from sqlalchemy.orm import Session

from database import make_engine
from main import read_customer
from models import Customer, normalize_name

TEST_CUSTOMER_MIN_ID = 9000


def rename_customer(engine, customer_id, new_name):
    # Sessionen använder engine för att få en anslutning. begin() håller ihop uppslag och ändring.
    with Session(engine) as session, session.begin():
        # Ett lyckat avslut gör commit. Om ett undantag lämnar blocket görs rollback.
        customer = session.get(Customer, customer_id)
        if customer is None:
            raise LookupError("Kunden saknas")
        customer.rename(new_name)  # Objektet validerar namnet. Sessionen följer ändringen.


def create_customer(engine, customer_id, name):
    # Reservera ID från 9000 och uppåt för testkunder.
    if customer_id < TEST_CUSTOMER_MIN_ID:
        raise ValueError("Använd bara din egen testpost med ID 9000 eller högre")
    clean_name = normalize_name(name)
    with Session(engine) as session, session.begin():
        if session.get(Customer, customer_id) is not None:
            raise ValueError("Kunden finns redan")
        # Registrera det nya objektet för INSERT när sessionen gör flush.
        session.add(Customer(customer_id=customer_id, name=clean_name))


def delete_test_customer(engine, customer_id):
    if customer_id < TEST_CUSTOMER_MIN_ID:
        raise ValueError("Använd bara din egen testpost med ID 9000 eller högre")
    with Session(engine) as session, session.begin():
        customer = session.get(Customer, customer_id)
        if customer is None:
            raise LookupError("Kunden saknas")
        session.delete(customer)  # Markerar den hämtade kunden för DELETE vid nästa flush.


def main():
    parser = argparse.ArgumentParser(description="Dina ORM-uppgifter")
    parser.add_argument("action", choices=["rename", "create", "delete"])
    parser.add_argument("customer_id", type=int)
    parser.add_argument("name", nargs="?")
    parser.add_argument("--sql", action="store_true")
    args = parser.parse_args()
    if args.action != "delete" and args.name is None:
        parser.error("Ange namnet inom citattecken")
    engine = make_engine(echo=args.sql)
    try:
        if args.action == "rename":
            rename_customer(engine, args.customer_id, args.name)
        elif args.action == "create":
            create_customer(engine, args.customer_id, args.name)
        else:
            delete_test_customer(engine, args.customer_id)
        # Ett nytt uppslag med en egen session visar vad som faktiskt sparades.
        print("Ny läsning:", read_customer(engine, args.customer_id))
    except (ValueError, LookupError) as error:
        print(error)
        raise SystemExit(2)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
