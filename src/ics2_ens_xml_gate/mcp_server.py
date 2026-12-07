"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for EU Customs ICS2 Release 3 ENS Gate."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, BinaryIO

from .eori import validate_eori
from .hs_code import validate_hs6
from .models import ICS2_RULES
from .stopwords import check_goods_description
from .validator import Ics2EnsValidator

MCP_PROTOCOL_VERSION = "2026-07-28"
MAX_MESSAGE_BYTES = 4 * 1024 * 1024  # 4 MiB stdio frame guard
SERVER_NAME = "ics2-ens-xml-gate"
SERVER_VERSION = "1.0.0"

_TOOLS: list[dict[str, Any]] = [
    {
        "name": "ics2_validate_eori",
        "description": "Validate an EU Customs EORI identifier format and country prefix.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "eori": {"type": "string", "description": "EORI identifier (e.g. DE123456789012345)."},
                "require_eu": {"type": "boolean", "default": False},
            },
            "required": ["eori"],
        },
    },
    {
        "name": "ics2_validate_hs6",
        "description": "Validate a 6-digit WCO Harmonized System (HS) commodity code.",
        "inputSchema": {
            "type": "object",
            "properties": {"hs_code": {"type": "string", "description": "6-digit HS code (e.g. 851713)."}},
            "required": ["hs_code"],
        },
    },
    {
        "name": "ics2_check_description",
        "description": "Screen a goods description against EU TAXUD ICS2 prohibited stop-words.",
        "inputSchema": {
            "type": "object",
            "properties": {"description": {"type": "string", "description": "Goods description text."}},
            "required": ["description"],
        },
    },
    {
        "name": "ics2_audit_ens_xml",
        "description": "Audit an ICS2 Release 3 ENS XML filing from xml_text or xml_path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "xml_text": {"type": "string", "description": "Raw ENS XML document string."},
                "xml_path": {"type": "string", "description": "Path to ENS XML file on disk."},
            },
        },
    },
    {
        "name": "ics2_inspect_ens_xml",
        "description": "Inspect ENS XML structure, LRN, EORIs, and HS6 codes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "xml_text": {"type": "string", "description": "Raw ENS XML document string."},
                "xml_path": {"type": "string", "description": "Path to ENS XML file on disk."},
            },
        },
    },
    {
        "name": "ics2_list_rules",
        "description": "List deterministic EU Customs ICS2 Release 3 validation rules.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_result(payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
        "isError": is_error,
    }


def _load_xml_bytes(arguments: dict[str, Any]) -> bytes:
    xml_path = arguments.get("xml_path")
    xml_text = arguments.get("xml_text")
    if isinstance(xml_path, str) and xml_path.strip():
        path = Path(xml_path)
        if not path.is_file():
            raise FileNotFoundError(f"XML file not found: {xml_path}")
        data = path.read_bytes()
    elif isinstance(xml_text, str):
        data = xml_text.encode("utf-8")
    else:
        raise ValueError("Provide either 'xml_path' or 'xml_text'.")
    if len(data) > MAX_MESSAGE_BYTES:
        raise ValueError(f"XML payload exceeds {MAX_MESSAGE_BYTES} byte limit.")
    return data


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    validator = Ics2EnsValidator()

    if name == "ics2_validate_eori":
        eori = arguments.get("eori")
        if not isinstance(eori, str):
            return _tool_text_result({"error": "'eori' must be a string."}, is_error=True)
        res = validate_eori(eori, require_eu=bool(arguments.get("require_eu", False)))
        return _tool_text_result(res.to_dict(), is_error=not res.valid)

    if name == "ics2_validate_hs6":
        hs_code = arguments.get("hs_code")
        if not isinstance(hs_code, str):
            return _tool_text_result({"error": "'hs_code' must be a string."}, is_error=True)
        hs_res = validate_hs6(hs_code)
        return _tool_text_result(hs_res.to_dict(), is_error=not hs_res.valid)

    if name == "ics2_check_description":
        desc = arguments.get("description")
        if not isinstance(desc, str):
            return _tool_text_result({"error": "'description' must be a string."}, is_error=True)
        desc_res = check_goods_description(desc)
        return _tool_text_result(desc_res.to_dict(), is_error=not desc_res.valid)

    if name == "ics2_audit_ens_xml":
        try:
            payload = _load_xml_bytes(arguments)
        except (FileNotFoundError, ValueError) as exc:
            return _tool_text_result({"error": str(exc)}, is_error=True)
        report = validator.validate_xml_bytes(payload)
        return _tool_text_result(report.to_dict(), is_error=not report.valid)

    if name == "ics2_inspect_ens_xml":
        try:
            payload = _load_xml_bytes(arguments)
        except (FileNotFoundError, ValueError) as exc:
            return _tool_text_result({"error": str(exc)}, is_error=True)
        summary = validator.inspect_xml_bytes(payload)
        return _tool_text_result(summary, is_error=not bool(summary.get("valid_xml", False)))

    if name == "ics2_list_rules":
        return _tool_text_result({"rule_count": len(ICS2_RULES), "rules": ICS2_RULES})

    return _tool_text_result({"error": f"Unknown tool: {name}"}, is_error=True)


def handle_jsonrpc(request: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single MCP JSON-RPC 2.0 request dict and return response dict (or None for notifications)."""
    req_id = request.get("id")
    method = request.get("method")
    if request.get("jsonrpc") != "2.0" or not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Invalid Request: expected jsonrpc='2.0' and string method.")

    params = request.get("params")
    if params is None:
        params_dict: dict[str, Any] = {}
    elif isinstance(params, dict):
        params_dict = params
    else:
        return _jsonrpc_error(req_id, -32602, "Invalid params: expected JSON object.")

    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": _TOOLS})

    if method == "tools/call":
        tool_name = params_dict.get("name")
        arguments = params_dict.get("arguments", {})
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tools/call params: expected 'name' and 'arguments' object.")
        if tool_name not in {t["name"] for t in _TOOLS}:
            return _jsonrpc_error(req_id, -32601, f"Tool not found: {tool_name}")
        return _jsonrpc_result(req_id, _dispatch_tool(tool_name, arguments))

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def handle_raw_line(raw_line: bytes) -> bytes | None:
    """Process a single raw UTF-8 JSON-RPC line with strict 4 MiB guard."""
    if len(raw_line) > MAX_MESSAGE_BYTES:
        err = _jsonrpc_error(None, -32600, f"Message exceeds maximum allowed size of {MAX_MESSAGE_BYTES} bytes.")
        return (json.dumps(err) + "\n").encode("utf-8")

    stripped = raw_line.strip()
    if not stripped:
        return None

    try:
        parsed = json.loads(stripped.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        err = _jsonrpc_error(None, -32700, f"Parse error: {exc}")
        return (json.dumps(err) + "\n").encode("utf-8")

    if not isinstance(parsed, dict):
        err = _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object.")
        return (json.dumps(err) + "\n").encode("utf-8")

    resp = handle_jsonrpc(parsed)
    if resp is None:
        return None
    return (json.dumps(resp) + "\n").encode("utf-8")


def serve_stdio(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    """Run the MCP stdio JSON-RPC 2.0 loop until EOF."""
    in_stream = stdin or sys.stdin.buffer
    out_stream = stdout or sys.stdout.buffer

    while True:
        raw_line = in_stream.readline(MAX_MESSAGE_BYTES + 1)
        if not raw_line:
            break
        if len(raw_line) > MAX_MESSAGE_BYTES and not raw_line.endswith(b"\n"):
            while True:
                chunk = in_stream.read(65536)
                if not chunk or b"\n" in chunk:
                    break
        response_bytes = handle_raw_line(raw_line)
        if response_bytes is not None:
            out_stream.write(response_bytes)
            out_stream.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entrypoint for ics2-ens-xml-gate-mcp."""
    _ = argv
    return serve_stdio()


if __name__ == "__main__":
    sys.exit(main())
