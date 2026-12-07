"""Integration tests for CLI commands and MCP 2026-07-28 stdio JSON-RPC 2.0 server."""

from __future__ import annotations

import io
import json
from pathlib import Path

from conftest import VALID_ENS_XML

from ics2_ens_xml_gate.cli import main as cli_main
from ics2_ens_xml_gate.mcp_server import MCP_PROTOCOL_VERSION, serve_stdio


def test_cli_end_to_end(tmp_path: Path, capsys: object) -> None:
    xml_path = tmp_path / "ens.xml"
    xml_path.write_text(VALID_ENS_XML, encoding="utf-8")

    assert cli_main(["selftest", "--json"]) == 0
    assert cli_main(["version", "--json"]) == 0
    assert cli_main(["rules", "--json"]) == 0
    assert cli_main(["inspect", str(xml_path), "--json"]) == 0
    assert cli_main(["audit", str(xml_path), "--json"]) == 0
    assert cli_main(["validate", str(xml_path), "--json"]) == 0
    assert cli_main(["eori", "DE123456789012345", "--require-eu", "--json"]) == 0
    assert cli_main(["eori", "INVALID"]) == 1
    assert cli_main(["hs", "900211", "--json"]) == 0
    assert cli_main(["hs", "770100"]) == 1

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert '"ok": true' in captured.out
    assert '"lrn": "LRN-2026-DE-998877"' in captured.out


def test_mcp_stdio_protocol_and_all_tools(tmp_path: Path) -> None:
    xml_path = tmp_path / "ens.xml"
    xml_path.write_text(VALID_ENS_XML, encoding="utf-8")

    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": MCP_PROTOCOL_VERSION}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "ics2_validate_eori", "arguments": {"eori": "DE123456789012345", "require_eu": True}},
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "ics2_validate_hs6", "arguments": {"hs_code": "900211"}},
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "ics2_check_description",
                "arguments": {"description": "Optical camera objective lenses for industrial inspection"},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {"name": "ics2_audit_ens_xml", "arguments": {"xml_text": VALID_ENS_XML}},
        },
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "ics2_inspect_ens_xml", "arguments": {"xml_path": str(xml_path)}},
        },
        {
            "jsonrpc": "2.0",
            "id": 8,
            "method": "tools/call",
            "params": {"name": "ics2_list_rules", "arguments": {}},
        },
    ]
    stdin_buf = io.BytesIO(b"".join((json.dumps(r) + "\n").encode("utf-8") for r in requests))
    stdout_buf = io.BytesIO()

    assert serve_stdio(stdin=stdin_buf, stdout=stdout_buf) == 0

    responses = [json.loads(line) for line in stdout_buf.getvalue().decode("utf-8").splitlines() if line.strip()]
    assert len(responses) == 8  # notification produces no response
    assert responses[0]["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    tools = responses[1]["result"]["tools"]
    assert len(tools) >= 6
    for tool_resp in responses[2:]:
        assert tool_resp["result"]["isError"] is False
