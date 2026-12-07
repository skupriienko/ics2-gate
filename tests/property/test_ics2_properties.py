"""Property-based tests for EORI, HS6 chapters, and stop-words normalization."""

from __future__ import annotations

from ics2_ens_xml_gate import (
    PROHIBITED_STOPWORDS,
    check_goods_description,
    validate_eori,
    validate_hs6,
)
from ics2_ens_xml_gate.eori import EU_EORI_PREFIXES


def test_property_all_eu_prefixes_accept_valid_alnum_suffix() -> None:
    for prefix in sorted(EU_EORI_PREFIXES):
        res = validate_eori(f"{prefix}123456789", require_eu=True)
        assert res.valid is True
        assert res.country_prefix == prefix
        assert res.is_eu_member_state is True


def test_property_hs_chapters_01_to_97_except_77() -> None:
    for chap in range(1, 100):
        code = f"{chap:02d}0100"
        res = validate_hs6(code)
        expected = 1 <= chap <= 97 and chap != 77
        assert res.valid is expected


def test_property_all_prohibited_stopwords_rejected_case_insensitive() -> None:
    for sw in sorted(PROHIBITED_STOPWORDS):
        assert check_goods_description(sw).valid is False
        assert check_goods_description(sw.upper()).valid is False
