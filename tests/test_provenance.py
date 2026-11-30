import os

from edge_llm_bench import PROTOCOL_VERSION, PROMPT_SET_VERSION
from edge_llm_bench.provenance import env_fingerprint, sha256_file


def test_sha256_file_known_content(tmp_path):
    target = tmp_path / "blob.bin"
    target.write_bytes(b"abc")
    digest, size = sha256_file(str(target))
    assert digest == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert size == 3


def test_sha256_file_large_content(tmp_path):
    target = tmp_path / "big.bin"
    payload = os.urandom(3 * (1 << 20) + 17)
    target.write_bytes(payload)
    import hashlib
    digest, size = sha256_file(str(target))
    assert digest == hashlib.sha256(payload).hexdigest()
    assert size == len(payload)


def test_env_fingerprint_required_fields():
    env = env_fingerprint()
    required = [
        "os", "machine", "cpu", "cpu_name", "cores_logical", "system_total_bytes",
        "python", "tool_version", "protocol_version", "prompt_set_version",
        "recorded_at_utc",
    ]
    for key in required:
        assert env.get(key), f"missing or empty: {key}"
    assert env["protocol_version"] == PROTOCOL_VERSION
    assert env["prompt_set_version"] == PROMPT_SET_VERSION
    assert env["system_total_bytes"] > 0


def test_cpu_name_is_marketing_string():
    env = env_fingerprint()
    assert "Family" not in env["cpu_name"], (
        "cpu_name must be the human-citable marketing name, not the raw "
        "family/model/stepping string (sixth-critique finding F0)"
    )
