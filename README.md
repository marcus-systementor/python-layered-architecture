# Dag 9 – Dela upp en fungerande ORM-applikation

**Individuell labb.** Börja efter presentationen och arbeta i din egen takt genom steg 0–5. Startkoden är en färdig version av dag 8. Den kan redan läsa, skapa, ändra och ta bort kunder, visa kundens order och demonstrera rollback.

Du ska **refaktorera** namnbytet och övriga kundfall. Det betyder att du ändrar kodens organisation och bevarar det som användaren kan se: kommandon, utskrifter, fel och sparad data. Efter labben kan du följa ett anrop genom koden och förklara vem som ansvarar för namnregeln, databasåtkomsten och transaktionen.

| Steg | Vad du gör | Miljö |
| --- | --- | --- |
| 0 | Installera och kör startkodens tester | SQLite via pytest |
| 1 | Kartlägg namnbytet före ändringen | Läs kod och kör pytest |
| 2 | Flytta namnbytet till en service | SQLite via pytest |
| 3A–D | Flytta databasåtkomsten till ett repository | SQLite via pytest |
| 4 | Följ anropskedjan och prova med egen testkund | Lokal MySQL |
| 5 | Förklara lösningen och spara arbetet | Reflektion och pytest |

[Dag 8 – facit och körkommandon](DAG08-FACIT.md) är frivillig repetition. Steg 0–3 använder automatiska tester med tillfälliga SQLite-databaser. Du kan genomföra dem innan du har ställt in MySQL.

## Vem gör vad?

Ett **användarfall** är något en användare vill få gjort, till exempel att byta namn på en kund. I startkoden samlar `tasks.py` både terminalens argument och utskrifter och flera kundfall. När vi delar upp ansvaret kan utskrifter, kundregler och uppslag ändras där de hör hemma.

| Del | Uppgift i namnbytet |
| --- | --- |
| Konsol, `tasks.py` | Läser ID och namn från kommandoraden. Anropar servicen och visar resultat eller fel. |
| Service, `customer_service.py` | Samordnar namnbytet. Öppnar session och transaktion, hämtar kunden och ber den byta namn. |
| Repository, `customer_repository.py` | Hanterar databasåtkomst. Tar emot servicens befintliga session och hämtar kunden med `session.get()`. |
| Domänmodell, `Customer` i `models.py` | Representerar en kund. `Customer.rename()` tillämpar namnregeln. Samma klass är mappad till tabellen `customers`. |
| Databas, MySQL vid manuell körning | Lagrar kundraderna. SQLite fyller motsvarande roll under testerna. |

Konsol, service och repository är applikationens tre lager. Domänmodellen används av servicen och hämtas genom repositoryt. MySQL är lagringen utanför applikationslagren. När repositoryt lämnar tillbaka ett kundobjekt anropar **servicen** `customer.rename(new_name)` på objektet.

## 0. Starta från gröna tester

**Gör och förstå.** Öppna mappen med `requirements.txt` i VS Code och kör följande från dess terminal. Du behöver Python 3.11 eller senare. En virtuell miljö ger labbet egna paket. `requirements.txt` installerar bland annat SQLAlchemy, MySQL-drivrutinen, pytest och python-dotenv.

**Windows med Git Bash**

```bash
python --version
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

<details>
<summary>Extra stöd · PowerShell eller macOS/Linux</summary>

**PowerShell**

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Använd `.\.venv\Scripts\python.exe` i stället för `python` i resten av instruktionerna.

**macOS/Linux**

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

</details>

**Kontroll.** Alla tester ska passera på startkoden. De startar programmens vanliga kommandon men ersätter `database.make_engine` med en anslutning till tillfällig SQLite-data. Testkunderna där skapas på nytt för varje test. Under steg 1–5 behåller du testfilerna och konsolprogrammens anrop till `database.make_engine`. Testerna fångar regressioner, alltså beteenden som slutade fungera efter en ändring. Steg 4 innehåller även en egen granskning av ansvaren i din kod.

**Om något går fel.** Om `pytest` saknas använder terminalen ofta en annan Python än den där paketen installerades. Kontrollera den virtuella miljön och arbetsmappen. Vid ett misslyckat test visar `python -m pytest -x -vv` det första felet med mer detaljer.

### Förbered din MySQL-anslutning med `.env`

Gör detta nu eller när du når steg 4. Kopiera [.env.example](.env.example) till `.env` i labbets rot. Om `.env` redan finns kan du öppna och uppdatera den direkt.

```bash
cp .env.example .env
```

I PowerShell använder du `Copy-Item .env.example .env`. Ersätt varje `YOUR_...` med ditt värde från samma lokala MySQL-anslutning som du använder i DBeaver. `DB_PORT` ska vara ett heltal, ofta `3306`, och `DB_HOST` är ofta `127.0.0.1`. Sätt ditt eget `DB_USER` och `DB_PASSWORD`. Ett avsiktligt tomt lösenord skrivs `DB_PASSWORD=''`.

`database.py` läser filen med python-dotenv. Variabler som redan finns i terminalens miljö har företräde. Om användarnamn eller lösenord saknas frågar programmet i terminalen. `.env` finns i `.gitignore`. Spara dina uppgifter lokalt och dela endast mallen `.env.example`.

## 1. Kartlägg namnbytet

**Gör och förstå.** Läs koden innan du flyttar den. Följ hur programmet skulle hantera `python tasks.py rename 9001 "  Ada Arkitektur  "` när en egen testkund redan finns. Du kör skrivkommandona först i steg 4.

1. Börja i `main()` i [tasks.py](tasks.py). Hitta argumenten, anropet till `rename_customer()` och utskriften **Ny läsning**.
2. Följ `rename_customer()` från `Session(engine)` till uppslaget med `session.get(Customer, customer_id)`, beslutet när kunden saknas och anropet till `customer.rename(new_name)`.
3. Läs `Customer.rename()` och `normalize_name()` i [models.py](models.py). Hitta vad som händer med omgivande blanksteg, ett tomt namn och ett namn längre än 100 tecken efter trimning.
4. Följ till sist `read_customer()` i [main.py](main.py). Det anropet använder en ny session och läser det som faktiskt sparades.

**Skriv.** Skissa var argument, uppslag, namnregel, transaktion och utskrift finns före ändringen i [REFLECTION.md](REFLECTION.md). Skriv sedan vad du förväntar dig för en giltig ändring av kund 9001, ett namn med bara blanksteg och ett saknat ID.

<details>
<summary>Extra stöd · Håll isär de två uppslagen</summary>

Det första uppslaget sker inom namnbytets transaktion. Det ger servicen det objekt som ska ändras. Efterläsningen ger konsolen ett nytt svar från lagringen. Om `rename_customer()` avvisar ändringen går konsolen till sin felhantering, och du kan själv kontrollera det sparade namnet med ett nytt läskommando.

</details>

**Kontroll.** Peka ut var funktionsanropet till modellen finns och i vilken fil namnregeln står. Kör `python -m pytest -q`.

## 2. Flytta namnbytet till en service

**Gör och förstå.** Flytta användarfallet som en enhet. Terminalen ska kunna sköta argument och utskrifter medan servicen sköter namnbytet.

1. Skapa `customer_service.py`. Flytta hela `rename_customer(engine, customer_id, new_name)` från `tasks.py` dit. Lägg till de importer som funktionen själv behöver.
2. Importera `rename_customer` i `tasks.py` och låt det befintliga kommandot anropa den. Låt kommandots argument, felhantering och efterläsning vara kvar. Skapande och borttagning ligger kvar i `tasks.py` till steg 3.
3. Behåll session, uppslag, kontroll av saknad kund och `customer.rename(new_name)` i samma funktion. I detta delsteg gör servicen uppslaget direkt.

<details>
<summary>Extra stöd · Var börjar och slutar transaktionen?</summary>

`Session(engine)` skapar en session som hanterar ORM-objekten och får en anslutning via `engine` vid behov. `session.begin()` avgränsar transaktionen. Ett lyckat avslut bekräftar ändringarna med commit. Ett undantag som lämnar blocket leder till rollback. Låt därför `ValueError` och `LookupError` nå den befintliga felhanteringen i `tasks.py`, utanför transaktionsblocket.

</details>

**Kontroll.** Kör `python -m pytest -q`. Kontrollera att `rename_customer` har en definition i servicen och ett anrop från konsolen. Om koden ger `NameError`, kontrollera att `Session` och `Customer` finns importerade i filen som nu använder dem. `tasks.py` använder dem fortfarande för de kundfall som ännu ligger kvar där.

## 3. Skapa ett repository och flytta läsning och skrivning

**Gör och förstå.** Repositoryt samlar databasåtkomsten. Det får sessionen av den servicefunktion som behöver lagra eller hämta något. Då arbetar alla uppslag och skrivningar i samma användarfall inom samma transaktion och kan bekräftas eller ångras tillsammans. I det här upplägget finns `Session(engine)`, `session.begin()` och beslut om commit och rollback i skrivservicen. Repositoryt använder sessionen det får till `get()`, `add()` och `delete()`.

Kör `python -m pytest -q` efter **varje** delsteg och rätta eventuella fel innan du fortsätter.

### 3A. Flytta kunduppslaget för namnbytet

**Ändra.** Skapa `customer_repository.py` och en funktion `get_customer(session, customer_id)`. Flytta uppslaget med `session.get(Customer, customer_id)` dit. Funktionen ska ge tillbaka kunden eller `None`. Importera och anropa den från `rename_customer()` i `customer_service.py`. Skicka sessionen som servicen öppnar.

| Före i servicefunktionen | Efter i samma servicefunktion |
| --- | --- |
| `customer = session.get(Customer, customer_id)` | `customer = get_customer(session, customer_id)` |

Servicen hanterar fortfarande saknad kund och anropar `customer.rename(new_name)`. Då ändras kundobjektets `name`. SQLAlchemy följer ändringen på det mappade objektet och skickar vid **flush** ett `UPDATE` om värdet ändrats. Flush skickar SQL inom den öppna transaktionen. **Commit** bekräftar transaktionen. **Rollback** ångrar ändringar som fortfarande tillhör den öppna transaktionen.

**Kontroll.** Kör testsviten. Gå till definitionen av `get_customer()` och följ parametern `session` tillbaka till servicefunktionens `with`-block. Kontrollera att ett giltigt namn syns vid en ny läsning och att ett avvisat namn lämnar det gamla kvar.

<details>
<summary>Extra stöd · Ett uppslag räcker i 3A</summary>

Börja med en vanlig funktion. Importera `Customer` i repositorymodulen. `session.get()` slår upp kunden med primärnyckeln och kan återanvända ett objekt som sessionen redan håller reda på. Inom en session finns en gemensam instans per inläst databasidentitet. Det kallas **identity map**. Om kunden saknas får du `None`. Servicen översätter det till `LookupError("Kunden saknas")` i namnbytesfallet.

</details>

### 3B. Flytta skapandet av en kund

**Ändra.** Flytta `create_customer()` från `tasks.py` till `customer_service.py` och importera den i `tasks.py`. Låt servicen fortsätta kontrollera gränsen för test-ID, normalisera namnet med `normalize_name()` och avgöra om ID:t redan används. Använd `get_customer()` till uppslaget. Lägg till `add_customer(session, customer)` i repositoryt och flytta dit anropet till `session.add(customer)`.

**Kontroll.** Kör testsviten. Ett giltigt anrop ska spara en ny testkund. Ett dubblettförsök ska ge `Kunden finns redan` och bevara den befintliga raden. Om skyddet för låga ID:n faller bort, leta efter var gränsen `TEST_CUSTOMER_MIN_ID` används. Under delstegen kan borttagningen i `tasks.py` importera konstanten från servicen eller behålla den lokalt tills även borttagningen har flyttat.

### 3C. Flytta borttagningen av en kund

**Ändra.** Flytta `delete_test_customer()` från `tasks.py` till `customer_service.py` och importera den i `tasks.py`. Använd `get_customer()` för uppslaget. Lägg till `delete_customer(session, customer)` i repositoryt och flytta dit `session.delete(customer)`. Behåll ID-skyddet och felmeddelandet för en saknad kund i servicen.

**Kontroll.** Kör testsviten. Bara den valda testkunden ska försvinna och ID under 9000 ska avvisas även här. Läs terminalens importlista och ta bort importer som blev överflödiga när skrivfallen flyttades. Behåll en gemensam ID-gräns för skapande och borttagning.

### 3D. Samla läsningen i servicen

**Ändra.** Flytta `read_customer(engine, customer_id)` från `main.py` till `customer_service.py` och ersätt uppslaget med `get_customer(session, customer_id)`. Returnera fortfarande `None` om kunden saknas. Kopiera annars kundens ID och namn till en vanlig dictionary medan sessionen är öppen. Ändra importen så att `main.py`, efterläsningen i `tasks.py` och läsningen i `rollback_demo.py` använder samma servicefunktion.

**Kontroll.** Kör testsviten. Befintlig respektive saknad kund ska ge samma svar som före ändringen. Rollback-demon ska fortfarande visa det sparade namnet efter återställning. Testerna för `relations.py` kontrollerar orderdemon i sin separata testdatabas.

<details>
<summary>Extra stöd · Importer och typer efter steg 3</summary>

Konsolprogrammen importerar servicen. Servicen importerar repositoryfunktionerna och de modellbegrepp den använder. Repositoryt importerar `Customer` för uppslaget. Repositoryt behöver ingen import från konsolen eller servicen. Om du får ett fel om cirkulära importer, leta efter en import tillbaka mot konsolen. Läsfunktionen behöver bara `with Session(engine) as session:` för sitt uppslag och returnerar de enkla värdena som konsolen skriver ut.

</details>

## 4. Kontrollera ansvaren och kör mot MySQL

**Gör och förstå.** Kontrollera både kodens uppdelning och att beteendet stämmer i MySQL. Gröna SQLite-tester verifierar de beteenden testfallen täcker. Visa därutöver ansvaren genom att själv följa koden.

### Följ anropskedjan

1. Börja i `tasks.py`. Hitta där terminalen skickar namnbytet till `rename_customer()` i `customer_service.py`.
2. Följ `get_customer(session, customer_id)` in i `customer_repository.py`. Peka ut `session.get(Customer, customer_id)` och hur ett `Customer`-objekt lämnas tillbaka till servicen.
3. Följ sedan `customer.rename(new_name)` från servicen till `Customer` i `models.py`. Peka ut regeln och förklara varför den hör till kundmodellen.
4. Peka ut var skrivtransaktionen börjar, vem som bekräftar den och varför repositoryt använder samma session. Hitta också efterläsningen som går via `read_customer()` och använder en ny session.

Om du hittar `Session`, `commit()` eller terminalutskrifter i `customer_repository.py`, jämför med ansvarstabellen och flytta ansvaret till rätt del. Om konsolen fortfarande öppnar en session eller gör kunduppslag direkt, följ stegen 3A–D igen.

### Förbered säkra testdata

Använd din lokala MySQL-databas `course_storage` med `.env` från steg 0. Kör [setup.sql](setup.sql) i DBeaver om tabellen eller startkunderna saknas. Skriptet lägger till saknade startkunder och bevarar befintliga namn. Du **läser** kund 1 och gör alla manuella skrivförsök på en testkund som du själv skapar.

```bash
python main.py 1
python main.py 9001
```

Anteckna det namn kund 1 visar. Om 9001 visar **Kunden saknas** kan du använda det. Om ID:t är upptaget, leta upp ett ledigt ID från 9000 och uppåt. Byt då 9001 i samtliga kommandon och i SQL-frågan nedan. Använd aldrig en befintlig kund som testpost.

### Kör ett godkänt och två avvisade försök

```bash
python tasks.py create 9001 "Min testkund"
python tasks.py rename 9001 "  Ada Arkitektur  " --sql
python main.py 9001
python tasks.py rename 9001 "   "
python main.py 9001
python tasks.py create 9001 "Dubblettförsök"
python main.py 9001
```

| Kontroll | Förväntat resultat |
| --- | --- |
| Skapa testkunden | `Ny läsning` visar `Min testkund`. |
| Byt till ett giltigt namn | I SQL-loggen kan du se `UPDATE` och commit. Den separata läsningen visar `Ada Arkitektur`. |
| Prova bara blanksteg | Programmet visar `Namn måste anges`. Den separata läsningen visar fortfarande `Ada Arkitektur`. |
| Prova samma ID igen | Programmet visar `Kunden finns redan`. Den separata läsningen visar fortfarande `Ada Arkitektur`. |

Verifiera det senast sparade resultatet i DBeaver.

```sql
SELECT customer_id, name
FROM course_storage.customers
WHERE customer_id = 9001;
```

Ta sedan bort din egen testkund. Kör samma SELECT igen och kontrollera att den ger noll rader. Kund 1 ska visa samma namn som före försöken.

```bash
python tasks.py delete 9001
python main.py 9001
python main.py 1
```

<details>
<summary>Extra stöd · Felsök den manuella kontrollen</summary>

Kontrollera att DBeaver och terminalen pekar på samma lokala MySQL-server och `course_storage`. Dubbelkolla att `.env` ligger bredvid `database.py`, att `DB_PORT` är ett heltal och att terminalens miljövariabler har de värden du förväntar dig. Om en ny läsning visar det gamla namnet efter ett giltigt försök, följ servicefunktionens transaktionsblock och säkerställ att det slutfördes innan efterläsningen. SQLite-testerna kontrollerar till exempel validering och rollback. MySQL-kontrollen prövar dessutom faktiska anslutningsuppgifter, drivrutinen och databasen du arbetar mot.

</details>

**Kontroll.** Anteckna utfallet i [REFLECTION.md](REFLECTION.md) och kör `python -m pytest -q`.

## 5. Förklara och spara

**Gör och förstå.** Fyll i den andra delen av [REFLECTION.md](REFLECTION.md). Använd både ett godkänt och ett avvisat namnbyte. Följ anropet i koden, förklara skillnaden mellan flush och commit och visa med en ny läsning vilket namn som faktiskt sparades. Anteckna också vilka beteenden du kontrollerade med pytest och vad du granskade själv i arkitekturen.

**Kontroll.** Spara reflektionen tillsammans med koden och kör `python -m pytest -q` en sista gång. Om du använder Git, granska filerna med `git status` innan du sparar ändringarna i en commit. Kontrollera särskilt att `.env` är lokal och att de nya Pythonmodulerna finns med.

## Fortsätt med arkitekturen i ditt kursprojekt

Välj ett fungerande användarfall från självstudien. Följ anropet och bestäm vad konsolen, servicen, repositoryt och domänmodellen ansvarar för. Skriv vad du förväntar dig i ett lyckat och ett avvisat fall. Flytta ett ansvar i taget och kör båda fallen igen. Spara kod och resultat i ditt befintliga kursprojekt.

<details>
<summary>Frivillig fördjupning · Lägg till en ny regel med egna tester</summary>

Namnet `SYSTEM` är reserverat för automatiska åtgärder. Lägg till regeln att testkunder, ID 9000 eller högre, inte får heta `SYSTEM`. Regeln gäller både skapande och namnbyte oavsett versaler, gemener och omgivande blanksteg. `Systembolaget` ska vara giltigt. Övriga kunder fortsätter följa befintliga namnregler.

Skriv ett test för ett tillåtet namn och ett för varje avvisat användarfall. Kontrollera att ett avvisat namnbyte bevarar det gamla namnet. Bestäm var regeln hör hemma. Lägg till regeln först när du sett att dina nya avslagstest blir röda. Kör sedan `python -m pytest -q` och kontrollera även de befintliga fallen.

</details>

