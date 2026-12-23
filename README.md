<div align="center">

# VoIP poziv

**Glasovni pozivi između dva računara uz vlastiti signalizacijski protokol i vlastitu implementaciju G.711 kodeka.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Status](https://img.shields.io/badge/status-u%20razvoju-orange)
![Metodologija](https://img.shields.io/badge/metodologija-Scrum-blue)
![Fakultet](https://img.shields.io/badge/ETF%20Sarajevo-Telekomunikacije-lightgrey)

[Početak rada](#početak-rada) · [Scenariji](#scenariji-korak-po-korak) · [Protokol](#signalizacijske-poruke) · [Struktura](#struktura-projekta) · [Testovi](#testiranje) · [Tim](#tim)

</div>

---

## Sadržaj

- [O projektu](#o-projektu)
- [Ključne mogućnosti](#ključne-mogućnosti)
- [Status projekta](#status-projekta)
- [Arhitektura](#arhitektura)
- [Signalizacijske poruke](#signalizacijske-poruke)
- [Stanja poziva](#stanja-poziva)
- [Struktura projekta](#struktura-projekta)
- [Početak rada](#početak-rada)
- [Scenariji korak po korak](#scenariji-korak-po-korak)
- [Testiranje](#testiranje)
- [Poznata ograničenja](#poznata-ograničenja)
- [Dokumentacija](#dokumentacija)
- [Mapa puta](#mapa-puta)
- [Organizacija rada](#organizacija-rada)
- [Tim](#tim)
- [Licenca](#licenca)

---

## O projektu

**VoIP poziv** je studentski projekat iz predmeta **Telekomunikacijski softver inženjering** na Elektrotehničkom fakultetu Univerziteta u Sarajevu (Odsjek za telekomunikacije).

Cilj je razviti VoIP sistem u Pythonu koji omogućava glasovnu komunikaciju između dva korisnika putem računarske mreže. Sistem koristi **vlastiti tekstualni signalizacijski protokol po uzoru na SIP** i **vlastitu implementaciju G.711 kodeka**. Sastoji se od dva klijenta i registrara, a govor se prenosi direktno između klijenata.

WAV obrada koristi NumPy i SciPy. Zavisnosti se instaliraju zajedno s lokalnim paketom prema uputama u odjeljku [Početak rada](#početak-rada).

## Ključne mogućnosti

- Registracija klijenata na registrar i pronalaženje korisnika po korisničkom imenu
- Uspostavljanje poziva po korisničkom imenu uz prikaz zvonjenja
- Prihvatanje i odbijanje dolaznog poziva (automatsko odbijanje nakon isteka vremena za odgovor)
- Čekanje (hold), nastavak i završetak poziva s bilo koje strane
- Obrada izuzetaka: zauzet i neregistrovan korisnik
- G.711 A-law kodiranje 16-bitnih PCM uzoraka
- Dvosmjerni prenos govora *(planirano)*

## Status projekta

| Komponenta | Status |
|---|---|
| Projektna dokumentacija (iteracija 1) | ✅ Dostupna |
| Registrar (REGISTER, LOOKUP) | ✅ Radi |
| Signalizacija: poziv, zvonjenje, prihvatanje, odbijanje | ✅ Radi |
| Signalizacija: hold, resume, završetak poziva | ✅ Radi |
| Terminalski klijent (`run_client.py`) | ✅ Radi |
| Automatizovani testovi i pokrivenost koda | ✅ Dostupni |
| G.711 A-law kodiranje (`g711.py`) | ✅ Implementirano, nije povezano s klijentom |
| Prenos govora (mikrofon, mreža, zvučnik) | ⏳ Planirano |
| Registrar u Docker kontejneru | ⏳ Planirano |

## Arhitektura

Sistem kombinuje **klijent-server** i **peer-to-peer** pristup. Registrar je centralna komponenta za registraciju i pronalaženje korisnika. Nakon pronalaska adrese, klijenti signalizaciju (INVITE, ACK, HOLD, BYE...) razmjenjuju **direktno** jedan s drugim. Govorni tok je također direktan, bez registrara *(planirano)*.

```
                         REGISTER / LOOKUP
            ┌────────────────────┐    ┌────────────────────┐
            ▼                    │    │                    ▼
  ┌────────────┐            ┌────┴────┴───┐            ┌────────────┐
  │  Klijent A │            │  Registrar  │            │  Klijent B │
  └─────┬──────┘            │  (TCP 5060) │            └─────┬──────┘
        │                   └─────────────┘                  │
        │   INVITE, 180, 200 OK, ACK, HOLD, RESUME, BYE      │
        ├───────────────  signalizacija (TCP)  ──────────────┤
        │                                                    │
        └────────  govor: G.711, 20 ms paketi (planirano) ───┘
```

- **Registrar** (`src/voip/registar.py`) čuva preslikavanje korisničkog imena u mrežnu adresu u SQLite bazi i odgovara na REGISTER i LOOKUP. Signalizacija samog poziva odvija se direktno između klijenata.
- **Klijent** (`client.py` + komponente) jedna je klasa `VoIPClient` koja drži identitet i zajedničko stanje poziva. Komponente obrađuju pojedine dijelove poziva:

| Komponenta | Modul | Zadatak |
|---|---|---|
| `CallRinging` | `call_ringing.py` | Kreiranje poruka, slanje INVITE, zvonjenje (180), zauzetost (486) |
| `AcceptReject` | `accept_reject.py` | Prihvatanje i odbijanje, ACK, prijem poruka, `make_call`, osluškivanje |
| `HoldResume` | `hold_resume.py` | HOLD i RESUME |
| `EndCall` | `end_call.py` | LOOKUP adrese, BYE |
| `SIPMessage` | `sip.py` | Format poruke: `serialize()` i `parse()` |

- `VoIPClient.dispatch()` usmjerava svaku primljenu poruku na odgovarajući handler prema njenoj komandi.
- Klijent otvara TCP vezu prema registraru za registraciju ili pretragu. Za HOLD, RESUME i BYE otvara vezu direktno prema drugom klijentu.

## Signalizacijske poruke

Poruka je običan tekst: prva linija je **komanda** (zahtjev ili statusna linija), zatim zaglavlja `Ime: vrijednost`, prazan red i opcionalno tijelo.

```
INVITE
Call-ID: 805771c8-5347-495d-a8b4-10bc7d4c72d0
Seq: 1
From: alice
To: bob

```

Zajednička zaglavlja: `Call-ID` (identifikator poziva), `Seq`, `From`, `To`. Poruke imaju prazan red na kraju i obično nemaju tijelo.

| Poruka | Smjer | Značenje | Moguć odgovor |
|---|---|---|---|
| `REGISTER` | klijent → registrar | Prijava korisnika; zaglavlje `Reply-To: ip:port` | `200 OK`, `400 Bad Request` |
| `LOOKUP` | klijent → registrar | Traženje adrese korisnika (`To`) | `302 Moved Temporarily` (zaglavlje `Contact`), `404 Not Found`, `400 Bad Request` |
| `INVITE` | pozivalac → pozvani | Upućivanje poziva | `180 Ringing`, `486 Busy Here` |
| `180 Ringing` | pozvani → pozivalac | Poziv zvoni | |
| `200 OK` | pozvani → pozivalac | Poziv prihvaćen (ili potvrda HOLD/RESUME/BYE) | |
| `603 Decline` | pozvani → pozivalac | Poziv odbijen ili isteklo vrijeme za odgovor | |
| `486 Busy Here` | pozvani → pozivalac | Pozvani već ima poziv | |
| `ACK` | pozivalac → pozvani | Potvrda prihvatanja; poziv postaje aktivan | |
| `HOLD` | bilo koja strana | Stavljanje poziva na čekanje | `200 OK`, `400 Bad Request` |
| `RESUME` | bilo koja strana | Nastavak poziva sa čekanja | `200 OK`, `400 Bad Request` |
| `BYE` | bilo koja strana | Završetak poziva (iz stanja aktivan ili na čekanju) | `200 OK`, `400 Bad Request` |

**Tok uspostave poziva:**

```
  Alice (pozivalac)                  Registrar                    Bob (pozvani)
        │ LOOKUP To: bob ───────────────►│                              │
        │◄────── 302 Contact: ip:port ───┤                              │
        │                                                               │
        │ INVITE ──────────────────────────────────────────────────────►│
        │◄───────────────────────────────────────────────── 180 Ringing│
        │                                                  (korisnik: accept)
        │◄──────────────────────────────────────────────────── 200 OK  │
        │ ACK ─────────────────────────────────────────────────────────►│
        │                       poziv je ACTIVE                         │
```

Pri odbijanju umjesto `200 OK` stiže `603 Decline`, a pri zauzetosti umjesto `180 Ringing` stiže `486 Busy Here`.

## Stanja poziva

Stanje je zajedničko za sve komponente klijenta (`client.state`), a komanda `status` ga prikazuje.

| Stanje | Značenje |
|---|---|
| `IDLE` | Nema poziva (prikazuje se kao "Spreman" nakon završetka) |
| `CALLING` | INVITE poslan, čeka se odgovor |
| `RINGING` | Pozvani zvoni (pozivalac) |
| `INCOMING` | Dolazni poziv čeka odluku `accept` / `reject` |
| `CONNECTING` | Odluka donesena, čeka se potvrda |
| `ACTIVE` | Poziv aktivan ("Aktivan") |
| `HOLD_PENDING` | HOLD poslan, čeka se `200 OK` |
| `HELD` | Poziv na čekanju ("Na čekanju") |
| `RESUME_PENDING` | RESUME poslan, čeka se `200 OK` |
| `BYE_PENDING` | BYE poslan, čeka se `200 OK` |

```
IDLE ──call──► CALLING ──180──► RINGING ──200 OK──► ACTIVE ◄──resume──► HELD
IDLE ──INVITE──► INCOMING ──accept──► CONNECTING ──ACK──► ACTIVE
ACTIVE / HELD ──BYE──► IDLE          odbijanje, zauzetost, istek roka ──► IDLE
```

## Struktura projekta

| Putanja | Namjena |
|---|---|
| `src/voip/` | Izvorni Python paket |
| `src/voip/client.py` | Identitet klijenta, registracija, dispatcher i stanje poziva |
| `src/voip/registar.py` | Registrar i SQLite evidencija korisnika |
| `src/voip/call_ringing.py` | Upućivanje poziva i zvonjenje |
| `src/voip/accept_reject.py` | Prihvatanje, odbijanje i mrežni prijem |
| `src/voip/hold_resume.py` | Čekanje i nastavak poziva |
| `src/voip/end_call.py` | Pronalaženje adrese i završetak poziva |
| `src/voip/sip.py` | Serijalizacija i parsiranje signalizacijskih poruka |
| `src/voip/timeouts.py` | Zajedničke vremenske postavke |
| `src/voip/g711.py` | G.711 A-law enkoder |
| `src/voip/g711_decoder.py` | G.711 A-law dekoder |
| `src/voip/wav_processing.py` | Segmentacija i rekonstrukcija WAV signala |
| `src/voip/run_client.py` | Terminalski interfejs klijenta |
| `registar.py` | Početna skripta registrara |
| `run_client.py` | Početna skripta klijenta |
| `examples/` | Ručne provjere, WAV demonstracija i grafikon |
| `tests/` | Automatizovani testovi |
| `docs/` | Dokumentacija razvrstana po iteracijama |
| `pyproject.toml` | Podešavanje paketa i izvršne zavisnosti |
| `requirements-dev.txt` | Instalacija paketa i razvojnih alata |
| `ruff.toml` | Pravila provjere i formatiranja koda |
| `pytest.ini` | Podešavanje testova |
| `.coveragerc` | Mjerenje pokrivenosti paketa |
| `CONTRIBUTING.md` | Pravila zajedničkog razvoja |

Paket se instalira prema uputama ispod. Početne skripte zadržavaju naredbe `python registar.py` i `python run_client.py <korisnik>`.

Pri pokretanju kroz početnu skriptu registrara, baza `registar.db` ostaje u glavnom direktoriju i ne prati se Gitom.

Upute za demonstracijske skripte nalaze se u
[examples/README.md](examples/README.md).

## Početak rada

Potreban je Python 3.11 ili noviji i Git.

### Preuzimanje projekta

```bash
git clone https://github.com/S3nah1D/VoIP-poziv-main.git
cd VoIP-poziv-main
```

### Windows

Napravi okruženje i instaliraj paket s razvojnim alatima:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Aktivacija u PowerShellu:

```powershell
.\.venv\Scripts\Activate.ps1
```

Aktivacija u Command Promptu (CMD):

```cmd
.venv\Scripts\activate.bat
```

Ako aktivacija nije dostupna, umjesto `python` koristi direktno
`.\.venv\Scripts\python.exe`.

### Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
source .venv/bin/activate
```

### Provjera instalacije

```bash
python -c "import voip; print(voip.__file__)"
python -m pytest --cov=voip --cov-report=term-missing
```

Sve naredbe u nastavku pokreću se iz glavnog direktorija projekta. U svakom novom terminalu aktiviraj isto virtualno okruženje.


### Pokretanje registrara — terminal 1

```bash
python registar.py
```

Očekivani ispis:

```
[REGISTRAR] Pokrenut na 127.0.0.1:5060, čeka poruke...
```

Terminal ostaje zauzet dok registrar radi. Zaustavlja se s `Ctrl+C` (ako na Windowsu ne reaguje odmah, zatvorite terminal).

### Pokretanje prvog klijenta — terminal 2

Otvorite novi terminal, uđite u isti folder (`cd VoIP-poziv-main`) i pokrenite:

```bash
python run_client.py alice
```

### Pokretanje drugog klijenta — terminal 3

```bash
python run_client.py bob
```

Svaki klijent ispisuje adresu na kojoj je registrovan i listu komandi:

```
Registrovan kao alice na 127.0.0.1:35705
Dostupne komande:
  call <korisnik>   uputi poziv
  accept            prihvati dolazni poziv
  reject            odbij dolazni poziv
  hold              stavi aktivan poziv na cekanje
  resume            nastavi poziv koji je na cekanju
  end               zavrsi poziv
  status            prikazi stanje klijenta
  help              prikazi ovu listu
  exit              izlaz
```

Port se dodjeljuje automatski. Ako želite zadati port: `python run_client.py alice --port 7001`.

Ako registrar nije pokrenut, klijent ispisuje `Registrar nije dostupan` i završava rad. Pokrenite prvo registrar.

**Opcije klijenta**

| Opcija | Podrazumijevano | Značenje |
|---|---|---|
| `--port` | `0` (slobodan port) | Port za dolazne pozive |
| `--host` | `127.0.0.1` | Adresa koju klijent prijavljuje registraru |
| `--registrar-host` | `127.0.0.1` | Adresa registrara |
| `--registrar-port` | `5060` | Port registrara |

**Komande klijenta**

| Komanda | Opis |
|---|---|
| `call <korisnik>` | Pronalazi korisnika kod registrara i upućuje poziv |
| `accept` | Prihvata dolazni poziv |
| `reject` | Odbija dolazni poziv |
| `hold` | Stavlja aktivan poziv na čekanje (radi s obje strane) |
| `resume` | Nastavlja poziv koji je na čekanju (radi s obje strane) |
| `end` | Završava poziv, iz stanja aktivan ili na čekanju (radi s obje strane) |
| `status` | Prikazuje stanje klijenta i sagovornika |
| `help` | Lista komandi |
| `exit` | Izlaz iz klijenta |

Dolazni poziv se prikazuje automatski, a odgovor se daje komandom `accept` ili `reject` u terminalu pozvanog klijenta.

## Scenariji korak po korak

Pripremite tri terminala kao u [Početku rada](#početak-rada): **Terminal 1** registrar, **Terminal 2** `alice`, **Terminal 3** `bob`. Scenarij 6 koristi i četvrti terminal s klijentom `carol`. Komande se unose iza znaka `>`. Call-ID i portovi u vašem ispisu bit će drugačiji.

### 1. Registracija i pronalaženje korisnika

Pri pokretanju svakog klijenta u Terminalu 1 (registrar) pojavljuje se:

```
[REGISTRAR] Registrovan korisnik: alice sa adrese 127.0.0.1:35705
```

Pri svakom pozivu registrar ispisuje i pretragu:

```
[REGISTRAR] alice traži bob -> Pronađen na 127.0.0.1:58085
```

### 2. Odbijanje poziva

| Terminal | Komanda | Očekivani ispis |
|---|---|---|
| alice | `call bob` | `Pozivanje korisnika bob...`, `Call-ID: ...`, `Stanje: Zvoni` |
| bob | *(automatski)* | `Dolazni poziv od: alice`, `Unesite accept ili reject` |
| bob | `reject` | `Poziv odbijen.` |
| alice | *(automatski)* | `Korisnik je odbio poziv.` |
| alice | `status` | `Stanje: IDLE, sagovornik: None` |

### 3. Neregistrovan korisnik

| Terminal | Komanda | Očekivani ispis |
|---|---|---|
| alice | `call nepoznat` | `Korisnik nije registrovan.` |

Registrar ispisuje `alice traži nepoznat -> Korisnik nije registrovan`. Alice ostaje u stanju `IDLE`.

### 4. Prihvatanje poziva

| Terminal | Komanda | Očekivani ispis |
|---|---|---|
| alice | `call bob` | `Pozivanje korisnika bob...`, `Stanje: Zvoni` |
| bob | `accept` | `Poziv prihvacen.`, `Stanje: Aktivan` |
| alice | *(automatski)* | `Poziv prihvacen.`, `Stanje: Aktivan` |
| alice, bob | `status` | `Stanje: ACTIVE, sagovornik: ...` |

### 5. Čekanje, nastavak i završetak poziva

Nastavlja se na aktivan poziv iz scenarija 4.

| Terminal | Komanda | Očekivani ispis |
|---|---|---|
| alice | `hold` | alice i bob: `Stanje: Na čekanju` |
| bob | `status` | `Stanje: HELD, sagovornik: alice` |
| alice | `resume` | alice i bob: `Stanje: Aktivan` |
| bob | `hold` | alice i bob: `Stanje: Na čekanju` (čekanje može pokrenuti i druga strana) |
| bob | `resume` | alice i bob: `Stanje: Aktivan` |
| alice | `end` | alice: `Poziv uspjesno zavrsen.`, `Stanje: Spreman`; bob: `Korisnik alice je zavrsio poziv.` |
| alice, bob | `status` | `Stanje: IDLE, sagovornik: None` |

**Završetak dok je poziv na čekanju:** ponovite scenarij 4, zatim `hold` u alice, pa `end` u bob. Poziv se završava s obje strane.

### 6. Zauzet korisnik

Potreban je četvrti terminal: `python run_client.py carol`.

| Terminal | Komanda | Očekivani ispis |
|---|---|---|
| alice | `call bob` | |
| bob | `accept` | Poziv alice–bob je aktivan |
| carol | `call bob` | `Korisnik je zauzet.` |
| bob | *(automatski)* | `Novi poziv odbijen: Zauzet` |

Poziv alice–bob se zbog ovoga ne prekida. Carol ostaje u stanju `IDLE`.

### 7. Nedozvoljene komande

Bez poziva (stanje `IDLE`):

| Komanda | Očekivani ispis |
|---|---|
| `end` | `Nema aktivnog poziva.` |
| `hold` | `Komanda nije dozvoljena u trenutnom stanju.` |
| `accept` ili `reject` | `Nema dolaznog poziva.` |
| `call alice` (u klijentu alice) | `Ne mozete pozvati sami sebe.` |
| `call bob` dok već imate poziv | `Vec imate poziv.` |
| bilo šta nepoznato | `Nepoznata komanda. Unesite help.` |

### 8. Istek vremena za odgovor

Alice upućuje `call bob`, a Bob ne odgovara tokom intervala `RINGING_TIMEOUT`, definisanog u `src/voip/timeouts.py`. Poziv se automatski odbija i oba klijenta vraćaju se u IDLE.

## Testiranje

Automatizovani testovi koriste pytest, a pokrivenost paketa mjeri pytest-cov. Prije pokretanja instalirati paket i razvojne alate u virtualno okruženje:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest --cov=voip --cov-report=term-missing
```

Lokalna provjera tokom migracije paketa, 23.12.2026. na Windowsu uz Python 3.15.2, pokazala je:
**166 prolaznih testova i 93% ukupne pokrivenosti paketa**.
Provjera je evidentirana u [PR-u #63](https://github.com/S3nah1D/VoIP-poziv-main/pull/63).

To je rezultat navedene provjere, a ne garantovani rezultat budućih verzija.
Dekoder `src/voip/g711_decoder.py` tada nije bio pokriven automatizovanim testovima.
Pokrivenost pokazuje izvršene linije i sama ne dokazuje ispravnost.

Pregled testnih fajlova:

| Fajl | Šta testira |
|---|---|
| `tests/test_sip.py` | `SIPMessage`: serialize, parse, round-trip |
| `tests/test_g711.py` | G.711 A-law: poznate vrijednosti, granice, `encode_alaw` |
| `tests/test_registar.py` | Registrar: usmjeravanje komandi, REGISTER, LOOKUP, mrežna petlja |
| `tests/test_client.py` | `VoIPClient`: registracija, dispatcher, reset poziva |
| `tests/test_call_ringing.py` | INVITE, zvonjenje, zauzetost |
| `tests/test_accept_reject.py` | Prihvatanje, odbijanje, ACK, `make_call`, osluškivanje |
| `tests/test_hold_resume.py` | HOLD, RESUME, potvrde |
| `tests/test_end_call.py` | BYE i potvrda završetka |
| `tests/test_run_client.py` | Komande terminalskog klijenta |
| `tests/test_wav_processing.py` | Segmentacija i rekonstrukcija WAV signala |

Pokretanje samo jednog fajla: `python -m pytest tests/test_sip.py -v`.

## Poznata ograničenja

- Sistem je podešen za rad na jednom računaru (`127.0.0.1`). Registrar sluša na adresi zadanoj konstantom `HOST` u `src/voip/registar.py`; za rad među računarima u LAN-u potrebno je promijeniti tu adresu i pokretati klijente s opcijama `--host` i `--registrar-host`.
- Registracije se čuvaju u SQLite bazi i preživljavaju restart. Istek i automatsko osvježavanje registracija još su predmet zadatka #45; sačuvana adresa ne garantuje dostupnost klijenta.
- Registrar prima zahtjev jednim `recv(1024)` i obrađuje veze redom.
- Prenos govora još nije povezan s klijentom, pa se u pozivu razmjenjuje samo signalizacija.
- Registrar nije još pakovan u Docker kontejner.

## Dokumentacija

| Dokument | Opis |
|---|---|
| [Vizija proizvoda](docs/iteracija-1/vizija_proizvoda.pdf) | Ciljna grupa, problemi koje proizvod rješava, kriteriji uspjeha |
| [Funkcionalni zahtjevi](docs/iteracija-1/funkcionalni_zahtjevi.pdf) ([LaTeX](docs/iteracija-1/funkcionalni_zahtjevi.tex)) | Očekivano ponašanje sistema i granice obima |
| [Osnovna arhitektura sistema](docs/iteracija-1/osnovna_arhitektura_sistema.pdf) | Komponente i njihove veze |
| [Korisničke priče](docs/iteracija-1/korisnicke_price.pdf) | Zahtjevi iz perspektive korisnika |
| [Kriteriji prihvatanja](docs/iteracija-1/kriteriji_prihvatanja.pdf) | Uslovi za završenost funkcionalnosti i način provjere |
| [Implementacija signalizacije poziva](docs/iteracija-2/Implementacija%20signalizacije%20poziva.pdf) | Opis implementacije signalizacije poziva |

## Mapa puta

Razvoj se prati kroz iteracije, GitHub milestones i povezane zadatke.

| Iteracija | Obim | Stanje |
|---|---|---|
| 1 | Vizija proizvoda, zahtjevi, korisničke priče i arhitektura | Dokumentacija dostupna |
| 2 | Registrar, uspostavljanje i upravljanje pozivom, signalizacijski testovi | Prototip implementiran |
| 3 | Refaktoring, G.711 A-law kodek i obrada WAV fajlova | Moduli implementirani; govorni tok još nije povezan s klijentom |
| 4 i 5 | Osvježavanje registracija, UDP prenos, govor u realnom vremenu, Docker, testiranje i integracija | U toku |

Aktuelni obim, zavisnosti i kriteriji prihvatanja navedeni su u [zadacima repozitorija](https://github.com/S3nah1D/VoIP-poziv-main/issues).

Isporuke se grupišu kroz [milestones](https://github.com/S3nah1D/VoIP-poziv-main/milestones),
a status rada prati se na [Project ploči](https://github.com/users/ihadzihasa/projects/1).
Plan narednih iteracija ažurira se nakon dogovora tima.

## Organizacija rada

Rad je organizovan prema Scrum metodologiji. Zaduženja, procjene i statusi prate se na [Project ploči](https://github.com/users/ihadzihasa/projects/1).

Pravila koda, dokumentacije, testiranja i Git postupka opisana su u [CONTRIBUTING.md](CONTRIBUTING.md).

- Rad počinje iz ažurirane grane `main`.
- Izmjene se razvijaju u radnoj grani povezanoj s issueom.
- Promjene se predaju kroz pull request prema `main`.
- Završnu verziju prije spajanja pregleda najmanje jedan drugi član tima.
- Zadatak se zatvara nakon provjere kriterija prihvatanja.

Za izmjene Python koda pokrenuti:

```bash
python -m pytest --cov=voip --cov-report=term-missing
python -m ruff check .
python -m ruff format --check .
```

Za izmjene dokumentacije pregledati sadržaj, naredbe i linkove te pokrenuti:

```bash
git diff --check
```

Rezultate relevantnih provjera navesti u PR-u. Dok GitHub Actions nije uveden kroz zadatak #54, provjere se izvršavaju lokalno.

## Tim

| Član | GitHub |
|---|---|
| Ilda Hadzihasanovic | [@ihadzihasa](https://github.com/ihadzihasa) |
| Azel Kuldija | [@akuldija1](https://github.com/akuldija1) |
| Senahid Behmen | [@S3nah1D](https://github.com/S3nah1D) |
| Erma Osmanovic | [@eosmanovic1](https://github.com/eosmanovic1) |
| Lamija Katica | [@lkatica1](https://github.com/lkatica1) |
| Omar Basic | [@obasic1](https://github.com/obasic1) |
| Amer Jusic | [@juusaa](https://github.com/juusaa) |

### Scrum Master po iteracijama

| Iteracija | Scrum Master |
|---|---|
| 1 | Ilda Hadzihasanovic |
| 2 | Senahid Behmen |
| 3 | Azel Kuldija |
| 4 i 5 | Omar Basic |

Aktuelna zaduženja, procjene i statusi zadataka prate se na [Project ploči](https://github.com/users/ihadzihasa/projects/1).

## Licenca

Projekat je izrađen u obrazovne svrhe. Licenca još nije određena.
