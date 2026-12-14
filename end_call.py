"""Zavrsetak VoIP poziva i pronalazenje adrese korisnika.

Klasa EndCall koristi zajednicki VoIPClient objekat za
upravljanje zavrsetkom poziva i pronalazenje adrese
drugog korisnika preko registrara.

Funkcionalnosti modula:
    - Pronalazenje adrese korisnika putem LOOKUP zahtjeva.
    - Obrada uspjesnih i neuspjesnih LOOKUP odgovora.
    - Slanje i obrada BYE signalizacijskih poruka.
    - Potvrda zavrsetka poziva porukom 200 OK.
    - Povratak klijenta u pocetno stanje IDLE.

Socket timeout i tajmeri
    Implementirano je vremensko ogranicenje mreznih
    operacija, kao i obrada isteka vremena cekanja,
    prekida veze i nedostupnosti drugog korisnika.

    Prilikom resetovanja aktivnog poziva, preko metode
    reset_call() iz klase VoIPClient, ispisuje se ukupno
    trajanje poziva i resetuje se tajmer.

Refaktoring:
    Funkcionalnosti zavrsetka poziva objedinjene su unutar
    klase EndCall, koja koristi zajednicko stanje klijenta.
    Time se omogucava modularnost, bolja organizacija koda
    i jednostavnije odrzavanje sistema.

Zavisnosti:
    client.py - zajednicko stanje VoIP klijenta.
    call_ringing.py - kreiranje i slanje poruka.
    accept_reject.py - prijem signalizacijskih poruka.
    timeouts.py - definisanje vremenskih ogranicenja.
"""
import socket

# US-07: Uvoz vremenskog ogranicenja
from timeouts import SOCKET_TIMEOUT


class EndCall:

    def __init__(self, client):
        self.client = client

    # Pronalazenje adrese drugog korisnika
    def lookup_address(self, target):

        response = self.client.lookup_user(target)

        return self.client.dispatch(None, response)

    # Obrada uspjesnog LOOKUP odgovora
    def handle_lookup_success(self, connection, message):

        contact = message.headers.get("Contact")

        if not contact:
            return None

        ip, port = contact.rsplit(":", 1)

        return ip, int(port)

    # Obrada neuspjesnog LOOKUP odgovora
    def handle_lookup_failure(self, connection, message):

        print("Korisnik nije registrovan.")

        return None

    # Zavrsetak uspostavljenog poziva
    def end_call(self):

        with self.client.lock:

            if self.client.state not in ("ACTIVE", "HELD"):

                print("Nema aktivnog poziva.")
                return False

            previous_state = self.client.state
            call_id = self.client.call_id
            target = self.client.peer

            self.client.state = "BYE_PENDING"

        try:

            address = self.lookup_address(target)

            if address is None:

                # US-07: Povratak u pocetno stanje
                # ako adresa drugog korisnika nije dostupna
                self.client.reset_call(
                    expected_call_id=call_id
                )

                return False

            with socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            ) as connection:

                # US-07: Vremensko ogranicenje mreznih operacija
                connection.settimeout(SOCKET_TIMEOUT)

                connection.connect(address)

                message = self.client.call_ringing.create_message(
                    "BYE", call_id, target
                )

                self.client.call_ringing.send_message(
                    connection, message
                )

                response = self.client.accept_reject.receive_message(
                    connection
                )

                return self.client.dispatch(
                    connection, response
                )

        # US-07: Obrada isteka vremena cekanja
        except socket.timeout:

            print("Timeout: Nema odgovora pri zavrsetku poziva.")

            self.client.reset_call(
                expected_call_id=call_id
            )

            print("Stanje: Spreman")

            return False

        # US-07: Obrada prekida veze ili nedostupnosti
        except OSError as error:

            print(f"Greska pri zavrsetku poziva: {error}")

            self.client.reset_call(
                expected_call_id=call_id
            )

            print("Stanje: Spreman")

            return False

        except ValueError as error:

            print(f"Greska pri zavrsetku poziva: {error}")
            return False

        finally:

            with self.client.lock:

                if (
                    self.client.call_id == call_id
                    and self.client.state == "BYE_PENDING"
                ):
                    self.client.state = previous_state

    # Obrada primljene BYE poruke
    def handle_bye(self, connection, message):

        caller = message.headers.get("From")
        call_id = message.headers.get("Call-ID")

        with self.client.lock:

            valid = (
                self.client.state in (
                    "ACTIVE",
                    "HELD",
                    "HOLD_PENDING",
                    "RESUME_PENDING",
                    "BYE_PENDING"
                )
                and self.client.call_id == call_id
                and self.client.peer == caller
                and message.headers.get("To") == self.client.username
            )

        if not valid:

            response = self.client.call_ringing.create_message(
                "400 Bad Request",
                call_id or "0",
                caller or "unknown"
            )

            self.client.call_ringing.send_message(
                connection, response
            )

            print("Neispravan zahtjev za zavrsetak poziva.")

            return False

        response = self.client.call_ringing.create_message(
            "200 OK", call_id, caller
        )

        self.client.call_ringing.send_message(
            connection, response
        )

        print(f"Korisnik {caller} je zavrsio poziv.")

        self.client.reset_call(
            expected_call_id=call_id
        )

        return True

    # Obrada potvrde zavrsetka poziva
    def handle_confirmation(self, connection, message):

        with self.client.lock:

            valid = (
                self.client.state == "BYE_PENDING"
                and message.headers.get("Call-ID") == self.client.call_id
                and message.headers.get("From") == self.client.peer
                and message.headers.get("To") == self.client.username
            )

            call_id = self.client.call_id

        if not valid:
            return False

        self.client.reset_call(
            expected_call_id=call_id
        )

        print("Poziv uspjesno zavrsen.")
        print("Stanje: Spreman")

        return True
