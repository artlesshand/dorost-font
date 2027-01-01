"""Compare every reconstructed OpenType table with the shipped stable release."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "dist"


def table(font, tag):
    data = font.reader[tag]
    if tag == "head":
        # Ignore only checkSumAdjustment and modified (OpenType longDateTime).
        return data[:8] + data[12:28] + data[36:]
    return data


def compare(name, reference):
    with TTFont(ROOT / "build" / name) as actual, TTFont(reference) as expected:
        tags = set(actual.reader.keys()) | set(expected.reader.keys())
        changed = sorted(tag for tag in tags if tag not in actual.reader
                         or tag not in expected.reader
                         or table(actual, tag) != table(expected, tag))
        print(name, "changed " + ", ".join(changed) if changed else "OK")
        return bool(changed)


if __name__ == "__main__":
    package = RELEASE / "Dorost-Spelling-1.300.zip"
    differences = 0
    with ZipFile(package) as archive:
        for style in ("Underline", "Highlight"):
            for fmt in ("ttf", "woff2"):
                name = f"Dorost{style}.{fmt}"
                differences += compare(name, RELEASE / name)
            name = f"DorostSpelling{style}.ttf"
            differences += compare(name, BytesIO(archive.read(f"{package.stem}/{name}")))
    raise SystemExit(bool(differences))
