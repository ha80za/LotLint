"""Local-file validation and data-minimizing reports using the existing validator."""
from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

from .__main__ import Issue, normalized, validate, validate_xlsx


def validate_file(path: Path, *, delimiter: str = ",", sheet: str | None = None,
                  header_row: int = 1, end_row: int | None = None,
                  title_columns: tuple[str, ...] = (),
                  default_currency: str | None = None) -> tuple[int, list[Issue]]:
    """Validate supported inputs without modifying the source or using a network."""
    if header_row < 1 or (end_row is not None and end_row <= header_row):
        raise ValueError("Require 1 <= header row < end row.")
    if delimiter not in (",", ";", "\t"):
        raise ValueError("Choose comma, semicolon or tab as the CSV delimiter.")
    currency = normalized(default_currency).upper() if default_currency else None
    if currency and not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("Default currency must be a three-letter code.")
    options = dict(header_row=header_row, end_row=end_row, title_columns=title_columns,
                   default_currency=currency)
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        return validate_xlsx(path, sheet=sheet or None, **options)
    if suffix == ".csv":
        if sheet:
            raise ValueError("Worksheet selection applies only to XLSX.")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return validate(stream, delimiter, **options)
    raise ValueError("Supported inputs: .csv and .xlsx.")


def make_report(rows: int, issues: list[Issue]) -> dict:
    """Structured report; does not include source filenames or cell values."""
    errors = sum(i.severity == "error" for i in issues)
    return {"rows": rows, "errors": errors, "warnings": len(issues) - errors,
            "issues": [asdict(i) for i in issues]}


def save_report(path: Path, report: dict) -> None:
    """Save a JSON report only to a new path, never overwrite any existing file."""
    if path.suffix.lower() != ".json":
        raise ValueError("Choose a .json report filename.")
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    with path.open("x", encoding="utf-8") as stream:
        stream.write(payload)
