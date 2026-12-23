"""Pokreni registrar uz bazu smještenu pored ove skripte."""

from pathlib import Path

from voip.registar import RegistrarServer


def main():
    """Pokreni registrar koristeći postojeću lokalnu bazu."""
    db_path = Path(__file__).resolve().parent / "registar.db"
    RegistrarServer(db_path=str(db_path)).start()


if __name__ == "__main__":
    main()
