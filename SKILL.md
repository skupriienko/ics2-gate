---
name: ics2-ens-xml-gate
description: Zero-dependency EU Customs ICS2 Release 3 Entry Summary Declaration (ENS) XML, EORI format, 6-digit HS code, and prohibited stop-words/consignee-detail pre-flight gate with CLI and MCP 2026-07-28 stdio server.
---

# `ics2-ens-xml-gate`

Pre-flight validator for EU Customs ICS2 Release 3 ENS XML filings (`CC315A` / `IE3F10`..`IE3F43`), EORI identifiers, 6-digit WCO HS commodity codes, EU TAXUD prohibited stop-words, and consignee/consignor address completeness.

## CLI Usage

```bash
ics2-ens-xml-gate audit path/to/ens.xml --json
ics2-ens-xml-gate inspect path/to/ens.xml --json
ics2-ens-xml-gate rules --json
ics2-ens-xml-gate eori DE123456789012345 --json
ics2-ens-xml-gate hs 851713 --json
ics2-ens-xml-gate selftest --json
ics2-ens-xml-gate version --json
```

## MCP Server (`2026-07-28` stdio JSON-RPC 2.0)

Start via `ics2-ens-xml-gate-mcp` (4 MiB frame guard). Exposed tools:
- `ics2_validate_eori`: Validate EU EORI syntax and country prefix.
- `ics2_validate_hs6`: Validate 6-digit HS code (chapter 01..97, excluding reserved 77 and dummy codes).
- `ics2_check_description`: Screen goods descriptions against EU TAXUD ICS2 prohibited stop-words.
- `ics2_audit_ens_xml`: Audit an ICS2 Release 3 ENS XML payload (`xml_text` or `xml_path`).
- `ics2_inspect_ens_xml`: Inspect ENS parties, consignments, and goods items summary.
- `ics2_list_rules`: List deterministic ICS2 Release 3 validation rules.
