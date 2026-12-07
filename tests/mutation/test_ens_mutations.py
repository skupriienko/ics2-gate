"""Mutation tests verifying ICS2 ENS XML defects flip validation from PASS to FAIL."""

from __future__ import annotations

import pytest
from conftest import VALID_ENS_XML

from ics2_ens_xml_gate import Ics2EnsValidator


@pytest.mark.parametrize(
    ("target", "replacement", "expected_code"),
    [
        ("<LRN>LRN-2026-DE-998877</LRN>", "<LRN></LRN>", "MISSING_LRN"),
        ("DE123456789012345", "ZZ99999", "INVALID_EORI_FORMAT"),
        (
            "<transportModeAtBorder>4</transportModeAtBorder>",
            "<transportModeAtBorder>99</transportModeAtBorder>",
            "INVALID_TRANSPORT_MODE",
        ),
        (
            "<placeOfLoadingCode>CNSHA</placeOfLoadingCode>",
            "<placeOfLoadingCode>BAD</placeOfLoadingCode>",
            "INVALID_UNLOCODE",
        ),
        ("<city>Munich</city>", "<city></city>", "CONSIGNEE_INCOMPLETE"),
        ("<country>CN</country>", "<country>CHN</country>", "CONSIGNOR_INCOMPLETE"),
        ("900211", "770100", "INVALID_HS6_CODE"),
        (
            "Optical camera objective lenses for industrial inspection",
            "general cargo",
            "PROHIBITED_STOPWORD_DESCRIPTION",
        ),
        ("<grossMass>14.5</grossMass>", "<grossMass>0</grossMass>", "INVALID_GROSS_MASS"),
    ],
)
def test_mutation_ens_xml_defects_caught(target: str, replacement: str, expected_code: str) -> None:
    mutated = VALID_ENS_XML.replace(target, replacement, 1)
    report = Ics2EnsValidator().validate_xml_bytes(mutated.encode("utf-8"))
    assert report.valid is False
    assert any(issue.code == expected_code for issue in report.issues)


def test_mutation_xxe_doctype_rejected() -> None:
    xxe = (
        '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>'
        + VALID_ENS_XML.split("?>", 1)[1]
    )
    report = Ics2EnsValidator().validate_xml_bytes(xxe.encode("utf-8"))
    assert report.valid is False
    assert any(issue.code == "XXE_CONSTRUCT_FORBIDDEN" for issue in report.issues)
