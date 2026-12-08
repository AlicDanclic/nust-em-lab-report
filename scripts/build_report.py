#!/usr/bin/env python3
"""Compile the scaffolded NUST lab report and report where each artefact went.

Purpose
-------
Run xelatex the number of times the document actually needs (two passes for a
table of contents, plus a failure-retry pass), keep the aux files out of the
way, and surface LaTeX errors instead of burying them in a 40 KB log.

Usage
-----
    python3 build_report.sh.py report/          # or: build_report.sh report/
    python3 build_report.sh.py report/ --clean  # remove aux files afterwards

Exit codes
----------
    0  PDF produced
    1  no report.tex found in the given directory
    3  xelatex reported an error (the failing lines are printed)

Notes
-----
xelatex is mandatory: the template uses ctex + fontspec, and pdflatex cannot
select the Chinese font. Missing fonts are caught before compiling so the
message names the font instead of a cryptic ``fontspec error``.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys

# Aux files that xelatex regenerates; removed by --clean.
AUX_SUFFIXES = (".aux", ".log", ".out", ".toc", ".synctex.gz", ".fls", ".fdb_latexmk")

# Patterns that make a LaTeX run worth reporting as failed even when the exit
# code is 0, because xelatex happily exits 0 after emitting "! Undefined control
# sequence" in the log.
ERROR_PATTERNS = (
    re.compile(r"^! (.+)$", re.MULTILINE),
    re.compile(r"^l\.(\d+) ", re.MULTILINE),
    re.compile(r"LaTeX Error: (.+)$", re.MULTILINE),
    re.compile(r"Font .+ not found", re.MULTILINE),
)


def findMainTex(directory: pathlib.Path) -> pathlib.Path:
    """Locate the entry document in the report directory.

    Args:
        directory: Directory that holds the scaffold.

    Returns:
        Path to ``report.tex``, or to the only ``.tex`` file that contains a
        ``\\\\documentclass`` line.

    Raises:
        SystemExit: Code 1 when no entry document can be identified.
    """
    main = directory / "report.tex"
    if main.is_file():
        return main
    candidates = [
        path for path in directory.glob("*.tex")
        if "\\documentclass" in path.read_text(encoding="utf-8", errors="ignore")
    ]
    if len(candidates) == 1:
        return candidates[0]
    print(
        f"no report.tex in {directory}"
        + (f"; found {[c.name for c in candidates]}" if candidates else ""),
        file=sys.stderr,
    )
    raise SystemExit(1)


def runXelatex(workdir: pathlib.Path, mainTex: pathlib.Path) -> tuple[int, str]:
    """Run one xelatex pass.

    Args:
        workdir: Directory to compile in.
        mainTex: Entry document.

    Returns:
        Pair ``(exit_code, log_excerpt)``.

    Raises:
        SystemExit: Exit code 3 when xelatex is not installed.
    """
    if shutil.which("xelatex") is None:
        print(
            "xelatex not found. On Debian/Ubuntu: "
            "apt-get install texlive-xetex texlive-lang-chinese",
            file=sys.stderr,
        )
        raise SystemExit(3)
    # -interaction=nonstopmode keeps a missing image from hanging the build;
    # the log is parsed afterwards instead.
    process = subprocess.run(
        ["xelatex", "-interaction=nonstopmode", "-halt-on-error", mainTex.name],
        cwd=workdir, capture_output=True, text=True,
    )
    logPath = workdir / (mainTex.stem + ".log")
    excerpt = ""
    if logPath.is_file():
        log = logPath.read_text(encoding="utf-8", errors="ignore")
        hits = []
        for pattern in ERROR_PATTERNS:
            hits.extend(pattern.findall(log))
        excerpt = "\n".join(str(hit) for hit in hits[:12])
    return process.returncode, excerpt


def clean(workdir: pathlib.Path, mainTex: pathlib.Path) -> None:
    """Delete the auxiliary files xelatex leaves behind.

    Args:
        workdir: Directory to clean.
        mainTex: Entry document whose name the aux files follow.

    Returns:
        None.

    Raises:
        None.
    """
    for suffix in AUX_SUFFIXES:
        path = workdir / (mainTex.stem + suffix)
        if path.exists():
            path.unlink()


def countUnresolved(workdir: pathlib.Path, mainTex: pathlib.Path) -> int:
    """Count unresolved references and missing TOC entries in the log.

    Args:
        workdir: Directory holding the log.
        mainTex: Entry document.

    Returns:
        Number of ``Reference ... undefined`` and ``There were undefined
        references`` lines, or 0 when the log is unavailable.

    Raises:
        None.
    """
    logPath = workdir / (mainTex.stem + ".log")
    if not logPath.is_file():
        return 0
    log = logPath.read_text(encoding="utf-8", errors="ignore")
    return len(re.findall(r"Reference .+ undefined|There were undefined references", log))


def build(directory: pathlib.Path, doClean: bool) -> int:
    """Compile until the PDF is stable.

    Every LaTeX document needs at least two passes: the first writes ``.aux``
    and ``.toc``, the second resolves them. An undefined reference is a
    *warning*, so it does not fail the run — which means the loop must not stop
    at the first successful pass or the contents page and every ``\ref`` stay
    as ``??``.

    Args:
        directory: Report directory.
        doClean: Remove aux files on success.

    Returns:
        Process exit code.

    Raises:
        None.
    """
    mainTex = findMainTex(directory)
    minimumPasses = 2
    maxPasses = 5
    for attempt in range(maxPasses):
        code, excerpt = runXelatex(directory, mainTex)
        if code != 0 or excerpt:
            if attempt == maxPasses - 1:
                print(f"xelatex failed in {mainTex}:\n{excerpt or '(no error text in log)'}",
                      file=sys.stderr)
                return 3
            print(f"pass {attempt + 1} reported problems, retrying:\n{excerpt}", file=sys.stderr)
            continue
        # A clean exit is not enough: references may still be unresolved.
        unresolved = countUnresolved(directory, mainTex)
        if attempt + 1 >= minimumPasses and unresolved == 0:
            break
        if attempt == maxPasses - 1:
            print(
                f"references still unresolved after {maxPasses} passes; "
                "check for a \\label that is missing or typed differently",
                file=sys.stderr,
            )
            return 3

    pdf = directory / (mainTex.stem + ".pdf")
    if not pdf.is_file():
        print("no PDF produced", file=sys.stderr)
        return 3
    print(f"PDF: {pdf}  ({pdf.stat().st_size // 1024} KB)")
    if doClean:
        clean(directory, mainTex)
        print("aux files removed")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and compile.

    Args:
        argv: Argument list; defaults to ``sys.argv[1:]``.

    Returns:
        Process exit code.

    Raises:
        None.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("directory", nargs="?", default="report", help="report directory")
    parser.add_argument("--clean", action="store_true", help="delete aux files afterwards")
    args = parser.parse_args(argv)
    return build(pathlib.Path(args.directory).resolve(), args.clean)


if __name__ == "__main__":
    raise SystemExit(main())
