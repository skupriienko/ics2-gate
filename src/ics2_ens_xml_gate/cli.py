"""CLI entrypoint for ics2-ens-xml-gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .eori import validate_eori
from .hs_code import validate_hs6
from .license_guard import check_license
from .models import ICS2_RULES, ValidationReport
from .stopwords import check_goods_description
from .validator import Ics2EnsValidator

VERSION = "1.0.0"

_SELFTEST_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ENS>
  <LRN>LRN-2026-DE-0001</LRN>
  <declarant><identificationNumber>DE123456789012345</identificationNumber></declarant>
  <transportModeAtBorder>4</transportModeAtBorder>
  <consignment>
    <consignor>
      <name>Shenzhen Optics Co Ltd</name>
      <address><streetAndNumber>88 Science Rd</streetAndNumber><city>Shenzhen</city>
      <postCode>518000</postCode><country>CN</country></address>
    </consignor>
    <consignee>
      <name>Munich Precision GmbH</name>
      <address><streetAndNumber>12 Maximilianstr</streetAndNumber><city>Munich</city>
      <postCode>80539</postCode><country>DE</country></address>
    </consignee>
    <goodsItem>
      <goodsItemNumber>1</goodsItemNumber>
      <HSCode>900211</HSCode>
      <descriptionOfGoods>Optical camera objective lenses for industrial inspection</descriptionOfGoods>
      <grossMass>14.5</grossMass>
    </goodsItem>
  </consignment>
</ENS>
"""


def _run_selftest() -> dict[str, Any]:
    eori_ok = validate_eori("DE123456789012345").valid and not validate_eori("INVALID").valid
    hs_ok = validate_hs6("851713").valid and not validate_hs6("770100").valid
    sw_ok = check_goods_description("Lithium-ion battery packs 48V").valid and (
        not check_goods_description("general cargo").valid
    )
    validator = Ics2EnsValidator()
    xml_ok = validator.validate_xml_bytes(_SELFTEST_XML.encode("utf-8")).valid
    bad_xml = _SELFTEST_XML.replace("Optical camera objective lenses for industrial inspection", "consolidated")
    xml_fail_caught = not validator.validate_xml_bytes(bad_xml.encode("utf-8")).valid
    all_ok = eori_ok and hs_ok and sw_ok and xml_ok and xml_fail_caught
    return {
        "ok": all_ok,
        "checks": {
            "eori_format": eori_ok,
            "hs6_validation": hs_ok,
            "stopwords_gate": sw_ok,
            "valid_ens_xml_pass": xml_ok,
            "stopword_xml_caught": xml_fail_caught,
        },
        "version": VERSION,
    }


def _print_report(report: ValidationReport, *, as_json: bool) -> int:
    if as_json:
        print(report.to_json(indent=2))
    else:
        status = "PASS" if report.valid else "FAIL"
        print(
            f"[{status}] lrn={report.lrn} consignments={report.consignments_checked} "
            f"items={report.goods_items_checked} errors={report.error_count} ({report.elapsed_ms} ms)"
        )
        for issue in report.issues:
            print(f"  - {issue.severity.value} [{issue.code}] {issue.location}: {issue.message}")
    return 0 if report.valid else 1


def main(argv: list[str] | None = None) -> int:
    """Run the ICS2 Release 3 ENS Gate CLI."""
    parser = argparse.ArgumentParser(
        prog="ics2-ens-xml-gate",
        description="EU Customs ICS2 Release 3 ENS XML, EORI, HS6 & Stop-Words Gate",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name in ("audit", "validate"):
        p_cmd = sub.add_parser(cmd_name, help="Audit/validate an ICS2 ENS XML file")
        p_cmd.add_argument("xml_path", type=Path, help="Path to ENS XML file")
        p_cmd.add_argument("--json", action="store_true", help="Output JSON report")

    p_inspect = sub.add_parser("inspect", help="Inspect ENS XML structure, LRN, EORIs, and HS6 codes")
    p_inspect.add_argument("xml_path", type=Path, help="Path to ENS XML file")
    p_inspect.add_argument("--json", action="store_true", help="Output JSON summary")

    p_rules = sub.add_parser("rules", help="List ICS2 Release 3 validation rules")
    p_rules.add_argument("--json", action="store_true", help="Output JSON rules catalog")

    p_eori = sub.add_parser("eori", help="Validate an EU EORI identifier")
    p_eori.add_argument("eori", type=str, help="EORI string")
    p_eori.add_argument("--require-eu", action="store_true", help="Require EU-27/XI prefix")
    p_eori.add_argument("--json", action="store_true", help="Output JSON result")

    p_hs = sub.add_parser("hs", help="Validate a 6-digit WCO HS code")
    p_hs.add_argument("code", type=str, help="6-digit HS code")
    p_hs.add_argument("--json", action="store_true", help="Output JSON result")

    p_selftest = sub.add_parser("selftest", help="Run built-in deterministic self-test")
    p_selftest.add_argument("--json", action="store_true", help="Output JSON self-test result")

    p_version = sub.add_parser("version", help="Show version and license status")
    p_version.add_argument("--json", action="store_true", help="Output JSON version info")

    args = parser.parse_args(argv)

    if args.command in ("audit", "validate"):
        report = Ics2EnsValidator().validate_xml_file(args.xml_path)
        return _print_report(report, as_json=bool(args.json))

    if args.command == "inspect":
        summary = Ics2EnsValidator().inspect_xml_bytes(args.xml_path.read_bytes())
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print(
                f"valid_xml={summary.get('valid_xml')} lrn={summary.get('lrn')} "
                f"items={summary.get('goods_items_count', 0)}"
            )
        return 0 if summary.get("valid_xml") else 1

    if args.command == "rules":
        if args.json:
            print(json.dumps({"rule_count": len(ICS2_RULES), "rules": ICS2_RULES}, indent=2))
        else:
            for rule in ICS2_RULES:
                print(f"  - [{rule['code']}] ({rule['ref']}, {rule['scope']}): {rule['description']}")
        return 0

    if args.command == "eori":
        res = validate_eori(args.eori, require_eu=bool(args.require_eu))
        if args.json:
            print(json.dumps(res.to_dict(), indent=2))
        else:
            print(f"eori={res.eori} valid={res.valid} reason={res.reason}")
        return 0 if res.valid else 1

    if args.command == "hs":
        hs_res = validate_hs6(args.code)
        if args.json:
            print(json.dumps(hs_res.to_dict(), indent=2))
        else:
            print(f"hs6={hs_res.code} valid={hs_res.valid} reason={hs_res.reason}")
        return 0 if hs_res.valid else 1

    if args.command == "selftest":
        st = _run_selftest()
        if args.json:
            print(json.dumps(st, indent=2))
        else:
            print(f"selftest={'PASS' if st['ok'] else 'FAIL'} checks={st['checks']}")
        return 0 if st["ok"] else 1

    if args.command == "version":
        lic = check_license()
        payload = {"name": "ics2-ens-xml-gate", "version": VERSION, "license": lic.to_dict()}
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"ics2-ens-xml-gate {VERSION} ({lic.tier})")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
