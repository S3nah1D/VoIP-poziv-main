# G.711 A-law dekodiranje 8-bitnih uzoraka
# Implementacija bez eksternih biblioteka

def alaw_to_linear(sample):
    """
    Pretvara 8-bitni G.711 A-law uzorak
    u 16-bitni linearni PCM uzorak.

    Ulaz: 0 do 255
    Izlaz: 16-bitni PCM uzorak
    """

    # Provjera opsega ulaznog uzorka
    if not 0 <= sample <= 255:
        raise ValueError("A-law uzorak je izvan 8-bitnog opsega.")

    # Ponistavanje invertovanja naizmjenicnih bitova
    alaw = sample ^ 0x55

    # Izdvajanje predznaka, segmenta i mantise
    sign = alaw & 0x80
    segment = (alaw >> 4) & 0x07
    mantissa = alaw & 0x0F

    # Rekonstrukcija amplitude
    magnitude = mantissa << 4

    if segment == 0:
        magnitude += 8
    elif segment == 1:
        magnitude += 0x108
    else:
        magnitude += 0x108
        magnitude <<= segment - 1

    # Vracanje predznaka
    if sign:
        return magnitude
    else:
        return -magnitude


def decode_alaw(samples):
    """
    Dekodira niz 8-bitnih A-law bajtova
    i vraca niz 16-bitnih PCM uzoraka.
    """

    return [alaw_to_linear(sample) for sample in samples]