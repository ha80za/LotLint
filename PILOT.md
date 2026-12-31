# Try LotLint with your catalogue

LotLint is an early-stage, MIT-licensed catalogue data checker. We'd like feedback from auction teams, inventory managers and developers who regularly receive spreadsheet catalogues. Participation is optional, and there is no need to send your original data.

## A 10-minute evaluation

1. Install Python 3.10+ with Tk if you want the desktop interface. Download the repository as a ZIP from GitHub and extract it.
2. In the extracted folder, double-click `Start-LotLint.cmd` on Windows or run `python -m lotlint.gui` in a terminal (use `python3` where appropriate).
3. Choose `examples/valid.csv` and check it. Expect no errors or warnings.
4. Choose `examples/invalid.csv`. Review the reported duplicate identifier, invalid prices, reversed estimates and other diagnostics.
5. To try XLSX support, install `python -m pip install ".[excel]"`. Use a **copy** of a catalogue you are authorized to process locally. Adjust header and end row; if a title spans multiple headers, enter them separated by `|`. Choose a default currency only if you know the correct currency.
6. Tell us which checks helped, whether any expected checks were missing, and whether you would try it again. You do not need to share the source file.

Use the [GitHub feedback form](https://github.com/ha80za/LotLint/issues/new?template=pilot-feedback.yml). Do not send client names, contact details, prices, vehicle identifiers, contracts, or real spreadsheets. If you share a diagnostic report, review the row numbers and messages for confidentiality first. For a bug, create a synthetic example that reproduces it.

## تجربة سريعة بالعربية

- نزّل المشروع وفك الضغط وثبّت Python 3.10 أو أحدث مع Tk. افتح `Start-LotLint.cmd` على Windows أو شغّل `python -m lotlint.gui` من مجلد المشروع.
- جرّب الملف التجريبي السليم ثم الملف التجريبي المحتوي على أخطاء.
- لفحص Excel ثبّت الإضافة الاختيارية بالأمر `python -m pip install ".[excel]"`.
- افحص نسخة من ملف مزاد مصرح لك باستخدامه على جهازك فقط؛ اختر صف العناوين، آخر صف للقطع، والعملة إن كانت معروفة.
- شارك ملاحظاتك العامة: هل اكتشف البرنامج مشكلة؟ هل كان سهل الاستخدام؟ وما الفحص الذي ينقصه؟
- لا ترفق بيانات العملاء أو الأسعار أو أرقام الشاصي أو ملفات المزادات الفعلية. استخدم أمثلة اصطناعية في البلاغات.

## Limitations

LotLint validates data formatting only. It does not verify vehicle identity, certify an auction, calculate taxes, or assess market values. Excel requires the optional dependency; the desktop interface needs a graphical display and currently has English labels. The project is seeking real-world feedback; this guide is not evidence of completed external pilots.
