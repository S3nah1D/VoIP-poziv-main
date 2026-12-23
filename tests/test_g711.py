import pytest

from voip.g711 import encode_alaw, linear_to_alaw


@pytest.mark.parametrize(
    "sample,expected",
    [
        (0, 0xD5),  # tišina
        (-1, 0x55),
        (32767, 0xAA),  # maksimum
        (-32768, 0x2A),  # minimum
    ],
)
def test_known_values(sample, expected):
    assert linear_to_alaw(sample) == expected


@pytest.mark.parametrize("sample", [-32769, 32768, 100000])
def test_out_of_range(sample):
    with pytest.raises(ValueError):
        linear_to_alaw(sample)


def test_output_is_byte_for_full_range():
    for s in range(-32768, 32768, 7):
        assert 0 <= linear_to_alaw(s) <= 255


def test_sign_bit_after_inversion():
    # nakon XOR 0x55 bit 0x80 ostaje: pozitivni uzorci ga imaju
    assert linear_to_alaw(1000) & 0x80
    assert not linear_to_alaw(-1000) & 0x80


def test_monotonic_segments():
    # veća amplituda -> veći segment (bitovi 4-6 nakon uklanjanja XOR)
    def seg(s):
        return ((linear_to_alaw(s) ^ 0x55) >> 4) & 0x07

    assert seg(10) == 0
    assert seg(300) == 1
    assert seg(600) == 2
    assert seg(30000) == 7
    assert [seg(s) for s in (10, 300, 600, 1200, 30000)] == sorted(
        seg(s) for s in (10, 300, 600, 1200, 30000)
    )


def test_encode_alaw():
    out = encode_alaw([0, -1, 32767])
    assert isinstance(out, bytes)
    assert out == bytes([0xD5, 0x55, 0xAA])


def test_encode_empty():
    assert encode_alaw([]) == b""


def test_encode_invalid_sample():
    with pytest.raises(ValueError):
        encode_alaw([0, 40000])
