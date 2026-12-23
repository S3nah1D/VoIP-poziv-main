# Doprinos projektu VoIP poziv

Ovaj dokument određuje zajednička pravila razvoja, pregleda koda, testiranja i dokumentovanja projekta. Cilj je da svaki član tima može razumjeti, pokrenuti, provjeriti i nastaviti tuđi rad.

## 1. Primjena i prelazni period

Pravila se usvajaju pregledom ovog dokumenta kroz pull request (PR). Od spajanja tog PR-a primjenjuju se na novi i izmijenjeni kod. Stariji kod usklađuje se postepeno, kroz zasebne zadatke; postojeće odstupanje samo po sebi nije razlog da se zaustavi nepovezana funkcionalnost.

Izvorni kod nalazi se u `src/voip/`, a Ruff je konfigurisan kroz `ruff.toml`. Članovi koriste putanje, importe i naredbe navedene u aktuelnom README-u. Stvarno stanje automatizacije i zaštite grana određuju fajlovi i postavke repozitorija.

- Aktivni razvoj kolega nastavlja se u njihovim radnim granama.
- Organizacijske izmjene ne mijenjaju protokol, algoritme kodeka ili ponašanje poziva.
- Prije premještanja zajedničkih modula autor najavljuje spisak starih i novih putanja u issueu migracije i označava pogođene članove.
- Ne preimenujemo tuđe aktivne grane i ne brišemo ih bez provjere njihovog sadržaja.
- Promjena pravila, uvođenje alata i strukturna migracija prolaze PR kao i kod.

### Obavezno, preporučeno i planirano

**Obavezno** označava pravilo koje tim primjenjuje nakon usvajanja dokumenta. **Preporučeno** označava praksu od koje se može odstupiti uz obrazloženje. **Planirano** znači da je potreban poseban implementacijski PR. Pravila provjerena ručnim pregledom vrijede i prije automatizacije; nepostojeći alat ne navodi se kao izvršena provjera.

## 2. Odgovornosti i saradnja

Autor odgovara za obim izmjene, testiranje i opis PR-a. Recenzent provjerava ponašanje, čitljivost i kriterije prihvatanja. Odgovornost za kvalitet koda je zajednička.

Product Owner vodi prioritete i prihvatanje rezultata. Scrum Master koordinira proces, zavisnosti i prepreke. Obje uloge mogu rotirati i učestvovati u programiranju; aktuelna raspodjela navodi se u planu sprinta, ne kao trajna uloga u kodu.

- Dogovore o javnim interfejsima i obimu zapisujemo u issue ili PR; privatna poruka nije jedini zapis odluke.
- Primjedbe se odnose na kod i ponašanje, uz primjer ili razlog.
- Autor odgovara na zahtjev za izmjenu: ispravkom ili tehničkim obrazloženjem.
- Označavanje pregleda kao riješenog znači da je primjedba razriješena, ne samo pročitana.
- Ne spajamo izmjene preko neriješenog zahtjeva za ispravku bez dogovora s recenzentom.
- Kada je zadatak blokiran, bilježimo razlog i povezani issue; ne skrivamo prepreku statusom „u radu”.

## 3. Postavljanje okruženja

Paket zahtijeva Python 3.11 ili noviji, prema `pyproject.toml`. Promjena minimalne verzije zahtijeva dogovor i provjeru zavisnosti.

### Windows PowerShell

```powershell
git clone https://github.com/S3nah1D/VoIP-poziv-main.git
cd VoIP-poziv-main
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest --cov=voip --cov-report=term-missing
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
```

Aktivacija je opciona. Direktna putanja do Pythona omogućava izvršavanje naredbi bez aktivacije okruženja. Ako je aktivacija dozvoljena:

```powershell
.\.venv\Scripts\Activate.ps1
```

Nakon aktivacije umjesto pune putanje koristiti `python`.

### Linux

```bash
git clone https://github.com/S3nah1D/VoIP-poziv-main.git
cd VoIP-poziv-main
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest --cov=voip --cov-report=term-missing
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
```

`requirements-dev.txt` instalira projekat u editable režimu i razvojne alate. Izvršne zavisnosti deklarisane su u `pyproject.toml`. Nakon promjene deklaracija ponoviti instalaciju.

Matplotlib je dodatna zavisnost za grafički primjer; postupak je opisan u `examples/README.md`.

Virtualno okruženje ne ide u Git. `pip freeze` koristiti iz čistog projektnog okruženja; ne prepisivati zajedničke zavisnosti paketima iz globalnog Pythona. Ponovljiv izbor verzija zavisnosti ostaje zaseban zadatak.

## 4. Organizacija direktorija

Izvorni kod nalazi se u paketu `src/voip/`. Importe pišemo kroz naziv paketa, npr. `from voip.sip import SIPMessage`.

| Putanja | Sadržaj |
| --- | --- |
| `src/voip/` | Izvorni Python paket |
| `tests/` | Automatski testovi |
| `examples/` | Demonstracije kodeka, crtanje i WAV obrada |
| `docs/iteracija-1/` | Dokumentacija prve iteracije |
| `docs/iteracija-2/` | Dokumentacija druge iteracije |
| `.github/ISSUE_TEMPLATE/` | Issue predlošci |
| `.github/pull_request_template.md` | PR predložak |
| `README.md` | Pregled projekta i početak rada |
| `CONTRIBUTING.md` | Pravila doprinosa |
| `pyproject.toml` | Konfiguracija paketa i izvršne zavisnosti |
| `requirements-dev.txt` | Instalacija paketa i razvojnih alata |
| `ruff.toml` | Pravila lint provjere i formatiranja |
| `pytest.ini` | Konfiguracija testova |
| `.coveragerc` | Konfiguracija pokrivenosti |
| `.editorconfig` | Postavke uređivača |
| `.gitattributes` | Pravila završetaka redova |
| `.gitignore` | Isključivanje lokalnih i generisanih fajlova |

Početne skripte `registar.py` i `run_client.py` u korijenu pozivaju implementacije iz paketa. Pokretanje registrara kroz korijensku skriptu koristi `registar.db` pored te skripte. Postojeću lokalnu bazu ne premještamo niti brišemo tokom reorganizacije.

Direktoriji `scripts/`, `docs/adr/`, `docs/images/` i `tests/data/` uvode se kada postoji odgovarajući sadržaj. Automatizovane provjere u `.github/workflows/` uvode se kroz zadatak #54.

Ne pravimo prazne direktorije samo radi izgleda. Novi podpaket uvodi se kada ima jasnu odgovornost. Premještanje mora obuhvatiti importe, CLI, testove, konfiguraciju pokrivenosti i dokumentacijske linkove. Ne dodajemo ad hoc izmjene `sys.path` da bismo prikrili problem pakovanja.

Uklanjanje početnih skripti zahtijeva dogovor s timom, dokumentovane zamjenske naredbe i provjeru čistog klona.

## 5. Pravila pisanja Python koda

Osnova su [PEP 8](https://peps.python.org/pep-0008/) i [PEP 257](https://peps.python.org/pep-0257/). Projektna dopuna je širina formatiranja od 88 znakova, koju kontroliše Ruff prema konfiguraciji u `ruff.toml`. To nije tvrdnja da PEP 8 propisuje 88 znakova.

### Format i nazivi

- Četiri razmaka za uvlačenje; bez tabulatora u Python kodu.
- UTF-8, završni novi red i bez razmaka na kraju redova. Normalizacija završetaka redova radi se zasebno kada izaziva veliki diff.
- Funkcije, varijable i moduli: `snake_case`; klase: `PascalCase`; konstante: `UPPER_SNAKE_CASE`.
- Novi identifikatori pišu se na engleskom, opisno i bez dijakritike. Komentari i projektna dokumentacija pišu se na bosanskom; nazivi standarda i API elemenata ostaju izvorni.
- Postojeći javni bosanski identifikator ne preimenuje se usput. Najprije se provjere pozivaoci i dogovori kompatibilna migracija.
- Naziv sadrži jedinicu kada bi ona bila nejasna: `timeout_s`, `delay_ms`, `sample_rate_hz`, `payload_size_bytes`.
- Izbjegavati neodređene nazive `x2`, `temp_data` i `process_everything`; kratki indeksi su prihvatljivi u kratkoj lokalnoj petlji.
- Importi su na vrhu modula: standardna biblioteka, vanjske biblioteke, projektni moduli. Bez `from module import *`.
- Ne uvodimo funkcionalnu izmjenu samo radi stila ili skraćivanja broja redova.

### Funkcije, klase i tipovi

Funkcija ima jedan razumljiv zadatak. Granica se određuje odgovornošću i složenošću, ne proizvoljnim maksimalnim brojem redova. Klasa se uvodi za stanje i odgovornost; čiste funkcije kodeka ne pretvaraju se u klase bez koristi.

- Novi ili znatno izmijenjeni javni interfejsi dobijaju type hints za argumente i rezultat.
- Anotacija nije validacija pri izvršavanju. Tipovi i vrijednosti vanjskog ulaza provjeravaju se na granici modula.
- Ne koristiti promjenljive objekte kao podrazumijevane argumente (`headers={}`); koristiti `None` i napraviti objekat u tijelu funkcije.
- Zajedničke domenske vrijednosti imaju jedan izvor istine. Ne kopirati konstante za frekvenciju, trajanje okvira ili port u više modula.
- Sporedni efekti, mutiranje ulaza, prepisivanje fajla i otvaranje soketa moraju biti jasni iz ugovora.
- Uvoz modula ne pokreće server, ne čita `input()`, ne crta grafikon i ne kreira bazu. Pokretanje ide kroz funkciju i `if __name__ == "__main__":` ili deklarisanu CLI tačku.
- Izbjegavati duboko ugniježđene uslove. Dispatcher je prikladan za izbor handlera poruke; obični `if` za validaciju i provjeru stanja ostaju dozvoljeni.
- `TODO` sadrži razlog i povezani issue, npr. `# TODO (#52): Add body framing after protocol agreement.` Stari zakomentarisani kod uklanja se; historiju čuva Git.

### Validacija, izuzeci i resursi

- Provjeriti format, opseg, smislenost i konzistentnost ulaza na mrežnoj, fajlskoj ili korisničkoj granici.
- Ne koristiti `assert` za provjeru vanjskog ulaza: optimizovani Python ga može isključiti.
- Hvatati konkretne očekivane izuzetke na mjestu koje može odgovoriti ili oporaviti operaciju. Bez `except: pass` i bez prešućivanja greške.
- Neočekivanu grešku ne pretvarati u lažnu potvrdu uspjeha. Široko hvatanje izuzetaka na granici radne niti dopušteno je samo uz obrazloženje, traceback i određeno ponašanje oporavka.
- Soketi, fajlovi i DB konekcije zatvaraju se kroz context manager ili `finally`.
- Blokirajuće mrežne operacije imaju rok čekanja; ponavljanje ima ograničen broj pokušaja i ugovoreno ponašanje pri duplikatima.
- TCP je tok bajtova: jedan `recv` nije garancija jedne potpune poruke. Razgraničavanje i ograničenje veličine pripadaju ugovoru protokola.
- Zajedničko stanje niti ima jasno vlasništvo i zaštitu. Ne držati lock tokom čekanja korisnika ili mreže; ne mijenjati stanje poziva iz proizvoljnih modula.
- `logging` koristiti za dijagnostiku modula, a `print` za namjerne CLI poruke. Konfiguracija logovanja pripada ulaznoj tački, ne importovanom modulu.
- Dijagnostika navodi kontekst (komandu, Call-ID, peer ili redni broj paketa) bez tokena, lozinki i nepotrebnog sadržaja govora.

Ova pravila su kriteriji za novi razvoj; postojeće nedostatke evidentirati kao zadatke, ne popravljati prikriveno u PR-u za formatiranje.

## 6. Docstringovi i komentari

Opis modula govori čemu služi i koje važno ograničenje ima. Ne ponavlja sadržaj svih metoda, historiju sprintova ili opće tvrdnje o modularnosti.

Za javne funkcije i metode pišemo kratak Google-style docstring, usklađen s PEP 257. Jedna rečenica dovoljna je za očiglednu jednostavnu operaciju. Duži opis koristi `Args`, `Returns` i `Raises` samo gdje doprinose razumijevanju. Za generator koristiti `Yields`.

```python
def validate_frame_length(sample_count: int) -> None:
    """Provjeri da okvir sadrži 160 PCM uzoraka.

    Args:
        sample_count: Broj uzoraka u jednom okviru od 20 ms pri 8 kHz.

    Raises:
        ValueError: Ako broj uzoraka nije 160.
    """
    if sample_count != SAMPLES_PER_FRAME:
        raise ValueError("Okvir mora sadržavati 160 PCM uzoraka.")
```

Primjer prikazuje stil; ne propisuje novi API postojećeg projekta. Docstring navodi samo greške i ponašanje koje implementacija stvarno podržava.

- Ne prepisivati očigledan tip iz type hinta ako nisu potrebni oblik, jedinica ili opseg.
- Za codec opisati prihvaćene tipove elemenata i kontejnera, opseg, broj izlaznih bajtova i ponašanje na praznom ulazu.
- Kod NumPy nizova navesti `dtype`, oblik i da li se vraća kopija ili pogled.
- Kod greške kvantizacije ne obećavati tačnu rekonstrukciju PCM signala.
- Komentar objašnjava zašto, npr. proširenje numeričkog tipa prije računanja greške; ne opisuje `counter += 1` riječima.
- Ukloniti pretpostavke „klasa još nije gotova” kada interfejs postane stvaran.
- Duga objašnjenja algoritma, dijagrami i odluke pripadaju `docs/`, uz kratak link iz modula po potrebi.

## 7. Ugovori između komponenti

Prije integracije dogovaramo ulaz, izlaz, greške, jedinice, bočne efekte i ponašanje pri ponavljanju. Za mrežne poruke dodatno: obavezna/opciona polja, verzija, granice veličine, kodiranje, redoslijed bajtova i identitet transakcije.

- Specifikacija je zajednička referenca; pošiljalac i primalac ne izmišljaju format nezavisno.
- Primjeri iz predavanja nisu automatski naš protokol. Projekt koristi vlastiti dogovoreni format i G.711 A-law; μ-law vrijednosti ne prenose se u A-law testove.
- Verzionisanje protokola i dodavanje medijskih polja pripadaju zadatku signalizacije, uz zajednički PR i testove ugovora.
- Promjena naziva funkcije, putanje importa, tipa rezultata ili značenja polja smatra se promjenom interfejsa.
- Za nekompatibilnu promjenu najaviti migraciju, održati privremenu kompatibilnost gdje je potrebna i ažurirati zavisne komponente. Rok uklanjanja starog interfejsa mora biti vidljiv.
- Za timer trajanja koristiti monotoni sat; za trajne vremenske oznake eksplicitnu vremensku zonu, preporučeno UTC.
- Testovi ugovora provjeravaju tip, oblik, dužinu, jedinice i greške. Sam round-trip serializer/parser test ne zamjenjuje provjeru poznate poruke.

Domenske vrijednosti zapisivati precizno: 8 kHz, 20 ms, 160 uzoraka, 320 bajtova 16-bitnog mono PCM-a ili 160 bajtova G.711 sadržaja. Zaglavlja i transportni overhead nisu uključeni u tih 160 bajtova.

## 8. Issues i kriteriji prihvatanja

GitHub broj issuea (`#50`) jedinstveni je identifikator. Radi preglednosti naslov počinje tim istim brojem, npr. `#50 — Standardizacija repozitorija i pravila zajedničkog razvoja`.

Pri kreiranju novog issuea prvo se unosi opisni naslov, a nakon što GitHub dodijeli broj, naslov se dopunjava. Ne uvodimo dodatnu ručnu numeraciju `T01` ili `US-01`. Stare oznake mogu ostati u opisu kao historijska referenca.

Razlikujemo korisničku priču, tehnički zadatak, grešku i dokumentaciju. Korisnička priča koristi obrazac „Kao [uloga], želim [mogućnost], kako bih [korist]”. Tehnički zadatak navodi tehnički cilj i korist bez izmišljene korisničke uloge.

Svaki aktivni issue sadrži:

1. Problem ili cilj i očekivani rezultat.
2. Preduslove i zavisnosti kao linkove na issues.
3. Obim i eksplicitne granice prema povezanim zadacima.
4. Mjerljive kriterije prihvatanja: redovan rad, važne greške i granice.
5. Način provjere i očekivani dokaz završetka.
6. Odgovornog člana, milestone, vrstu i prioritet kroz metapodatke.

Primjer kriterija:

> Dato je da su A i B u aktivnom pozivu. Kada C pozove B, C dobija odgovor zauzetosti i vraća se u IDLE, dok poziv A–B ostaje aktivan.

„Radi ispravno”, „bez greške”, „kvalitetno” i „brzo” nisu dovoljni bez scenarija ili mjerljivog uslova. Eksperimentalne pragove i tolerancije dogovaramo prije gledanja rezultata, uz tehničko obrazloženje.

Priču razraditi prema INVEST: vrijedna, procjenjiva, dovoljno mala i provjerljiva, s jasnim zavisnostima. Veliku stavku podijeliti na povezane podzadatke bez dupliranja ukupne procjene u velocityju. Story pointi su procjena tima, nisu sati ili ocjena pojedinca; ne dodaju se retroaktivno radi ljepše statistike.

## 9. Milestones, labele i Project ploča

Milestone predstavlja sprint ili dogovorenu isporuku, s ciljem i stvarnim rokom. Ako iteracije 4 i 5 imaju zajednički cilj i plan, zajednički milestone je prihvatljiv uz dogovor sa Scrum Masterom. Ranije završene zadatke moguće je naknadno grupisati, uz napomenu da je riječ o historijskoj organizaciji, bez izmišljenih datuma.

**Uvedeni skup labela:** `type:story`, `type:task`, `type:bug`, `type:docs`, `type:debt`; `area:signaling`, `area:media`, `area:codec`, `area:registrar`, `area:tooling`; `priority:high`, `priority:medium`, `priority:low`; `blocked`. Aktivnim zadacima dodijeljene su odgovarajuće labele. Status je polje ploče; ne dupliramo ga dodatnim labelama.

Tok: **Novo → Backlog/Icebox → Sprint/Ready → In Progress → Review → Done**. Nazive prilagoditi postojećoj ploči tako da ostanu jednoznačni.

- U `Review` postoji PR i dodijeljen recenzent.
- Spojen PR može čekati prihvatnu provjeru ili demo; to zabilježiti na issueu i ne proglašavati unaprijed `Done`.
- `Done` zahtijeva zajedničku definiciju završetka iz ovog dokumenta.
- Kartica pokazuje stvarno stanje; dodijeljena grana ili broj commitova nisu dokaz završetka.
- Ploču tehnički uređujemo sa Scrum Masterom; ne mijenjamo samostalno poslovni prioritet, procjenu ili članove zaduženja.

## 10. Grane i očuvanje historije

Standardni tok je `main → radna grana → PR → review → main`. `main` sadrži integrisanu provjerenu verziju i iz njega se priprema demo.

Nove grane:

```text
feature/45-registration-refresh
fix/52-invalid-message
refactor/50-package-layout
docs/50-contributing
chore/50-repository-standards
```

Obrazac je `<vrsta>/<issue>-<kratak-opis>`, malim slovima, bez razmaka i dijakritike. `feature/` koristimo dosljedno umjesto miješanja s `feat/` u nazivima grana. U commitovima je tip `feat` dozvoljen.

Jedna priča ili tehnički zadatak ima jednu primarnu granu i PR. Ako je potrebno više nezavisnih PR-ova, napraviti povezane podzadatke. Ne gradimo lanac zavisnih grana bez vidljivo navedenog razloga.

Postojeće `razvoj/...` grane su naslijeđene: aktivnom radu se ne mijenja baza bez koordinacije. Nove grane nastaju iz ažuriranog `main`, osim dokumentovane zavisnosti. Historijska sprint grana nije zamjena za milestone.

- Ne raditi direktno u `main`.
- Ne koristiti force push ili rebase na zajedničkim granama.
- Ne brisati i ponovo kreirati issues radi renumeracije.
- Ne prepisivati postojeću historiju radi čišćenja stila ili uklanjanja generisanih fajlova.
- Radnu granu brisati nakon spajanja i provjere da nema nespojenih izmjena; dokumentacijske grane mogu sadržavati jedinstvene fajlove.
- U prelaznoj fazi koristiti merge commit za integraciju da bi pojedinačni commitovi ostali u historiji. Promjenu merge strategije tim dogovara zasebno.

## 11. Svakodnevni Git postupak

Primjer za novu dokumentacijsku granu, ako takva grana već ne postoji:

```bash
git status
git switch main
git pull --ff-only origin main
git switch -c docs/50-contributing
```

Ako postoje lokalne izmjene, prvo ih pregledati i sačuvati odgovarajućim commitom ili kontrolisanim stashom. Ne koristiti `reset --hard`, `clean -fd` ili „Discard Changes” da se zaobiđe nejasna situacija. `--ff-only` staje ako su historije raziđene; tada treba pregledati uzrok.

Prije commita:

```bash
git diff
git add CONTRIBUTING.md
git diff --cached
git commit -m "docs: Definiši pravila doprinosa (#50)"
git push -u origin docs/50-contributing
```

Koristiti stvarne putanje izmijenjenih fajlova; ne slati automatski sve iz radnog direktorija. Ako je grana već objavljena, dovoljan je `git push`.

Ažuriranje vlastite grane bez prepisivanja historije:

```bash
git fetch origin
git merge origin/main
```

Nakon konflikta razumjeti obje izmjene, dogovoriti ugovor s pogođenim kolegom, ukloniti markere konflikta i pokrenuti provjere. Ne prihvatati automatski „Current” ili „Incoming” za cijeli fajl. Ako spajanje treba odgoditi, `git merge --abort` koristiti samo za upravo započeti merge, uz provjeru prethodnog lokalnog rada.

## 12. Commit poruke

Commit je mala logička cjelina koja se može objasniti jednom rečenicom. Format:

```text
<tip>: <konkretna radnja> (#issue)
```

Tipovi: `feat`, `fix`, `refactor`, `test`, `docs`, `style`, `chore`, `ci`, `build`. Opis je na bosanskom, u imperativu; tehnički identifikatori ostaju izvorni.

```text
feat: Dodaj osvježavanje registracije (#45)
fix: Sačuvaj aktivni poziv pri zauzetosti (#49)
refactor: Premjesti signalizaciju u paket (#50)
style: Uskladi formatiranje modula (#50)
```

Izbjegavati `update`, `final`, `radi sad` i `izmjene` bez konkretnog opisa. Duži razlog, kompromis ili migraciju navesti u tijelu commita ili PR-u. Čisto formatiranje odvojiti od funkcionalne promjene.

## 13. Pull request i pregled koda

Otvoriti Draft PR rano kada interfejs ili zajednički fajl zahtijeva koordinaciju. Draft nije spreman za spajanje.

Opis spremnog PR-a sadrži problem i rezultat, povezani issue, bitne promjene, testove s tačnom naredbom i rezultatom te poznata ograničenja. Za nekompatibilnu izmjenu dodati postupak migracije.

- `Closes #50` koristiti samo ako PR završava cijeli issue i automatsko zatvaranje odgovara dogovorenom toku prihvatanja. Dok čeka demo ili preostale kriterije, koristiti `Related to #50` i zatvoriti nakon provjere.
- Najmanje jedan drugi član tima pregleda završnu verziju prije spajanja. Autor ne odobrava vlastiti PR.
- Nakon značajnih izmjena poslije odobrenja tražiti ponovni pregled pogođenog dijela.
- Ne spajati kod s neuspjelim relevantnim provjerama. Postojeći nepovezani pad testa evidentirati i dogovoriti postupak; ne sakriti ga preskakanjem.
- Ako CI još nije uveden, lokalna naredba i rezultat moraju biti zabilježeni; ne tvrditi da je CI prošao.
- Recenzent provjerava kriterije prihvatanja, ugovor, resurse, greške, testove, dokumentaciju i obim. Kozmetički prijedlog jasno označiti kao neblokirajući.
- Prije spajanja provjeriti ciljnu granu i promjene na njoj. Za zajedničke module uključiti članove čiji ih kod koristi.

**Zaštita `main` — dogovorene postavke:** zahtijeva se pull request, a force push i brisanje zaštićene grane nisu dozvoljeni. Pregled najmanje jednog drugog člana tima obavezno je pravilo saradnje; automatsko zahtijevanje odobrenja i razrješenja razgovora nije uključeno u trenutni dogovor. CI provjere uvode se kroz #54; do tada se relevantne provjere izvršavaju lokalno i evidentiraju u PR-u. Ne zahtijevati naziv CI provjere koja još nije izvršena. Ne uključivati linearnu historiju uz dogovorene merge commitove. Promjene zaštite tim dogovara zasebno i usklađuje s ovim dokumentom.

## 14. Testiranje

Testovi provjeravaju ponašanje i ugovor, ne samo poziv metode. `print` ili uspješan import nisu dovoljna provjera. Novi test ne prilagođava očekivani rezultat pogrešnom ponašanju samo da bi postao zelen.

- Za novi razvoj koristiti TDD: prvo smislen test koji pada zbog očekivanog nedostajućeg ponašanja, zatim implementacija i refaktorisanje.
- Za ispravku greške dodati regresijski test koji prije ispravke reprodukuje grešku.
- Sačuvati dokaz barem jednog stvarnog red–green ciklusa za demonstraciju predmeta. Ne izmišljati naknadno da je test napisan prije koda.
- Test ima pripremu, radnju i provjeru. Naziv opisuje uslov i očekivanje, npr. `test_busy_response_preserves_existing_call`.
- Testovi su nezavisni; fixture priprema vlastito stanje i čisti resurse.
- Baze i generisane fajlove praviti u privremenom direktoriju, npr. pytest `tmp_path`, ne u stvarnoj bazi projekta.
- Jedinični testovi koriste lažnu mrežu/sat gdje je prikladno. Integracijski testovi posebno provjeravaju stvarnu komunikaciju komponenti; mockovi ih ne zamjenjuju.
- Ne koristiti stvarni mikrofon ili dostupnost LAN-a kao preduslov svih jediničnih testova. Hardverske i LAN provjere označiti i dokumentovati odvojeno.
- Uključiti redovne, prazne, granične i neispravne ulaze, duplikate, zakašnjele poruke, nepoznate komande, nedozvoljena stanja i timeout.
- Za nasumične ulaze fiksan seed; za rokove koristiti lažni sat gdje je moguće, bez nepotrebnog `sleep`.
- Za float koristiti obrazložene tolerancije (`pytest.approx`, `numpy.allclose`). Cjelobrojne referentne G.711 kodove porediti tačno.
- Kod izračuna greške proširiti `int16` prije oduzimanja i apsolutne vrijednosti, da overflow ne pokvari rezultat.
- Za G.711 provjeriti referentne A-law vrijednosti, ugovor, kvantizacionu grešku i granice. Sam povratni put ne dokazuje usklađenost sa standardom.
- Za eksperimente navesti trajanje, broj uzoraka/paketa i statističku nesigurnost. Kratak poziv ne opravdava precizne zaključke o malim razlikama gubitka.

Trenutna lokalna provjera iz aktiviranog okruženja:

```bash
python -m pytest --cov=voip --cov-report=term-missing
```

Pokrivenost mjeri izvršene linije, ne dokazuje ispravnost. Raniji zadatak traži više od 75%; tu granicu ne predstavljamo kao opći zahtjev iz predavanja. Ne izuzimamo funkcionalne module da bi procenat rastao. README navodi rezultat uz datum/commit i uslove ili upućuje na provjerljiv CI izvještaj.

### Formatiranje i lint

```bash
python -m ruff check .
python -m ruff format --check .
```

Obje provjere obavezne su prije predaje PR-a. Ne uključivati nesigurne automatske ispravke bez pregleda diff-a. Dok CI nije uveden, autor izvršava provjere lokalno i bilježi rezultate u PR-u. Automatizacija se usklađuje s odgovornim za zadatak #54.

## 15. Projektna dokumentacija

README odgovara na pitanja: šta sistem radi sada, šta još ne radi, kako ga instalirati, pokrenuti i provjeriti, te gdje su detalji. Ne sadrži cjelokupnu specifikaciju protokola i dnevnik razvoja.

- Detalje arhitekture, signalizacije, instalacije, testiranja i eksperimenata izdvojiti u odgovarajuće dokumente pod `docs/`.
- Dokument opisuje provjereno trenutno stanje. Planirano označiti eksplicitno; ne navoditi Docker, LAN ili audio uživo kao završene bez dokaza.
- Naredbe kopirati iz stvarno provjerenog postupka. Razdvojiti PowerShell i Bash sintaksu; ne kopirati prompt `PS C:\...>` ili `(.venv)` kao dio naredbe.
- Navesti radni direktorij, preduslove, verzije, argumente i očekivani izlaz. Naredba za postavljanje mora raditi iz čistog klona.
- Fajlovi: opisni `snake_case` nazivi bez sufiksa `final_v2` i bez ličnih imena kao verzije.
- Koristiti relativne linkove unutar repozitorija i provjeriti ih nakon premještanja. Ne ostavljati lokalne apsolutne putanje drugih računara.
- Dijagrami imaju svrhu, legendu po potrebi i jasan status trenutnog ili planiranog rješenja. Jednostavne dijagrame čuvati i kao tekstualni izvor.
- Screenshot je dopunski dokaz; ne zamjenjuje kopirljivu naredbu, tekst greške ili tabelu rezultata.
- Za bitnu arhitektonsku odluku napisati kratak ADR: status, kontekst, odluka, posljedice i povezani issue. Kasniju promjenu povezati s ranijim ADR-om.

### LaTeX, PDF i dnevnik rada

Izvori i objavljeni PDF imaju različitu svrhu. Čuvati potrebne `.tex`, slike i bibliografiju uz jasno određeni glavni fajl; PDF kao pregledni artefakt kada je potreban za predaju. Provjeriti kompilaciju i `\input`/putanje do slika nakon reorganizacije.

Ne pratiti `.aux`, `.log`, `.toc` i druge privremene rezultate. ZIP izvor ne brisati dok se ne potvrdi da su svi potrebni izvori raspakovani i sačuvani. Arhiva nije zamjena za pregledive izvore u Gitu.

Dnevnik navodi stvarni doprinos, datum, issue/PR, postupak i rezultat provjere te ograničenja. Test na jednom računaru s više terminala ne naziva se LAN testom na više računara. Ne ponavljati opis implementacije u svakom pododjeljku.

## 16. Zavisnosti, rezultati i fajlovi koji ne idu u Git

Izvršne zavisnosti deklarisane su u `pyproject.toml`. Fajl `requirements-dev.txt` uključuje projekat kroz `-e .` i razvojne alate. Dodatne zavisnosti primjera dokumentuju se u `examples/README.md`.

Svaka nova biblioteka zahtijeva razlog, deklaraciju zavisnosti i provjeru podržanih Python/OS verzija. Projektni G.711 codec ostaje vlastita implementacija prema zadatku; referentnu biblioteku za testiranje ne predstavljati kao vlastiti codec.

U Git ne idu lokalna okruženja, cache, coverage HTML, lokalne baze i njihove journal/WAL/SHM datoteke, logovi, tajne, privatni ključevi, lokalne `.env` vrijednosti i veliki ponovljivo generisani rezultati.

Ne ignorisati globalno sve `*.wav`, `*.png` ili `*.csv`: mali testni ulaz ili namjenski grafikon može biti potreban. Lokalni rezultati pripadaju dogovorenom ignorisanom direktoriju. Verziona slika ili tabela za izvještaj ima generator, parametre, seed, porijeklo podataka i razlog čuvanja. Za tuđi govor/podatke navesti dozvolu korištenja i ne objavljivati privatne snimke.

Dodavanje u `.gitignore` ne uklanja već praćen fajl. Za opravdano uklanjanje iz praćenja koristiti `git rm --cached <putanja>` nakon provjere, uz običan commit; lokalni fajl ostaje. Ne čistiti historiju zbog običnih privremenih fajlova. Ako se objavi tajna, najprije opozvati je i prijaviti vlasniku; samo brisanje posljednje verzije nije dovoljno.

## 17. Definition of Ready i Definition of Done

### Spremno za rad

- Cilj, granice i kriteriji su jasni; procjena je dogovorena.
- Zavisnosti i vlasnici interfejsa su poznati.
- Zadatak je dovoljno mali za sprint ili podijeljen na povezane cjeline.
- Član može početi bez nagađanja o formatu poruke ili očekivanom rezultatu.

### Završeno

- Kriteriji prihvatanja su provjereni i dokaz je povezan s issueom.
- Kod je pregledao najmanje jedan drugi član i spojen je u `main` kroz PR.
- Relevantni testovi i postojeće automatizovane provjere prolaze.
- Dokumentacija, docstringovi i zavisnosti su usklađeni s promjenom.
- Nema nenamjernih generisanih fajlova, tajni ili nepovezanih izmjena.
- Promjena može biti ponovljena iz opisanog okruženja i pokazana je na demo-u.
- Product Owner provjerio je kriterije, a ploča odgovara stvarnosti.

Kod spojen prije demo-a označiti kao integrisan i spreman za demonstraciju; ne tvrditi da je demonstriran. Na kraju sprinta nedovršeni obim vratiti na procjenu. Ako se urađeni dio prihvata zasebno, razdvojiti kriterije i napraviti povezani zadatak za ostatak; ne zatvarati neispunjenu priču kao potpuno završenu i ne brojati iste pointe dvaput.

## 18. Izvori i odnos prema predavanjima

Predavanja 2026. predstavljaju primarni nastavni okvir. Stariji dostavljeni materijali služe dopuni i ne nadjačavaju novije upute ili konkretnu postavku projekta. Putanje do predavanja nisu navedene jer PDF-ovi nisu dio ovog repozitorija.

| Izvor | Primjena u pravilima |
| --- | --- |
| Predavanje 2 (2026), slajdovi 37, 41, 47–55 | DoD, sprint milestone, grana/PR, pregled i historija |
| Predavanje 3 (2026), slajdovi 19–28 | Korisnička priča, INVEST, tehnički zadatak i Given–When–Then |
| Predavanje 4 (2026), slajdovi 13–15, 40–41 | Granice komponenti, ugovori, ADR i tok govora |
| Predavanje 5 (2026), slajdovi 24, 27, 32–35 | Okruženje, ponovljive naredbe i automatizacija |
| Predavanje 6 (2026), slajdovi 6, 22–29, 31–36 | Tipovi, jedinice, kompatibilnost i testovi ugovora |
| Predavanje 7 (2026), slajdovi 13–18, 21–38 | TDD, fixture, granice, tolerancije, coverage i scenariji stanja |
| Predavanje 8 (2026), slajdovi 9–12, 17–29 | Složenost, validacija, izuzeci, timeout i logovanje |
| [PEP 8](https://peps.python.org/pep-0008/), [PEP 257](https://peps.python.org/pep-0257/) | Python stil i docstring konvencije |
| [Ruff dokumentacija](https://docs.astral.sh/ruff/) | Provjera i formatiranje koda prema `ruff.toml` |
| [GitHub dokumentacija](https://docs.github.com/en) | PR-ovi, zaštita grana, predlošci i milestones |

Engleski identifikatori, Google-style docstringovi, format commitova s tipom, Ruff i 88 znakova su **projektni izbori**, a ne navodni obavezni zahtjevi profesora. Vrijednosti, poruke i algoritmi iz nastavnih primjera moraju se provjeriti prema vlastitom A-law codecu i specifikaciji protokola.

Izmjene ovog dokumenta predaju se kroz mali PR povezan s organizacijskim issueom. Pravilo koje tim ne može objasniti ili provjeriti treba pojednostaviti, umjesto dodavanja još teksta.
