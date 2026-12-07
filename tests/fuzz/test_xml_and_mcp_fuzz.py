"""Fuzz tests for ENS XML parser, EORI/HS6 validators, and MCP 4 MiB stdio guard."""

from __future__ import annotations

import random

from ics2_ens_xml_gate import Ics2EnsValidator, validate_eori, validate_hs6
from ics2_ens_xml_gate.mcp_server import MAX_MESSAGE_BYTES, handle_raw_line


def test_fuzz_xml_bytes_never_raises() -> None:
    validator = Ics2EnsValidator()
    rng = random.Random(2026)  # noqa: S311
    for size in (0, 1, 16, 128, 512):
        payload = bytes(rng.randrange(0, 256) for _ in range(size))
        report = validator.validate_xml_bytes(payload)
        assert report.valid is False
        assert report.error_count >= 1
        summary = validator.inspect_xml_bytes(payload)
        assert summary["valid_xml"] is False


def test_fuzz_eori_and_hs6_never_raise() -> None:
    rng = random.Random(99)  # noqa: S311
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_ !@#"
    for _ in range(200):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 25)))
        assert isinstance(validate_eori(s).valid, bool)
        assert isinstance(validate_hs6(s).valid, bool)


def test_fuzz_mcp_4mib_guard_and_bad_json() -> None:
    oversized = b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"pad":"' + (b"x" * MAX_MESSAGE_BYTES) + b'"}}\n'
    resp = handle_raw_line(oversized)
    assert resp is not None
    assert b"-32600" in resp

    for bad in (b"{broken\n", b"\xff\xfe\n", b"[1,2]\n", b'{"jsonrpc":"1.0"}\n'):
        out = handle_raw_line(bad)
        assert out is not None
        assert b'"error"' in out
