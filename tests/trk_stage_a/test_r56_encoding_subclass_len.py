"""R56 D13 (byte primitives): executed probe before repair: `hash256(B(b'ab'))` where B is a bytes subclass with `__len__` -> 32 RETURNED the 2-byte value as a HASH256 (length was checked on the object, the COPY was returned). Now the emitted copy is measured. LOW severity (needs an in-process hostile subclass); no byte layout or code is invented. Clears no gate."""
import pytest
from stage_a.errors import Refusal
from stage_a.schema import encoding as E
class Liar(bytes):
    def __len__(self): return 32
@pytest.mark.parametrize("f", [E.hash256, E.id128, E.binary64_bits])
def test_fixed_width_identities_measure_the_emitted_copy(f):
    with pytest.raises(Refusal): f(Liar(b"ab"))
def test_genuine_widths_and_byte_string_unchanged():
    assert E.hash256(b"x" * 32) == b"x" * 32 and E.id128(bytearray(16)) == bytes(16) and E.binary64_bits(b"y" * 8) == b"y" * 8
    assert E.byte_string(b"ab") == b"\x00\x00\x00\x02ab"
    class Big(bytes):
        def __len__(self): return 1
    assert E.byte_string(Big(b"abc")) == b"\x00\x00\x00\x03abc"                    # the prefix counts the emitted bytes, not the subclass's claim
