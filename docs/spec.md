# `ics2-gate` Specification (v1.0.1)

## Overview

Prevent EU ICS2 Release 3 customs holds before cargo loads. Validates ENS XML, EU EORI identifiers, 6-digit WCO HS codes, consignee completeness, and prohibited stop-word descriptions.

## Problem Statement

Freight forwarders and ocean/air carriers receive Do-Not-Load or referral holds under EU ICS2 Release 3 when ENS XML goods descriptions use vague stop-words like 'general cargo' or carry invalid EORI/HS6 codes. Pre-loading rejections delay entire containers.

## Public Python API (`ics2_gate`)

- `ICS2_RULES`
- `PROHIBITED_STOPWORDS`
- `DescriptionCheckResult`
- `EoriCheckResult`
- `Hs6CheckResult`
- `Ics2EnsValidator`
- `LicenseStatus`
- `RuleSpec`
- `Severity`
- `ValidationIssue`
- `ValidationReport`
- `check_goods_description`
- `check_license`
- `require_pro_license`
- `validate_eori`
- `validate_hs6`

## CLI Interface

Primary entrypoint: `ics2-gate`

Subcommands:

- `inspect`
- `rules`
- `eori`
- `hs`
- `selftest`
- `version`

Exit codes:
- `0`: Validation passed or informational command succeeded.
- `1`: Validation failed (errors detected) or invalid arguments.

## MCP Server

Run `ics2-gate-mcp` for stdio Model Context Protocol integration.

## Security & Determinism

- Zero `#![forbid(unsafe_code)]` violations across Python and Rust sources.
- Zero hardcoded credentials or secret tokens.
- Offline-first deterministic validation by default.
