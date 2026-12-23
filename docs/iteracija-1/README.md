# Dokumentacija prve iteracije

Historijski dokumenti o početnim zahtjevima i arhitekturi projekta.

## Dokumenti

- [Vizija proizvoda](vizija_proizvoda.pdf)
- [Funkcionalni zahtjevi](funkcionalni_zahtjevi.pdf)
- [Osnovna arhitektura sistema](osnovna_arhitektura_sistema.pdf)
- [Korisničke priče](korisnicke_price.pdf)
- [Kriteriji prihvatanja](kriteriji_prihvatanja.pdf)

## Izvori

Sačuvani su postojeći TEX, DOCX i ZIP izvori.

`funkcionalni_zahtjevi.tex` nije samostalan dokument.
Iz glavnog LaTeX fajla u korijenu repozitorija uključuje se pomoću:

    \input{docs/iteracija-1/funkcionalni_zahtjevi}

Potrebni su paket `tikz` i biblioteke `positioning` i `arrows.meta`.

PDF dokumenti zadržani su u izvornom obliku.