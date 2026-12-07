"""Deterministic EU Customs ICS2 Release 3 ENS XML validator (pure stdlib, XXE-safe)."""

from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .eori import validate_eori
from .hs_code import validate_hs6
from .models import Severity, ValidationIssue, ValidationReport
from .stopwords import check_goods_description

_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
_UNLOCODE_RE = re.compile(r"^[A-Z]{2}[A-Z2-9]{3}$")
_VALID_TRANSPORT_MODES = frozenset({"1", "2", "3", "4", "5", "6", "7", "8", "9"})
_XXE_RE = re.compile(r"<!(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_PLACEHOLDER_NAMES = frozenset({"n/a", "na", "none", "unknown", "tbd", "test", "consignee", "consignor"})


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find_child(elem: ET.Element, *names: str) -> ET.Element | None:
    target = set(names)
    for child in elem:
        if _local(child.tag) in target:
            return child
    return None


def _find_children(elem: ET.Element, *names: str) -> list[ET.Element]:
    target = set(names)
    return [child for child in elem if _local(child.tag) in target]


def _find_text(elem: ET.Element, *names: str) -> str:
    child = _find_child(elem, *names)
    if child is not None and child.text:
        return child.text.strip()
    return ""


def _find_descendant_text(elem: ET.Element, *names: str) -> str:
    target = set(names)
    for node in elem.iter():
        if _local(node.tag) in target and node.text and node.text.strip():
            return node.text.strip()
    return ""


class Ics2EnsValidator:
    """Stateless pre-flight validator for EU Customs ICS2 Release 3 ENS XML filings."""

    def validate_xml_file(self, path: Path | str) -> ValidationReport:
        """Validate an ICS2 Release 3 ENS XML file from disk."""
        return self.validate_xml_bytes(Path(path).read_bytes())

    def validate_xml_bytes(self, payload: bytes) -> ValidationReport:
        """Validate an ICS2 Release 3 ENS XML payload in memory."""
        t0 = time.perf_counter()
        issues: list[ValidationIssue] = []

        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            return ValidationReport(
                valid=False,
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="INVALID_UTF8_XML",
                        location="ens.xml",
                        message=f"ENS XML must be valid UTF-8: {exc}",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        if _XXE_RE.search(text):
            return ValidationReport(
                valid=False,
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="XXE_CONSTRUCT_FORBIDDEN",
                        location="ens.xml",
                        message="XML DOCTYPE/ENTITY declarations are forbidden (CWE-611).",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        try:
            root = ET.fromstring(text)  # noqa: S314
        except ET.ParseError as exc:
            return ValidationReport(
                valid=False,
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="MALFORMED_XML",
                        location="ens.xml",
                        message=f"Failed to parse ENS XML: {exc}",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        lrn = _find_descendant_text(root, "LRN", "lrn", "MRN", "mrn")
        if not lrn:
            issues.append(
                ValidationIssue(
                    code="MISSING_LRN",
                    location="ENS/LRN",
                    message="ENS header is missing Local Reference Number (LRN) or MRN.",
                )
            )

        # Validate declarant / carrier / representative EORI
        eori_nodes = [
            node
            for node in root.iter()
            if _local(node.tag) in {"identificationNumber", "EORI", "eori"}
        ]
        if not eori_nodes:
            issues.append(
                ValidationIssue(
                    code="EORI_MISSING",
                    location="ENS/declarant",
                    message="No EORI identificationNumber found in ENS XML.",
                )
            )
        for idx, node in enumerate(eori_nodes):
            val = (node.text or "").strip()
            res = validate_eori(val)
            if not res.valid:
                issues.append(
                    ValidationIssue(
                        code="INVALID_EORI_FORMAT",
                        location=f"EORI[{idx}]",
                        value=val,
                        message=res.reason,
                    )
                )

        # Validate transport mode at border if present
        tmode = _find_descendant_text(root, "modeOfTransportAtTheBorder", "transportModeAtBorder")
        if tmode and tmode not in _VALID_TRANSPORT_MODES:
            issues.append(
                ValidationIssue(
                    code="INVALID_TRANSPORT_MODE",
                    location="ENS/transportModeAtBorder",
                    value=tmode,
                    message=f"Invalid UN/EDIFACT transport mode '{tmode}' (expected 1..9).",
                )
            )

        # Validate UN/LOCODEs if present
        for loc_node in root.iter():
            if _local(loc_node.tag) in {"UNLocode", "placeOfLoadingCode", "placeOfUnloadingCode"}:
                loc_val = (loc_node.text or "").strip().upper()
                if loc_val and not _UNLOCODE_RE.match(loc_val):
                    issues.append(
                        ValidationIssue(
                            code="INVALID_UNLOCODE",
                            location=_local(loc_node.tag),
                            value=loc_val,
                            message=f"Invalid UN/LOCODE '{loc_val}' (expected 5-char CCLLL).",
                        )
                    )

        # Consignments (master/house) or root-level parties & goods items
        consignments = _find_children(root, "consignment", "Consignment", "houseConsignment", "HouseConsignment")
        if not consignments:
            consignments = [root]

        goods_checked = 0
        for c_idx, cons in enumerate(consignments):
            c_loc = f"consignment[{c_idx}]"
            self._check_party(cons, ("consignor", "Consignor"), c_loc, "CONSIGNOR_INCOMPLETE", issues)
            self._check_party(cons, ("consignee", "Consignee"), c_loc, "CONSIGNEE_INCOMPLETE", issues)

            items = [
                node
                for node in cons.iter()
                if _local(node.tag) in {"goodsItem", "GoodsItem"}
            ]
            if not items:
                issues.append(
                    ValidationIssue(
                        code="NO_GOODS_ITEMS",
                        location=c_loc,
                        message=f"Consignment {c_loc} contains no goodsItem elements.",
                    )
                )
                continue

            seen_item_nums: set[str] = set()
            for g_idx, item in enumerate(items):
                goods_checked += 1
                g_loc = f"{c_loc}/goodsItem[{g_idx}]"
                item_num = _find_text(item, "goodsItemNumber", "itemNumber")
                if item_num:
                    if item_num in seen_item_nums:
                        issues.append(
                            ValidationIssue(
                                code="DUPLICATE_GOODS_ITEM_NUMBER",
                                location=g_loc,
                                value=item_num,
                                message=f"Duplicate goodsItemNumber '{item_num}' in {c_loc}.",
                            )
                        )
                    seen_item_nums.add(item_num)

                hs_code = _find_descendant_text(
                    item, "harmonizedSystemSubHeadingCode", "HSCode", "hsCode", "commodityCode"
                )
                hs_res = validate_hs6(hs_code)
                if not hs_res.valid:
                    issues.append(
                        ValidationIssue(
                            code="INVALID_HS6_CODE",
                            location=f"{g_loc}/HSCode",
                            value=hs_code,
                            message=hs_res.reason,
                        )
                    )

                desc = _find_descendant_text(item, "descriptionOfGoods", "goodsDescription", "description")
                desc_res = check_goods_description(desc)
                if not desc_res.valid:
                    issues.append(
                        ValidationIssue(
                            code="PROHIBITED_STOPWORD_DESCRIPTION",
                            location=f"{g_loc}/descriptionOfGoods",
                            value=desc,
                            message=desc_res.reason,
                        )
                    )

                mass_str = _find_descendant_text(item, "grossMass", "weight")
                if mass_str:
                    try:
                        mass_val = float(mass_str)
                    except ValueError:
                        mass_val = -1.0
                    if mass_val <= 0.0:
                        issues.append(
                            ValidationIssue(
                                code="INVALID_GROSS_MASS",
                                location=f"{g_loc}/grossMass",
                                value=mass_str,
                                message=f"grossMass '{mass_str}' must be a positive number > 0.",
                            )
                        )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        error_count = sum(1 for i in issues if i.severity == Severity.ERROR)
        warning_count = sum(1 for i in issues if i.severity == Severity.WARNING)

        return ValidationReport(
            valid=error_count == 0,
            lrn=lrn or None,
            consignments_checked=len(consignments),
            goods_items_checked=goods_checked,
            error_count=error_count,
            warning_count=warning_count,
            issues=issues,
            elapsed_ms=elapsed_ms,
        )

    def inspect_xml_bytes(self, payload: bytes) -> dict[str, Any]:
        """Inspect an ICS2 Release 3 ENS XML payload and return structural summary."""
        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            return {"valid_xml": False, "error": f"Invalid UTF-8: {exc}"}
        if _XXE_RE.search(text):
            return {"valid_xml": False, "error": "DOCTYPE/ENTITY declarations are forbidden."}
        try:
            root = ET.fromstring(text)  # noqa: S314
        except ET.ParseError as exc:
            return {"valid_xml": False, "error": str(exc)}

        lrn = _find_descendant_text(root, "LRN", "lrn", "MRN", "mrn")
        eoris = [
            (node.text or "").strip()
            for node in root.iter()
            if _local(node.tag) in {"identificationNumber", "EORI", "eori"} and (node.text or "").strip()
        ]
        hs_codes = [
            (node.text or "").strip()
            for node in root.iter()
            if _local(node.tag) in {"harmonizedSystemSubHeadingCode", "HSCode", "hsCode"}
            and (node.text or "").strip()
        ]
        goods_count = sum(1 for node in root.iter() if _local(node.tag) in {"goodsItem", "GoodsItem"})
        return {
            "valid_xml": True,
            "root_tag": _local(root.tag),
            "lrn": lrn or None,
            "eoris": eoris,
            "goods_items_count": goods_count,
            "hs6_codes": hs_codes,
        }

    @staticmethod
    def _check_party(
        consignment: ET.Element,
        tag_names: tuple[str, ...],
        c_loc: str,
        err_code: str,
        issues: list[ValidationIssue],
    ) -> None:
        party = _find_child(consignment, *tag_names)
        label = tag_names[0]
        if party is None:
            issues.append(
                ValidationIssue(
                    code=err_code,
                    location=f"{c_loc}/{label}",
                    message=f"Missing mandatory {label} block in {c_loc}.",
                )
            )
            return

        name = _find_text(party, "name", "Name")
        addr_elem = _find_child(party, "address", "Address")
        addr = addr_elem if addr_elem is not None else party
        street = _find_text(addr, "streetAndNumber", "street", "Street")
        city = _find_text(addr, "city", "City")
        postcode = _find_text(addr, "postCode", "postalCode", "PostCode")
        country = _find_text(addr, "country", "countryCode", "Country")

        missing: list[str] = []
        if not name or name.lower() in _PLACEHOLDER_NAMES:
            missing.append("name")
        if not street:
            missing.append("streetAndNumber")
        if not city:
            missing.append("city")
        if not postcode:
            missing.append("postCode")
        if not country or not _COUNTRY_RE.match(country.upper()):
            missing.append("country(ISO-2)")

        if missing:
            issues.append(
                ValidationIssue(
                    code=err_code,
                    location=f"{c_loc}/{label}",
                    value=", ".join(missing),
                    message=f"{label.capitalize()} in {c_loc} is missing/invalid: {', '.join(missing)}.",
                )
            )
