import pytest

from ithamar.dates import parse_date
from ithamar.money import AmountError, fmt_inr, looks_like_amount, parse_amount
from ithamar.narration import decode
from ithamar.parse.layout import Word, _summary_amount, classify, join_wrapped, parse_words


@pytest.mark.parametrize("text,paise,marker", [
    ("1,00,000.00", 10_000_000, None),
    ("100,000.00", 10_000_000, None),
    ("12.50", 1250, None),
    ("2,45,670.05 Cr", 24_567_005, "Cr"),
    ("3,210.00Dr", 321_000, "Dr"),
    ("(1,234.00)", -123_400, None),
    ("-45.10", -4510, None),
    ("Rs. 500.00", 50_000, None),
    ("₹1,250.00", 125_000, None),
    ("INR 2,500.00", 250_000, None),
    ("Rs -75.00", -7500, None),
    ("(Rs 75.00)", -7500, None),
    ("1,000.00 cr", 100_000, "Cr"),
    ("1,000.00 DR.", 100_000, "Dr"),
    ("12,34,56,789.00", 12_345_678_900, None),
    ("1,000,000.00", 100_000_000, None),
    ("1,00,00,000.00", 1_000_000_000, None),
    ("(500.00) Dr", -50_000, "Dr"),
])
def test_amounts(text, paise, marker):
    assert parse_amount(text) == (paise, marker)


@pytest.mark.parametrize("text", [
    "000123456789", "412345", "2026", "12.5", "abc", "", "1,2,3",
    "(500.00", "500.00)", "(Rs 75.00", "12,34.00", "1,00.00", "1,000,00.00",
])
def test_not_amounts(text):
    assert not looks_like_amount(text)
    with pytest.raises(AmountError):
        parse_amount(text)


@pytest.mark.parametrize("line,paise", [
    ("Closing Balance 1,000.00 Cr", 100_000),
    ("Opening Balance (500.00) Dr", -50_000),
    ("Closing Balance 12,34.00", None),
    ("Opening Balance -Rs 500.00", None),
])
def test_summary_amount_never_raises(line, paise):
    assert _summary_amount(line) == paise


@pytest.mark.parametrize("line,paise", [
    ("Opening Balance: 150000.00", 15_000_000),
    ("Opening Balance: 1234.00", 123_400),
    ("Opening Balance: 500.00 dr", -50_000),
    ("Opening Balance: 500.00 cr", 50_000),
    ("Opening Balance: 500.00 drawn", 50_000),
    ("Opening Balance: Rs.1,000.00", 100_000),
    ("Opening Balance.....1,00,000.00", 10_000_000),
])
def test_summary_amount_reads_the_whole_number(line, paise):
    assert _summary_amount(line) == paise


@pytest.mark.parametrize("summary", [
    "Opening Balance: 1,000.00 Closing Balance: 1,500.00",
    "Closing Balance: 1,500.00 Opening Balance: 1,000.00",
])
def test_one_summary_line_with_both_balances(summary):
    def line(top, *cells):
        return [Word(t, x, x + 6 * len(t), top, 0) for x, t in cells]

    words = line(30, *[(40 + i * 60, t) for i, t in enumerate(summary.split())])
    words += line(60, (40, "Date"), (120, "Narration"), (300, "Withdrawal"), (400, "Deposit"), (500, "Balance"))
    words += line(80, (40, "01/04/2026"), (120, "SALARY"), (410, "500.00"), (510, "1,500.00"))
    st = parse_words(words)
    assert (st.opening_balance, st.closing_balance) == (100_000, 150_000)


def test_fmt_inr_lakh_grouping():
    assert fmt_inr(123_456_789) == "12,34,567.89"
    assert fmt_inr(100) == "1.00"
    assert fmt_inr(-5_00_000_00) == "-5,00,000.00"
    assert fmt_inr(None) == ""


@pytest.mark.parametrize("paise,text", [
    (0, "0.00"),
    (-5, "-0.05"),
    (99_999_99, "99,999.99"),
    (1_00_000_00, "1,00,000.00"),
    (-12_34_56_789_00, "-12,34,56,789.00"),
])
def test_fmt_inr_boundaries(paise, text):
    assert fmt_inr(paise) == text


@pytest.mark.parametrize("paise", [0, 1, -1, 99_999, 1_00_000_00, -98_76_54_321_09])
def test_fmt_inr_round_trips_through_parse_amount(paise):
    assert parse_amount(fmt_inr(paise)) == (paise, None)


@pytest.mark.parametrize("text,iso", [
    ("03/04/2026", "2026-04-03"),   # day first, always
    ("03/04/26", "2026-04-03"),
    ("05 Oct 2026", "2026-10-05"),
    ("05-Oct-2026", "2026-10-05"),
    ("2026-10-05", "2026-10-05"),
    ("31/02/2026", None),
    ("05 Sept 2026", "2026-09-05"),
    ("05 September 2026", "2026-09-05"),
    ("5 Market 2026", None),         # only a real month name, not its first 3 letters
    ("12 Decimal 2026", None),
    ("3 Mayor 2026", None),
    ("7 Octopus 2026", None),
])
def test_dates(text, iso):
    assert parse_date(text) == iso


def test_date_without_year_uses_statement_year():
    assert parse_date("05 Oct", 2026) == "2026-10-05"
    assert parse_date("05 Oct") is None
    assert parse_date("5 Market", 2026) is None


@pytest.mark.parametrize("header,field", [
    ("Withdrawal Amt.", "debit"), ("Deposit Amt.", "credit"), ("Closing Balance", "balance"),
    ("Chq./Ref.No.", "ref"), ("Value Dt", "value_date"), ("Txn Date", "date"),
    ("Particulars", "narration"), ("Dr/Cr", "dir"), ("Amount", "amount"), ("Description", "narration"),
])
def test_header_classification(header, field):
    assert classify(header) == field


def test_wrapped_narration_join():
    assert join_wrapped("UPI/1234/PAYMENT/", "ravi@okaxis") == "UPI/1234/PAYMENT/ravi@okaxis"
    assert join_wrapped("NEFT CR", "KONARK LOGISTICS") == "NEFT CR KONARK LOGISTICS"


def test_decode_upi():
    d = decode("UPI/412345678901/RENT/ravi.kumar@okaxis/RAVI KUMAR")
    assert (d.rail, d.rrn, d.vpa) == ("UPI", "412345678901", "ravi.kumar@okaxis")
    assert d.counterparty == "Ravi Kumar"


def test_decode_neft():
    d = decode("NEFT CR-KONK0123456-MERIDIAN SOFTWARE LLP-KONKN521234567890")
    assert d.rail == "NEFT"
    assert d.ifsc == "KONK0123456"
    assert d.utr == "KONKN521234567890"
    assert d.rrn == ""  # the UTR's digit tail is not an RRN
    assert d.counterparty == "Meridian Software Llp"


def test_decode_other_rails():
    assert decode("ATM WDL/123456/HYDERABAD").rail == "ATM"
    assert decode("POS 4123XXXXXXXX9876 LOTUS PHARMACY").rail == "CARD"
    assert decode("CHQ PAID-004521-GRACE NAIR").cheque == "004521"
    assert decode("INT.PD:SB INTEREST CREDIT").rail == "INTEREST"
    assert decode("GST ON CHGS").rail == "CHARGES"
