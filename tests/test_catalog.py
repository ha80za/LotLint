import io
import unittest
from decimal import Decimal
from lotlint.__main__ import parse_money, validate, validate_xlsx
from pathlib import Path
import tempfile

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

    def test_csv_syntax_after_valid_row_retains_count(self):
        count, issues = validate(io.StringIO('lot,title\n1,valid\n2,"unfinished\n'))
        self.assertEqual(count, 1)
        self.assertIn("CSV_SYNTAX", [x.code for x in issues])

    def test_empty_catalog(self):
        self.assertIn("EMPTY_CATALOG", [x.code for x in self.issues("lot,title\n")])


    def test_non_first_header_and_footer(self):
        text = "Auction inventory\n\nLot,Title\n1,Van\n2,Truck\nTOTAL,\n"
        rows, issues = validate(io.StringIO(text), header_row=3, end_row=5)
        self.assertEqual((rows, issues), (2, []))

    def test_title_mapping_and_bid(self):
        text = "Lot,Make,Model,Year,Highest Bid\n1,Example,Truck,2022,400\n"
        rows, issues = validate(io.StringIO(text), title_columns=("Make","Model","Year"), default_currency="AED")
        self.assertEqual((rows, issues), (1, []))

    def test_partial_title(self):
        text = "Lot,Make,Model,Year\n1,Example,,2022\n"
        _, issues = validate(io.StringIO(text), title_columns=("Make","Model","Year"))
        self.assertEqual([(x.code,x.severity) for x in issues], [("TITLE_PART_MISSING","warning")])

    def test_absent_mapped_title_column(self):
        text = "Lot,Make,Model\n1,Example,Truck\n"
        _, issues = validate(io.StringIO(text), title_columns=("Make","Unknown"))
        self.assertIn("TITLE_COLUMN_MAPPING", [x.code for x in issues])

    def test_default_currency_and_bad_bid(self):
        text = "Lot,Title,Highest Bid\n1,Example,invalid\n"
        _, issues = validate(io.StringIO(text), default_currency="AED")
        self.assertEqual([x.code for x in issues], ["INVALID_PRICE"])

    def test_xlsx_sheet_and_row_mapping(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("optional Excel dependency not installed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"synthetic.xlsx"
            workbook = Workbook()
            workbook.active.title = "Cover"
            sheet = workbook.create_sheet("Inventory")
            sheet.append(["Example catalogue"])
            sheet.append([None])
            sheet.append(["Lot","Make","Model","Year","Highest Bid"])
            sheet.append([1,"Example","Van",2020,100.5])
            sheet.append([2,"Example","Truck",2022,200])
            sheet.append(["Total",None,None,None,300.5])
            workbook.save(path)
            rows, issues = validate_xlsx(path, sheet="Inventory", header_row=3, end_row=5,
                                         title_columns=("Make","Model","Year"), default_currency="AED")
            self.assertEqual((rows, issues), (2, []))

    def test_xlsx_empty_optional_last_cell(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("optional Excel dependency not installed")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"synthetic.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.append(["Lot","Title","Currency"])
            sheet.append([1,"Example",None])
            workbook.save(path)
            self.assertEqual(validate_xlsx(path), (1,[]))

if __name__ == "__main__":
    unittest.main()
