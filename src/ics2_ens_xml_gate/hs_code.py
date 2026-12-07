"""WCO 6-digit Harmonized System (HS) commodity code validator for EU ICS2 Release 3."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

_HS6_RE = re.compile(r"^\d{6}$")
_DUMMY_HS6 = frozenset({"000000", "111111", "123456", "999999"})


@dataclass(slots=True)
class Hs6CheckResult:
    """Result of 6-digit HS code validation."""

    code: str
    valid: bool
    chapter: int | None
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize HS6 check result to dictionary."""
        return asdict(self)


def validate_hs6(code: str) -> Hs6CheckResult:
    """Validate a 6-digit HS code (chapters 01..97, excluding reserved chapter 77 and dummy codes)."""
    cleaned = code.strip().replace(".", "").replace(" ", "")
    if not _HS6_RE.match(cleaned):
        return Hs6CheckResult(
            code=cleaned,
            valid=False,
            chapter=None,
            reason="ICS2 Release 3 requires a 6-digit numeric HS code (e.g. '851713').",
        )

    if cleaned in _DUMMY_HS6:
        return Hs6CheckResult(
            code=cleaned,
            valid=False,
            chapter=int(cleaned[:2]),
            reason=f"Placeholder/dummy HS6 code '{cleaned}' is rejected by ICS2.",
        )

    chapter = int(cleaned[:2])
    if chapter < 1 or chapter > 97 or chapter == 77:
        return Hs6CheckResult(
            code=cleaned,
            valid=False,
            chapter=chapter,
            reason=f"HS chapter {chapter:02d} is invalid or reserved (valid: 01..97, excluding 77).",
        )

    return Hs6CheckResult(
        code=cleaned,
        valid=True,
        chapter=chapter,
        reason="Valid 6-digit WCO HS code.",
    )
