"""Obradi ulaz.wav G.711 A-law kodekom i snimi izlaz.wav."""

from voip.g711 import encode_alaw
from voip.g711_decoder import decode_alaw
from voip.wav_processing import obradi_wav


def enkodiraj_paket(paket):
    """Pretvori PCM uzorke u Python int i kodiraj ih u A-law bajtove."""
    return encode_alaw(map(int, paket))


if __name__ == "__main__":
    obradi_wav("ulaz.wav", "izlaz.wav", enkodiraj_paket, decode_alaw)
    print("Obrada završena. Otvori izlaz.wav i poslušaj snimku.")
