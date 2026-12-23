# Primjeri korištenja

Sve naredbe pokreću se iz glavnog direktorija repozitorija,
nakon aktivacije Python okruženja i instalacije:

    python -m pip install -r requirements-dev.txt

## Ručna provjera kodeka

    python examples/check_g711_decoder.py

Ispisuje kodirane i dekodirane vrijednosti te grešku rekonstrukcije.
Ova skripta dopunjuje automatske testove, ali ih ne zamjenjuje.

## Obrada WAV fajla

    python examples/pokreni_wav.py

U glavnom direktoriju treba postojati ulaz.wav:
mono, 8 kHz, 16-bitni PCM.

Rezultat se zapisuje u izlaz.wav u trenutnom radnom direktoriju.
Postojeći izlazni fajl može biti prepisan.

## Grafičko poređenje

Dodatna zavisnost:

    python -m pip install matplotlib

Pokretanje:

    python examples/plot_g711.py

Prikazuje originalni i rekonstruisani sinusni signal.
Matplotlib nije potreban za pokretanje registrara i klijenata.