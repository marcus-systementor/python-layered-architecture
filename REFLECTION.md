# Reflektion · Dag 9

## Min skiss efter steg 1

Peka ut argument och utskrifter, kunduppslag, namnregel och transaktion i startkoden. Skissa vart varje ansvar ska flytta. Använd testkund 9001 i namnbytesfallen.

| Fall | Förväntat beteende före refaktoreringen |
| --- | --- |
| `9001` får namnet `"  Ada Arkitektur  "` | |
| `9001` får ett namn med bara blanksteg | |
| Kund-ID:t saknas | |

## Min lösning efter steg 5

1. Följ anropet från `tasks.py` till `rename_customer()` i servicen. Var hämtar repositoryt kunden och var anropar servicen `Customer.rename()`?
2. Vem äger skrivtransaktionen? Varför får repositoryt servicens session? När skickas ändringen som SQL och när blir den bekräftad?
3. Beskriv ett beteende som ett test kontrollerar och ett ansvar i arkitekturen som du kontrollerade genom att läsa koden.

| Kontroll | Vad såg du? |
| --- | --- |
| Kund 1 före och efter den manuella kontrollen | |
| Lyckat namnbyte för egen testkund och ny läsning | |
| Avvisat namnbyte, dubblett och ny läsning | |
| Testkunden borttagen, samma ID saknas vid ny läsning | |
| Sista körningen med pytest | |

