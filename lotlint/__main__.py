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
from typing import TextIO

ALIASES = {
    "lot": ("lot", "lot_id", "lot_number", "lot number", "lotnum", "رقم القطعة", "رقم اللوت"),
    "title": ("title", "name", "عنوان", "العنوان", "اسم القطعة"),
    "start_price": ("start_price", "startprice", "starting bid", "starting price", "سعر البداية"),
    "low_estimate": ("low_estimate", "lowest", "lowestimate", "lowest est", "low est", "low estimate", "التقدير الأدنى"),
    "high_estimate": ("high_estimate", "highest", "highestimate", "high est", "high estimate", "التقدير الأعلى"),
    "currency": ("currency", "عملة", "العملة"),
}
MONEY = {"start_price", "low_estimate", "high_estimate"}
NUM_TRANS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
PRICE_PATTERN = re.compile(r"^[+]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?$", re.ASCII)

def normalized(text: str) -> str:
    return unicodedata.normalize("NFKC", text).translate(NUM_TRANS).strip()

def header_key(text: str) -> str:
    return normalized(text).casefold().replace("_", " ")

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

def validate(stream: TextIO, delimiter: str = ",") -> tuple[int, list[Issue]]:
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    issues: list[Issue] = []
    row_count = 0
    seen: dict[str, int] = {}
    try:
        headings = next(reader, [])
        headings = [h.strip().lstrip("\ufeff") for h in headings]
        mapped: dict[str, int] = {}
        for index, raw in enumerate(headings):
            key = HEADER_LOOKUP.get(header_key(raw))
            if key:
                if key in mapped:
                    issues.append(Issue(1, "DUPLICATE_HEADER", key, "Multiple columns map to the same field."))
                else:
                    mapped[key] = index
        for required in ("lot", "title"):
            if required not in mapped:
                issues.append(Issue(1, "MISSING_HEADER", required, "Required column is absent."))
        if issues:
            return row_count, issues
        for row in reader:
            line = reader.line_num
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
            if not value("title"):
                issues.append(Issue(line, "EMPTY_TITLE", "title", "Title is required."))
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
            currency = normalized(value("currency")).upper()
            if currency and not re.fullmatch(r"[A-Z]{3}", currency):
                issues.append(Issue(line, "CURRENCY_FORMAT", "currency", "Use a three-letter currency code, e.g. AED."))
            if prices and not currency:
                issues.append(Issue(line, "CURRENCY_MISSING", "currency", "Price supplied with no currency.", "warning"))
        if row_count == 0:
            issues.append(Issue(1, "EMPTY_CATALOG", "", "No non-empty data rows found."))
    except csv.Error as exc:
        issues.append(Issue(reader.line_num, "CSV_SYNTAX", "", f"Malformed CSV: {exc}"))
    return row_count, issues

def main() -> int:
    parser = argparse.ArgumentParser(description="Validate auction catalogue CSVs locally; no upload or network access.")
    parser.add_argument("file", type=Path)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--delimiter", choices=(",", ";", "\t"), default=",")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    args = parser.parse_args()
    try:
        with args.file.open(encoding="utf-8-sig", newline="") as stream:
            rows, issues = validate(stream, args.delimiter)
    except (OSError, UnicodeError) as exc:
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
