"""Streaming SHA-256 and GGUF magic validation."""
import hashlib

GGUF_MAGIC = b"GGUF"
_CHUNK = 1 << 20


class NotAGgufFile(Exception):
    pass


def validate_gguf(path):
    with open(path, "rb") as fh:
        if fh.read(len(GGUF_MAGIC)) != GGUF_MAGIC:
            raise NotAGgufFile(f"{path} does not start with GGUF magic")


def sha256_file(path):
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size
