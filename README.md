# LotLint

Offline, dependency-free CSV catalogue validation for auction operators and developers. Designed for English and Arabic data (including Arabic-Indic and Persian digits). It helps catch issues before imports into auction systems; it does not claim compatibility with any particular vendor.

## Quick start

Requires Python 3.10+.

```sh
python -m lotlint examples/valid.csv
python -m lotlint examples/invalid.csv --format json
python -m lotlint your-catalogue.csv --strict
python -m unittest discover -s tests -v
```

Run from this repository directory. Input CSV should be UTF-8, optionally with BOM. Use `--delimiter ';'` for semicolon-delimited catalogues. Output contains diagnostics rather than exporting or changing customer records. No API, account, telemetry or upload is used.

## Data contract

A lot identifier and title are required. Starting price, low/high estimate and currency columns are optional. Common English aliases and Arabic column labels are supported. Price fields must be non-negative; correctly grouped comma or Arabic thousands separators and dot or Arabic decimal separators are accepted. Lot IDs preserve leading zeros; Arabic-Indic digits normalize for duplicate detection. Case and compatibility normalization are used for ID comparisons.

Validation catches missing/duplicate recognized columns, malformed CSV, inconsistent row width, duplicate identifiers, missing lot/title, malformed prices, inverted estimates and malformed or missing currency. Currency validation checks format only and does not certify that every three-letter string is a real currency.

Exit codes: 0 = no errors, 1 = validation failed (warnings fail too with --strict), 2 = file read/CLI error.

## العربية

أداة محلية لفحص ملفات قوائم المزادات بصيغة CSV قبل الاستيراد. تدعم العناوين العربية والإنجليزية والأرقام العربية والفارسية، وتكتشف التكرار والأخطاء في الأسعار والتقديرات. لا ترفع ملفاتك إلى الإنترنت ولا تعدل الملفات الأصلية.

## Status and limitations

Initial release v0.1.0. The included examples contain synthetic data. No external adoption or official vendor support is claimed. Only CSV is supported; native Excel workbooks, real ISO currency verification, schema mapping and integrations are possible future work if users need them.

## Contributing

Report reproducible issues with synthetic sample data. Never include real customer records, VINs, contact details, access tokens, or private commercial information. Run the unittest suite before proposing changes.

## License status

MIT — see [LICENSE](LICENSE).
