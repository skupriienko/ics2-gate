# ics2-gate — Architecture

`ics2-gate` (`v1.0.2`) is a zero-dependency Python `>=3.11` pre-flight validation gate for **EU Import Control System 2 (ICS2) Release 3** Entry Summary Declarations (ENS). It validates ENS XML payloads, EU EORI identifier syntax, 6-digit WCO Harmonized System (HS6) commodity codes, consignee completeness, and prohibited stop-word goods descriptions locally—before cargo is tendered to ocean, air, road, or rail carriers.

## System Topology & Dataflow

```text
+-------------------------------------------------------------------------+
|                    Caller: Forwarder CI / ERP / AI Agent                |
|   `ics2-gate inspect | rules | eori | hs | selftest | version`          |
|   `ics2-gate-mcp` (Stdio JSON-RPC 2.0 MCP server)                       |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                 src/ics2_gate/__init__.py (16 exported symbols)         |
|   Pure Python >=3.11 standard library (dependencies = [])               |
+------------------------------------+------------------------------------+
                                     |
        +----------------------------+----------------------------+
        |                            |                            |
        v                            v                            v
+------------------+      +---------------------+      +------------------+
|  ENS XML Parser  |      |  Identifier Checks  |      |  Description &   |
|  - Structure &   |      |  - EU EORI syntax   |      |  Consignee Gate  |
|    required nodes|      |    (country prefix  |      |  - Consignee     |
|  - Release 3     |      |    + format rules)  |      |    completeness  |
|    house/master  |      |  - WCO HS6 6-digit  |      |  - Stop-word     |
|    ENS elements  |      |    commodity codes  |      |    rejection     |
+--------+---------+      +----------+----------+      +--------+---------+
         |                           |                          |
         +-------------+-------------+-------------+------------+
                       |                           |
                       v                           v
             +-----------------------------------------------+
             |  Deterministic Findings + Pass/Fail Exit Code |
             |  (0 = PASS, non-zero = HOLD / REJECTION)      |
             +-----------------------------------------------+
```

## Module Breakdown

### 1. `src/ics2_gate/__init__.py` — Public Python API
- Exports **16 symbols** covering ENS XML inspection, rule listing, EORI syntax checking, HS6 validation, and self-test diagnostics.
- Uses strictly the Python `>=3.11` standard library (`dependencies = []`) for air-gapped CI/CD and logistics middleware deployments.

### 2. `src/ics2_gate/cli.py` — Command-Line Interface (`ics2-gate`)
Exposes 6 subcommands registered in `pyproject.toml`:

| Subcommand | Purpose | Output |
| :--- | :--- | :--- |
| `inspect` | Inspect an ENS XML declaration for ICS2 Release 3 compliance | Structured findings + exit code |
| `rules` | Enumerate all active ICS2 validation rules and stop-word checks | Rule catalog |
| `eori` | Validate EU EORI identifier format offline (country prefix + syntax) | Pass/fail + diagnostics |
| `hs` | Validate 6-digit WCO HS6 commodity code structure | Pass/fail + diagnostics |
| `selftest` | Run deterministic built-in verification vectors (`--json`) | Self-test receipt |
| `version` | Emit installed package version (`1.0.2`) | Version string / JSON |

### 3. `src/ics2_gate/mcp_server.py` — Stdio MCP Server (`ics2-gate-mcp`)
- Exposes deterministic ICS2 pre-flight validation tools over stdio JSON-RPC 2.0 so AI logistics/customs agents can verify ENS payloads before filing.

### 4. `examples/quickstart.py` and `tests/`
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites (`pytest -v --strict-markers`, `mypy --strict`, `ruff`, `mutmut` targeting `src/ics2_gate`).

## Validated ICS2 Release 3 Rule Surfaces

| # | Rule Surface | What Is Checked Offline | Hold Risk Prevented |
| :---: | :--- | :--- | :--- |
| 1 | **ENS XML Structure** | Required Release 3 elements across house/master filings | Gateway schema rejection |
| 2 | **EU EORI Syntax** | Member State country prefix + alphanumeric format | Invalid declarant/carrier/consignee ID |
| 3 | **WCO HS6 Code** | Strict 6-digit numeric Harmonized System commodity code | Missing/malformed tariff code hold |
| 4 | **Stop-Word Descriptions** | Rejects vague descriptions (e.g., `"general cargo"`) | Do-Not-Load / Request for Information (RFI) |
| 5 | **Consignee Completeness** | Required party name, address, and identifier nodes | Referral hold at EU port of entry |

## Design Invariants

- **Offline-First & Zero Egress:** Never transmits commercial invoices, consignee PII, or ENS XML payloads to external servers.
- **Deterministic Findings:** Identical XML inputs produce identical rule verdicts and exit codes across developer machines and CI runners.
- **Zero Runtime Dependencies:** Installs cleanly on stock Python `>=3.11` without Java/JVM, Docker, or native C extensions.
- **Fail-Closed Pre-Flight:** Prohibited stop-word descriptions or malformed EORI/HS6 fields fail explicitly with non-zero exit codes rather than silent warnings.
- **Strict Type Safety:** Enforced with `mypy --strict` and `ruff` (`select = ["E", "F", "W", "I", "UP", "B", "SIM", "S"]`, line-length 120).

## Verification & Quality Gates

- `pytest -v --strict-markers` (configured in `pyproject.toml`, `pythonpath = ["src", "tests"]`).
- `ruff check src tests` (Python 3.11 target, includes Bandit-equivalent `S` security rules).
- `mypy --strict src/ics2_gate`.
- `mutmut` configured with `paths_to_mutate = ["src/ics2_gate"]`.

## Failure Modes & Effects Analysis (AIAG-VDA FMEA)

| ID | Failure Mode | Potential Effect | Severity (1-10) | Mitigation |
| :--- | :--- | :--- | :---: | :--- |
| **FM-01** | Vague goods description (`"general cargo"`) | EU ICS2 Do-Not-Load / RFI hold | 9 | Stop-word rejection rule flags descriptions pre-filing |
| **FM-02** | Malformed EORI prefix or length | ENS rejected by EU STI gateway | 8 | `ics2-gate eori` validates Member State prefix & syntax |
| **FM-03** | Invalid or truncated HS code (`<6` digits) | Customs referral delay at port | 8 | `ics2-gate hs` enforces strict 6-digit WCO HS6 format |
| **FM-04** | Incomplete consignee address/party block | Container held before vessel load | 8 | Consignee completeness rule verifies required fields |
| **FM-05** | Live EORI deactivated despite valid syntax | Gateway rejection at filing | 7 | Documented in `When NOT to Use`; pair with EC EOS API |
| **FM-06** | Malformed XML syntax | Parser crash or false pass | 9 | Strict stdlib XML parsing fails closed with error code |
| **FM-07** | Sensitive shipper/consignee data leaked | Confidentiality breach | 9 | 100% offline execution; zero external network calls |

## Operational Boundaries

- **Best Fit:** Freight forwarder CI/CD pipelines, EDI-to-XML integration testing, and AI agent pre-flight checks prior to EU STI/ICS2 portal submission.
- **Not a Replacement For:** EU STI/ICS2 portal transmission gateways, live EC EOS EORI status registries, or full customs brokerage ERPs.

## Related Documentation

- [README.md](../README.md) — Overview, Quickstart, CLI, and license information
- [spec.md](spec.md) — Technical specification, schema rules, and exit codes
- [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md) — Ecosystem research, competitor profiles, and primary citations
