"""EU TAXUD ICS2 Release 3 prohibited stop-words & goods description screener."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

# Based on European Commission TAXUD "Guidance on Acceptable and Unacceptable Terms
# for the Description of Goods" for ICS2.
PROHIBITED_STOPWORDS = frozenset(
    {
        "accessories",
        "apparel",
        "appliances",
        "as per invoice",
        "auto parts",
        "baggage",
        "clothes",
        "clothing",
        "commodities",
        "consolidated",
        "consolidation",
        "consumer goods",
        "dry cargo",
        "electricals",
        "electronics",
        "equipment",
        "fak",
        "foodstuffs",
        "freight",
        "freight all kinds",
        "general cargo",
        "gift",
        "gifts",
        "goods",
        "hardware",
        "household goods",
        "items",
        "machinery",
        "merchandise",
        "misc",
        "miscellaneous",
        "n/a",
        "na",
        "none",
        "other",
        "parts",
        "personal effects",
        "products",
        "said to contain",
        "sample",
        "samples",
        "spare parts",
        "spares",
        "stc",
        "stuff",
        "sundries",
        "supplies",
        "tbd",
        "textiles",
        "tools",
        "unknown",
        "various",
        "various goods",
        "various merchandise",
    }
)

_TOKEN_CLEAN_RE = re.compile(r"[^a-z0-9/\s]+")


@dataclass(slots=True)
class DescriptionCheckResult:
    """Result of goods description stop-word screening."""

    description: str
    valid: bool
    matched_stopword: str | None
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize description check result to dictionary."""
        return asdict(self)


def check_goods_description(description: str) -> DescriptionCheckResult:
    """Screen a goods description against EU TAXUD ICS2 prohibited stop-words."""
    raw = description.strip()
    if len(raw) < 4:
        return DescriptionCheckResult(
            description=raw,
            valid=False,
            matched_stopword=None,
            reason="Goods description must be at least 4 characters.",
        )

    if raw.replace(" ", "").isdigit():
        return DescriptionCheckResult(
            description=raw,
            valid=False,
            matched_stopword=None,
            reason="Goods description cannot be purely numeric.",
        )

    normalized = _TOKEN_CLEAN_RE.sub(" ", raw.lower()).strip()
    normalized = " ".join(normalized.split())

    if normalized in PROHIBITED_STOPWORDS:
        return DescriptionCheckResult(
            description=raw,
            valid=False,
            matched_stopword=normalized,
            reason=f"Prohibited generic stop-word description '{normalized}' rejected by EU TAXUD ICS2.",
        )

    for phrase in ("said to contain", "as per invoice", "freight all kinds", "general cargo", "various goods"):
        if phrase in normalized:
            return DescriptionCheckResult(
                description=raw,
                valid=False,
                matched_stopword=phrase,
                reason=f"Description contains prohibited generic phrase '{phrase}'.",
            )

    return DescriptionCheckResult(
        description=raw,
        valid=True,
        matched_stopword=None,
        reason="Acceptable specific goods description.",
    )
