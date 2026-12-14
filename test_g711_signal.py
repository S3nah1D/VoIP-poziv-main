import math
import matplotlib.pyplot as plt
from g711 import encode_alaw
from g711_decoder import decode_alaw

fs = 8000
f = 440
amplitude = 30000
duration = 0.01

N = int(fs * duration)

t = [n / fs for n in range(N)]

original = [
    int(amplitude * math.sin(2 * math.pi * f * time))
    for time in t
]

encoded = encode_alaw(original)
decoded = decode_alaw(encoded)

plt.plot(t, original, label="Originalni PCM signal")
plt.plot(t, decoded, "--", label="Dekodirani PCM signal")

plt.xlabel("Vrijeme [s]")
plt.ylabel("Amplituda")
plt.title("G.711 A-law kodiranje i dekodiranje")
plt.legend()
plt.grid()
plt.show()