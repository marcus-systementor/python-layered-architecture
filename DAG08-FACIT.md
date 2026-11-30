# Dag 8 – facit och körkommandon

Den här genomgången beskriver de färdiga ORM-flödena i startversionen av Dag 9. Labbets huvuduppgift för måndag finns i [README.md](README.md). Du kan köra flödena i terminalen och kontrollera samma data i DBeaver.

## 1. Läs en kund

Installera paket enligt [steg 0 i README](README.md#0-starta-från-gröna-tester). Kör hela [setup.sql](setup.sql) i DBeaver mot din MySQL-server. Skriptet använder `course_storage` och sätter in kund 1 och 2 om de saknas. Det bevarar namn som redan finns.

Kör från labbets rot. Lägg dina lokala MySQL-uppgifter i `.env` enligt [README](README.md#förbered-din-mysql-anslutning-med-env). Om användarnamn eller lösenord saknas frågar programmet i terminalen.

```bash
python main.py 1 --sql
python main.py 999
```

Jämför i DBeaver.

```sql
SELECT customer_id, name
FROM course_storage.customers
WHERE customer_id IN (1, 999)
ORDER BY customer_id;
```

`read_customer()` hämtar på primärnyckeln med `session.get(Customer, customer_id)`. För kund 1 ska Python och DBeaver visa samma namn. Om ID 999 är ledigt får du **Kunden saknas** med Python och ingen rad för det ID:t i DBeaver. Välj ett annat saknat ID om du redan har lagt in kund 999.

## 2. Spara ett giltigt namn och avvisa ett ogiltigt

Välj ett ledigt ID från 9000 och uppåt och skapa en egen testkund. Exemplen använder 9001. Byt konsekvent om det ID:t är upptaget. Spara testkunden till steg 3.

```bash
python main.py 9001
python tasks.py create 9001 "Min testkund"
python tasks.py rename 9001 "  Ada Arkitektur  " --sql
python tasks.py rename 9001 "   "
python main.py 9001
```

I [tasks.py](tasks.py) gör `rename_customer()` uppslaget och namnbytet i samma transaktionsblock. Ett saknat ID ger `LookupError`. I [models.py](models.py) använder `Customer.rename()` funktionen `normalize_name()`, som trimmar omgivande blanksteg och avvisar tomma namn och namn över 100 tecken. Programmet ska läsa `Ada Arkitektur` efter det giltiga försöket och efter försöket med blanksteg. Testsviten kontrollerar också fallet där kundens ID saknas.

## 3. Skapa och ta bort egen testkund

Testkunden du skapade i steg 2 ska gå att läsa. Prova att registrera samma ID igen, ta bort den egna testkunden och sök sedan på ID:t på nytt.

```bash
python main.py 9001
python tasks.py create 9001 "Försök med samma ID"
python main.py 9001
python tasks.py delete 9001
python main.py 9001
python main.py 1
```

`create_customer()` kräver minst ID 9000, normaliserar namnet, kontrollerar om ID:t finns och anropar `session.add()`. Dubblettförsöket lämnar det sparade namnet kvar. `delete_test_customer()` tillämpar samma ID-gräns och anropar `session.delete()` på den hämtade kunden. Transaktionsblocket bekräftar en lyckad operation. Efter borttagningen ska din testkund saknas. Kund 1 ska fortfarande gå att läsa.

## 4. Följ flush och rollback

Skapa en egen testkund på ett ledigt ID från 9000 och uppåt. Byt 9001 i samtliga kommandon om det ID:t redan används.

```bash
python main.py 9001
python tasks.py create 9001 "Min testkund"
python rollback_demo.py 9001
python main.py 9001
python tasks.py delete 9001
```

I [rollback_demo.py](rollback_demo.py) ändras din testkund tillfälligt i transaktionen. `flush()` skickar uppdateringen till MySQL. Efter `rollback()` ska **Ny session efter rollback** visa samma namn som **Före**. Mellan dem visar **Efter flush** det tillfälliga namnet. Jämför med läsningen efter att demon har avslutats.

## 5. Läs kundens order med SQL och ORM

Kör [setup_relations.sql](setup_relations.sql) i DBeaver en gång om `orm_relations_lab` saknas. Relationsdemon använder den separata databasen.

```bash
python relations.py 1 --sql
python relations.py 2
python relations.py 3
python relations.py 999
```

```sql
SELECT c.customer_id, c.name, o.order_id
FROM orm_relations_lab.customers AS c
LEFT JOIN orm_relations_lab.orders AS o
    ON o.customer_id = c.customer_id
WHERE c.customer_id IN (1, 2, 3, 999)
ORDER BY c.customer_id, o.order_id;
```

| Kund-ID | Resultat med startdata |
| --- | --- |
| 1 | Order 11 och 12 |
| 2 | Order 13 |
| 3 | Kunden finns och ordersamlingen är tom. SQL visar en kundrad med `NULL` för order-ID. |
| 999 | Kunden saknas. SQL ger ingen rad för det här ID:t. |

I [relations.py](relations.py) läses `customer.orders` medan sessionen är öppen. Resultatet kopieras till vanliga Pythonvärden, och orderna visas i ID-ordning.

## 6. Förklara relationen

`Customer` mappar tabellen `customers`, där `customer_id` är primärnyckel. `Order` mappar `orders`, där `order_id` är primärnyckel och `customer_id` är främmande nyckel till `customers.customer_id`. En kund kan ha noll, en eller flera order. Varje order hör till en kund.

`order.customer_id` är det lagrade heltalet. `order.customer` är kundobjektet som kan nås via ORM-relationen. `customer.orders` leder i andra riktningen. Kundklassens `rename()` i kundövningen är ett exempel på beteende hos ett objekt.

## 7. Överför arbetssättet till ditt eget projekt

Välj en tabell och matcha namn, primärnyckel och kolumner med din mappade Pythonklass. Visa ett lyckat uppslag, ett saknat ID och en kontrollerad ändring på egen testdata. Läs om från en ny session. Prova sedan ett avvisat värde och kontrollera att det tidigare värdet finns kvar.

Mappa därefter ett verkligt 1:N-samband. Rita klasserna och markera var den främmande nyckeln finns. Spara kod, körinstruktioner och dina förväntade och faktiska resultat i projektet. Förbered gärna samma flöde för Dag 9.

**Kör testsviten för labbrepot igen** med `python -m pytest -q` om du vill kontrollera facitflödena automatiskt. Testerna använder isolerad SQLite och den manuella genomgången ovan använder MySQL.
