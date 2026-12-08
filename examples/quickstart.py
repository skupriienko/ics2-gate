"""Quickstart example for ics2-gate."""

from ics2_gate import check_goods_description, validate_eori, validate_hs6


def main() -> None:
    eori = validate_eori("DE123456789012345")
    hs = validate_hs6("900211")
    desc = check_goods_description("Optical camera objective lenses for industrial inspection")
    print(f"EORI: {eori.valid} | HS6: {hs.valid} | Description: {desc.valid}")


if __name__ == "__main__":
    main()
