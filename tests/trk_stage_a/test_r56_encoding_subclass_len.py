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
class Flip(bytes):
    """Root finding on #248: __bytes__ returns a valid-width value on the FIRST call and different bytes on later calls (double conversion)."""
    def __new__(cls, first, later): o = super().__new__(cls, b""); o.f, o.l, o.n = first, later, 0; return o
    def __bytes__(self): self.n += 1; return self.f if self.n == 1 else self.l
@pytest.mark.parametrize("f,w", [(E.hash256, 32), (E.id128, 16), (E.binary64_bits, 8)])
def test_a_changing_dunder_bytes_is_never_validated_on_one_value_and_returned_as_another(f, w):
    got = f(Flip(b"x" * w, b"ab")); assert got == b"x" * w and type(got) is bytes and len(got) == w          # the emitted value IS the validated snapshot
    with pytest.raises(Refusal): f(Flip(b"ab", b"x" * w))                                                      # invalid first conversion is refused (second never rescues it)
def test_byte_string_frames_the_same_snapshot_it_checks_and_max_len_is_exact():
    assert E.byte_string(Flip(b"abc", b"z")) == b"\x00\x00\x00\x03abc"
    assert E.byte_string(b"abc", max_len=3) == b"\x00\x00\x00\x03abc"
    with pytest.raises(Refusal): E.byte_string(b"abcd", max_len=3)
    with pytest.raises(Refusal): E.byte_string(Flip(b"abcd", b"a"), max_len=3)
    assert E.byte_string(bytearray(b"hi")) == b"\x00\x00\x00\x02hi"
    class Boom(bytes):
        def __bytes__(self): raise RuntimeError("x")
    with pytest.raises(Refusal): E.byte_string(Boom())
    with pytest.raises(Refusal): E.hash256(Boom())

class Echo(bytes):
    """Root finding on #250: __bytes__ returns self (a bytes SUBCLASS) and __len__ lies; the raw buffer is b"ab"."""
    def __bytes__(self): return self
    def __len__(self): return 32
@pytest.mark.parametrize("f", [E.hash256, E.id128, E.binary64_bits])
def test_a_bytes_conversion_that_returns_a_subclass_is_pinned_to_real_plain_bytes(f):
    with pytest.raises(Refusal): f(Echo(b"ab"))
def test_echo_subclass_is_framed_by_its_real_content_and_returns_plain_bytes():
    got = E.byte_string(Echo(b"abc")); assert got == b"\x00\x00\x00\x03abc" and type(got) is bytes
    class Good(bytes):
        def __bytes__(self): return self
    r = E.hash256(Good(b"y" * 32)); assert r == b"y" * 32 and type(r) is bytes and memoryview(r).nbytes == 32
