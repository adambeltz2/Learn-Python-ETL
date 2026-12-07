# Backlog

Where this site is going, in value order. `Shipped` means it is on the published
page as of the version named; `Partly` means the mechanism exists but a person has
to flip a setting; `Open` means not started.

| # | Item | Why it matters | Status |
| --- | --- | --- | --- |
| 1 | Drift guard: tests that the page's code blocks match the shipped scripts, and that all four copies are identical | The course promises "the file you type is the file that runs". Nothing enforced it before; a single edit to a `.py` or a fence silently breaks a beginner's run | **Shipped** — `_build/test_page.py`, run by CI on every push |
| 2 | Troubleshooting appendix for everything *after* setup | Setup errors were covered; the pandas, SQLite and pipeline failures were not, and those are where people stop | **Shipped** — "When it breaks" |
| 3 | A week-by-week schedule with checkpoints | The intro promised six weeks but gave no sittings and no way to tell whether you were on track | **Shipped** — "Your six weeks" |
| 4 | `LICENSE` file | No licence meant default copyright, which contradicted the README's "free to use" | **Shipped** — MIT |
| 5 | Build and publish Pages from CI instead of committing four copies | Removes the whole class of drift between generated copies | **Partly** — `.github/workflows/pages.yml` builds once and deploys an artifact, but it is manual: repo Settings → Pages → Source must be "GitHub Actions" first, and the committed copies must then be deleted |
| 6 | Favicon and link-preview metadata | The URL was shared with a blank tab and a bare unfurl | **Shipped** — inline SVG favicon (still zero network requests) plus Open Graph tags |
| 7 | A feedback path in the footer | Without one there is no signal about where readers stall | **Shipped** — footer link opens a prefilled issue |
| 8 | Decide the Doc artifact's fate | It had become a fork of the course: same title, different content | **Decided** — it is now labelled a snapshot and the page is authoritative; see the Doc's first paragraph |
| 9 | A printable "map of the course" | A 186 KB page with no JavaScript has no search, so finding a topic is Ctrl+F guesswork | **Shipped** — generated from the same TOC the Contents panel uses |

## Also worth doing, not yet

| Item | Why | Status |
| --- | --- | --- |
| Pin `markdown` for the build | An unpinned formatter could reflow all 164 code blocks | **Shipped** — `_build/requirements.txt` pins `markdown==3.11.4` |
| Remove `site/` | The Freebuff deployment is offline; dead config invites a stale redeploy | Open |
| `CHANGELOG.md` | A reader who saved 1.0.1 cannot tell what 1.0.4 fixed | Open |
| Accessibility sweep | 3 inline SVG figures to name, muted text to check against AA at small sizes | Open |
| Old repo `Learning-Python-ETL` | Still exists and still 404s; archive it or point it here | Open — needs repo settings |

## Deliberately rejected

- **Analytics.** It would cost the one property that makes this page good: zero external requests.
- **Copy buttons, progress tracking, dark-mode toggle.** Each needs JavaScript and would trade "save it and read it on a plane" for a convenience the zip already provides.
- **Redeploying the Freebuff preview.** A second live copy is the maintenance burden that produced the stale 1.0.0.
