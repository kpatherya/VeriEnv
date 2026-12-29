"""Backend + SDK smoke tests. Run from websites/gharkhoj/backend:
    python -m unittest discover -s tests
Uses a throwaway database, so the seeded gharkhoj.db is not touched."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["GHARKHOJ_DB"] = str(Path(_tmp.name) / "test.db")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "sdk"))

from fastapi.testclient import TestClient  # noqa: E402

from app import seed  # noqa: E402
from app.main import app  # noqa: E402
from app.labels import floor_hi, inr  # noqa: E402
from gharkhoj_sdk import GharKhojClient, GharKhojError  # noqa: E402


def sdk_client() -> GharKhojClient:
    c = GharKhojClient("http://testserver")
    c._http = TestClient(app)
    return c


class GharKhojTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed.main()

    def test_counts(self):
        c = sdk_client()
        cities = c.cities()
        self.assertEqual(len(cities), 6)
        self.assertEqual(sum(x["listing_count"] for x in cities), 240)
        self.assertEqual(c.search_listings()["total"], 240)

    def test_hindi_and_english_search_agree(self):
        c = sdk_client()
        hi = c.search_listings(q="कोरमंगला")["total"]
        self.assertEqual(hi, c.search_listings(q="Koramangala")["total"])
        self.assertEqual(hi, c.search_listings(q="koramangala")["total"])
        # nukta-insensitive: व्हाइटफ़ील्ड typed without the nukta still matches
        self.assertEqual(c.search_listings(q="व्हाइटफ़ील्ड")["total"], c.search_listings(q="व्हाइटफील्ड")["total"])

    def test_two_indira_nagars_are_different_places(self):
        c = sdk_client()
        blr = c.search_listings(locality="bengaluru-indiranagar")["items"]
        lko = c.search_listings(locality="lucknow-indira-nagar")["items"]
        self.assertTrue(blr and lko)
        self.assertTrue(all(x["city"]["slug"] == "bengaluru" for x in blr))
        self.assertTrue(all(x["city"]["slug"] == "lucknow" for x in lko))

    def test_sort_and_filters(self):
        c = sdk_client()
        items = c.search_listings(city="mumbai", sort="rent_asc", page_size=100)["items"]
        rents = [x["rent"] for x in items]
        self.assertEqual(rents, sorted(rents))
        pg = c.search_listings(property_type="pg", pg_for="women", page_size=100)["items"]
        self.assertTrue(all(c.get_listing(x["id"])["pg_for"] == "women" for x in pg))

    def test_auth_shortlist_visit(self):
        c = sdk_client()
        with self.assertRaises(GharKhojError):
            c.shortlist()
        c.login("demo1@gharkhoj.test", "Ghar@2027")
        self.assertEqual(c.shortlist()["total"], 2)
        c.add_to_shortlist(3)
        self.assertEqual(c.shortlist()["total"], 3)
        c.remove_from_shortlist(3)
        v = c.book_visit(7, "2027-01-09", "morning")
        self.assertEqual(v["slot_hi"], "सुबह (9-12)")
        self.assertEqual(c.visits()["total"], 1)
        with self.assertRaises(GharKhojError):
            c.login("demo1@gharkhoj.test", "wrong")

    def test_labels(self):
        self.assertEqual(inr(1250000), "₹12,50,000")
        self.assertEqual(inr(25000), "₹25,000")
        self.assertEqual(inr(500), "₹500")
        self.assertEqual(floor_hi(0, 4), "भूतल (4 में से)")
        self.assertEqual(floor_hi(2, 10), "दूसरी मंज़िल (10 में से)")
        self.assertEqual(floor_hi(7, 10), "7वीं मंज़िल (10 में से)")


if __name__ == "__main__":
    unittest.main()
