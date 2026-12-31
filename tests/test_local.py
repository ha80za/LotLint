import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lotlint.gui import parse_options
from lotlint.local import validate_file, make_report, save_report


class LocalInterfaceTests(unittest.TestCase):
    def test_report_has_no_source_cell_values_or_filename(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "private-name.csv"
            source.write_text("lot,title,start_price\n1,PrivateTitle,33\n1,OtherTitle,19\n", encoding="utf-8")
            original = source.read_bytes()
            report = make_report(*validate_file(source))
            self.assertEqual((report["rows"], report["errors"], report["warnings"]), (2, 1, 2))
            out = Path(folder) / "report.json"
            save_report(out, report)
            self.assertEqual(json.loads(out.read_text()), report)
            for value in ("private-name", "PrivateTitle", "OtherTitle"):
                self.assertNotIn(value, out.read_text())
            self.assertEqual(source.read_bytes(), original)

    def test_report_never_overwrites(self):
        with TemporaryDirectory() as folder:
            out = Path(folder) / "exists.json"
            out.write_text("keep me")
            with self.assertRaises(FileExistsError):
                save_report(out, {})
            self.assertEqual(out.read_text(), "keep me")

    def test_report_rejects_wrong_extension(self):
        with TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                save_report(Path(folder) / "source.csv", {})

    def test_file_and_options_validation(self):
        for path, options in [
            ("a.txt", {}), ("a.csv", {"sheet": "Sheet1"}), ("a.csv", {"header_row": 0}),
            ("a.csv", {"default_currency": "invalid"}), ("a.csv", {"delimiter": ":"}),
        ]:
            with self.subTest(path=path, options=options), self.assertRaises(ValueError):
                validate_file(Path(path), **options)

    def test_gui_option_mapping(self):
        opts = parse_options("3", "5", "Semicolon", "Inventory", "Make | Model | year", " AED ")
        self.assertEqual(opts, {"header_row": 3, "end_row": 5, "delimiter": ";", "sheet": "Inventory",
                                "title_columns": ("Make", "Model", "year"), "default_currency": "AED"})

    def test_gui_invalid_row_ranges(self):
        for start, end in [("abc", ""), ("0", ""), ("3", "3"), ("5", "4"), ("1", "two")]:
            with self.subTest(start=start,end=end), self.assertRaises(ValueError):
                parse_options(start, end, "Comma", "", "", "")

    def test_local_excel_matches_cli_core(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("optional Excel dependency not installed")
        with TemporaryDirectory() as folder:
            source = Path(folder) / "catalogue.xlsx"
            wb = Workbook()
            ws = wb.active
            ws.title = "Inventory"
            ws.append(["Lot", "Make", "Model", "Highest Bid"])
            ws.append(["01", "Example", "Van", 100])
            wb.save(source)
            result = validate_file(source, **parse_options("1", "", "Comma", "Inventory", "Make|Model", "AED"))
            self.assertEqual(result, (1, []))


if __name__ == "__main__":
    unittest.main()
