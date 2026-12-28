# ics2-gate — Competitive Research (2024–2026)

## Executive Summary

**EU Import Control System 2 (ICS2) Release 3** extends advance cargo security and safety Entry Summary Declaration (ENS) filing across maritime, inland waterways, road, and rail transport. Logistics teams validating ENS XML payloads before submission choose among official JVM/Docker validators (`ISAITB/xml-validator`, `itplr-kosit/validator`), commercial customs SaaS/STI portals, or generic XML schema libraries (`xmlschema`). `ics2-gate` (`v1.0.2`) occupies the **zero-dependency, offline Python pre-flight gate** niche—catching prohibited stop-word descriptions, malformed EU EORI syntax, invalid WCO HS6 codes, and incomplete consignee blocks in milliseconds before data ever leaves the local CI boundary.

## Key Research & Ecosystem Findings (Cited)

1. **EU ICS2 Release 3 Expansion:** The European Commission's ICS2 Release 3 mandates house-level and master-level ENS XML filings containing valid HS6 commodity codes, complete consignee details, and EORI identifiers for maritime, road, and rail cargo (<https://taxation-customs.ec.europa.eu/customs-4/customs-security/import-control-system-2-ics2-0_en>).
2. **Official EC Interoperability Test Bed (`ISAITB/xml-validator`):** DG DIGIT maintains the open-source XML validator (`isaitb/xml-validator` Docker image) for validating XML against XSD and Schematron rule sets via REST API or CLI (<https://github.com/ISAITB/xml-validator>).
3. **European Public-Sector Daemon (`itplr-kosit/validator`):** KoSIT's open-source Java XML validator daemon executes complex XSD + Schematron validation rules widely used across European government e-invoicing and customs projects (<https://github.com/itplr-kosit/validator>).
4. **Syntax vs Business-Rule Split:** Generic W3C XSD validators confirm XML tag nesting but rarely ship ready-to-use ICS2 Release 3 stop-word rejection lists (e.g., blocking `"general cargo"` or `"consolidated"`), which are a leading cause of RFI/Do-Not-Load holds.
5. **EORI Syntax vs Live EOS Registry Status:** Local syntax checks (country prefix + format) catch typos immediately in CI without external network calls, while active registration verification requires querying the European Commission's online EORI Operational System (EOS).
6. **Zero-Dependency Local Privacy:** Freight forwarders and importers often restrict uploading commercial invoices and consignee PII to third-party validation SaaS platforms before formal customs filing.

## Competitor & Adjacent Ecosystem Profiles

### 1. EC Interoperability Test Bed (`ISAITB/xml-validator`)
- **Stack:** Java / Docker (`isaitb/xml-validator`), REST API, XSD + Schematron.
- **Strengths:** Official European Commission open-source validation engine; supports arbitrary XSD and `.sch` Schematron business rules; CI/CD container ready.
- **Weaknesses:** Requires JVM/Docker runtime and manual mounting/configuration of official ICS2 Release 3 technical packages from national trader portals; does not ship a Python SDK or stdio MCP server.

### 2. KoSIT Validator (`itplr-kosit/validator`)
- **Stack:** Java XML validation daemon (XSD + Schematron).
- **Strengths:** Battle-tested across European public-sector compliance pipelines; configurable XML scenarios and detailed HTML/XML validation reports.
- **Weaknesses:** Heavy Java footprint and scenario configuration; requires external ICS2 XSD/Schematron rule packs rather than zero-config Python pre-flight checks.

### 3. Commercial EU STI / ICS2 Portal Clients
- **Stack:** Hosted SaaS / enterprise customs brokerage ERPs (e.g., integrated MuleSoft / Apache Camel gateways).
- **Strengths:** Direct encrypted transmission to EU Member State customs portals, live EOS/TARIC lookups, MRN tracking, and SLA-backed compliance support.
- **Weaknesses:** Recurring per-filing or per-seat fees, slow procurement, cloud data egress, and slow feedback loops during local developer/ERP integration testing.

### 4. Generic Python `xmlschema` Library
- **Stack:** Pure Python W3C XML Schema (XSD) parser and validator.
- **Strengths:** Flexible programmatic XSD validation integrated cleanly into Python microservices.
- **Weaknesses:** Structural XSD only—does not bundle EU EORI format validators, WCO HS6 checks, consignee completeness rules, or prohibited ICS2 stop-word descriptions out of the box.

## Competitive Comparison Matrix (8 Dimensions)

| Dimension | `ics2-gate` | `ISAITB/xml-validator` | `itplr-kosit/validator` | Commercial STI Portal | Generic `xmlschema` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Runtime Footprint** | Zero deps (Python 3.11+) | Java / Docker | Java daemon | Hosted SaaS / ERP | Python package |
| **2. Offline Privacy (Zero Egress)** | 100% local | 100% local | 100% local | Cloud upload | 100% local |
| **3. Stop-Word Goods Check** | Built-in | Via custom `.sch` | Via custom `.sch` | At filing time | None |
| **4. EU EORI Syntax Check** | Built-in (`eori`) | Via custom XSD/.sch | Via custom XSD/.sch | Live EOS lookup | Manual regex |
| **5. WCO HS6 Validation** | Built-in (`hs`) | Via custom XSD/.sch | Via custom XSD/.sch | Live TARIC lookup | Manual regex |
| **6. Full XSD + Schematron Engine** | Focused rule set | Full engine | Full engine | Full engine | XSD only |
| **7. Direct EU Gateway Filing** | No | No | No | Yes | No |
| **8. Built-In Stdio MCP Server** | Native (`ics2-gate-mcp`) | None | None | None | None |

## When Competitors Are Strictly Superior

- **Choose `ISAITB/xml-validator` or `itplr-kosit/validator`** when you must validate full official EU Member State XSD + Schematron `.sch` packages verbatim inside a Java/Docker compliance service.
- **Choose a Commercial EU STI / ICS2 Portal Client** when you need to legally transmit ENS filings to customs authorities, receive Movement Reference Numbers (MRNs), and verify live EORI/TARIC status against EC EOS services.
- **Choose `xmlschema`** when writing a custom Python parser against arbitrary non-ICS2 W3C XSD schemas.

## Architectural Deep-Dive: Why Pre-Flight Gating Cuts Customs Holds

Ocean and air carriers increasingly enforce automated pre-loading risk screening under ICS2 Release 3. Rejections triggered *after* EDI/XML transmission cause container rollovers, demurrage fees, and manual RFI cycles. Placing `ics2-gate` inside ERP export CI/CD pipelines catches the highest-frequency defects—vague stop-word descriptions, missing consignee fields, malformed EORI syntax, and invalid HS6 codes—in milliseconds before any network filing occurs.

## Threat Model & Non-Goals

- **In Scope:** Pre-flight ENS XML structural checks, EU EORI syntax errors, invalid WCO HS6 codes, incomplete consignee records, and prohibited stop-word descriptions (`"general cargo"`).
- **Out of Scope:** Legal filing transmission to EU STI gateways, live EC EOS/TARIC web-service queries, customs duty calculation, and full customs brokerage ERP workflows.

## Adoption & Integration Checklist

1. Install `ics2-gate` (`pip install -e .`, zero runtime dependencies, Python `>=3.11`).
2. Run `ics2-gate selftest --json` and `python examples/quickstart.py` to confirm clean local operation.
3. Validate individual identifiers during ERP unit tests via `ics2-gate eori <ID>` and `ics2-gate hs <CODE>`.
4. Gate generated ENS XML fixtures in CI using `ics2-gate inspect <file.xml>`.
5. Register `ics2-gate-mcp` for AI logistics agents that draft or audit shipping manifests.
6. Pair local pre-flight checks with `ISAITB/xml-validator` (full XSD/Schematron) and your licensed EU STI portal for final transmission.

## Frequently Asked Architectural Questions

- **Does `ics2-gate` transmit ENS declarations to EU customs?** No. It validates locally and offline; licensed STI gateways handle transmission and MRN receipt.
- **Does `ics2-gate` check whether an EORI is currently active in EOS?** No. It verifies Member State prefix and syntax offline without querying European Commission web services.
- **Why zero runtime dependencies?** Freight-forwarding CI environments and air-gapped sandboxes benefit from pure Python `>=3.11` stdlib execution with zero JVM/Docker overhead.
- **Can AI agents call `ics2-gate` directly?** Yes, via `ics2-gate-mcp` over stdio JSON-RPC 2.0.
- **Which Python versions are supported?** Python `3.11`, `3.12`, and `3.13` with strict `mypy --strict` typing.

## Evidence Notes & Methodology

- Regulatory scope reflects European Commission ICS2 Release 3 documentation (maritime, inland waterways, road, rail).
- Open-source validator comparisons reference the official `ISAITB/xml-validator` and `itplr-kosit/validator` repositories.
- No speculative rejection rates, demurrage estimates, or vendor pricing figures are claimed.

## ICS2 Release 3 Filing Levels & Data Elements

- **Master-Level ENS (F14/F16/F17):** Submitted by ocean/air/road/rail carriers covering high-level transport contract and container routing.
- **House-Level ENS (F10/F11/F12/F13):** Submitted by freight forwarders or NVOCCs detailing actual buyer, seller, consignee, HS6 commodity codes, and granular goods descriptions.
- **Multiple Filing:** Release 3 permits carriers and house-level forwarders to submit separate linked ENS XML messages sharing a common transport document reference.
- **Acceptable vs Prohibited Descriptions:** `"Hydraulic steel valves, HS 848180"` passes stop-word screening; vague labels such as `"general cargo"`, `"parts"`, `"accessories"`, or `"consolidated"` trigger RFI/Do-Not-Load risk.
- **EORI Structure:** Two-letter EU Member State ISO prefix followed by up to 15 alphanumeric characters; offline syntax validation catches typos before online EOS queries.

## Common Pre-Loading Hold Scenarios Prevented

1. **Vague Goods Description Hold:** Stop-word filter catches non-specific descriptions before vessel manifest lock.
2. **Truncated HS Code Hold:** Rejects 4-digit or alphanumeric commodity codes when WCO HS6 requires 6 numeric digits.
3. **Invalid EORI Typo Hold:** Catches transposed country prefixes or illegal characters in declarant/consignee IDs.
4. **Missing Consignee Street/Country:** Flags incomplete consignee blocks before EDI/XML transmission.
5. **House/Master Mismatch:** Structural checks catch missing required XML parent/child elements early in ERP tests.

## Research Limitations & Future Work

- **Live EC EOS Integration:** Optional online adapters can verify whether a syntactically valid EORI is actively registered and unrevoked.
- **TARIC 10-Digit Extensions:** Extending offline checks from 6-digit WCO HS6 to EU 8-digit CN / 10-digit TARIC nomenclature where national customs require deeper granularity.
- **Official `.sch` Schematron Bundle Sync:** Automating comparison against newly published national customs authority ICS2 Release 3 Schematron packages.
- **ICS2 Release 3 Mode Profiles:** Dedicated CLI presets for maritime containerized, air express, road, and rail filing subsets.

## Ecosystem Comparison Notes

- **`ISAITB/xml-validator`** excels when an organization already runs Docker/Java microservices and maintains official XSD + Schematron `.sch` packs.
- **`itplr-kosit/validator`** fits European government and enterprise back-offices standardized on JVM validation daemons.
- **Commercial STI Portals** remain mandatory for legal filing, MRN receipt, and live EOS/TARIC verification.
- **`ics2-gate`** complements all three as the zero-dependency Python developer/CI pre-flight gate.

## Verified Primary Sources (2024–2026)

1. **European Commission — Import Control System 2 (ICS2)** — <https://taxation-customs.ec.europa.eu/customs-4/customs-security/import-control-system-2-ics2-0_en>
2. **`ISAITB/xml-validator`** (Official EC Interoperability Test Bed XML Validator) — <https://github.com/ISAITB/xml-validator>
3. **`itplr-kosit/validator`** (KoSIT open-source XML/Schematron validator daemon) — <https://github.com/itplr-kosit/validator>
4. **European Commission — EORI System Overview** — <https://taxation-customs.ec.europa.eu/customs-4/customs-procedures-import-and-export-0/customs-procedures/economic-operators-registration-and-identification-number-eori_en>
5. **World Customs Organization (WCO) — Harmonized System (HS)** — <https://www.wcoomd.org/en/topics/nomenclature/overview.aspx>
6. **Python `xmlschema` Library** — <https://github.com/sissaschool/xmlschema>

## Related Documentation

- [README.md](../README.md) — Overview, Quickstart, CLI, and license information
- [ARCHITECTURE.md](ARCHITECTURE.md) — System topology, CLI surface, and AIAG-VDA FMEA
- [spec.md](spec.md) — Technical specification, schema rules, and exit codes
