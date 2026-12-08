"""Data models and deterministic rule catalog for EU Customs ICS2 Release 3 ENS Gate."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any, TypedDict


class Severity(StrEnum):
    """Validation issue severity."""

    ERROR = "ERROR"
    WARNING = "WARNING"


@dataclass(slots=True)
class ValidationIssue:
    """A single deterministic ICS2 validation finding."""

    code: str
    location: str
    message: str
    severity: Severity = Severity.ERROR
    value: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize issue to a JSON-compatible dictionary."""
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass(slots=True)
class ValidationReport:
    """Complete pre-flight validation report for an ICS2 Release 3 ENS XML filing."""

    valid: bool
    lrn: str | None = None
    consignments_checked: int = 0
    goods_items_checked: int = 0
    error_count: int = 0
    warning_count: int = 0
    issues: list[ValidationIssue] = field(default_factory=list)
    elapsed_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to a JSON-compatible dictionary."""
        return {
            "valid": self.valid,
            "lrn": self.lrn,
            "consignments_checked": self.consignments_checked,
            "goods_items_checked": self.goods_items_checked,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "issues": [issue.to_dict() for issue in self.issues],
            "elapsed_ms": self.elapsed_ms,
        }

    def to_json(self, indent: int | None = 2) -> str:
        """Serialize report to JSON."""
        return json.dumps(self.to_dict(), indent=indent)


class RuleSpec(TypedDict):
    """Metadata for a deterministic ICS2 Release 3 validation rule."""

    code: str
    ref: str
    severity: str
    scope: str
    description: str


ICS2_RULES: list[RuleSpec] = [
    {
        "code": "XXE_CONSTRUCT_FORBIDDEN",
        "ref": "CWE-611",
        "severity": "ERROR",
        "scope": "XML Payload",
        "description": "XML payload must not contain DOCTYPE or ENTITY declarations.",
    },
    {
        "code": "MALFORMED_XML",
        "ref": "ICS2 R3 XSD",
        "severity": "ERROR",
        "scope": "XML Payload",
        "description": "ENS payload must be well-formed UTF-8 XML.",
    },
    {
        "code": "MISSING_LRN",
        "ref": "ICS2 R3 IE3F10",
        "severity": "ERROR",
        "scope": "ENS Header",
        "description": "Local Reference Number (LRN) or MRN must be present and non-empty.",
    },
    {
        "code": "INVALID_EORI_FORMAT",
        "ref": "EU UCC Art. 9",
        "severity": "ERROR",
        "scope": "Declarant / Carrier / Parties",
        "description": "EORI must match 2-letter ISO 3166-1 country prefix + 1..15 alphanumeric characters.",
    },
    {
        "code": "CONSIGNEE_INCOMPLETE",
        "ref": "ICS2 R3 Annex B",
        "severity": "ERROR",
        "scope": "Consignee",
        "description": "Consignee must include name, street, city, postCode, and 2-letter ISO country.",
    },
    {
        "code": "CONSIGNOR_INCOMPLETE",
        "ref": "ICS2 R3 Annex B",
        "severity": "ERROR",
        "scope": "Consignor",
        "description": "Consignor must include name, street, city, postCode, and 2-letter ISO country.",
    },
    {
        "code": "INVALID_HS6_CODE",
        "ref": "WCO HS / TARIC",
        "severity": "ERROR",
        "scope": "GoodsItem",
        "description": "Every goods item must carry a valid 6-digit HS code (chapters 01..97, excluding 77).",
    },
    {
        "code": "PROHIBITED_STOPWORD_DESCRIPTION",
        "ref": "EU TAXUD Guidance",
        "severity": "ERROR",
        "scope": "GoodsItem",
        "description": "Goods description must be plain, specific, and free of TAXUD prohibited stop-words.",
    },
    {
        "code": "INVALID_GROSS_MASS",
        "ref": "ICS2 R3 Annex B",
        "severity": "ERROR",
        "scope": "GoodsItem",
        "description": "Gross mass must be a positive numeric value > 0.",
    },
    {
        "code": "INVALID_TRANSPORT_MODE",
        "ref": "UN/EDIFACT 8067",
        "severity": "ERROR",
        "scope": "Transport",
        "description": "Transport mode at border must be a valid UN/EDIFACT code (1..9).",
    },
]
