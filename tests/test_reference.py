from datetime import date
import unittest

from indodatakit import clean, datasets, geo, holidays, region


class RegionTests(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(clean.province("Prov. Jabar"), "Jawa Barat")
        self.assertEqual(clean.province("D.I. Yogyakarta"), "Daerah Istimewa Yogyakarta")
        self.assertEqual(clean.province("Kaltim"), "Kalimantan Timur")
        self.assertEqual(clean.regency("Jaksel"), "Kota Administrasi Jakarta Selatan")
        self.assertEqual(clean.regency("Kab. Bogor"), "Kabupaten Bogor")
        self.assertEqual(clean.regency("Kota Bogor"), "Kota Bogor")
        self.assertEqual(clean.regency("Tangsel"), "Kota Tangerang Selatan")
        with self.assertRaises(ValueError):
            region.normalize_regency("Bogor", province="Bali")

    def test_ambiguous(self):
        with self.assertRaises(region.AmbiguousRegionError) as ctx:
            clean.regency("Bandung")
        self.assertEqual({r.kemendagri for r in ctx.exception.candidates}, {"3204", "3273"})
        self.assertEqual(len(region.search("Bandung", level="regency", partial=True)), 3)
        with self.assertRaises(ValueError):
            clean.province("Jaw")

    def test_code_systems(self):
        self.assertEqual(clean.bps_to_kemendagri("3171"), "3174")
        self.assertEqual(clean.kemendagri_to_bps("31.71"), "3173")
        self.assertEqual(clean.kemendagri_to_bps("11.01"), "1103")
        self.assertEqual(clean.bps_to_kemendagri("9701"), "9508")
        self.assertEqual(region.by_code("91", system="bps").name, "Papua Barat")
        self.assertEqual(region.by_code("91", system="kemendagri").name, "Papua")
        self.assertEqual(region.by_code("92", system="bps").name, "Papua Barat Daya")

    def test_national_name_round_trip(self):
        for level, dataset in (("province", "provinces"), ("regency", "regencies")):
            for row in datasets.rows(dataset):
                self.assertEqual(region.resolve(row["name"], level=level).kemendagri, row["id"])

    def test_hierarchy(self):
        item = region.by_code("32.73.01.1001", system="kemendagri")
        path = region.lineage(item)
        self.assertEqual([r.name for r in path], ["Jawa Barat", "Kota Bandung", "Sukasari", "Sukarasa"])
        self.assertEqual(region.resolve("Kel. Sukarasa", level="village", parent=path[2]), item)
        self.assertIn(item, region.children(path[2]))
        self.assertEqual(region.children(item), [])
        self.assertIsNone(item.bps)
        with self.assertRaises(ValueError):
            item.code("bps")
        with self.assertRaises(ValueError):
            region.search("Bandung", level="regency", parent=item)

    def test_village_literal_prefix(self):
        r = region.by_code("1303102004", system="kemendagri")
        self.assertIn(r, region.search(r.name, level="village"))

    def test_invalid_inputs(self):
        for code, system in (("31.7.1", "kemendagri"), ("32.73", "bps"), ("327301", "bps"),
                             ("00", "bps"), ("31", "auto"), (31, "bps")):
            with self.assertRaises(ValueError):
                region.by_code(code, system=system)
        with self.assertRaises(ValueError):
            region.search("", level="village")
        with self.assertRaises(ValueError):
            region.search("Jabar", level="unknown")
        with self.assertRaises(ValueError):
            datasets.load("../private")

    def test_integrity_of_every_level(self):
        ids = set()
        for name, count, size, parent_col in (
            ("provinces", 38, 2, None), ("regencies", 514, 4, "province_id"),
            ("districts", 7285, 6, "regency_id"), ("villages", 83762, 10, "district_id"),
        ):
            found = set()
            for row in datasets.rows(name):
                code = row["id"]
                self.assertTrue(len(code) == size and code.isdigit() and row["name"].strip())
                if parent_col:
                    self.assertIn(row[parent_col], ids)
                    self.assertTrue(code.startswith(row[parent_col]))
                self.assertNotIn(code, found)
                found.add(code)
            self.assertEqual(len(found), count)
            ids = found

    def test_bijection_and_parent_alignment(self):
        x = datasets.load("crosswalk")
        self.assertEqual(len(x), 552)
        for system in ("kemendagri", "bps"):
            self.assertEqual(len({row[system] for row in x}), 552)
        for row in x:
            record = region.by_code(row["kemendagri"], system="kemendagri")
            self.assertEqual(record.bps, row["bps"])
            self.assertEqual(region.by_code(row["bps"], system="bps"), record)
            self.assertEqual(clean.kemendagri_to_bps(record.kemendagri[:2]), record.bps[:2])


class CalendarTests(unittest.TestCase):
    def test_coverage(self):
        for year, expected in ((2026, 17), (2027, 18)):
            self.assertEqual(len(holidays.calendar(year)), expected)
            self.assertEqual(len(holidays.calendar(year, include_leave=True)), expected + 8)
        for value in ("2025-01-01", "2028-01-01"):
            with self.assertRaises(ValueError):
                holidays.is_business_day(value)

    def test_leave(self):
        self.assertTrue(holidays.is_holiday(date(2026, 8, 17)))
        self.assertFalse(holidays.is_holiday("24 Desember 2026"))
        self.assertTrue(holidays.is_holiday("24 Desember 2026", include_leave=True))
        self.assertTrue(holidays.is_holiday("26 Desember 2027"))

    def test_business_days(self):
        self.assertEqual(holidays.business_days("2026-12-21", "2026-12-28"), 4)
        self.assertEqual(holidays.business_days("2026-12-21", "2026-12-28", include_leave=True), 3)
        self.assertEqual(holidays.business_days("2026-12-31", "2027-01-04"), 1)
        with self.assertRaises(ValueError):
            holidays.business_days("2026-12-22", "2026-12-21")


    def test_calendar_empty_and_exclusive_boundary(self):
        self.assertEqual(holidays.business_days("2026-01-01", "2026-01-01"), 0)
        self.assertEqual(holidays.business_days("2027-12-31", "2028-01-01"), 1)
        for left, right in (
            ("2025-01-01", "2025-01-01"),
            ("2028-01-01", "2028-01-01"),
            ("2027-12-31", "2028-01-02"),
            ("2025-12-31", "2026-01-01"),
        ):
            with self.subTest(left=left, right=right), self.assertRaises(ValueError):
                holidays.business_days(left, right)


class GeoTests(unittest.TestCase):
    def test_distances(self):
        self.assertEqual(geo.haversine_km(0, 0, 0, 0), 0)
        self.assertAlmostEqual(geo.haversine_km(0, 179.5, 0, -179.5), 111.195, places=3)
        self.assertTrue(geo.in_indonesia_bbox(-6.2, 106.8))
        self.assertFalse(geo.in_indonesia_bbox(40.7, -74.0))

    def test_bounds(self):
        for value in (92, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                geo.in_indonesia_bbox(value, 115)
