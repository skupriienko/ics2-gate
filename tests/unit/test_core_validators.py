"""Unit tests for EORI, HS6, stop-words, license_guard, and ENS XML validator."""

from __future__ import annotations

import hashlib
import hmac

from conftest import VALID_ENS_XML

from ics2_ens_xml_gate import (
    Ics2EnsValidator,
    check_goods_description,
    check_license,
    require_pro_license,
    validate_eori,
    validate_hs6,
)


def test_eori_validation() -> None:
    assert validate_eori("DE123456789012345", require_eu=True).valid is True
    assert validate_eori("XI987654321000", require_eu=True).valid is True
    assert validate_eori("CH123456789", require_eu=False).valid is True
    assert validate_eori("CH123456789", require_eu=True).valid is False
    assert validate_eori("ZZ12345").valid is False
    assert validate_eori("D12345").valid is False


def test_hs6_validation() -> None:
    assert validate_hs6("851713").valid is True
    assert validate_hs6("9002.11").valid is True
    assert validate_hs6("770100").valid is False  # reserved chapter 77
    assert validate_hs6("000000").valid is False
    assert validate_hs6("999999").valid is False
    assert validate_hs6("8517").valid is False


def test_stopwords_screening() -> None:
    assert check_goods_description("Optical camera objective lenses for industrial inspection").valid is True
    assert check_goods_description("consolidated").valid is False
    assert check_goods_description("General Cargo").valid is False
    assert check_goods_description("spare parts").valid is False
    assert check_goods_description("Toys said to contain electronics").valid is False


def test_valid_ens_xml_passes_and_inspects() -> None:
    validator = Ics2EnsValidator()
    report = validator.validate_xml_bytes(VALID_ENS_XML.encode("utf-8"))
    assert report.valid is True
    assert report.lrn == "LRN-2026-DE-998877"
    assert report.consignments_checked == 1
    assert report.goods_items_checked == 1

    summary = validator.inspect_xml_bytes(VALID_ENS_XML.encode("utf-8"))
    assert summary["valid_xml"] is True
    assert summary["hs6_codes"] == ["900211"]


def test_license_guard_enforcement() -> None:
    assert check_license(enforce=False).valid is True
    assert check_license(token="", enforce=True).valid is False

    secret = "ics2-test-secret"
    payload = "broker:eu-customs"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    status = require_pro_license(token=f"{payload}.{sig}", signing_secret=secret, enforce=True)
    assert status.valid is True
    assert status.tier == "commercial_enterprise"
