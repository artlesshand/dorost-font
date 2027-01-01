"""Compile the stable fonts in isolation, never modifying published downloads."""
import argparse
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
OUTPUT = HERE.parent / "build"


def build(edition, work, word):
    source = work / "src"
    dist = work / "dist"
    dist.mkdir()
    shutil.copytree(HERE / "src", source, ignore=shutil.ignore_patterns("__pycache__"))

    def run(script, *args):
        print(f"Building {edition} — {script}", *args, flush=True)
        env = dict(os.environ, DOROST_BASE=edition, PYTHONHASHSEED="0", PYTHONUTF8="1")
        subprocess.run([sys.executable, "-u", script, *args], cwd=source, env=env, check=True)

    if edition == "spelling":
        run("spell_base.py")
        run("highlight.py")
        rules = work / "rules"
        rules.mkdir()
        for name in ("pairs", "phrases"):
            with gzip.open(HERE / "data" / (name + ".gz")) as src, (rules / name).open("wb") as out:
                shutil.copyfileobj(src, out)
        run("spell_build.py", rules)
        run("spell_build.py", rules, "--highlight")
        for path in rules.glob("*.ttf"):
            path.replace(OUTPUT / path.name)
    else:
        run("build.py")
        run("highlight.py")
        if word:
            run("word_edition.py", OUTPUT)
            shutil.copytree(dist / "word", OUTPUT / "word", dirs_exist_ok=True)
        for path in dist.glob("Dorost*.*"):
            path.replace(OUTPUT / path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition", choices=["all", "writing", "spelling"], nargs="?", default="all")
    parser.add_argument("--word", action="store_true", help="also generate four Word for Mac documents")
    args = parser.parse_args()
    if args.word and args.edition != "all":
        parser.error("--word requires both editions")
    if not __debug__ or os.getenv("PYTHONOPTIMIZE"):
        parser.error("Enable Python assertions for build checks")
    OUTPUT.mkdir(exist_ok=True)
    for edition in ("spelling", "writing"):
        if args.edition in ("all", edition):
            with TemporaryDirectory(dir=OUTPUT) as tmp:
                build(edition, Path(tmp), args.word)
    print("Output", OUTPUT)
