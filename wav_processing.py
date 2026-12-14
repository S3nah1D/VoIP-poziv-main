"""Segmentacija i rekonstrukcija WAV signala pomoću G.711 A-law kodeka."""

import numpy as np
from scipy.io import wavfile

SAMPLE_RATE = 8000
SAMPLES_PER_PACKET = 160


def obradi_wav(ulazni_wav, izlazni_wav, enkodiraj, dekodiraj):
        """Učitaj 8 kHz mono WAV sa 16-bitnim PCM uzorcima i snimi obrađeni signal.

    Signal se dijeli na pakete od 160 uzoraka (20 ms). Svaki paket
    prolazi kroz proslijeđene funkcije enkodera i dekodera. Ako je
    zadnji paket kraći, dopunjava se nulama koje se uklanjaju prije
    snimanja, pa izlazni WAV zadržava trajanje ulazne snimke.
    """

    frekvencija, uzorci = wavfile.read(ulazni_wav)

    if frekvencija != SAMPLE_RATE or uzorci.ndim != 1 or uzorci.dtype != np.int16:
        raise ValueError("Ulaz mora biti mono WAV od 8 kHz sa 16-bitnim PCM uzorcima.")

    rezultat = np.empty_like(uzorci)

    # Na 8 kHz paket od 160 uzoraka predstavlja 20 ms zvuka
    for pocetak in range(0, len(uzorci), SAMPLES_PER_PACKET):
        kraj = min(pocetak + SAMPLES_PER_PACKET, len(uzorci))
        broj_uzoraka = kraj - pocetak

        # Kraći zadnji paket dopunjujemo nulama do 160 uzoraka
        paket = np.zeros(SAMPLES_PER_PACKET, dtype=np.int16)
        paket[:broj_uzoraka] = uzorci[pocetak:kraj]

        kodirani_paket = enkodiraj(paket)
        dekodirani_paket = np.asarray(dekodiraj(kodirani_paket))

        if dekodirani_paket.shape != (SAMPLES_PER_PACKET,):
            raise ValueError("Dekoder mora vratiti 160 PCM uzoraka po paketu.")

        # U izlaz spremamo stvarne uzorke kako bi trajanje ostalo isto
        rezultat[pocetak:kraj] = dekodirani_paket[:broj_uzoraka]

    wavfile.write(izlazni_wav, SAMPLE_RATE, rezultat)

