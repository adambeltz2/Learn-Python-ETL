# Backlog

Where this site is going, in value order. `Shipped` means it is on the published
page as of the version named; `Partly` means the mechanism exists but a person has
to flip a setting; `Open` means not started.

| # | Item | Why it matters | Status |
| --- | --- | --- | --- |
| 1 | Drift guard: tests that the page's code blocks match the shipped scripts, and that every copy is identical | The course promises "the file you type is the file that runs". Nothing enforced it before; a single edit to a `.py` or a fence silently breaks a beginner's run | **Shipped** — `_build/test_page.py`, run by CI on every push |
| 2 | Troubleshooting appendix for everything *after* setup | Setup errors were covered; the pandas, SQLite and pipeline failures were not, and those are where people stop | **Shipped** — "When it breaks" |
| 3 | A week-by-week schedule with checkpoints | The intro promised six weeks but gave no sittings and no way to tell whether you were on track | **Shipped** — "Your six weeks" |
| 4 | `LICENSE` file | No licence meant default copyright, which contradicted the README's "free to use" | **Shipped** — MIT |
| 5 | Build and publish Pages from CI instead of committing four copies | Removes the whole class of drift between generated copies | **Partly** — `.github/workflows/pages.yml` builds once and deploys an artifact, but it is manual: repo Settings → Pages → Source must be "GitHub Actions" first, and the committed copies must then be deleted. Both need the repo owner; deleting the copies before that flip would take the live page down |
| 6 | Favicon and link-preview metadata | The URL was shared with a blank tab and a bare unfurl | **Shipped** — inline SVG favicon (still zero network requests) plus Open Graph tags |
| 7 | A feedback path in the footer | Without one there is no signal about where readers stall | **Shipped** — footer link opens a prefilled issue |
| 8 | Decide the Doc artifact's fate | It had become a fork of the course: same title, different content | **Decided** — it is now labelled a snapshot and the page is authoritative; see the Doc's first paragraph |
| 9 | A printable "map of the course" | A 186 KB page with no JavaScript has no search, so finding a topic is Ctrl+F guesswork | **Shipped** — generated from the same TOC the Contents panel uses |

## Also worth doing, not yet

| Item | Why | Status |
| --- | --- | --- |
| Pin `markdown` for the build | An unpinned formatter could reflow all 164 code blocks | **Shipped** — `_build/requirements.txt` pins `markdown==3.11.4` |
| Remove `site/` | The Freebuff deployment is offline; dead config invites a stale redeploy | **Shipped** — 1.0.6; the build writes two copies, and a test fails if the folder returns |
| `CHANGELOG.md` | A reader who saved 1.0.1 cannot tell what 1.0.4 fixed | **Shipped** — 1.0.6; the footer version links to it |
| Accessibility sweep | Figures to name, muted text to check against AA, keyboard reachability of the page's scroll boxes | **Shipped** — 1.0.6; skip link, focus ring, reduced motion, focusable code blocks and table wrappers, scoped `th`. Figures already had `role="img"` and labels; muted text is 5.6:1 light / 6.6:1 dark. A manual screen-reader pass is still worth doing by ear |
| Old repo `Learning-Python-ETL` | Still exists and still 404s; archive it or point it here | Open — needs repo settings |
| A project area of three briefs | Part 5 gives one model answer, and the exercises are snippets rather than programs, so a reader who wants a second attempt has only the extension list in 5.7. freeCodeCamp's new Python course is built this way: three terminal programs of rising difficulty, each called portfolio-ready. The transferable part is the brief and the "done when" list, not the video editor | Note — a reference note for the author, not scheduled work. If it is ever built: three briefs under Part 6, which are the reader's own CSV, a reconciler for two files that should agree, and a scheduled load run twice to prove the second run changes nothing. Each would ship data, a model answer and a local `pytest` file, because the page cannot run code; progress stays a printed tick-box list. An in-page Python editor is out: a WebAssembly runtime plus JavaScript breaks the zero-request, offline promise |

## Raised by the 1.0.6 review

The first two shipped in 1.1.0; the rest are not started.

| Item | Why | Status |
| --- | --- | --- |
| Test the transcripts, not just the scripts | 37 `text` blocks quote what the scripts print, including the three checkpoints. A changed log line leaves the page quoting an output no reader will see, and the current guard cannot catch it | **Shipped** — 1.1.0; `_build/test_transcripts.py` runs the scripts and compares the three checkpoints, the `7 passed` count and every quoted reject-rate error |
| Answer the other 18 exercises | 30 exercises, 12 sketches, and the labels collide with section numbers. Exercises are the only part that proves a reader can do this without the page open | **Shipped** — 1.1.0; all 30 exercises have a sketch under an `Exercise N.N` heading, linked from the exercise |
| Finish item 5 above | Four committed copies and a stale-deployment class exist only because Pages serves `main` | Open |
| Run CI on the version and OS the course recommends | `verify.yml` was Python 3.12 on Ubuntu; `01_start.md` tells novices to install 3.14, most of them on Windows | **Shipped** — 1.2.0; `verify.yml` runs 3.12 and 3.14 on Ubuntu and Windows. Getting it green meant printing paths with forward slashes and writing LF from the build, both of which were real Windows-only aggressions against the page |
| Print a table of contents | `@media print` hides the header, which is the only contents list, and there are no page numbers | **Shipped** — 1.2.0; the printed page opens with every section and heading, and the paper footer carries `page / pages` in Chrome and Edge 131+ |
| Add `LICENSE` to the zip | MIT requires the notice to travel with copies, and the zip is the copy people keep | **Shipped** — 1.2.0; `_build/make_zip.py` writes `etl-course/LICENSE` into the archive from the root `LICENSE` |
| Page numbers beside the printed contents entries | The contents page has no numbers against the headings, so paper still needs a flip-through to find a topic | Open — needs CSS `target-counter()`, which no browser has implemented; it would take a paged-media engine such as Paged.js, and that means JavaScript, which this page does not load |
| Two headings share the id `pandas` | "When it breaks" and the Reference both have a `## pandas`, so `#pandas` and the contents entry land in the troubleshooting section and the reference table cannot be linked at all | Open — one of the two headings needs renaming in `_build/md/` |
| A live-versus-committed smoke check | The stale 1.0.0 mirror and the cached 1.0.4 were both invisible locally |

## Raised by the 1.2.1 fixes

| Item | Why | Status |
| --- | --- | --- |
| Troubleshooting matched the pandas the course recommends | The `SettingWithCopyWarning` entry taught the pandas 2 fix, but pandas 3.1.2 (what the course installs) has no such warning and discards the write silently — the exact "looks fine, loads rubbish" failure the course is about | **Shipped** — 1.2.1; the entry is headed by `ChainedAssignmentError`, teaches `.loc`, and the Part 3 error table points the same way |
| Tell readers to diff against the shipped script | The zip already contains the reference answer, and the commonest stuck case is wrong output with no error to read | **Shipped** — 1.2.1; the catch-all section opens with `diff` / `fc` / VS Code compare |
| `fix.md` hands Windows readers bash commands | Windows Terminal opens PowerShell. `head -5` in the reject-rate entry and `wc -l` in the empty-export entry fail there, and a bare `python3` is not a command Windows has | **Shipped** — 1.2.2; both commands show their PowerShell form, and a tip at the top says `python3` means `python` on Windows. The setup activation was never broken: `01_start.md` step 4 already shows `.venv\Scripts\activate` and the execution-policy line PowerShell needs |
| The rest of the page still says `python3` | `plan.md` had three commands and `02_basics.md`, `03_files.md` and `etl-course/README.md` one each, all with only the note in *Start here* step 1 to warn a Windows reader | **Shipped** — 1.2.3; every run command is now `python`, and the schedule says why that works on all three systems (an active venv answers to `python` on Linux too, so no Linux reader loses a command). The venv *creation* line keeps `python3 -m venv` with `python -m venv .venv` beside it, because that one runs before the venv exists. The root `README.md` had the same line and got the same fix |
| Exercise 4.1's parquet prerequisite is not in `fix.md` | It reads `data/out/orders_clean.parquet`, which only exists after Part 3 or `pipeline.py`; skipping ahead gives a `FileNotFoundError` the index does not cover | Open |
| Runtime requirements allow a new major | `etl-course/requirements.txt` says `pandas>=3.0`, so an install after pandas 4 ships gets behaviour the page was never checked against; the build pins `markdown`, nothing pins pandas | Open |
| The scripts still call `.copy()` after filtering | 3.16 says it is no longer needed, while `clean_orders.py` and `pipeline.py` still do it. Harmless, but it contradicts the text a reader just read | Open |

## Deliberately rejected

- **Analytics.** It would cost the one property that makes this page good: zero external requests.
- **Copy buttons, progress tracking, dark-mode toggle.** Each needs JavaScript and would trade "save it and read it on a plane" for a convenience the zip already provides.
- **Redeploying the Freebuff preview.** A second live copy is the maintenance burden that produced the stale 1.0.0.
