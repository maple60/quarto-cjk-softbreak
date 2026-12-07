"""Check cjk-softbreak.lua against Pandoc's own east_asian_line_breaks.

Pandoc implements the same rule as a markdown reader extension. Quarto
cannot use it, but as an implementation it is the reference. So the same
input goes through both paths and the HTML is compared byte for byte:

    reference: pandoc -f markdown+east_asian_line_breaks -t html
    filter:    pandoc -f markdown                        -t html \
                   --lua-filter=cjk-softbreak.lua

Usage:
    python test/compare_with_pandoc.py                 # the fixtures here
    python test/compare_with_pandoc.py path/to/a/repo  # plus every .qmd there

Pandoc is taken from Quarto's bundled copy when Quarto is on PATH, since
that is the one Quarto itself runs. Override with the PANDOC variable.
"""

import difflib
import io
import os
import shutil
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILTER = os.path.join(ROOT, "_extensions", "cjk-softbreak", "cjk-softbreak.lua")
HANGUL = os.path.join(HERE, "cases-hangul.md")


def find_pandoc():
    env = os.environ.get("PANDOC")
    if env and os.path.exists(env):
        return env
    quarto = shutil.which("quarto")
    if quarto:
        qbin = os.path.dirname(os.path.realpath(quarto))
        for rel in (
            "tools/pandoc.exe",
            "tools/pandoc",
            "tools/x86_64/pandoc",
            "tools/aarch64/pandoc",
        ):
            p = os.path.join(qbin, rel)
            if os.path.exists(p):
                return p
    p = shutil.which("pandoc")
    if p:
        return p
    sys.exit("pandoc not found. Set the PANDOC environment variable.")


PANDOC = find_pandoc()


def run(args, path):
    r = subprocess.run([PANDOC] + args + ["-t", "html", path], capture_output=True)
    if r.returncode != 0:
        return None, r.stderr.decode("utf-8", "replace")
    return r.stdout.decode("utf-8"), None


def reference(path):
    return run(["-f", "markdown+east_asian_line_breaks"], path)


def filtered(path):
    return run(["-f", "markdown", "--lua-filter=" + FILTER], path)


def collect(argv):
    """The fixtures, plus any .qmd / .md found under the given paths."""
    files = [os.path.join(HERE, "cases.md")]
    for arg in argv:
        if os.path.isfile(arg):
            files.append(arg)
            continue
        for dirpath, dirnames, filenames in os.walk(arg):
            dirnames[:] = [
                d for d in dirnames if not d.startswith((".", "_")) and d != "renv"
            ]
            for name in sorted(filenames):
                if name.endswith((".qmd", ".md")):
                    files.append(os.path.join(dirpath, name))
    return files


def check_hangul():
    """A deliberate difference from Pandoc, so it gets its own check.

    The rule is "both sides F / W / H **and neither side Hangul**".
    Pandoc leaves out the second half and joins Korean words, which is
    wrong: Korean separates words with spaces. This filter keeps them.
    """
    ref, _ = reference(HANGUL)
    got, _ = filtered(HANGUL)
    ok = True
    if "단어 사이는" not in got:
        print("FAIL  a break between two Hangul syllables was removed")
        ok = False
    if "漢字의 경계" not in got:
        print("FAIL  a break between Han and Hangul was removed")
        ok = False
    if ref == got:
        print("NOTE  Pandoc may have been fixed; revisit this divergence")
    elif ok:
        print("ok    cases-hangul.md (differs from Pandoc on purpose)")
    return ok


def main(argv):
    print("pandoc: %s" % PANDOC)
    ver = subprocess.run([PANDOC, "--version"], capture_output=True)
    print(ver.stdout.decode().splitlines()[0])
    print()

    files = collect(argv)
    failed = []
    for path in files:
        rel = os.path.relpath(path)
        want, err1 = reference(path)
        got, err2 = filtered(path)
        if err1 or err2:
            print("ERR   %s\n      %s" % (rel, (err1 or err2).strip()[:300]))
            failed.append(rel)
            continue
        if want == got:
            print("ok    %s" % rel)
            continue
        failed.append(rel)
        print("FAIL  %s" % rel)
        diff = list(
            difflib.unified_diff(
                want.split("\n"),
                got.split("\n"),
                fromfile="pandoc",
                tofile="filter",
                lineterm="",
                n=0,
            )
        )
        for line in diff[:40]:
            print("      " + line)
        if len(diff) > 40:
            print("      ... %d more lines" % (len(diff) - 40))

    if not check_hangul():
        failed.append("cases-hangul.md")

    print()
    if failed:
        print("%d failed: %s" % (len(failed), ", ".join(failed)))
        return 1
    print("%d files identical (Hangul excepted)" % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
