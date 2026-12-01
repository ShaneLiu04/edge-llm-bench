# Copyright (c) 2026 edge-llm-bench contributors.
# SPDX-License-Identifier: MIT
"""Extract the official Ed25519 test vectors from an RFC 8032 text dump.

Usage: python scripts/extract_rfc8032.py <rfc8032.txt> <out.json>

The output records the source URL and the SHA-256 of the exact RFC file the
vectors were parsed from, so the fixture is reproducible from the primary
source. Do not hand-edit the generated file.
"""
import hashlib
import json
import re
import sys


def parse(text: str) -> list:
    text = text.replace("\f", "")
    text = re.sub(
        r"^\s*(?:Josefsson & Liusvaara.*|RFC 8032 .*|\[Page \d+\])\s*$",
        "",
        text,
        flags=re.M,
    )
    starts = [m.start() for m in re.finditer(r"7\.1\.\s+Test Vectors for Ed25519", text)]
    ends = [m.start() for m in re.finditer(r"7\.2\.\s+Test Vectors for Ed25519ctx", text)]
    if not starts or not ends:
        raise SystemExit("could not locate RFC 8032 section 7.1")
    body = text[starts[-1]:ends[-1]]
    vectors = []
    blocks = re.split(r"-----(TEST [^\n]+)", body)
    for i in range(1, len(blocks), 2):
        name = blocks[i].strip()
        chunk = blocks[i + 1]
        fields = {}
        for key in ("SECRET KEY", "PUBLIC KEY", "MESSAGE", "SIGNATURE"):
            match = re.search(
                key + r"(?:\s*\(length (\d+) bytes?\))?:\s*\n((?:\s*[0-9a-f]{2,}\s*\n?)*)",
                chunk,
            )
            if not match:
                raise SystemExit(f"field {key} not found in {name}")
            fields[key] = {
                "length": int(match.group(1) or 0),
                "hex": "".join(match.group(2).split()),
            }
        vectors.append(
            {
                "name": name,
                "secret": fields["SECRET KEY"]["hex"],
                "public": fields["PUBLIC KEY"]["hex"],
                "message_hex": fields["MESSAGE"]["hex"],
                "message_len": fields["MESSAGE"]["length"],
                "signature": fields["SIGNATURE"]["hex"],
            }
        )
    return vectors


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    rfc_path, out_path = sys.argv[1], sys.argv[2]
    with open(rfc_path, "rb") as fh:
        raw = fh.read()
    text = raw.decode("utf-8", errors="replace")
    vectors = parse(text)
    fixture = {
        "source": "RFC 8032, section 7.1 (https://www.rfc-editor.org/rfc/rfc8032.txt)",
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "vectors": vectors,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(fixture, fh, indent=2)
        fh.write("\n")
    print(f"extracted {len(vectors)} vectors -> {out_path}")
    for v in vectors:
        print(f"  {v['name']}: message {v['message_len']} bytes")


if __name__ == "__main__":
    main()
