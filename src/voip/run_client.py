"""Terminalski VoIP klijent.

Pokretanje:
    python run_client.py <korisnicko_ime>

Opcije:
    --port PORT              port za dolazne pozive (0 = slobodan port)
    --host HOST              adresa koju klijent prijavljuje registraru
    --registrar-host HOST    adresa registrara (podrazumijevano 127.0.0.1)
    --registrar-port PORT    port registrara (podrazumijevano 5060)
"""

import argparse
import socket
import threading

from voip.client import VoIPClient

HELP = """Dostupne komande:
  call <korisnik>   uputi poziv
  accept            prihvati dolazni poziv
  reject            odbij dolazni poziv
  hold              stavi aktivan poziv na cekanje
  resume            nastavi poziv koji je na cekanju
  end               zavrsi poziv
  status            prikazi stanje klijenta
  help              prikazi ovu listu
  exit              izlaz"""


def parse_args():
    parser = argparse.ArgumentParser(description="VoIP klijent")
    parser.add_argument("username", help="korisnicko ime")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--registrar-host", default="127.0.0.1")
    parser.add_argument("--registrar-port", type=int, default=5060)
    return parser.parse_args()


def start_call(client, target):
    """Pronadji korisnika kod registrara i pokreni poziv u zasebnoj niti."""
    if target == client.username:
        print("Ne mozete pozvati sami sebe.")
        return

    if client.state != "IDLE":
        print("Vec imate poziv.")
        return

    try:
        address = client.end_call.lookup_address(target)
    except (OSError, ValueError) as error:
        print(f"Greska pri pronalazenju korisnika: {error}")
        return

    if address is None:
        return

    threading.Thread(
        target=client.accept_reject.make_call,
        args=(target, address),
        daemon=True,
    ).start()


def run_command(client, line):
    """Izvrsi jednu komandu. Vraca False kada treba izaci."""
    parts = line.split()

    if not parts:
        return True

    command, args = parts[0].lower(), parts[1:]

    if command == "call":
        target = args[0] if args else input("Koga zelite pozvati: ").strip()
        start_call(client, target)
    elif command == "accept":
        client.accept_reject.accept_call()
    elif command == "reject":
        client.accept_reject.reject_call()
    elif command == "hold":
        client.hold_resume.hold_call()
    elif command == "resume":
        client.hold_resume.resume_call()
    elif command == "end":
        client.end_call.end_call()
    elif command == "status":
        print(f"Stanje: {client.state}, sagovornik: {client.peer}")
    elif command == "help":
        print(HELP)
    elif command == "exit":
        return False
    else:
        print("Nepoznata komanda. Unesite help.")

    return True


def main():
    args = parse_args()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((args.host, args.port))
    server.listen(5)
    port = server.getsockname()[1]

    client = VoIPClient(
        args.username,
        port,
        listening_host=args.host,
        registrar_host=args.registrar_host,
        registrar_port=args.registrar_port,
    )

    try:
        response = client.register_user()
    except (OSError, ValueError) as error:
        print(f"Registrar nije dostupan: {error}")
        print("Pokrenite ga komandom: python registar.py")
        server.close()
        return 1

    if response.command != "200 OK":
        print(f"Registracija nije uspjela: {response.command}")
        server.close()
        return 1

    print(f"Registrovan kao {args.username} na {args.host}:{port}")

    threading.Thread(
        target=client.accept_reject.listen,
        args=(server,),
        daemon=True,
    ).start()

    print(HELP)

    try:
        while True:
            try:
                line = input("\n> ")
            except EOFError:
                break
            if not run_command(client, line.strip()):
                break
    except KeyboardInterrupt:
        pass
    finally:
        server.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
