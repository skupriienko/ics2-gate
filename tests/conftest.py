"""Shared fixtures for 5-tier ICS2 Release 3 ENS XML test suite."""

from __future__ import annotations

VALID_ENS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ENS xmlns="urn:eu:taxud:ics2:r3:ens">
  <LRN>LRN-2026-DE-998877</LRN>
  <declarant>
    <identificationNumber>DE123456789012345</identificationNumber>
  </declarant>
  <transportModeAtBorder>4</transportModeAtBorder>
  <placeOfLoadingCode>CNSHA</placeOfLoadingCode>
  <placeOfUnloadingCode>DEFRA</placeOfUnloadingCode>
  <consignment>
    <consignor>
      <name>Shenzhen Precision Optics Ltd</name>
      <address>
        <streetAndNumber>88 Hi-Tech Park Rd</streetAndNumber>
        <city>Shenzhen</city>
        <postCode>518057</postCode>
        <country>CN</country>
      </address>
    </consignor>
    <consignee>
      <name>Munich Industrial Imaging GmbH</name>
      <address>
        <streetAndNumber>12 Maximilianstrasse</streetAndNumber>
        <city>Munich</city>
        <postCode>80539</postCode>
        <country>DE</country>
      </address>
    </consignee>
    <goodsItem>
      <goodsItemNumber>1</goodsItemNumber>
      <commodityCode>
        <harmonizedSystemSubHeadingCode>900211</harmonizedSystemSubHeadingCode>
      </commodityCode>
      <descriptionOfGoods>Optical camera objective lenses for industrial inspection</descriptionOfGoods>
      <grossMass>14.5</grossMass>
    </goodsItem>
  </consignment>
</ENS>
"""
