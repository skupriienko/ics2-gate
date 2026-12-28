# `ics2-gate`

![Version](https://img.shields.io/badge/version-1.0.1-blue)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

**EU Customs ICS2 Release 3 ENS XML Gate** — Prevent EU ICS2 Release 3 customs holds before cargo loads. Validates ENS XML, EU EORI identifiers, 6-digit WCO HS codes, consignee completeness, and prohibited stop-word descriptions.

## The Problem: EU ICS2 Release 3 Customs Holds

Freight forwarders and ocean/air carriers receive Do-Not-Load or referral holds under EU ICS2 Release 3 when ENS XML goods descriptions use vague stop-words like 'general cargo' or carry invalid EORI/HS6 codes. Pre-loading rejections delay entire containers.

## Quickstart

Verified examples:

Install editable or from source in Python 3.11+:

```bash
pip install -e .
ics2-gate selftest --json
python examples/quickstart.py
```

Key capabilities:

- **Zero Runtime Python Dependencies:** Runs on Python `>=3.11` standard library.
- **Deterministic Validation:** Repeatable pass/fail outputs suited for CI/CD gates and pre-flight audits.
- **MCP Server (`ics2-gate-mcp`):** Exposes deterministic validation tools over stdio MCP.

## Competitive Comparison Matrix

| Capability | `ics2-gate` | EU STI Portal Client | Generic XML Validator |
| :--- | :--- | :--- | :--- |
| Runtime dependencies | `0` (pure stdlib) | SaaS / heavy | Varies |
| Offline EORI + HS6 checks | Built-in | Online only | None |
| Stop-word goods check | Built-in | At filing | None |
| Stdio MCP server | `ics2-gate-mcp` | None | None |
| **6. Offline Privacy** | 100% local | Cloud upload | Cloud upload |

See [Architecture](docs/ARCHITECTURE.md) and [Competitive Research](docs/COMPETITIVE_RESEARCH.md).
## Technical Architecture & Specialist Reference

See [docs/spec.md](docs/spec.md) for the full technical specification, schema rules, and exit codes.

- `src/ics2_gate/__init__.py`: Public Python API (16 exported symbols).
- `src/ics2_gate/cli.py`: CLI entrypoint supporting `inspect, rules, eori, hs, selftest, version` subcommands.
- `src/ics2_gate/mcp_server.py`: Stdio MCP server entrypoint (`ics2-gate-mcp`).
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites.

## When NOT to Use

- **Not an EU STI/ICS2 Gateway Client:** Validates ENS XML locally; it does not transmit declarations to EU Member State customs portals.
- **Not a Live EORI/TARIC Registry:** Checks EORI syntax and HS6 structure offline without querying European Commission web services.
- **Not a Customs Brokerage ERP:** Built for pre-flight CI/CD and integration gating.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
