from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable, TextIO
from zipfile import BadZipFile

ALIASES = {
    "lot": ("lot", "lot_id", "lot_number", "lot number", "lotnum", "رقم القطعة", "رقم اللوت"),
    "title": ("title", "name", "عنوان", "العنوان", "اسم القطعة"),
    "start_price": ("start_price", "startprice", "starting bid", "starting price", "سعر البداية"),
    "low_estimate": ("low_estimate", "lowest", "lowestimate", "lowest est", "low est", "low estimate", "التقدير الأدنى"),
    "high_estimate": ("high_estimate", "highest", "highestimate", "high est", "high estimate", "التقدير الأعلى"),
    "bid_price": ("bid_price", "winning bid", "highest bid", "highest individual bid", "أعلى مزايدة"),
    "currency": ("currency", "عملة", "العملة"),
}
MONEY = {"start_price", "low_estimate", "high_estimate", "bid_price"}
NUM_TRANS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
PRICE_PATTERN = re.compile(r"^[+]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$", re.ASCII)


def normalized(text: str) -> str:
    return unicodedata.normalize("NFKC", text).translate(NUM_TRANS).strip()


def header_key(text: str) -> str:
    return " ".join(normalized(text).casefold().replace("_", " ").split())


HEADER_LOOKUP = {header_key(alias): key for key, aliases in ALIASES.items() for alias in aliases}


@dataclass
class Issue:
    line: int
    code: str
    field: str
    message: str
    severity: str = "error"


def parse_money(value: str) -> Decimal:
    text = normalized(value).replace("٬", ",").replace("٫", ".")
    if not PRICE_PATTERN.fullmatch(text):
        raise ValueError("Expected a non-negative decimal with optional correctly grouped thousands.")
    try:
        return Decimal(text.replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError("Invalid decimal.") from exc


def check_rows(numbered_rows: Iterable[tuple[int, list[str]]], *,
               header_row: int = 1, end_row: int | None = None,
               title_columns: tuple[str, ...] = (),
               default_currency: str | None = None) -> tuple[int, list[Issue]]:
    """Validate numbered source rows without persisting or revealing cell contents."""
    issues: list[Issue] = []
    row_count = 0
    seen: dict[str, int] = {}
    headings: list[str] | None = None
    mapped: dict[str, int] = {}
    title_indices: list[int] = []
    if header_row < 1 or (end_row is not None and end_row <= header_row):
        return 0, [Issue(header_row, "INVALID_ROW_RANGE", "", "Require 1 <= header row < end row.")]

    for line, row in numbered_rows:
        if line < header_row:
            continue
        if end_row is not None and line > end_row:
            break
        if headings is None:
            if line != header_row:
                return 0, [Issue(header_row, "MISSING_HEADER", "", "Header row not found at the selected line.")]
            headings = [h.strip().lstrip("\ufeff") for h in row]
            for index, raw in enumerate(headings):
                key = HEADER_LOOKUP.get(header_key(raw))
                if key:
                    if key in mapped:
                        issues.append(Issue(line, "DUPLICATE_HEADER", key, "Multiple columns map to the same field."))
                    else:
                        mapped[key] = index
            if "lot" not in mapped:
                issues.append(Issue(line, "MISSING_HEADER", "lot", "Required lot column is absent."))
            if title_columns:
                for column in title_columns:
                    matches = [i for i, v in enumerate(headings) if header_key(v) == header_key(column)]
                    if len(matches) != 1:
                        issues.append(Issue(line, "TITLE_COLUMN_MAPPING", "title",
                                            "Each chosen title column must match exactly one source header."))
                    else:
                        title_indices.append(matches[0])
            elif "title" in mapped:
                title_indices = [mapped["title"]]
            else:
                issues.append(Issue(line, "MISSING_HEADER", "title",
                                    "Required title column is absent; choose one or more title columns."))
            if issues:
                return row_count, issues
            continue

        if not any(field.strip() for field in row):
            continue
        row_count += 1
        if len(row) != len(headings):
            issues.append(Issue(line, "ROW_WIDTH", "", f"Expected {len(headings)} cells, found {len(row)}."))
            continue

        def value(field: str) -> str:
            return row[mapped[field]].strip() if field in mapped else ""

        lot_id = normalized(value("lot")).casefold()
        if not lot_id:
            issues.append(Issue(line, "EMPTY_LOT", "lot", "Lot identifier is required."))
        elif lot_id in seen:
            issues.append(Issue(line, "DUPLICATE_LOT", "lot", f"Identifier also appears on line {seen[lot_id]}."))
        else:
            seen[lot_id] = line

        title_parts = [row[i].strip() for i in title_indices]
        if not any(title_parts):
            issues.append(Issue(line, "EMPTY_TITLE", "title", "Title is required."))
        elif not all(title_parts):
            issues.append(Issue(line, "TITLE_PART_MISSING", "title", "One or more selected title components are missing.", "warning"))

        prices = {}
        for field in sorted(MONEY):
            raw = value(field)
            if not raw:
                continue
            try:
                prices[field] = parse_money(raw)
            except ValueError as exc:
                issues.append(Issue(line, "INVALID_PRICE", field, str(exc)))
        lo = prices.get("low_estimate")
        hi = prices.get("high_estimate")
        if lo is not None and hi is not None and lo > hi:
            issues.append(Issue(line, "ESTIMATE_ORDER", "high_estimate", "High estimate is below low estimate."))
        currency = normalized(value("currency")).upper() or (default_currency or "")
        if currency and not re.fullmatch(r"[A-Z]{3}", currency):
            issues.append(Issue(line, "CURRENCY_FORMAT", "currency", "Use a three-letter currency code, e.g. AED."))
        if prices and not currency:
            issues.append(Issue(line, "CURRENCY_MISSING", "currency", "Price supplied with no currency.", "warning"))

    if headings is None:
        issues.append(Issue(header_row, "MISSING_HEADER", "", "Header row not found."))
    elif row_count == 0:
        issues.append(Issue(header_row, "EMPTY_CATALOG", "", "No non-empty data rows found."))
    return row_count, issues


def validate(stream: TextIO, delimiter: str = ",", **kwargs) -> tuple[int, list[Issue]]:
    reader = csv.reader(stream, delimiter=delimiter, strict=True)

    parse_issues: list[Issue] = []

    def numbered_rows():
        try:
            for row in reader:
                yield reader.line_num, row
        except csv.Error as exc:
            parse_issues.append(Issue(reader.line_num, "CSV_SYNTAX", "", f"Malformed CSV: {exc}"))

    count, issues = check_rows(numbered_rows(), **kwargs)
    return count, issues + parse_issues


def validate_xlsx(path: Path, *, sheet: str | None = None, **kwargs) -> tuple[int, list[Issue]]:
    try:
        import openpyxl
    except ImportError as exc:
        raise RuntimeError("Excel support requires the optional dependency: pip install '.[excel]'") from exc
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_links=False)
    try:
        worksheet = workbook[sheet] if sheet else workbook.active
        # Some exporters omit or understate worksheet dimensions.
        worksheet.reset_dimensions()
        def cell_text(value) -> str:
            if value is None:
                return ""
            if isinstance(value, float):
                return format(Decimal(str(value)), "f")
            return str(value)
        rows = ((i, [cell_text(v) for v in row])
                for i, row in enumerate(worksheet.iter_rows(values_only=True), 1))
        # Streaming Excel rows can omit trailing empty cells. Normalize each data row
        # to the header width, but preserve any additional non-empty cells for diagnostics.
        def padded_rows():
            width = None
            for i, row in rows:
                while row and not row[-1].strip():
                    row.pop()
                if i == kwargs.get("header_row", 1):
                    width = len(row)
                elif width is not None and len(row) < width:
                    row += [""] * (width - len(row))
                yield i, row
        return check_rows(padded_rows(), **kwargs)
    finally:
        workbook.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate auction catalogue CSV/XLSX files locally; no upload or network access.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--delimiter", choices=(",", ";", "\t"), default=",")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument("--header-row", type=int, default=1, help="1-based header row/CSV physical line.")
    parser.add_argument("--end-row", type=int, help="Last source row to validate, inclusive (exclude footers).")
    parser.add_argument("--sheet", help="Excel worksheet name; defaults to the active sheet.")
    parser.add_argument("--title-column", action="append", default=[], help="Source header used to build the title; may be repeated.")
    parser.add_argument("--default-currency", help="Currency to use only when the input has no currency value; choose explicitly.")
    args = parser.parse_args()
    if args.header_row < 1 or (args.end_row is not None and args.end_row <= args.header_row):
        parser.error("requires 1 <= --header-row < --end-row")
    default_currency = normalized(args.default_currency).upper() if args.default_currency else None
    if default_currency and not re.fullmatch(r"[A-Z]{3}", default_currency):
        parser.error("--default-currency must be a three-letter code")
    options = dict(header_row=args.header_row, end_row=args.end_row,
                   title_columns=tuple(args.title_column), default_currency=default_currency)
    try:
        if args.file.suffix.lower() == ".xlsx":
            rows, issues = validate_xlsx(args.file, sheet=args.sheet, **options)
        elif args.file.suffix.lower() == ".csv":
            if args.sheet:
                parser.error("--sheet applies to XLSX files only")
            with args.file.open(encoding="utf-8-sig", newline="") as stream:
                rows, issues = validate(stream, args.delimiter, **options)
        else:
            parser.error("supported inputs: .csv and .xlsx")
    except (OSError, UnicodeError, BadZipFile, ValueError, KeyError, RuntimeError) as exc:
        print(f"Cannot read input: {exc}", file=sys.stderr)
        return 2

    errors = sum(i.severity == "error" for i in issues)
    warnings = len(issues) - errors
    if args.format == "json":
        print(json.dumps({"rows": rows, "errors": errors, "warnings": warnings,
                          "issues": [asdict(i) for i in issues]}, ensure_ascii=False, indent=2))
    else:
        for i in issues:
            print(f"Line {i.line}: {i.severity.upper()} {i.code} [{i.field}] — {i.message}")
        print(f"Rows: {rows}; errors: {errors}; warnings: {warnings}")
    return int(bool(errors or (args.strict and warnings)))


if __name__ == "__main__":
    raise SystemExit(main())
