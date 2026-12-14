"""Registrar za registraciju i pronalaženje VoIP korisnika.

Registrar obrađuje REGISTER i LOOKUP zahtjeve preko TCP-a.
Nakon pronalaska korisnika, signalizacija poziva odvija se
direktno između klijenata.

Registracije se trajno čuvaju u SQLite bazi registar.db i ostaju
dostupne nakon ponovnog pokretanja servera. Registrovana adresa ne potvrđuje da je klijent još
uvijek dostupan.

Zavisnost:
    Modul sip.py treba sadržavati klasu SIPMessage s atributima
    command, headers i body, kako zahtijeva US-04.

    Za ovu implementaciju pretpostavljen je sljedeći interfejs:
        SIPMessage.parse(text) -> SIPMessage
        SIPMessage(command=..., headers=..., body=...)
        message.serialize() -> str

    Nazivi metoda parse i serialize nisu propisani tekstom US-04
    i treba ih uskladiti sa stvarnom implementacijom klase.

Ograničenja:
    Prijem koristi jedan recv(1024), što ne garantuje prijem
    cijele TCP poruke. Pouzdano razgraničavanje poruka i mrežni
    timeout treba doraditi u odgovarajućim zadacima.

    Veze se obrađuju redom, bez paralelne obrade klijenata.
    Klijent koji ne šalje podatke može blokirati obradu.

Pokretanje:
    python registar.py
"""

import os
import socket
import sqlite3
from contextlib import closing

from sip import SIPMessage

# US-07: Uvoz vremenskog ogranicenja
try:
    from timeouts import SOCKET_TIMEOUT
except ImportError:
    SOCKET_TIMEOUT = 5


# Loopback adresa omogućava testiranje na jednom računaru.
# Za LAN rad potrebno je posebno podesiti adresu slušanja
# i adrese koje koriste klijenti.
HOST = "127.0.0.1"
PORT = 5060
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registar.db")


class RegistrarServer:
    """Upravljaj registracijama i usmjeravanjem zahtjeva.

    Obrada protokola odvojena je od prijema i slanja podataka:
    metode handle_register i handle_lookup vraćaju SIPMessage
    objekte, dok handle_connection obavlja mrežnu komunikaciju.

    Takva podjela omogućava provjeru poslovne logike bez
    pokretanja stvarnog TCP servera.

    Attributes:
        host (str): IPv4 adresa na kojoj registrar sluša.
        port (int): TCP port registrara.
        db_path (str): Putanja do SQLite baze s korisničkim
            imenima i adresama oblika ip:port.
        handlers (dict): Preslikavanje komande u vezanu metodu
            koja prima zahtjev i vraća odgovor.
    """

    def __init__(self, host=HOST, port=PORT, db_path=DB_PATH):
        """Pripremi bazu i registrar bez otvaranja mrežnog soketa.

        Args:
            host (str): Lokalna adresa za vezivanje servera.
            port (int): TCP port za prijem zahtjeva.
            db_path (str): Putanja do SQLite baze.
        """
        self.host = host
        self.port = port
        self.db_path = db_path
        self.create_table()
        self.active_users = {}

        # Dodavanje podržane komande ne zahtijeva proširivanje
        # if/elif lanca. Svaki handler ima isti način pozivanja.
        self.handlers = {
            "REGISTER": self.handle_register,
            "LOOKUP": self.handle_lookup,
        }

    def execute(self, query, parameters=()):
        """Izvrši SQL upit, potvrdi izmjene i vrati prvi red."""
        with closing(sqlite3.connect(self.db_path)) as db:
            with db:
                return db.execute(query, parameters).fetchone()

    def create_table(self):
        """Kreiraj tabelu korisnika ako ne postoji."""
        self.execute(
            "CREATE TABLE IF NOT EXISTS korisnici ("
            "username TEXT PRIMARY KEY, "
            "adresa TEXT NOT NULL)"
        )

    def save_user(self, username, address):
        """Upiši korisnika ili ažuriraj njegovu adresu."""
        self.execute(
            "INSERT OR REPLACE INTO korisnici (username, adresa) "
            "VALUES (?, ?)",
            (username, address),
        )

    def find_user(self, username):
        """Vrati adresu korisnika ili None ako ne postoji."""
        row = self.execute(
            "SELECT adresa FROM korisnici WHERE username = ?",
            (username,),
        )
        return row[0] if row else None

    def create_response(self, request, command, extra_headers=None):
        """Kreiraj odgovor povezan s primljenim zahtjevom.

        Call-ID i Seq prenose se iz zahtjeva radi povezivanja
        odgovora s odgovarajućom razmjenom poruka.

        Args:
            request (SIPMessage): Primljeni zahtjev.
            command (str): Statusna linija, npr. "200 OK".
            extra_headers (dict | None): Dodatna zaglavlja
                odgovora. Istoimena zaglavlja zamjenjuju
                početne vrijednosti.

        Returns:
            SIPMessage: Novi odgovor s praznim tijelom.
        """
        headers = {
            "Call-ID": request.headers.get("Call-ID", "0"),
            "Seq": request.headers.get("Seq", "1"),
        }

        if extra_headers:
            headers.update(extra_headers)

        return SIPMessage(
            command=command,
            headers=headers,
            body="",
        )

    def dispatch(self, message):
        """Usmjeri zahtjev na handler prema njegovoj komandi.

        Nepodržana komanda koristi podrazumijevani handler.
        Ova metoda ne obavlja mrežnu komunikaciju.

        Args:
            message (SIPMessage): Parsirani zahtjev.

        Returns:
            SIPMessage: Odgovor iz odabranog handlera.
        """
        handler = self.handlers.get(
            message.command,
            self.handle_unknown_command,
        )
        return handler(message)

    def handle_register(self, message):
        """Evidentiraj ili ažuriraj adresu korisnika.

        From određuje korisničko ime, a Reply-To adresu na
        kojoj klijent prima dolaznu signalizaciju. Ponovna
        registracija istog imena zamjenjuje prethodnu adresu.

        Args:
            message (SIPMessage): REGISTER zahtjev.

        Returns:
            SIPMessage: 200 OK nakon upisa ili 400 Bad Request
            ako nedostaje korisničko ime ili adresa.

        Note:
            Provjerava se prisustvo zaglavlja, ali ne i format
            adrese, identitet korisnika ili njegova dostupnost.
        """
        username = message.headers.get("From")
        reply_to = message.headers.get("Reply-To")

        

        if not username or not reply_to:
            return self.create_response(
                message,
                "400 Bad Request",
                {"Message": "Nedostaje From ili Reply-To"},
            )

        self.active_users[username] = reply_to
        self.save_user(username, reply_to)

        print(
            f"[REGISTRAR] Registrovan korisnik: {username} "
            f"sa adrese {reply_to}"
        )

        return self.create_response(
            message,
            "200 OK",
            {"To": username},
        )

    def handle_lookup(self, message):
        """Pronađi prijavljenu adresu ciljnog korisnika. 

        Registrar vraća adresu iz evidencije. Ne pokušava
        uspostaviti vezu s klijentom niti provjeriti zauzetost.

        Args:
            message (SIPMessage): LOOKUP zahtjev sa zaglavljem
                To koje određuje traženog korisnika.

        Returns:
            SIPMessage: 302 Moved Temporarily s Contact adresom,
            404 Not Found ako korisnik nije evidentiran ili
            400 Bad Request ako nedostaje ciljni korisnik.
        """
        sender = message.headers.get("From")
        target = message.headers.get("To")

        if not target:
            return self.create_response(
                message,
                "400 Bad Request",
                {"Message": "Nedostaje To"},
            )

        address = self.active_users.get(target)

        if address is None:
            print(
                f"[REGISTRAR] {sender} traži {target} "
                "-> Korisnik nije registrovan"
            )
            return self.create_response(
                message,
                "404 Not Found",
                {"Message": "Korisnik nije registrovan"},
            )

        print(
            f"[REGISTRAR] {sender} traži {target} "
            f"-> Pronađen na {address}"
        )

        return self.create_response(
            message,
            "302 Moved Temporarily",
            {"Contact": address},
        )

    def handle_unknown_command(self, message):
        """Kreiraj odgovor za nepodržanu komandu.

        Args:
            message (SIPMessage): Zahtjev čija komanda nije
                registrovana u rječniku handlers.

        Returns:
            SIPMessage: Odgovor 400 Bad Request.
        """
        return self.create_response(
            message,
            "400 Bad Request",
            {"Message": "Nepodrzana komanda"},
        )

    def handle_connection(self, connection):
        """Obradi jedan zahtjev preko prihvaćene TCP veze.

        Primljeni UTF-8 tekst pretvara se u SIPMessage objekat.
        Dispatcher bira handler, a odgovor se serijalizuje
        i šalje kroz istu vezu.

        Args:
            connection (socket.socket): Već prihvaćeni,
                povezani TCP soket. Pozivalac zatvara vezu.

        Raises:
            OSError: Ako prijem ili slanje podataka ne uspije.
            UnicodeError: Ako UTF-8 dekodiranje ili kodiranje
                podataka ne uspije.
            ValueError: Ako SIPMessage parser prijavi neispravnu
                poruku ovim tipom izuzetka.

        Note:
            Jedan recv poziv može vratiti samo dio poruke.
            Ovaj način prijema zadržan je iz početne verzije
            i treba ga zamijeniti pouzdanim čitanjem poruke.
        """
        raw_data = connection.recv(1024)

        # Prazan rezultat znači da je druga strana zatvorila
        # vezu bez slanja zahtjeva.
        if not raw_data:
            return

        message = SIPMessage.parse(raw_data.decode("utf-8"))
        response = self.dispatch(message)

        connection.sendall(
            response.serialize().encode("utf-8")
        )

    def start(self):
        """Pokreni TCP server i obrađuj dolazne veze redom.

        Server radi do prekida preko Ctrl+C. Kontekstni
        menadžeri zatvaraju serverski i klijentske sokete
        pri izlasku iz pripadajućih blokova.

        Greške tokom obrade pojedinačne veze ispisuju se,
        nakon čega server prihvata narednu vezu. Neispravna
        poruka koja izazove izuzetak trenutno ne dobija
        protokolarni odgovor.

        Raises:
            OSError: Ako kreiranje, vezivanje, slušanje ili
                prihvatanje veze ne uspije. Greške pri obradi
                već prihvaćene veze obrađuju se lokalno.
        """
        with socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM,
        ) as server:
            # Zadržano iz prethodne verzije. Ponašanje opcije
            # zavisi od operativnog sistema; ne dozvoljava nam
            # da pretpostavimo da je port uvijek slobodan.
            server.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_REUSEADDR,
                1,
            )
            server.bind((self.host, self.port))
            server.listen(5)

            print(
                f"[REGISTRAR] Pokrenut na "
                f"{self.host}:{self.port}, čeka poruke..."
            )

            try:
                while True:
                    connection, address = server.accept()

                    with connection:
                        try:
                            # US-07: Vremensko ogranicenje
                            # prijema i slanja podataka
                            connection.settimeout(SOCKET_TIMEOUT)

                            self.handle_connection(connection)

                        # US-07: Obrada isteka vremena cekanja
                        except socket.timeout:
                            print(
                                f"[REGISTRAR] Timeout: "
                                f"Klijent {address} ne odgovara."
                            )
                        except (
                            OSError,
                            UnicodeError,
                            ValueError,
                            sqlite3.Error,
                        ) as error:
                            print(
                                f"[REGISTRAR] Greška pri obradi "
                                f"zahtjeva sa {address}: {error}"
                            )
            except KeyboardInterrupt:
                print("\n[REGISTRAR] Zaustavljen.")


# Uvoz modula u testovima ne pokreće server.
if __name__ == "__main__":
    RegistrarServer().start()