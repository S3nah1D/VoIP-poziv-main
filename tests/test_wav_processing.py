import numpy as np
from scipy.io import wavfile

from voip.wav_processing import SAMPLE_RATE, obradi_wav


def test_wav_processing():
    # 8003 uzorka daju 50 punih paketa i zadnji paket s tri uzorka
    vrijeme = np.arange(8003) / SAMPLE_RATE
    ton = (8000 * np.sin(2 * np.pi * 440 * vrijeme)).astype(np.int16)
    wavfile.write("ulaz_test.wav", SAMPLE_RATE, ton)

    velicine_paketa = []

    def provjeri_paket(paket):
        velicine_paketa.append(len(paket))
        return paket

    # Za provjeru WAV obrade prosljeđujemo pakete bez promjene
    obradi_wav(
        "ulaz_test.wav",
        "izlaz_test.wav",
        provjeri_paket,
        lambda paket: paket,
    )

    frekvencija, izlaz = wavfile.read("izlaz_test.wav")

    assert velicine_paketa == [160] * 51, "Očekuje se 51 paket od 160 uzoraka."
    assert frekvencija == SAMPLE_RATE, "Izlaz mora imati frekvenciju od 8 kHz."
    assert izlaz.dtype == np.int16, "Izlaz mora sadržavati 16-bitne PCM uzorke."
    assert np.array_equal(izlaz, ton), "Izlaz mora sadržavati sve originalne uzorke."

    print(f"Test prošao. Izlaz ima {len(izlaz)} uzoraka.")


if __name__ == "__main__":
    test_wav_processing()
