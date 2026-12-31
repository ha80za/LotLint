# LotLint

Offline catalogue validation for auction operators and developers. Designed for English and Arabic data (including Arabic-Indic and Persian digits). Catch issues before importing catalogue data into auction systems. No particular vendor compatibility or official certification is claimed.

## Desktop interface (new in 0.3.0)

For users who prefer a graphical interface, download or clone the repository, open a terminal in the project folder, and run:

```sh
python -m lotlint.gui
```

On Windows, with Python 3 installed, you may double-click `Start-LotLint.cmd`. Install the optional Excel dependency first with `python -m pip install ".[excel]"` if you need XLSX. If Tk is unavailable, use the command-line interface below. Browse for your file, choose optional settings, check it, and save a new JSON diagnostics file. Your source file remains unchanged.

**Try it with synthetic examples first:** see [the pilot guide](PILOT.md) for a short trial in English and Arabic.

## Quick start

Requires Python 3.10+. CSV validation uses only the standard library. Optional Excel support requires openpyxl.

```sh
# From the repository directory
python -m lotlint examples/valid.csv
python -m lotlint examples/invalid.csv --format json
python -m lotlint your-catalogue.csv --strict

# Optional XLSX support
python -m pip install ".[excel]"
python -m lotlint sample.xlsx --sheet Inventory --header-row 3 --end-row 25 \
  --title-column Make --title-column Model --title-column Year --format json
```

Use `--delimiter ';'` for semicolon-delimited UTF-8 CSV. Inspect your workbook to set the actual sheet, header row and final lot row; the example row numbers are illustrative. `--title-column` can be repeated to compose a title from multiple columns. Use `--default-currency AED` only if you have confirmed AED is the applicable currency. Diagnostics include source row references and counts, not the underlying titles or prices. No API, account, telemetry or upload is used.

## Data contract

A lot identifier and title are required. Starting price, low/high estimate, highest/winning bid and currency are optional. Common English aliases and Arabic column labels are supported. Prices must be non-negative; correctly grouped comma or Arabic thousands separators and dot or Arabic decimal separators are accepted. Lot IDs preserve leading zeros when the underlying cell contains text; if Excel stores a number, display-only zeros cannot be recovered. Arabic-Indic digits normalize for duplicate detection, along with case and compatibility normalization.

Validation catches missing/duplicate recognized columns, malformed CSV, inconsistent row width, duplicate identifiers, missing lot/title, incomplete mapped titles, malformed prices, inverted estimates and malformed/missing currency. Currency validation checks code format, not membership in the ISO currency registry. XLSX reading uses cached formula values, if present; it does not recalculate spreadsheets. A CSV header row refers to a physical line (use a one-line header).

Exit codes: 0 = no errors, 1 = validation failed (warnings fail too with --strict), 2 = input/CLI error.

## العربية

أداة محلية لفحص قوائم المزادات بصيغة CSV أو Excel (XLSX) قبل الاستيراد. تدعم العناوين العربية والإنجليزية والأرقام العربية والفارسية، وتكتشف التكرار والأخطاء في الأسعار والتقديرات، وتسمح بتحديد الورقة وصف العناوين وتكوين عنوان القطعة من أعمدة متعددة. لا ترفع ملفاتك إلى الإنترنت ولا تعدل الملفات الأصلية.

## Testing

```sh
python -m pip install ".[excel]"
python -m unittest discover -s tests -v
```

The suite creates synthetic XLSX fixtures in temporary directories. No client or third-party datasets are redistributed.

## Status and limitations

Early-stage v0.3.0 preview. The desktop interface currently uses English labels; the validator supports English and Arabic data. The included examples contain synthetic data. No external adoption or official vendor support is claimed. Only UTF-8 CSV and standard XLSX are supported; legacy XLS files, full currency registry validation, and vendor-specific integrations are possible future work if users need them. The tool reports data-format issues; it does not certify auction results, calculate taxes, evaluate bids, or verify valuations.

## Contributing

Report reproducible issues with synthetic sample data. Never include customer records, VINs, contact details, access tokens, or private commercial information. Run the unittest suite before proposing changes.

## License

MIT — see [LICENSE](LICENSE).
