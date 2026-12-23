# Dokumentacija druge iteracije

Dokumenti opisuju signalizacijski prototip druge iteracije.
Predstavljaju historijski zapis i ne zamjenjuju aktuelne upute
za pokretanje iz glavnog README-a.

## Dokumenti

- [Implementacija signalizacije poziva](Implementacija%20signalizacije%20poziva.pdf)
- [Specifikacija signalizacije i ADR](Specifikacija%20signalizacije%20i%20ADR.pdf)
- [Testiranje scenarija](testiranje_scenarija_iteracija_2.pdf)

## LaTeX izvori

`Specifikacija signalizacije i ADR.tex` je dio većeg LaTeX
dokumenta i nije samostalan fajl za kompilaciju.

Koristi prateće fajlove:

- `tabela.tex`
- `tabela2.tex`
- `tabela3.tex`

Postojeći pozivi `\input{tabela}`, `\input{tabela2}` i
`\input{tabela3}` zahtijevaju da ovaj direktorij bude dostupan
LaTeXu pri kompilaciji.

Ako se izvori uključuju u drugi projekat, putanje treba
prilagoditi njegovom glavnom fajlu. Glavni LaTeX dokument
i njegova preambula nisu sadržani u ovom direktoriju.

PDF dokumenti zadržani su u izvornom obliku.