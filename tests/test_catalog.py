import io
import unittest
from decimal import Decimal
from lotlint.__main__ import parse_money, validate

class CatalogTests(unittest.TestCase):
    def issues(self, content):
        return validate(io.StringIO(content))[1]

    def test_valid_english(self):
        rows, issues = validate(io.StringIO("Lot Number,Title,Low Estimate,High Estimate,Currency\n001,Desk,100,200,AED\n001A,Chair,20,40,AED\n"))
        self.assertEqual((rows, issues), (2, []))

    def test_valid_arabic(self):
        self.assertEqual(self.issues("رقم القطعة,العنوان,سعر البداية,العملة\n٠٠١,مكتب,١٬٢٥٠٫٥٠,AED\n"), [])

    def test_preserves_leading_zeros_as_distinct(self):
        self.assertEqual(self.issues("lot,title\n01,A\n1,B\n"), [])

    def test_duplicate_cross_script(self):
        self.assertIn("DUPLICATE_LOT", [x.code for x in self.issues("lot,title\n001,A\n٠٠١,B\n")])

    def test_duplicate_header(self):
        self.assertIn("DUPLICATE_HEADER", [x.code for x in self.issues("lot,lotnum,title\n1,1,A\n")])

    def test_missing_header(self):
        self.assertIn("MISSING_HEADER", [x.code for x in self.issues("lot,description\n1,A\n")])

    def test_empty_title(self):
        self.assertIn("EMPTY_TITLE", [x.code for x in self.issues("lot,title\n1,\n")])

    def test_width_mismatch(self):
        self.assertIn("ROW_WIDTH", [x.code for x in self.issues("lot,title\n1,A,extra\n")])

    def test_money_decimal(self):
        self.assertEqual(parse_money("۱٬۲۵۰٫۵۰"), Decimal("1250.50"))

    def test_bad_money(self):
        for bad in ("1,2", "-4", "1.2.3", "1e3", "NaN"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_money(bad)

    def test_estimate_order(self):
        self.assertIn("ESTIMATE_ORDER", [x.code for x in self.issues("lot,title,low_estimate,high_estimate,currency\n1,A,200,100,AED\n")])

    def test_currency_warning(self):
        issues = self.issues("lot,title,start_price\n1,A,10\n")
        self.assertEqual([(x.code, x.severity) for x in issues], [("CURRENCY_MISSING", "warning")])

    def test_malformed_csv(self):
        self.assertIn("CSV_SYNTAX", [x.code for x in self.issues('lot,title\n1,"unfinished\n')])

    def test_empty_catalog(self):
        self.assertIn("EMPTY_CATALOG", [x.code for x in self.issues("lot,title\n")])

if __name__ == "__main__":
    unittest.main()
