#!/usr/bin/env python3
"""Scaffold a NUST electromagnetic-field lab report from the bundled template.

Purpose
-------
Copy the template, substitute the cover placeholders, and emit either a
single-author or a dual-author cover table. Every value that identifies a
person (name, student id, class) must come from command-line arguments or the
interactive prompt; nothing personal is ever invented.

Usage
-----
    python3 make_report.py OUTDIR --single
    python3 make_report.py OUTDIR --dual
    python3 make_report.py OUTDIR --single --no-prompt \\
        --name 张三 --sid 000000000001 --college 示例学院 \\
        --major 示例专业 --class 0000000000 --course 电磁场与电磁波实验 \\
        --title 电磁场与电磁波实验 --date 2026-12-07

    python3 make_report.py --check      # dry run: print what would be written

Exit codes
----------
    0  scaffold written
    1  bad arguments
    2  a required personal field is missing and prompting is disabled

Notes
-----
* ``--dual`` asks for two sets of name/id; both rows carry both authors, which
  is how the department's dual-author cover is laid out.
* If a CJK font named in ``--cjk-font`` is not installed, the script falls back
  to a font that is, and says so. The LaTeX file is written with the resolved
  name, so compiling does not fail on a missing font.
"""

from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import re
import shutil
import subprocess
import sys

# Placeholders that the LaTeX template carries. A value left as a
# double-underscore token would compile into the PDF verbatim, so every one of
# them is either substituted here or replaced by a visible TODO marker.
COVER_KEYS = (
    "COURSE", "AUTHOR_1", "SID_1", "COLLEGE", "MAJOR", "CLASS", "TITLE",
    "DATE", "DATE_LONG", "AUTHOR_2", "SID_2",
)

# Fonts that are commonly present on a Chinese Windows install versus a Linux
# box. The first match wins; the resolved name is what the .tex receives.
CJK_FALLBACK_CHAIN = (
    "SimSun", "Noto Serif CJK SC", "Source Han Serif SC",
    "FandolSong", "WenQuanYi Zen Hei",
)

# Latin fallbacks for Times New Roman. Liberation Serif is metric-compatible
# with Times New Roman, so a substituted build keeps the same line breaks and
# page count instead of reflowing the whole report.
LATIN_FALLBACK_CHAIN = (
    "Times New Roman", "Liberation Serif", "DejaVu Serif",
    "TeX Gyre Termes", "Nimbus Roman",
)

SECTION_TODO = "__TODO__"

COVER_SINGLE = r"""\begin{tabular}{p{1.7cm}p{0.2cm}p{3.5cm}p{1.7cm}p{0.2cm}p{3.5cm}}
作\ \ 者&\textbf{:}&\ \ \ \ __AUTHOR_1__&学\  \ 号&\textbf{:}&__SID_1__\\\cline{3-3}\cline{6-6}
学\  \ 院&\textbf{:}&\multicolumn{4}{c}{__COLLEGE__}\\\cline{3-6}
专\ \ 业&\textbf{:}&\multicolumn{4}{c}{__MAJOR__}\\\cline{3-6}
班\ \ 级&\textbf{:}&\multicolumn{4}{c}{__CLASS__}\\\cline{3-6}
题 \ \ 目&\textbf{:}&\multicolumn{4}{c}{__TITLE__}\\\cline{3-6}
%教\ \ 师&\textbf{:}&\multicolumn{4}{c}{__TEACHER__} \\ \cline{3-6}
"""

# 双人版照 通信系统实验 模板：两行「成员」，各带自己的学号；不用「合作」行。
COVER_DUAL = r"""\begin{tabular}{p{1.7cm}p{0.2cm}p{3.5cm}p{1.7cm}p{0.2cm}p{3.5cm}}
成\ \ 员&\textbf{:}&\ \ \ \ __AUTHOR_1__&学\  \ 号&\textbf{:}&__SID_1__\\\cline{3-3}\cline{6-6}
成\ \ 员&\textbf{:}&\ \ \ \ __AUTHOR_2__&学\  \ 号&\textbf{:}&__SID_2__\\\cline{3-3}\cline{6-6}
学\  \ 院&\textbf{:}&\multicolumn{4}{c}{__COLLEGE__}\\\cline{3-6}
专\ \ 业&\textbf{:}&\multicolumn{4}{c}{__MAJOR__}\\\cline{3-6}
班\ \ 级&\textbf{:}&\multicolumn{4}{c}{__CLASS__}\\\cline{3-6}
题 \ \ 目&\textbf{:}&\multicolumn{4}{c}{__TITLE__}\\\cline{3-6}
"""


def installedCjkFonts() -> list[str]:
    """Return the CJK font families fontconfig can see.

    Args:
        None.

    Returns:
        Family names, or an empty list when ``fc-list`` is unavailable.

    Raises:
        None.
    """
    try:
        result = subprocess.run(
            ["fc-list", ":lang=zh", "family"], capture_output=True, text=True, timeout=20
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return []
    families: set[str] = set()
    for line in result.stdout.splitlines():
        for part in line.split(","):
            if part.strip():
                families.add(part.strip())
    return sorted(families)


def installedLatinFonts() -> list[str]:
    """Return Latin font families fontconfig can see.

    Args:
        None.

    Returns:
        Family names, or an empty list when ``fc-list`` is unavailable.

    Raises:
        None.
    """
    try:
        result = subprocess.run(
            # ": family" is the correct pattern form; a bare "family" argument is
            # silently ignored and yields empty output.
            ["fc-list", ": family"], capture_output=True, text=True, timeout=20
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return []
    families: set[str] = set()
    for line in result.stdout.splitlines():
        # "path: Family,Family Alias:style=..." — only the middle field is a name.
        segments = line.split(":")
        if len(segments) < 2:
            continue
        for part in segments[1].split(","):
            if part.strip():
                families.add(part.strip())
    return sorted(families)


def resolveLatinFont(requested: str) -> tuple[str, str]:
    """Pick a Latin serif that exists, preferring a metric-compatible one.

    Args:
        requested: Font family the caller asked for.

    Returns:
        Pair ``(resolved_name, note)``, ``note`` empty when no substitution
        happened.

    Raises:
        None.
    """
    available = installedLatinFonts()
    if not available:
        return requested, "fontconfig unavailable; kept the requested font name"
    if requested in available:
        return requested, ""
    for candidate in LATIN_FALLBACK_CHAIN:
        if candidate in available:
            return candidate, (
                f"'{requested}' not installed; using '{candidate}'"
                + (" (metric-compatible with Times New Roman)"
                   if candidate == "Liberation Serif" else "")
            )
    return requested, f"no Latin serif fallback found; kept '{requested}'"


def resolveCjkFont(requested: str) -> tuple[str, str]:
    """Pick a CJK font that actually exists on this machine.

    Args:
        requested: Font family the caller asked for.

    Returns:
        Pair ``(resolved_name, note)``. ``note`` is empty when the requested
        font was found and explains the substitution otherwise.

    Raises:
        None.
    """
    available = installedCjkFonts()
    if not available:
        return requested, "fontconfig unavailable; kept the requested font name"
    if requested in available:
        return requested, ""
    for candidate in CJK_FALLBACK_CHAIN:
        if candidate in available:
            return candidate, f"'{requested}' not installed; using '{candidate}'"
    return available[0], f"'{requested}' not installed; using '{available[0]}'"


def promptValue(label: str, default: str | None = None) -> str:
    """Ask the user for one value.

    Args:
        label: Field name shown in the prompt.
        default: Suggested value, accepted by pressing Enter.

    Returns:
        The entered value, or the default.

    Raises:
        None.
    """
    suffix = f" [{default}]" if default else ""
    answer = input(f"{label}{suffix}: ").strip()
    if answer:
        return answer
    return default or ""


def collectIdentity(args) -> dict[str, str]:
    """Resolve every personal field, prompting only when allowed.

    Args:
        args: Parsed command-line namespace.

    Returns:
        Mapping with keys ``author1``, ``sid1``, ``author2``, ``sid2``,
        ``college``, ``major``, ``class``, ``teacher``.

    Raises:
        SystemExit: Code 2 when a required field is empty and prompting is off.
    """
    fields = {
        "author1": args.name, "sid1": args.sid,
        "author2": args.name2, "sid2": args.sid2,
        "college": args.college, "major": args.major, "class": args.student_class,
        "teacher": args.teacher, "title": args.title,
    }
    required = ["author1", "sid1"]
    if args.dual:
        required += ["author2", "sid2"]

    missing = [key for key in required if not fields.get(key)]
    if missing and args.no_prompt:
        print(
            "missing required fields (pass them on the command line or drop --no-prompt): "
            + ", ".join(missing),
            file=sys.stderr,
        )
        raise SystemExit(2)

    labels = {
        "author1": "第一位作者姓名", "sid1": "第一位作者学号",
        "author2": "第二位作者姓名", "sid2": "第二位作者学号",
        "college": "学院", "major": "专业", "class": "班级",
        "teacher": "任课教师（可选，留空则不显示）",
    }
    # Only ask for fields that version of the report actually uses; single
    # mode has no second author, so prompting for one would be nonsense.
    ask_order = ["author1", "sid1"]
    if args.dual:
        ask_order += ["author2", "sid2"]
    ask_order += ["college", "major", "class"]
    for key in ask_order:
        if not fields.get(key) and not args.no_prompt:
            fields[key] = promptValue(labels[key], fields.get(key))
    if fields["author1"] == fields.get("author2") and args.dual:
        print("the two authors have the same name; check --name and --name2", file=sys.stderr)
    return {k: (v or "") for k, v in fields.items()}


def formatDate(args) -> tuple[str, str]:
    """Return the short and long date strings for the cover.

    Args:
        args: Parsed command-line namespace.

    Returns:
        Pair ``(short, long)``. ``short`` is ISO for the header, ``long`` is
        the Chinese form printed under the table.

    Raises:
        SystemExit: Code 1 when ``--date`` is not an ISO date.
    """
    if args.date:
        try:
            day = dt.date.fromisoformat(args.date)
        except ValueError:
            print(f"--date must be YYYY-MM-DD, got {args.date!r}", file=sys.stderr)
            raise SystemExit(1)
    else:
        day = dt.date.today()
    long = f"{day.year}\\ 年\\ {day.month}月 {day.day}日"
    return day.isoformat(), long


def renderCoverTable(identity: dict[str, str], dual: bool) -> str:
    """Build the LaTeX cover table for the chosen author count.

    Args:
        identity: Resolved personal fields.
        dual: True for the two-author layout.

    Returns:
        LaTeX table source with values substituted.

    Raises:
        None.
    """
    # TITLE and TEACHER live inside the table text, so they must be resolved
    # here: the outer pass only replaces __COVER_TABLE__ itself.
    template = COVER_DUAL if dual else COVER_SINGLE
    values = {
        "TITLE__": identity["title"],
        "TEACHER__": identity["teacher"],
        "AUTHOR_1__": identity["author1"],
        "SID_1__": identity["sid1"],
        "AUTHOR_2__": identity.get("author2", ""),
        "SID_2__": identity.get("sid2", ""),
        "COLLEGE__": identity["college"],
        "MAJOR__": identity["major"],
        "CLASS__": identity["class"],
    }
    for token, value in values.items():
        template = template.replace("__" + token, value)
    return template


def substitute(text: str, mapping: dict[str, str]) -> str:
    """Replace every ``__KEY__`` token, leaving unknown tokens untouched.

    Args:
        text: Source text.
        mapping: Token name (without underscores) to replacement.

    Returns:
        Text with the known tokens replaced.

    Raises:
        None.
    """
    for key, value in mapping.items():
        text = text.replace(f"__{key}__", value)
    return text


def salvageBanner(assetsDir: pathlib.Path, target: pathlib.Path) -> str:
    """Copy the university banner, or leave a placeholder note.

    Args:
        assetsDir: Skill assets directory.
        target: Destination inside the scaffold.

    Returns:
        A note for the operator; empty when the banner was copied.

    Raises:
        None.
    """
    source = assetsDir / "template" / "figures" / "njust-banner.png"
    if source.is_file():
        shutil.copy2(source, target)
        return ""
    print(
        f"note: {source} is missing; replace figures/njust-banner.png with your own "
        "cover image before compiling",
        file=sys.stderr,
    )
    return f"missing banner: {source}"


TITLE_BLOCKS = {
    "numbered": """\\usepackage{titlesec}
\\titleformat{\\section}{\\songti\\zihao{-3}\\bfseries}{\\thesection}{1em}{}
\\titleformat{\\subsection}{\\songti\\zihao{4}\\bfseries}{\\thesubsection}{1em}{}
\\titleformat{\\subsubsection}{\\songti\\zihao{-4}\\bfseries}{\\thesubsubsection}{1em}{}""",
    "centered": """\\usepackage{titlesec}
\\titleformat{\\section}{\\centering\\songti\\zihao{2}\\bfseries}{}{0pt}{}
\\titleformat{\\subsection}{\\songti\\zihao{3}\\bfseries}{\\chinese{subsection}、}{0.5em}{}
\\titleformat{\\subsubsection}{\\songti\\zihao{-4}\\bfseries}{\\arabic{subsection}.\\arabic{subsubsection}}{0.5em}{}
\\titlespacing*{\\section}{0pt}{18pt}{18pt}
\\titlespacing*{\\subsection}{0pt}{12pt}{12pt}
\\titlespacing*{\\subsubsection}{0pt}{6pt}{6pt}""",
}

LABEL_BLOCKS = {
    "dash": """\\renewcommand{\\thetable}{\\thesection{}-\\arabic{table}}
\\renewcommand{\\thefigure}{\\thesection{}-\\arabic{figure}}""",
    "dot": """\\numberwithin{table}{section}
\\numberwithin{figure}{section}""",
}


HEADER_BLOCKS = {
    # 单人：左右页都写作者，右页另行课程名，左页另起写节标题
    "single": """\\fancyhead[LE]{\\songti\\zihao{5}__HEADER_AUTHOR_1__}
\\fancyhead[RO]{\\songti\\zihao{5}__COURSE__}
\\fancyhead[RE]{\\songti\\zihao{5}\\leftmark}
\\fancyhead[LO]{\\songti\\zihao{5}__HEADER_AUTHOR_1__}""",
    # 双人：左页两行都写课程名，两位作者一左一右
    "dual": """\\fancyhead[LO]{\\songti\\zihao{5}__HEADER_AUTHOR_1__}
\\fancyhead[RE]{\\songti\\zihao{5}__HEADER_AUTHOR_2__}
\\fancyhead[RO]{\\songti\\zihao{5}__COURSE__}
\\fancyhead[LE]{\\songti\\zihao{5}__COURSE__}""",
}


def build(args) -> int:
    """Scaffold the report directory.

    Args:
        args: Parsed command-line namespace.

    Returns:
        Process exit code.

    Raises:
        None; failures are reported and mapped to exit codes.
    """
    skillDir = pathlib.Path(__file__).resolve().parent.parent
    templateDir = skillDir / "assets" / "template"
    outDir = pathlib.Path(args.outdir).resolve()

    identity = collectIdentity(args)
    shortDate, longDate = formatDate(args)
    cjkFont, fontNote = resolveCjkFont(args.cjk_font)
    mainFont, latinNote = resolveLatinFont(args.main_font)

    if args.check:
        print(f"would write: {outDir}")
        print(f"  mode      : {'dual' if args.dual else 'single'}")
        print(f"  authors   : {identity['author1']} / {identity.get('author2') or '—'}")
        print(f"  cjk font  : {cjkFont}" + (f"  ({fontNote})" if fontNote else ""))
        print(f"  latin font: {mainFont}" + (f"  ({latinNote})" if latinNote else ""))
        print(f"  date      : {shortDate} → {longDate}")
        print(f"  title     : {args.title_style}")
        print(f"  labels    : {args.label_style}")
        return 0

    outDir.mkdir(parents=True, exist_ok=True)
    (outDir / "figures").mkdir(exist_ok=True)

    coverTable = renderCoverTable(identity, args.dual)
    # Header shows every author so the second group member is credited on
    # every spread; a single-author report collapses to one "id name" pair.
    headerAuthors = f"{identity['sid1']} {identity['author1']}"
    if args.dual and identity.get("author2"):
        headerAuthors += f"　{identity['sid2']} {identity['author2']}"
    mapping = {
        "HEADER_BLOCK": HEADER_BLOCKS["dual" if args.dual else "single"],
        "TITLE_BLOCK": TITLE_BLOCKS[args.title_style],
        "LABEL_BLOCK": LABEL_BLOCKS[args.label_style],
        "COURSE": args.course,
        "TITLE": args.title,
        "AUTHOR_1": identity["author1"],
        "SID_1": identity["sid1"],
        "AUTHOR_2": identity.get("author2", ""),
        "SID_2": identity.get("sid2", ""),
        "COLLEGE": identity["college"],
        "MAJOR": identity["major"],
        "CLASS": identity["class"],
        "TEACHER": identity["teacher"],
        "DATE": shortDate,
        "DATE_LONG": longDate,
        "CJK_FONT": cjkFont,
        "MAIN_FONT": mainFont,
        "COVER_TABLE": coverTable,
        "HEADER_AUTHOR_1": f"{identity['sid1']} {identity['author1']}",
        "HEADER_AUTHOR_2": (
            f"{identity['sid2']} {identity['author2']}" if args.dual and identity.get("author2") else ""
        ),
        "SECTION_TITLE": args.section_title,
    }

    for name in ("preamble.tex", "cover.tex", "report.tex", "section.tex"):
        source = templateDir / name
        target = outDir / name
        target.write_text(substitute(source.read_text(encoding="utf-8"), mapping), encoding="utf-8")

    note = salvageBanner(skillDir / "assets", outDir / "figures" / "njust-banner.png")
    if fontNote:
        print(f"note: {fontNote}", file=sys.stderr)
    if latinNote:
        print(f"note: {latinNote}", file=sys.stderr)
    if note:
        print(f"note: {note}", file=sys.stderr)

    print(f"scaffolded {outDir}")
    print("next: write the eight subsections in section.tex, then run: python3 scripts/build_report.py <outdir>")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and dispatch.

    Args:
        argv: Argument list; defaults to ``sys.argv[1:]``.

    Returns:
        Process exit code.

    Raises:
        None.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("outdir", nargs="?", default="report", help="output directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--single", action="store_true", help="one author (default)")
    mode.add_argument("--dual", action="store_true", help="two authors")
    parser.add_argument("--name", default=None, help="first author name")
    parser.add_argument("--sid", default=None, help="first author student id")
    parser.add_argument("--name2", default=None, help="second author name")
    parser.add_argument("--sid2", default=None, help="second author student id")
    parser.add_argument("--college", default=None, help="college / school")
    parser.add_argument("--major", default=None, help="major")
    parser.add_argument("--class", dest="student_class", default=None, help="class code")
    parser.add_argument("--teacher", default="", help="teacher (optional)")
    parser.add_argument("--course", default="电磁场与电磁波实验", help="course name")
    parser.add_argument("--title", default="电磁场与电磁波实验", help="report title")
    parser.add_argument("--date", default=None, help="submit date, YYYY-MM-DD")
    parser.add_argument("--cjk-font", default="SimSun", help="CJK font family")
    parser.add_argument("--main-font", default="Times New Roman", help="Latin main font")
    parser.add_argument(
        "--section-title",
        default="实验一",
        help="first experiment heading in section.tex",
    )
    parser.add_argument(
        "--title-style",
        choices=sorted(TITLE_BLOCKS),
        default="centered",
        help="section heading style: centered (no number) or numbered (left, with number)",
    )
    parser.add_argument(
        "--label-style",
        choices=sorted(LABEL_BLOCKS),
        default="dash",
        help="figure/table numbering: dash (1-1) or dot (1.1)",
    )
    parser.add_argument("--no-prompt", action="store_true", help="fail instead of asking")
    parser.add_argument("--check", action="store_true", help="dry run")
    args = parser.parse_args(argv)
    return build(args)


if __name__ == "__main__":
    raise SystemExit(main())
