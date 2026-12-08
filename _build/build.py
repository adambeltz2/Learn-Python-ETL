"""Build one self-contained, offline course.html from the Markdown sources."""

import os
import re
from datetime import date
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
MD_DIR = HERE / "md"
OUT = HERE.parent / "etl-course" / "course.html"
ROOT = HERE.parent / "index.html"

# The footer stamp on every copy of the page. Bump VERSION by hand when the
# course changes in a way worth telling a reader about; the date is the day
# the page was built, so a rebuilt page shows when it was rebuilt.
VERSION = "1.2.0"
# The stamp is the day the page is built, but it can be pinned with
# COURSE_BUILD_DATE so a rebuild is byte-identical (CI pins it to the date
# already baked into the page before diffing).
BUILD_DATE = os.environ.get("COURSE_BUILD_DATE") or date.today().isoformat()

TABS = [
    ("start", "Start here", "01_start.md"),
    ("plan", "Your six weeks", "plan.md"),
    ("basics", "1 · Basics", "02_basics.md"),
    ("files", "2 · Files", "03_files.md"),
    ("pandas", "3 · pandas", "04_pandas.md"),
    ("databases", "4 · Databases", "05_databases.md"),
    ("capstone", "5 · Capstone", "06_capstone.md"),
    ("next", "6 · Next steps", "07_next.md"),
    ("fix", "When it breaks", "fix.md"),
    ("reference", "Reference", "08_reference.md"),
]

LABELS = {
    "note": "Note",
    "tip": "Tip",
    "important": "Important",
    "warning": "Warning",
    "caution": "Caution",
}

CSS = """
*,*::before,*::after{box-sizing:border-box}
:root{
  --bg:#fdfcfb;--bg-90:rgba(253,252,251,.93);--fg:#191817;--muted:#6a6660;--line:#e6e1d9;
  --card:#ffffff;--accent:#0b6e5f;--accent-soft:rgba(11,110,95,.075);
  --warn:#a1500b;--warn-soft:rgba(161,80,11,.085);--note:#1d4ed8;--note-soft:rgba(29,78,216,.07);
  --code-bg:#171b22;--code-fg:#e7ecf3;--inline-bg:rgba(11,110,95,.09);--max:47rem;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#121416;--bg-90:rgba(18,20,22,.93);--fg:#e8e5e0;--muted:#a09a91;--line:#2a2e33;
  --card:#191c20;--accent:#5fd0b8;--accent-soft:rgba(95,208,184,.11);
  --warn:#e8a95b;--warn-soft:rgba(232,169,91,.11);--note:#8fb0ff;--note-soft:rgba(143,176,255,.1);
  --code-bg:#0d1015;--code-fg:#dde5ef;--inline-bg:rgba(95,208,184,.14);
}}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
/* a smooth scroll cannot be opted out of if the stylesheet never asks */
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
:focus-visible{outline:2.5px solid var(--accent);outline-offset:2px}
body{margin:0;background:var(--bg);color:var(--fg);
  font:1.0625rem/1.62 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
.wrap{max-width:var(--max);margin:0 auto;padding:0 1.15rem 5rem}
/* the only way past a contents button and 177 code blocks without a mouse */
.skip{position:absolute;left:0;top:0;z-index:30;transform:translateY(-130%);
  background:var(--card);color:var(--fg);padding:.55rem .9rem;border:1px solid var(--line);
  border-radius:0 0 .5rem 0;font-weight:650;text-decoration:none}
.skip:focus{transform:none}

/* header + contents */
.site-header{position:sticky;top:0;z-index:20;background:var(--bg-90);
  backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.bar{max-width:var(--max);margin:0 auto;padding:.5rem 1.15rem;display:flex;
  gap:.75rem;align-items:center;justify-content:space-between}
.brand{font-weight:650;font-size:.95rem;letter-spacing:-.01em;text-decoration:none;color:inherit}
.brand small{display:block;font-weight:400;color:var(--muted);font-size:.7rem;letter-spacing:0}
details.contents>summary{list-style:none;cursor:pointer;padding:.42rem .7rem;border:1px solid var(--line);
  border-radius:.5rem;background:var(--card);font-size:.85rem;font-weight:600}
details.contents>summary::-webkit-details-marker{display:none}
details.contents>summary::before{content:"\\2630  "}
.nav-panel{position:absolute;left:0;right:0;top:100%;background:var(--card);border-bottom:1px solid var(--line);
  max-height:78vh;overflow:auto;padding:.9rem 1.15rem 1.4rem;box-shadow:0 14px 28px rgba(0,0,0,.1)}
.nav-panel ol{list-style:none;margin:0 auto;padding:0;max-width:var(--max)}
.nav-panel>ol>li{margin:.2rem 0}
.nav-panel a{color:inherit;text-decoration:none;display:inline-block;padding:.28rem 0}
.nav-panel>ol>li>a{font-weight:650;color:var(--accent)}
.nav-panel ul{list-style:none;margin:.1rem 0 .6rem;padding-left:.9rem;border-left:2px solid var(--line)}
.nav-panel ul a{color:var(--muted);font-size:.85rem}

/* hero */
.hero{padding:2.4rem 0 1.5rem;border-bottom:1px solid var(--line);margin-bottom:1.6rem}
.eyebrow{margin:0 0 .6rem;font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;
  color:var(--accent);font-weight:700}
.hero h1{font-size:clamp(1.85rem,7vw,2.7rem);line-height:1.08;letter-spacing:-.022em;margin:0}
.hero p{margin:.55rem 0 0;color:var(--muted)}
.hero p.byline{font-size:.8rem;margin-top:.9rem}
.hero p.zip-line{margin-top:1.1rem;font-size:.9rem}
.hero p.zip-line a{font-weight:660}

/* type */
h1,h2,h3,h4{line-height:1.25;letter-spacing:-.012em;scroll-margin-top:4.6rem}
.tab>h1{font-size:1.6rem;margin:2.8rem 0 1rem;padding-top:1.3rem;border-top:1px solid var(--line)}
h2{font-size:1.27rem;margin:2.2rem 0 .65rem}
h3{font-size:1.05rem;margin:1.7rem 0 .45rem}
p{margin:.85rem 0}
a{color:var(--accent);text-underline-offset:2px}
ul,ol{padding-left:1.35rem;margin:.85rem 0}
li{margin:.34rem 0}
li>ul,li>ol{margin:.28rem 0}
strong{font-weight:660}
hr{border:0;border-top:1px solid var(--line);margin:2rem 0}

/* code */
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;font-size:.86em}
:not(pre)>code{background:var(--inline-bg);padding:.12em .34em;border-radius:.28rem;word-break:break-word}
pre{background:var(--code-bg);color:var(--code-fg);padding:.95rem 1rem;border-radius:.6rem;
  overflow-x:auto;margin:1.15rem 0;-webkit-overflow-scrolling:touch}
pre code{background:none;padding:0;font-size:.84rem;line-height:1.55;white-space:pre}

/* tables */
.table-wrap{overflow-x:auto;margin:1.2rem 0;-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{border-bottom:1px solid var(--line);padding:.5rem .6rem;text-align:left;vertical-align:top}
th{background:var(--accent-soft);font-weight:660}
tbody tr:last-child td{border-bottom:0}

/* callouts */
blockquote{margin:1.3rem 0;padding:.7rem .95rem;border-left:3px solid var(--line);
  background:var(--card);border-radius:0 .45rem .45rem 0}
blockquote p{margin:.3rem 0}
blockquote .callout-label{display:block;font-size:.68rem;letter-spacing:.09em;text-transform:uppercase;margin:0 0 .15rem}
.callout-tip{border-left-color:var(--accent);background:var(--accent-soft)}
.callout-tip .callout-label{color:var(--accent)}
.callout-note,.callout-important{border-left-color:var(--note);background:var(--note-soft)}
.callout-note .callout-label,.callout-important .callout-label{color:var(--note)}
.callout-warning,.callout-caution{border-left-color:var(--warn);background:var(--warn-soft)}
.callout-warning .callout-label,.callout-caution .callout-label{color:var(--warn)}

/* figures (inline svg, so they work offline) */
figure.fig{max-width:32rem;margin:1.5rem auto;padding:.85rem .85rem .55rem;background:var(--card);
  border:1px solid var(--line);border-radius:.75rem}
figure.fig svg{display:block;width:100%;height:auto}
figure.fig text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
  font-size:13.2px;fill:var(--fg)}
figure.fig .t{font-size:15px;font-weight:650}
figure.fig .s{font-size:13.2px;fill:var(--muted)}
figure.fig .mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px}
figure.fig .box{fill:var(--card);stroke:var(--line);stroke-width:1.6}
figure.fig .step{fill:var(--accent-soft);stroke:var(--accent);stroke-width:1.6}
figure.fig .bad{fill:var(--warn-soft);stroke:var(--warn);stroke-width:1.6;stroke-dasharray:6 4}
figure.fig .arrow{fill:none;stroke:var(--muted);stroke-width:1.8}
figure.fig .arrowhead{fill:var(--muted)}
figure.fig figcaption{margin:.7rem 0 .2rem;font-size:.8rem;line-height:1.45;color:var(--muted);text-align:center}
@media (prefers-color-scheme:dark){figure.fig{background:#1a1e22}}

/* map of the course */
.map-list{list-style:none;padding:0;margin:1.2rem 0;columns:2;column-gap:2.2rem}
.map-list>li{break-inside:avoid;margin:0 0 1rem}
.map-list>li>a{font-weight:660;text-decoration:none}
.map-list ul{list-style:none;padding-left:.75rem;margin:.25rem 0 0;border-left:2px solid var(--line)}
.map-list ul a{font-size:.85rem;color:var(--muted);text-decoration:none}
@media (max-width:640px){.map-list{columns:1}}
/* the printed contents: the screen has the header button, paper does not */
.print-toc{display:none}

footer{margin-top:3.4rem;padding-top:1.2rem;border-top:1px solid var(--line);color:var(--muted);font-size:.82rem}
footer p{margin:.4rem 0}
footer .build-stamp{margin-top:.9rem;font-size:.78rem;letter-spacing:.02em;font-variant-numeric:tabular-nums}

@media (max-width:520px){body{font-size:1rem}.wrap{padding:0 1rem 4rem}}

/* paper: browsers print on white and drop backgrounds by default, so the page
   forces its own light palette rather than trusting the reader's dark mode */
@media print{
  :root{--bg:#fff;--bg-90:#fff;--fg:#111;--muted:#3d3d3d;--line:#c2c2c2;--card:#fff;
    --accent:#0b5f52;--accent-soft:#eef2f1;--note:#1d3fb0;--note-soft:#eef1fa;
    --warn:#8a4409;--warn-soft:#faf1e8;--code-bg:#f4f4f3;--code-fg:#111;--inline-bg:#eeeeed}
  .site-header,.skip{display:none}
  /* a printed page has no contents button, and the header that carries one is
     hidden above, so the contents become their own first pages */
  .print-toc{display:block;break-before:page;break-after:page}
  .print-toc-title{margin:0 0 1rem;font-size:10pt;font-weight:700;letter-spacing:.12em;
    text-transform:uppercase;color:var(--muted)}
  .print-toc ol{list-style:none;padding:0;margin:0}
  .print-toc>ol>li{margin:.9rem 0 0;break-inside:avoid}
  .print-toc>ol>li>a{font-weight:660}
  .print-toc ul{list-style:none;padding-left:1rem;margin:.2rem 0 0;font-size:10pt}
  .print-toc a{color:var(--fg);text-decoration:none}
  .print-toc ul a{color:var(--muted)}
  body{font-size:11pt}
  .wrap{padding:0}
  a{color:var(--fg)}
  a[href^="http"]::after{content:" (" attr(href) ")";font-size:.85em;color:var(--muted);word-break:break-all}
  footer a[href^="http"]::after{content:""}
  pre{background:var(--code-bg);color:var(--code-fg);white-space:pre-wrap;overflow:visible;
    border:1px solid #c2c2c2;break-inside:avoid}
  /* the screen has a scrolling code box; paper has no scrollbar, so long
     lines have to wrap or they are simply cut off at the right margin */
  pre code{font-size:8.6pt;white-space:pre-wrap;overflow-wrap:break-word}
  .table-wrap{overflow:visible}
  table{font-size:9pt}
  figure.fig,blockquote,tr{break-inside:avoid}
  h2,h3,h4{break-after:avoid}
  p,li{orphans:3;widows:3}
  .tab>h1{break-before:page}
  /* page numbers in the paper footer. Browsers only gained @page margin boxes
     recently (Chrome and Edge 131+); one that does not understand this simply
     prints no footer, which is what it did before. Numbers beside the contents
     entries would need target-counter(), which no browser implements yet. */
  @page{margin:16mm 16mm 20mm;
    @bottom-center{content:counter(page) " / " counter(pages);
      font:9pt/1 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#555}}
}
"""


def load_markdown(filename, drop_header=False):
    text = (MD_DIR / filename).read_text(encoding="utf-8")
    # drop the invisible editor markers
    text = re.sub(r"^\[//\]: # .*$\n?", "", text, flags=re.M)
    if drop_header:
        text = re.sub(r"^# .*\n+", "", text, count=1, flags=re.M)
        text = re.sub(r"^\*As of.*\*\n+", "", text, count=1, flags=re.M)
    return text


def convert(text):
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "sane_lists", "toc", "attr_list"],
        extension_configs={"toc": {"permalink": False}},
    )
    body = md.convert(text)
    return body, md.toc_tokens


def flatten(tokens, level):
    for token in tokens:
        if token["level"] == level:
            yield token
        yield from flatten(token.get("children", []), level)


def fix_html(body):
    # style GitHub-style alerts: > [!TIP] ... -> blockquote.callout
    def alert(match):
        kind = match.group(1).lower()
        return (
            f'<blockquote class="callout callout-{kind}">'
            f'<p><strong class="callout-label">{LABELS[kind]}</strong> '
        )

    body = re.sub(
        r"<blockquote>\s*<p>\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*",
        alert,
        body,
    )
    # a header cell is only a header to a screen reader when it is scoped;
    # markdown never emits the attribute
    body = re.sub(
        r"(<thead>.*?</thead>)",
        lambda match: match.group(1).replace("<th>", '<th scope="col">'),
        body,
        flags=re.S,
    )
    # A code block and a wide table both scroll sideways on a narrow screen. A
    # scrollbar is not a keyboard affordance, so make each box focusable and the
    # arrow keys can reach the part that is cut off (WCAG 2.1.1).
    body = re.sub(r"<pre>", '<pre tabindex="0">', body)
    # let wide tables scroll instead of breaking the layout
    body = re.sub(
        r"<table>(.*?)</table>",
        r'<div class="table-wrap" tabindex="0"><table>\1</table></div>',
        body,
        flags=re.S,
    )
    return body


def build():
    sections = []
    nav = []
    map_groups = []

    for index, (key, label, filename) in enumerate(TABS):
        text = load_markdown(filename, drop_header=(index == 0))
        body, tokens = convert(text)
        body = fix_html(body)
        sections.append(
            f'<section class="tab" id="tab-{key}">\n{body}\n</section>'
        )
        items = "".join(
            f'<li><a href="#{token["id"]}">{token["name"]}</a></li>'
            for token in flatten(tokens, 2)
        )
        nav.append(
            f'<li><a href="#tab-{key}">{label}</a>'
            f'{f"<ul>{items}</ul>" if items else ""}</li>'
        )
        map_groups.append(
            (key, label, [(token["name"], token["id"]) for token in flatten(tokens, 2)])
        )

    # One printable sheet of every heading, built from the same TOC the contents
    # panel uses, so it can never fall out of step with the sections.
    map_parts = []
    for key, label, heads in map_groups:
        sub = "".join(f'<li><a href="#{anchor}">{name}</a></li>' for name, anchor in heads)
        map_parts.append(
            f'<li><a href="#tab-{key}"><strong>{label}</strong></a>'
            + (f"<ul>{sub}</ul>" if sub else "")
            + "</li>"
        )
    map_html = (
        '<section class="tab" id="tab-map">\n'
        "<h1>Map of the course</h1>\n"
        "<p>Every heading on the page and where it leads. Print this one, or use it "
        "when you know the topic but not the part.</p>\n"
        f'<ul class="map-list">{"".join(map_parts)}</ul>\n'
        "</section>"
    )
    nav.append('<li><a href="#tab-map">Map</a></li>')

    # The printed contents, built from the same headings as the screen ones so
    # the two cannot disagree. The map is left out: on paper this is the map.
    print_toc_parts = []
    for key, label, heads in map_groups:
        sub = "".join(f'<li><a href="#{anchor}">{name}</a></li>' for name, anchor in heads)
        print_toc_parts.append(
            f'<li><a href="#tab-{key}">{label}</a>'
            + (f"<ul>{sub}</ul>" if sub else "")
            + "</li>"
        )
    print_toc = (
        '<nav class="print-toc" aria-label="Contents">\n'
        '<p class="print-toc-title">Contents</p>\n'
        f'<ol>{"".join(print_toc_parts)}</ol>\n'
        "</nav>"
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="description" content="A hands-on Python for ETL course for complete beginners. Self-contained, works offline.">
<meta property="og:type" content="article">
<meta property="og:title" content="Python for ETL — a hands-on course">
<meta property="og:description" content="A hands-on Python for ETL course for complete beginners. Self-contained, works offline.">
<meta property="og:url" content="https://adambeltz2.github.io/Learn-Python-ETL/">
<meta name="twitter:card" content="summary">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230b6e5f'/%3E%3Ctext x='32' y='45' font-family='system-ui,sans-serif' font-size='32' font-weight='700' fill='%23ffffff' text-anchor='middle'%3EPy%3C/text%3E%3C/svg%3E">
<title>Python for ETL — a hands-on course</title>
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#top">Skip to the course</a>
<header class="site-header">
  <div class="bar">
    <a class="brand" href="#top">Python for ETL<small>a hands-on course</small></a>
    <details class="contents">
      <summary>Contents</summary>
      <nav class="nav-panel" aria-label="Contents">
        <ol>{"".join(nav)}</ol>
      </nav>
    </details>
  </div>
</header>

<main class="wrap" id="top">
  <div class="hero">
    <p class="eyebrow">Single-file edition</p>
    <h1>Python for ETL</h1>
    <p>a hands-on course for complete beginners</p>
    <p class="byline">As of {BUILD_DATE} · single file, no network needed</p>
    <p class="zip-line"><a href="https://adambeltz2.github.io/Learn-Python-ETL/etl-course.zip">Download the whole course as one zip</a> — this page, the scripts and the tests, to keep or read on a phone.</p>
  </div>

{print_toc}

{chr(10).join(sections)}

{map_html}

  <footer>
    <p><strong>Python for ETL</strong> — everything on this page was run before it was written down
    (Python 3.12, pandas 3.1).</p>
    <p>The companion scripts are in the <code>etl-course</code> folder of the repo —
    <code>make_data.py</code>, <code>clean_orders.py</code>, <code>pipeline.py</code>,
    <code>query.py</code>, <code>test_pipeline.py</code>, <code>requirements.txt</code> —
    and they sit beside <code>course.html</code> inside the zip.</p>
    <p>Stuck, or found a mistake? <a href="https://github.com/adambeltz2/Learn-Python-ETL/issues/new?body=Version%20{VERSION}%20-%20section%3A%20">Open an issue</a>
    with the section, the command you typed, and the exact message.</p>
    <p class="build-stamp">Version {VERSION} · built {BUILD_DATE} ·
    <a href="https://github.com/adambeltz2/Learn-Python-ETL/blob/main/CHANGELOG.md">what changed</a></p>
  </footer>
</main>

</body>
</html>
"""

    OUT.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" because Windows would otherwise write CRLF and every rebuild
    # there would look like a change to git
    OUT.write_text(html, encoding="utf-8", newline="\n")
    # The repo root opens the course directly and the zip ships the same bytes,
    # so both copies are written from one string and cannot drift.
    ROOT.write_text(html, encoding="utf-8", newline="\n")

    # sanity checks
    assert "[//]:" not in html, "editor marker leaked into html"
    assert "[!TIP]" not in html and "[!NOTE]" not in html, "alert marker leaked"
    return html


if __name__ == "__main__":
    html = build()
    print(f"wrote {OUT} ({len(html):,} chars, {OUT.stat().st_size:,} bytes)")
    print("sections:", html.count('<section class="tab"'))
    print("code blocks:", html.count("<pre tabindex"))
    print("tables:", html.count("<table>"))
    print("callouts:", html.count('class="callout callout-'))
    print("figures:", html.count("<figure"))
    print("nav links:", html.count('<li><a href="#'))
