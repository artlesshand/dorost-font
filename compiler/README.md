# Building Dorost

[فارسی](../README.fa.md) · [English](../README.en.md) · [العربية](../README.ar.md)

The stable builds use only the files in this directory. No installed fonts, training corpora, private repository or network calls are required after dependency installation. The reference files in `dist/` are used only for comparison.

## Quick start

Run these commands from the repository root with 64-bit Python 3.14. Use a machine with several GB of free RAM for Spelling. The five million entries are processed in memory, one style at a time.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r compiler/requirements.txt
.venv/bin/python compiler/build.py
.venv/bin/python tests/check.py --local
.venv/bin/python tests/compare.py
```

On Windows use `py -3.14` for the first command and `.venv\Scripts\python.exe` for each subsequent Python command. Keep assertions enabled. Outputs go to `build/`, which Git ignores.

| Command after Python | Output |
| --- | --- |
| `compiler/build.py writing` | Writing 4.002 in TTF and WOFF2, both styles |
| `compiler/build.py spelling` | Spelling 1.300 in TTF, both styles |
| `compiler/build.py` | All six font files |
| `compiler/build.py --word` | All six files and four Word for Mac examples in `build/word/` |

The separate experimental Windows Spelling 1.312 RC collection has additional rules and depends on unavailable development inputs. This build covers the stable editions. It does not recreate that preview.

On an unmodified fork, enable GitHub Actions and run **Build stable fonts** for the same build and comparison on Linux. The workflow does not publish downloads.

## Change a rule

**Writing.** Start with [rules.json](src/rules.json). Keys are suspect strings and values are corrections. [foundation.py](src/foundation.py) filters these pairs for spacing and assembles punctuation and Arabic letter rules. [lexical380.py](src/lexical380.py) expands spacing patterns. [compact.py](src/compact.py) reads the boundary entries from [edges](src/edges.json), [morphology](src/morphology.json) and [extend](src/extend.json). [hekasre.py](src/hekasre.py) coordinates the ezafe modules. [soft.py](src/soft.py) handles Arabic digits ٤٥٦ and adjacent warning marks.

**Spelling.** The complete ordered 1.300 compiler inputs are compressed with gzip. [pairs.gz](data/pairs.gz) holds 5,251,672 UTF-8 lines, each a suspect spelling and its proposed correction separated by a space. [phrases.gz](data/phrases.gz) holds 165,018 JSON arrays of the form `[phrase, zero_based_word_index, suggestion]`. A dash in the suggestion field means warning only. The numbers count records, including generated forms. They do not measure accuracy or vocabulary size.

To edit either file, decompress it, edit the UTF-8 text, then recompress it. For example, from the repository root on macOS or Linux run the first command, edit the file, then run the second.

```sh
gzip -dc compiler/data/pairs.gz > pairs.txt
gzip -n -6 -c pairs.txt > compiler/data/pairs.gz
```

Keep existing rule order and use supported characters from [spell_build.py](src/spell_build.py). The compiler encodes joined lam-alef as one class and groups rules by their first three classes. Context rules are inserted before isolated forms. For a small contribution, include the changed pairs in your pull request description so reviewers can read them without unpacking a binary diff.

## Verify a change

[check.py](../tests/check.py) checks warning colors on mistakes and the absence of warnings on corrected examples. Add examples to [examples.json](../tests/examples.json) and run with `--local` after building both editions. Without that flag the tests use the published downloads.

[compare.py](../tests/compare.py) compares all six files against the stable releases, table by table. It ignores only the modified timestamp and checksum adjustment in the head table. Run it before editing. Intentional changes will produce differences. Check the affected tables and the rendered result before sharing a build.

## Licenses

- Original compiler code and its documentation are under [MIT](LICENSE).
- The adapted lexical data, including spelling pairs, context records and lexical entries in source files, is under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Credit the sources, indicate changes and share adapted data under the same license. See the [Writing](../NOTICES.txt) and [Spelling](../spelling/NOTICES.txt) notices.
- The supplied base fonts and generated fonts use SIL OFL 1.1. Retain the [Vazirmatn](../OFL.txt) and [Estedad](../Estedad-OFL.txt) notices with redistributed fonts.
