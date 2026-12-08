"""Integrity checks for the published course.

These are the guard rails behind the page's promise that what a reader types is
exactly what ships in the zip. Run them after a build:

    python -m pytest -q _build/test_page.py

CI runs this on every push, so a commit that edits a script without rebuilding
the page — or edits the generated HTML by hand — fails before it reaches Pages.
"""

import html
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / "_build"
COPIES = (
    ROOT / "index.html",
    ROOT / "etl-course" / "course.html",
)


def page():
    """The published page, as a string."""
    return (ROOT / "index.html").read_text(encoding="utf-8")


def test_both_copies_are_identical():
    for path in COPIES:
        assert path.exists(), f"{path} is missing — run ./_build/build_all.sh"
    first = COPIES[0].read_bytes()
    for path in COPIES[1:]:
        assert path.read_bytes() == first, f"{path} has drifted from index.html"


def test_shipped_scripts_appear_verbatim():
    text = html.unescape(page())
    scripts = sorted((ROOT / "etl-course").glob("*.py"))
    assert scripts, "no scripts found in etl-course/"
    for path in scripts:
        assert path.read_text(encoding="utf-8").strip() in text, (
            f"{path.name} no longer appears verbatim in the page — either the "
            f"script changed or the course text did, and the reader would be "
            f"typing code that no longer runs"
        )


def test_zip_matches_the_page():
    archive = ROOT / "etl-course.zip"
    assert archive.exists(), "etl-course.zip is missing — run ./_build/build_all.sh"
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
        assert zf.read("etl-course/course.html") == (
            ROOT / "etl-course" / "course.html"
        ).read_bytes(), "the zip holds a different course.html than the repo"
    for name in (
        "make_data.py",
        "clean_orders.py",
        "pipeline.py",
        "query.py",
        "test_pipeline.py",
        "requirements.txt",
        "README.md",
    ):
        assert f"etl-course/{name}" in names, f"{name} is missing from the zip"


def test_zip_carries_the_licence():
    """MIT requires the notice to travel with the copies people keep."""
    archive = ROOT / "etl-course.zip"
    assert archive.exists(), "etl-course.zip is missing — run ./_build/build_all.sh"
    with zipfile.ZipFile(archive) as zf:
        assert "etl-course/LICENSE" in zf.namelist(), (
            "the zip is the copy a reader keeps, and it has no licence in it"
        )
        assert zf.read("etl-course/LICENSE") == (ROOT / "LICENSE").read_bytes(), (
            "the zip's licence has drifted from LICENSE in the repo root"
        )


def test_print_contents_lists_every_section():
    text = page()
    assert '<nav class="print-toc"' in text, (
        "paper has no table of contents: the header that carries one is hidden in print"
    )
    block = text.split('<nav class="print-toc"', 1)[1].split("</nav>", 1)[0]
    sections = [
        anchor
        for anchor in re.findall(r'<section class="tab" id="([^"]+)"', text)
        if anchor != "tab-map"  # on paper the contents *are* the map
    ]
    assert len(sections) > 5, "the page has no sections"
    for anchor in sections:
        assert f'href="#{anchor}"' in block, f"the printed contents omits {anchor}"
    # the screen has the contents button; printing it as well would be clutter
    assert ".print-toc{display:none}" in text, "the printed contents show on screen"
    assert "counter(pages)" in text, "paper pages carry no page numbers"


def test_version_stamp_is_current():
    version = re.search(
        r'^VERSION = "([0-9.]+)"', (BUILD / "build.py").read_text(), flags=re.M
    ).group(1)
    assert f"Version {version} · built " in page(), (
        "the page was built by an older VERSION than build.py declares"
    )


def test_no_stale_branding_or_editor_markers():
    text = page()
    assert "Freebuff" not in text
    assert "offline edition" not in text.lower()
    for marker in ("[//]:", "[!TIP]", "[!NOTE]", "[!IMPORTANT]", "[!WARNING]"):
        assert marker not in text, f"editor marker {marker} leaked into the page"


def test_head_metadata():
    text = page()
    assert '<html lang="en">' in text
    for needle in (
        'name="viewport"',
        'name="description"',
        'property="og:title"',
        'property="og:description"',
        'name="twitter:card"',
        'rel="icon"',
    ):
        assert needle in text, f"missing from <head>: {needle}"


def test_page_needs_no_network():
    text = page()
    assert "<script" not in text
    assert not re.search(r'src="https?://', text), "external resource referenced"
    assert not re.search(r'<link[^>]+href="https?://', text), "external stylesheet linked"


def test_every_fragment_link_resolves():
    text = page()
    ids = set(re.findall(r'\bid="([^"]+)"', text))
    broken = sorted(
        {
            href[1:]
            for href in re.findall(r'href="(#[^"]+)"', text)
            if href[1:] and href[1:] not in ids
        }
    )
    assert broken == [], f"links to missing anchors: {broken}"


def test_new_sections_are_published():
    text = page()
    for anchor in ('id="tab-plan"', 'id="tab-fix"', 'id="tab-map"'):
        assert anchor in text, f"{anchor} is missing from the page"
    assert "Download the whole course as one zip" in text
    assert "issues/new" in text, "the footer feedback link is gone"


def test_windows_prints_the_same_paths_as_the_page():
    """A reader on Windows must see `data/raw/orders.csv`, not `data\\raw\\orders.csv`.

    The scripts print paths with as_posix() for that reason; a str(Path) would
    print backslashes there and every quoted transcript would be wrong.
    """
    # these three print a path the course also quotes, so each has to print it
    # the way the page shows it on every OS
    for name in ("make_data.py", "pipeline.py", "query.py"):
        source = (ROOT / "etl-course" / name).read_text(encoding="utf-8")
        assert "as_posix()" in source, (
            f"{name} prints a path the Windows way, so a Windows reader's screen "
            f"would not match the page"
        )


def test_there_is_only_one_published_copy():
    """site/ was a second deployment and shipped an outdated 1.0.0."""
    assert not (ROOT / "site").exists(), (
        "site/ is back; GitHub Pages is meant to be the only live copy"
    )


def test_changelog_covers_the_shipped_version():
    changelog = ROOT / "CHANGELOG.md"
    assert changelog.exists(), "CHANGELOG.md is missing"
    version = re.search(
        r'^VERSION = "([0-9.]+)"', (BUILD / "build.py").read_text(), flags=re.M
    ).group(1)
    text = changelog.read_text(encoding="utf-8")
    assert f"## {version} " in text, (
        f"the page says {version} but CHANGELOG.md has no entry for it"
    )
    assert f"Version {version} · built " in page(), "the footer stamp is stale"


def test_every_exercise_links_to_its_sketch():
    text = page()
    linked = set(re.findall(r'href="#answer-(\d+)-(\d+)"', text))
    sketched = set(re.findall(r'id="answer-(\d+)-(\d+)"', text))
    assert len(linked) == 30, f"{len(linked)} exercises link to a sketch, expected 30"
    missing = sorted(linked - sketched)
    assert not missing, f"exercise links with no sketch behind them: {missing}"
    orphaned = sorted(sketched - linked)
    assert not orphaned, f"sketches no exercise points at: {orphaned}"


def test_accessibility_basics():
    text = page()
    assert '<a class="skip" href="#top">' in text, "no way past the contents button"
    assert "prefers-reduced-motion" in text, "smooth scrolling cannot be turned off"
    assert ":focus-visible" in text, "keyboard focus is invisible"
    assert '<pre tabindex="0">' in text, "a scrolling code block is mouse-only"
    # a scroll box a keyboard cannot reach is a WCAG 2.1.1 failure, and neither
    # a scrolled code block nor a scrolled table has a focusable child of its own
    assert text.count('<div class="table-wrap" tabindex="0">') == text.count("<table>")
    # markdown emits bare <th>; a header cell is only a header when it is scoped
    assert "<th>" not in text, "a table header cell has no scope"
