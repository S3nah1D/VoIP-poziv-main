from g711 import encode_alaw
from g711_decoder import decode_alaw

samples = [-32768, -20000, -10000, -1000, -100, 0,
           100, 1000, 10000, 20000, 32767]

encoded = encode_alaw(samples)
decoded = decode_alaw(encoded)

print("Originalni PCM uzorci:", samples)
print("Kodirani A-law uzorci:", list(encoded))
print("Dekodirani PCM uzorci:", decoded)

print("\nPoredjenje uzoraka:")

for original, reconstructed in zip(samples, decoded):
    error = abs(original - reconstructed)

    print(f"Original: {original:6d} | "
          f"Dekodirani: {reconstructed:6d} | "
          f"Greska: {error:4d}")

samples = list(range(-32768, 32768))

encoded = encode_alaw(samples)
decoded = decode_alaw(encoded)

errors = [
    abs(original - reconstructed)
    for original, reconstructed in zip(samples, decoded)
]

print("\nTest svih PCM vrijednosti:")
print("Broj testiranih uzoraka:", len(samples))
print("Maksimalna greska:", max(errors))
print("Srednja apsolutna greska:", sum(errors) / len(errors))

assert len(samples) == len(decoded)
assert max(errors) <= 512
assert all(-32768 <= sample <= 32767 for sample in decoded)

print("Svi testovi uspjesno prosli.")    