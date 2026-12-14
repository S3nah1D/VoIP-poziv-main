"""Kreiranje i parsiranje VoIP signalizacijskih poruka.

Klasa SIPMessage predstavlja zajednicki format
signalizacijskih poruka koje se razmjenjuju izmedju
klijenata i registrara unutar VoIP sistema.

Struktura signalizacijske poruke:
    - Komanda ili statusni odgovor (command).
    - Zaglavlja poruke (headers).
    - Tijelo poruke (body).

Funkcionalnosti modula:
    - Kreiranje objekta signalizacijske poruke.
    - Pretvaranje objekta u tekstualni format.
    - Parsiranje primljenih tekstualnih poruka.
    - Izdvajanje komande, zaglavlja i tijela poruke.

Metode:
    serialize() - pretvara SIPMessage objekat u tekstualnu
    poruku pogodnu za slanje preko mreze.

    parse() - pretvara primljenu tekstualnu poruku
    u SIPMessage objekat radi dalje obrade.

Refaktoring:
    Kreiranje i parsiranje signalizacijskih poruka
    objedinjeno je unutar klase SIPMessage, cime se
    smanjuje ponavljanje koda u ostalim modulima.

    Koristenjem zajednickog formata poruka omogucava
    se bolja modularnost, preglednost, jednostavnije
    odrzavanje i prosirivanje signalizacijskog protokola.

Zavisnosti:
    Modul ne zahtijeva dodatne Python biblioteke.

Napomena:
    Implementacija predstavlja pojednostavljeni vlastiti
    signalizacijski protokol inspirisan SIP protokolom,
    a ne potpunu implementaciju SIP standarda.
"""

class SIPMessage:

    def __init__(self, command, headers=None, body=""):
        self.command = command
        self.headers = headers if headers is not None else {}
        self.body = body

    # Pretvaranje objekta u tekstualnu poruku
    def serialize(self):

        message = self.command + "\n"

        for key, value in self.headers.items():
            message += f"{key}: {value}\n"

        message += "\n"
        message += self.body

        return message 

    # Pretvaranje tekstualne poruke u objekat
    @classmethod
    def parse(cls, data):

        header_part, separator, body = data.partition("\n\n")

        lines = header_part.splitlines()

        command = lines[0].strip() if lines else ""

        headers = {}

        for line in lines[1:]:
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.strip()] = value.strip()

        return cls(command, headers, body)

    