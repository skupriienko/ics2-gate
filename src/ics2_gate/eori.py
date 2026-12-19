"""EU Customs EORI (Economic Operators Registration and Identification) format validator."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

_EORI_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{1,15}$")

# EU-27 + XI (Northern Ireland) + EEA/EFTA & major customs partner prefixes
VALID_EORI_COUNTRY_PREFIXES = frozenset(
    {
        "AT",
        "BE",
        "BG",
        "HR",
        "CY",
        "CZ",
        "DK",
        "EE",
        "FI",
        "FR",
        "DE",
        "GR",
        "HU",
        "IE",
        "IT",
        "LV",
        "LT",
        "LU",
        "MT",
        "NL",
        "PL",
        "PT",
        "RO",
        "SK",
        "SI",
        "ES",
        "SE",
        "XI",
        "GB",
        "NO",
        "CH",
        "IS",
        "LI",
        "TR",
        "UA",
    }
)

EU_EORI_PREFIXES = frozenset(
    {
        "AT",
        "BE",
        "BG",
        "HR",
        "CY",
        "CZ",
        "DK",
        "EE",
        "FI",
        "FR",
        "DE",
        "GR",
        "HU",
        "IE",
        "IT",
        "LV",
        "LT",
        "LU",
        "MT",
        "NL",
        "PL",
        "PT",
        "RO",
        "SK",
        "SI",
        "ES",
        "SE",
        "XI",
    }
)


@dataclass(slots=True)
class EoriCheckResult:
    """Result of EORI format and prefix validation."""

    eori: str
    valid: bool
    country_prefix: str | None
    is_eu_member_state: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize EORI check result to dictionary."""
        return asdict(self)


def validate_eori(eori: str, *, require_eu: bool = False) -> EoriCheckResult:
    """Validate an EORI identifier against EU UCC syntax (^[A-Z]{2}[A-Z0-9]{1,15}$)."""
    normalized = eori.strip().upper()
    if not _EORI_RE.match(normalized):
        return EoriCheckResult(
            eori=normalized,
            valid=False,
            country_prefix=normalized[:2] if len(normalized) >= 2 else None,
            is_eu_member_state=False,
            reason="EORI must be 2 uppercase letters followed by 1 to 15 ASCII alphanumeric characters.",
        )

    prefix = normalized[:2]
    is_eu = prefix in EU_EORI_PREFIXES
    if require_eu and not is_eu:
        return EoriCheckResult(
            eori=normalized,
            valid=False,
            country_prefix=prefix,
            is_eu_member_state=False,
            reason=f"Country prefix '{prefix}' is not an EU-27/XI EORI issuing authority.",
        )

    if prefix not in VALID_EORI_COUNTRY_PREFIXES:
        return EoriCheckResult(
            eori=normalized,
            valid=False,
            country_prefix=prefix,
            is_eu_member_state=False,
            reason=f"Unrecognized EORI country prefix '{prefix}'.",
        )

    return EoriCheckResult(
        eori=normalized,
        valid=True,
        country_prefix=prefix,
        is_eu_member_state=is_eu,
        reason="Valid EORI format.",
    )
