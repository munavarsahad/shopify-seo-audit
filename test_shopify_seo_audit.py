import os
import unittest

from shopify_seo_audit import audit_html, valid_hreflang

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    with open(os.path.join(HERE, "fixtures", name), encoding="utf-8") as f:
        return f.read()


class TestAudit(unittest.TestCase):
    def test_good_product_page_has_no_issues(self):
        r = audit_html(load("product-ok.html"), "https://example.ae/en-ae/products/oud-perfume")
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["product_blocks"], 1)
        self.assertIn("ar-AE", r["hreflang_codes"])

    def test_broken_product_page_flags_problems(self):
        r = audit_html(load("product-broken.html"), "https://example.ae/products/oud-perfume")
        text = " | ".join(r["issues"])
        self.assertIn("noindex", text)
        self.assertIn("2 canonical tags", text)
        self.assertIn("Invalid hreflang code 'english-uae'", text)
        self.assertIn("does not reference this page", text)
        self.assertIn("Offer missing price", text)
        self.assertIn("Offer missing priceCurrency", text)
        self.assertIn("Product missing image", text)
        self.assertIn("invalid JSON", text)
        notes = " | ".join(r["notes"])
        self.assertIn("no x-default", notes)
        self.assertIn("missing alt", notes)

    def test_hreflang_codes(self):
        for c in ["en", "en-AE", "ar-AE", "x-default", "zh-Hant", "es-419"]:
            self.assertTrue(valid_hreflang(c), c)
        for c in ["english-uae", "e", "en-UAE1", ""]:
            self.assertFalse(valid_hreflang(c), c)

    def test_missing_basics(self):
        r = audit_html("<html><body>hi</body></html>", "https://example.ae/")
        text = " | ".join(r["issues"])
        self.assertIn("Missing title", text)
        self.assertIn("Missing meta description", text)
        self.assertIn("Missing canonical tag", text)


if __name__ == "__main__":
    unittest.main()
