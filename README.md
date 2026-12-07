# EU Customs ICS2 Release 3 ENS XML Gate (`ics2-ens-xml-gate`)

[![OSS License](https://img.shields.io/static/v1?label=OSS%20License&message=Apache-2.0&color=blue)](LICENSE)
[![Commercial License](https://img.shields.io/static/v1?label=Commercial&message=Enterprise&color=purple)](LICENSE-COMMERCIAL.md)
[![Python](https://img.shields.io/static/v1?label=Python&message=3.11%2B&color=blue)](pyproject.toml)

Zero-dependency pre-flight validator for **EU Customs ICS2 Release 3** Entry Summary Declaration (**ENS**) XML filings, **EORI** format, **6-digit HS** commodity codes, **EU TAXUD prohibited stop-words**, and **consignee/consignor** address completeness.

## Features

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library (`dependencies = []`).
- **XXE-Safe ENS XML Parser**: Rejects `<!DOCTYPE` / `<!ENTITY` constructs before parsing ICS2 Release 3 XML (`CC315A`, `IE3F10`..`IE3F43`, `ENS`).
- **EORI Validation**: Enforces EU EORI format (`^[A-Z]{2}[A-Z0-9]{1,15}$`) and valid EU-27/XI/EEA/partner ISO 3166-1 alpha-2 prefixes.
- **6-Digit HS Code Gate**: Validates `^\d{6}$`, chapters `01`..`97` (rejecting reserved chapter `77` and dummy codes like `000000` / `999999`).
- **EU TAXUD Stop-Words Screening**: Rejects vague descriptions (`consolidated`, `various`, `general cargo`, `spare parts`, `samples`, `misc`, `n/a`, etc.).
- **Consignee & Consignor Completeness**: Verifies name, street, city, postcode, and ISO 3166-1 alpha-2 country code.
- **CLI (`ics2-ens-xml-gate`)**: `audit`, `validate`, `inspect`, `rules`, `eori`, `hs`, `selftest`, `version` with `--json`.
- **MCP 2026-07-28 Stdio Server (`ics2-ens-xml-gate-mcp`)**: JSON-RPC 2.0 over stdio with 4 MiB frame guard and 6 domain tools.

## Quickstart

```bash
ics2-ens-xml-gate selftest --json
ics2-ens-xml-gate audit path/to/ens.xml --json
ics2-ens-xml-gate inspect path/to/ens.xml --json
ics2-ens-xml-gate rules --json
ics2-ens-xml-gate-mcp
```

## Development & Verification

```bash
PYTHONPATH=src pytest -W error
ruff check .
mypy --strict src
```
