"""Identity of the exact files reviewed for a publication package."""

from hashlib import sha256


def package_fingerprint(slide_one: bytes, slide_two: bytes, caption: str) -> str:
    """Bind ordered PNG bytes and UTF-8 caption to a single approval identity."""
    digest = sha256(b"arctic-signals-editorial-package-v1\0")
    for content in (slide_one, slide_two, caption.encode("utf-8")):
        digest.update(len(content).to_bytes(8, byteorder="big"))
        digest.update(content)
    return digest.hexdigest()
