# مشارکت در درست · Contributing to Dorost

<div dir="rtl">

برای گزارش خطا نیازی به نصب ابزار یا ساختن فورک ندارید. [یک گزارش باز کنید](https://github.com/artlesshand/dorost-font/issues/new/choose) و نمونه را به صورت متن بفرستید تا نیم‌فاصله و شکل دقیق حروف حفظ شود. اگر پیشنهاد قلم به جمله بستگی دارد، چند کلمهٔ قبل و بعد را هم بنویسید. گزارش‌ها عمومی‌اند.

برای تغییر سایت یا افزودن آزمون، [مخزن را فورک کنید](https://github.com/artlesshand/dorost-font/fork). برای تغییر قواعد و ساخت هر دو قلم، [راهنمای ساخت](compiler/README.md) را بخوانید. برای هر تغییر، یک نمونهٔ غلط و یک نمونهٔ درست اضافه کنید.

</div>

Issues and pull requests in Persian or English are welcome. For a missed warning, false alarm or wrong suggestion, send a short, copyable example and its correction. Include the edition, style, version, app and OS. Remove private details.

## Preview a fork

[Fork on GitHub](https://github.com/artlesshand/dorost-font/fork), then replace YOUR-USERNAME below. A shallow clone skips the history of large font releases.

```sh
git clone --depth 1 https://github.com/YOUR-USERNAME/dorost-font.git
cd dorost-font
git switch -c improve-example
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the homepage](http://127.0.0.1:8000/) or [the writing playground](http://127.0.0.1:8000/dorost.html#play). No build step is required. Stop the server with Ctrl+C. On Windows, use `py -3` in place of `python3`.

- Edit [index.html](index.html), [dorost.html](dorost.html) or [spelling.html](spelling.html) directly. Shared styles and scripts live in [media](media/).
- Check changes on a narrow and wide screen, including right-to-left text and keyboard navigation.
- For any release file listed in [SHA256SUMS.txt](SHA256SUMS.txt), refresh its entry after editing. Pass only the paths you changed, for example `python3 tests/update_hashes.py index.html`. Review the diff before committing.
- Keep generated downloads, historical scores and license notices intact. Check the applicable [font license](OFL.txt) before distributing modified fonts. It covers the fonts only.

## Build the fonts from source

Follow the [compiler guide](compiler/README.md) for the stable releases. Run the reference comparison before making changes. Edit the [Writing rules](compiler/src/) or [Spelling data](compiler/data/), then rebuild and run `tests/check.py --local` with the compiler environment. Include both a triggering example and a clean control. Describe the origin and license of any new lexical data. Do not commit generated fonts, private messages or review datasets.

For changes that require a new font release, include the proposed regression pair in the pull request description. The default CI suite checks the published downloads, so keep unreleased cases separate until the matching fonts ship.

## Test the released fonts

Use Python 3.11 or newer. The tests read local desktop TTF files, including the two inside the Spelling ZIP. No system font installation is needed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r tests/requirements.txt
.venv/bin/python tests/check.py
```

On Windows use `.venv\Scripts\python.exe` for the last two commands.

To cover an existing behavior, add a pair under `writing` or `spelling` in [tests/examples.json](tests/examples.json). Each row contains a mistake, clean text and expected palette index.

```json
["مینویسم", "می‌نویسم", 1]
```

Use 0 for Arabic characters or spelling, 1 for spacing, 2 for punctuation and 3 for هکسره. Keep one issue per example. If the released font fails your example, [file an issue](https://github.com/artlesshand/dorost-font/issues/new/choose) with the pair.

[The test runner](tests/check.py) shapes both strings with HarfBuzz and checks the set of warning colors in Underline and Highlight. It does not verify the exact position or wording of suggestions, app compatibility or overall accuracy. Include a screenshot for visual issues.

## Submit changes

Commit the relevant files on your branch, then run `git push -u origin improve-example`. Open a pull request against `artlesshand/dorost-font:main`. Describe the change, how you tested it and any related issue. Include before and after screenshots for layout changes.

Pull requests run read-only checks for release checksums and font examples. A fork can preview locally without enabling Pages. To publish your own copy, enable GitHub Actions as the Pages source in your fork and manually run **Publish Dorost** on its main branch. Check links and redistribution permissions before publishing.

## Translate the website

Edit the Persian HTML outside the generated locale blocks and update the corresponding English and Arabic strings in [messages.json](i18n/messages.json). Keep the Persian proofreading examples in their original script. Run `python3 i18n/build.py` to regenerate the localized pages and player scripts, then `python3 tests/locales.py` to check navigation and downloads. Refresh the changed release checksums and commit the generated files alongside the source.
