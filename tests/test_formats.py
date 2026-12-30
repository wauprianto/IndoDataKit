from datetime import date, datetime, timedelta
from decimal import Decimal, localcontext
from random import Random
import unittest

from indodatakit import clean, format_number, format_rupiah, format_date, parse_date, parse_datetime
from indodatakit.address import parse_address
from indodatakit.phone import local_phone
from indodatakit.text import clean_text, tokenize
from indodatakit.validation import is_valid_email, is_valid_nik, is_valid_phone, is_valid_postal_code


class CurrencyTests(unittest.TestCase):
    def test_rupiah_forms(self):
        cases = {
            "Rp1.250.000": "1250000", "IDR 9.012,10": "9012.10",
            "(Rp 1.000)": "-1000", "Rp. -29.000,-": "-29000", "-Rp75": "-75",
            "2,75 jt": "2750000", "1,05 ribu": "1050", "1,2 Miliar": "1200000000",
            "1,00001 rb": "1000.01", "Rp 0": "0", "  +10 ": "10",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(clean.currency(raw), Decimal(expected))

    def test_reject_broken_values(self):
        for raw in ("", "1.23", "1,234.00", "1.00.000", "1.234,50,-", "RP", "+-1",
                    "(-1)", "NaN", "1e6", "3 kl", "1M", "12,", "Rp12 Rp15", True, float("inf"), None):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                clean.currency(raw)

    def test_locale_precedence(self):
        self.assertEqual(clean.number("1.234"), 1234)
        self.assertEqual(clean.number("1,234"), Decimal("1.234"))
        self.assertEqual(clean.number(1.234), Decimal("1.234"))
        self.assertEqual(clean.percent("12,5 %"), Decimal("0.125"))
        for raw in ("Rp1", "12%", "1 234", "12.3", "1,2,3"):
            with self.assertRaises(ValueError):
                clean.number(raw)
        with self.assertRaises(ValueError):
            clean.percent("50")

    def test_decimal_precision(self):
        with localcontext() as ctx:
            ctx.prec = 4
            self.assertEqual(clean.currency("987654321012345678,91 jt"), 987654321012345678910000)
            self.assertEqual(clean.percent("-12345678,91%"), Decimal("-123456.7891"))

    def test_formatting(self):
        self.assertEqual(format_rupiah(-1234.5), "-Rp1.235")
        self.assertEqual(format_rupiah("Rp. 12,505", decimals=2), "Rp12,51")
        self.assertEqual(format_number(-0.001), "0,00")
        for places in (-1, 21, True):
            with self.assertRaises(ValueError):
                format_number(1, decimals=places)

    def test_reversible(self):
        rng = Random(17)
        for _ in range(500):
            amount = Decimal(rng.randrange(-10**14, 10**14)).scaleb(-2)
            self.assertEqual(clean.currency(format_rupiah(amount, decimals=2)), amount)


class DateTests(unittest.TestCase):
    def test_valid(self):
        expected = date(2026, 8, 17)
        for raw in ("17 Agustus 2026", "17 AGT. 2026", "17-08-2026", "17/8/2026",
                    "17.08.2026", "Senin, 17 Agu 2026", "2026-08-17", datetime(2026, 8, 17)):
            with self.subTest(raw=raw):
                self.assertEqual(parse_date(raw), expected)
                self.assertEqual(clean.date(raw), "2026-08-17")
        self.assertEqual(format_date(expected, weekday=True), "Senin, 17 Agustus 2026")
        self.assertEqual(clean.date("29 Februari 2024"), "2024-02-29")
        self.assertEqual(clean.date("01/02/2026"), "2026-02-01")

    def test_invalid(self):
        for raw in ("10/11/12", "31 April 2026", "17/08-2026", "2026-02-29", "17 Mars 2026",
                    "Selasa, 17 Agustus 2026", None, "7/8/2026 12:00"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                clean.date(raw)

    def test_zones(self):
        for hours, zone in enumerate(("WIB", "WITA", "WIT"), start=7):
            d = parse_datetime("17 Agustus 2026 pukul 8.09.01 " + zone)
            self.assertEqual(d.utcoffset(), timedelta(hours=hours))
            self.assertEqual(d.second, 1)
        self.assertEqual(clean.datetime("2026-08-17 10:00 WIB"), "2026-08-17T10:00:00+07:00")
        for value in ("17/08/2026 10:00", "2026-01-02 24:00 WIB", "17/08/2026 13:00 UTC"):
            with self.assertRaises(ValueError):
                parse_datetime(value)


class IdentityTests(unittest.TestCase):
    def test_mobile(self):
        for value in ("0812-3456-7890", "+62 812 3456 7890", "6281234567890", "+62 (0) 81234567890"):
            self.assertEqual(clean.phone(value), "+6281234567890")
            self.assertEqual(local_phone(value), "081234567890")
            self.assertTrue(is_valid_phone(value, mobile_only=True))
        self.assertEqual(clean.phone("(021) 555 0000"), "+62215550000")
        self.assertFalse(is_valid_phone("(021) 555 0000", mobile_only=True))

    def test_invalid_phone(self):
        for raw in ("+62081234567890", "81234567890", "+1234567890", "0800123456",
                    "0812", "0812abc345678", "08(12)345678", "081234567890123", 81234567890):
            self.assertFalse(is_valid_phone(raw))

    def test_postal_code(self):
        self.assertTrue(is_valid_postal_code("40123"))
        for raw in ("00000", "12A45", 12345, "１２３４５", "123456"):
            self.assertFalse(is_valid_postal_code(raw))

    def test_email(self):
        self.assertTrue(is_valid_email("demo+1@example.invalid"))
        for address in ("a..b@c.d", "@no.address", "a@b", "a@y..x", "first last@a.b", "a@-host.id"):
            self.assertFalse(is_valid_email(address))

    def test_nik_shape_only(self):
        # Fictional region codes, no identity resolution.
        for code in ("9999992902000001", "9999996902000001"):
            self.assertTrue(is_valid_nik(code))
            self.assertEqual(clean.mask_nik(code), "************0001")
        for code in ("0000000000000000", "9999993104000001", "9999992902010001",
                     "9999997201000001", "9999990712000000", None, "invalid"):
            self.assertFalse(is_valid_nik(code))
            with self.assertRaises(ValueError):
                clean.mask_nik(code)

    def test_display_masks(self):
        self.assertEqual(clean.mask_email("foo@example.invalid"), "f***@example.invalid")
        self.assertEqual(clean.mask_email("f@example.invalid"), "***@example.invalid")
        self.assertEqual(clean.mask_phone("0812-3456-7890"), "+62*******7890")
        with self.assertRaises(ValueError):
            clean.mask_email("secret")


class TextTests(unittest.TestCase):
    def test_address(self):
        parsed = parse_address("Jl. Mawar No.7 RT 2/RW 5, Bandung 40123")
        self.assertEqual(parsed.normalized, "Jalan Mawar Nomor 7 RT 002 RW 005, Bandung 40123")
        self.assertEqual((parsed.rt, parsed.rw, parsed.postal_code), ("002", "005", "40123"))
        self.assertEqual(clean.address(parsed.normalized), parsed.normalized)
        self.assertIsNone(parse_address("Jln Kenanga No. 12345").postal_code)
        self.assertEqual(clean.address("RT.03/04, Kel. Baru"), "RT 003 RW 004, Kelurahan Baru")
        self.assertEqual(clean.address("Jln. Nona Gg. 5"), "Jalan Nona Gang 5")

    def test_unicode_and_tokens(self):
        self.assertEqual(clean_text("\ufeff  A\u0301\u200b  B\nhttps://example.invalid", remove_urls=True), "Á B")
        self.assertEqual(tokenize("Anak-anak, pukul 12!"), ["anak-anak", "pukul", "12"])

    def test_binary(self):
        for raw in (True, " iya ", "y", 1):
            self.assertIs(clean.yes_no(raw), True)
        for raw in (False, "TDK", "Tidak", "0", 0):
            self.assertIs(clean.yes_no(raw), False)
        for raw in ("mungkin", "belum", 3, None):
            with self.assertRaises(ValueError):
                clean.yes_no(raw)
