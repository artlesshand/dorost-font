"""Check the released desktop fonts without installing them or rebuilding GSUB."""
import json
import argparse
from pathlib import Path
from zipfile import ZipFile

import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
LOCAL = False


def load_font(edition, style):
    if LOCAL:
        prefix = "Dorost" if edition == "writing" else "DorostSpelling"
        data = (ROOT / "build" / f"{prefix}{style}.ttf").read_bytes()
    elif edition == "writing":
        data = (DIST / f"Dorost{style}.ttf").read_bytes()
    else:
        package = DIST / "Dorost-Spelling-1.300.zip"
        with ZipFile(package) as archive:
            data = archive.read(f"{package.stem}/DorostSpelling{style}.ttf")
    return hb.Font(hb.Face(data))


def warnings(font, text):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.language = "fa"
    hb.shape(font, buffer, {"calt": True})
    colors = set()
    for glyph in buffer.glyph_infos:
        if not glyph.codepoint:
            raise ValueError(f"Missing glyph in {text!r}")
        for layer in font.face.get_glyph_color_layers(glyph.codepoint):
            if layer.color_index != 0xFFFF:  # current text color
                colors.add(layer.color_index)
    return colors


def check(edition, style, pairs):
    font = load_font(edition, style)
    failures = 0
    for mistake, correction, color in pairs:
        for text, expected in [(mistake, {color}), (correction, set())]:
            actual = warnings(font, text)
            if actual != expected:
                print(f"{edition}/{style} {text!r} expected {expected}, got {actual}")
                failures += 1
    print(f"{edition}/{style} — {2 * len(pairs)} checks, {failures} failures")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="test the files in build/")
    LOCAL = parser.parse_args().local
    examples = json.loads((ROOT / "tests/examples.json").read_text(encoding="utf-8"))
    if set(examples) != {"writing", "spelling"} or not all(examples.values()):
        raise ValueError("Include examples for both editions")
    errors = sum(check(edition, style, pairs)
                 for edition, pairs in examples.items()
                 for style in ("Underline", "Highlight"))
    raise SystemExit(bool(errors))
