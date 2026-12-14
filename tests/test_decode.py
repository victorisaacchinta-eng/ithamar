"""Narration rails not covered in test_parsing.py: IMPS (and MMT), RTGS,
ACH (NACH, ECS) and CASH, plus how references are kept apart."""

import pytest

from ithamar.narration import decode


@pytest.mark.parametrize("narration,name", [
    ("IMPS/P2A/412345678901/ANITA SHARMA/SBIN0001234", "Anita Sharma"),
    ("MMT/IMPS/412345678901/PRIYA NAIR/HDFC0000123", "Priya Nair"),
])
def test_decode_imps_and_mmt(narration, name):
    d = decode(narration)
    assert d.rail == "IMPS"
    assert d.rrn == "412345678901"
    assert d.counterparty == name


def test_imps_ifsc_is_not_reported_as_utr():
    d = decode("IMPS/P2A/412345678901/ANITA SHARMA/SBIN0001234")
    assert d.ifsc == "SBIN0001234"
    assert d.utr == ""


def test_decode_rtgs_keeps_ifsc_and_utr_apart():
    d = decode("RTGS CR-HDFC0000123-ACME TRADERS PVT LTD-HDFCR52024121400123456")
    assert d.rail == "RTGS"
    assert d.ifsc == "HDFC0000123"
    assert d.utr == "HDFCR52024121400123456"
    assert d.counterparty == "Acme Traders Pvt Ltd"


@pytest.mark.parametrize("narration", [
    "ACH D- TP ACH ICICI PRU-1234567",
    "NACH DR LIC OF INDIA",
    "ECS/BAJAJ FINANCE LTD",
])
def test_decode_ach_family(narration):
    d = decode(narration)
    assert d.rail == "ACH"
    assert d.utr == ""  # UTRs are only read for NEFT, RTGS and IMPS


@pytest.mark.parametrize("narration", ["CASH DEPOSIT BY SELF", "BY CASH"])
def test_decode_cash_deposit(narration):
    assert decode(narration).rail == "CASH"


def test_cash_withdrawal_is_atm_not_cash():
    d = decode("CASH WDL ATM HYDERABAD")
    assert d.rail == "ATM"
    assert d.counterparty == ""


def test_rail_is_first_pattern_in_list_order():
    # Pins current behaviour, not the ideal: rails are tried in _RAILS order
    # and match anywhere, so a payee named "UPI ..." on a NEFT credit reads
    # as UPI. A fix has to change web/src/engine/narration.ts the same way.
    d = decode("NEFT CR-KONK0123456-UPI PAYMENTS LLP-KONKN521234567890")
    assert d.rail == "UPI"
    assert d.utr == ""
