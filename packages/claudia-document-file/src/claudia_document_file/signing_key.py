"""A signer's OpenPGP public key, as a document keeps it with the person (E2.14, D2201, D2207).

The document does not use the key: clients check signatures with it (D2206). What the file checks is only the framing,
so that what it keeps is a public key and nothing else: a sequence of OpenPGP packets (RFC 9580, section 4.2) that
starts with a public-key packet and holds no secret-key or secret-subkey packet. That is the server's half of "the
private key never reaches the server" (D2201): a client that sent its secret key by mistake is refused, and nothing is
written. Reading the packets' contents is not needed for that and is not done here: no cryptography of our own.
"""

MAX_SIGNING_KEY_BYTES = 64 * 1024
"""The largest public key a document keeps for one person: a key with many signatures on it is still far smaller."""

_PUBLIC_KEY = 6
_SECRET_TAGS = frozenset({5, 7})  # secret key, secret subkey
_PARTIAL_START = 224
_FOUR_OCTET = 255
_TWO_OCTET_START = 192


class SigningKeyTaken(Exception):
    """The document already holds another public key for this person; the first one stays (D2202, D2207)."""


def check_public_key(data: bytes) -> None:
    """Accept ``data`` if it is a binary OpenPGP public key; else ``ValueError`` saying why."""
    if not data:
        raise ValueError("the signing key is empty")
    if len(data) > MAX_SIGNING_KEY_BYTES:
        raise ValueError(f"the signing key is too large (at most {MAX_SIGNING_KEY_BYTES} bytes)")
    tags = _packet_tags(data)
    if _SECRET_TAGS.intersection(tags):
        raise ValueError("the signing key holds a secret key: only the public key may leave the device")
    if tags[0] != _PUBLIC_KEY:
        raise ValueError("the signing key does not start with a public key")


def _packet_tags(data: bytes) -> list[int]:
    tags = []
    at = 0
    while at < len(data):
        tag, body, at = _header(data, at)
        if at + body > len(data):
            raise ValueError("the signing key is cut off")
        tags.append(tag)
        at += body
    return tags


def _header(data: bytes, at: int) -> tuple[int, int, int]:
    """The tag and body length of the packet at ``at``, and where its body starts."""
    first = data[at]
    if not first & 0x80:
        raise ValueError("the signing key is not OpenPGP packets (binary, not armored)")
    if first & 0x40:
        return first & 0x3F, *_new_length(data, at + 1)
    return (first >> 2) & 0x0F, *_old_length(data, at + 1, first & 0x03)


def _new_length(data: bytes, at: int) -> tuple[int, int]:
    first = _octets(data, at, 1)[0]
    if first < _TWO_OCTET_START:
        return first, at + 1
    if first < _PARTIAL_START:
        second = _octets(data, at + 1, 1)[0]
        return ((first - _TWO_OCTET_START) << 8) + second + _TWO_OCTET_START, at + 2
    if first == _FOUR_OCTET:
        return int.from_bytes(_octets(data, at + 1, 4), "big"), at + 5
    raise ValueError("the signing key uses partial lengths, which a key never does")


def _old_length(data: bytes, at: int, kind: int) -> tuple[int, int]:
    size = {0: 1, 1: 2, 2: 4}.get(kind)
    if size is None:
        raise ValueError("the signing key has a packet of unknown length")
    return int.from_bytes(_octets(data, at, size), "big"), at + size


def _octets(data: bytes, at: int, count: int) -> bytes:
    if at + count > len(data):
        raise ValueError("the signing key is cut off")
    return data[at : at + count]
