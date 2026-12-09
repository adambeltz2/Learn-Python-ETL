# Changelog

What changed in each version of the course. The page footer carries the version and
the build date, so a copy saved months ago can be identified and compared here.

The course is one page built from `_build/md/`; the number is bumped in
`_build/build.py` whenever a reader would notice the difference.

## 1.2.3 — 2026-12-09

- **`python`, everywhere a command appears.** 1.2.2 put a tip on the
  troubleshooting page, but the schedule and Parts 1 and 2 still spelled the
  command `python3`, which Windows does not have. The three checkpoints in *Your
  six weeks* and the run commands for `part1.py` and `part2.py` now say `python`,
  which is the same program on Windows, macOS and Linux once the venv is active
  (the schedule now says so, and gives the reason). Nothing breaks for a Linux
  reader: an active venv answers to `python` as well as `python3`. The setup line
  in both READMEs keeps `python3 -m venv` for macOS and Linux and shows
  `python -m venv .venv` beside it for Windows.

## 1.2.2 — 2026-12-08

- **Troubleshooting that works in the terminal Windows gives you.** Windows
  Terminal opens PowerShell, where `head -5` in the reject-rate entry and `wc -l`
  in the empty-export entry are not commands. Both now show the PowerShell form
  (`Get-Content … -TotalCount 5`, `(Get-Content …).Count`) beside the bash one, and
  a tip at the top of the page says that `python3` is `python` on Windows, which
  covers every other command in the page. The setup section was already right:
  `01_start.md` step 4 shows `.venv\Scripts\activate` and the execution-policy
  line that PowerShell needs.

## 1.2.1 — 2026-12-08

- **The pandas 3 entry that still described pandas 2.** *When it breaks* told a
  reader who saw `SettingWithCopyWarning` to add `.copy()` or use `.loc`. That
  warning was removed in pandas 3.0, and chained assignment now fails silently:
  `df[mask]["amount"] = 0` leaves the old values in place and raises nothing. The
  entry is now headed by the message pandas 3 actually prints
  (`ChainedAssignmentError`), says plainly that the write is discarded, and
  teaches `df.loc[mask, "amount"] = 0`. The pandas error table in Part 3 points
  at the same answer.
- **Compare your file with the shipped one.** Every script already ships in
  `etl-course.zip`, and nothing told a reader to use them for the commonest
  beginner problem: output that is wrong with no error to read. The catch-all
  section of *When it breaks* now opens with a one-line `diff` against the
  reference script — `fc` on Windows, or VS Code's **Compare with Selected** — and
  explains what a blank result means versus a one-line difference.

## 1.2.0 — 2026-12-08

- **A printed table of contents.** Printing hid the header, and the header held
  the only contents list — so printing this page produced a stack of paper with
  no way in. The first pages of a print are now the contents: every section and
  every heading under it. The paper footer carries `page / pages` in browsers
  that print page numbers at all (Chrome and Edge 131+); numbers *beside* each
  contents entry need a print feature no browser has implemented yet, which is
  noted in `BACKLOG.md`.
- **The licence travels in the zip.**   `etl-course/LICENSE` is written into `etl-course.zip` from the root `LICENSE` on every build, so the copy a reader
  saves carries the notice MIT asks for. The archive is now built by
  `_build/make_zip.py`, because Windows has no `zip` command; it stamps every
  entry with the build date rather than the build machine's clock, so a rebuild
  on another day does not change the download. Its compressed bytes still vary
  with the interpreter's zlib (3.14 on Windows ships zlib-ng), so CI diffs the
  page and the tests check the archive's contents.
- **Checked on Python 3.14 and Windows.** CI runs the rebuild, the drift check
  and every test on Python 3.12 and 3.14, on Ubuntu and on Windows. Two things
  had to change for that to be true rather than merely configured:
  - The scripts print paths with forward slashes, so a Windows reader now sees
    `wrote data/raw/orders.csv (20 rows)`, exactly as the page says, instead of
    `data\raw\orders.csv`.
  - The build writes LF line endings on purpose and `.gitattributes` keeps the
    checkout LF, so a rebuild on Windows produces the same bytes as a rebuild on
    Linux and the "did anything drift?" check means the same thing on both.

## 1.1.0 — 2026-12-08

- **The other eighteen answers.** All thirty exercises now have a sketch in the
  Reference, each under its own heading with a link from the exercise itself, so
  checking your attempt is one click instead of a scroll. The labels read
  `Exercise 3.4` rather than `Part 3.4`, which used to collide with section numbers.
  The numbers in the sketches (17 of the 19 rows, four distinct customers, the
  monthly totals) come from running them against the course data.
- **Transcript tests.** `_build/test_transcripts.py` runs the scripts in a scratch
  folder and fails when the page quotes output they no longer print: the three
  checkpoints, the `7 passed` summary, and every `reject rate N% exceeds the M%
  limit` line. CI runs it beside the page tests.
- **A wrong error message, caught by that test.** "When it breaks" quoted
  `reject rate 21% exceeds the 25% limit - stopping`, which the pipeline cannot
  produce: 21% passes a 25% limit, and 25% is the default. It now shows the 5%
  message that `--max-reject-rate 0.05` really prints.

## 1.0.6 — 2026-12-07

- **One published copy.** `site/` (the closed Freebuff deployment) is gone, along with
  the two page copies the build used to write into it. The build now emits
  `index.html` and `etl-course/course.html` from one string, and a test fails if
  `site/` reappears. `README.md` and `.gitignore` follow.
- **This file.** The footer's version stamp now links to the changelog, so "what did
  1.0.4 fix?" is one click instead of a git log.
- **Accessibility sweep.** A skip link past the contents button, a visible
  `:focus-visible` ring, `prefers-reduced-motion` respected by the smooth scrolling,
  `tabindex="0"` on code blocks and wide tables so a keyboard can reach the part that
  is scrolled out of view, and `scope="col"` on every table header cell. The three
  inline SVG figures were already named; the muted text measures 5.6:1 on the light
  palette and 6.6:1 on the dark one, both above AA.

## 1.0.5 — 2026-12-07

- **Paper printing.** The print stylesheet forces its own light palette instead of
  trusting the reader's dark mode (browsers drop backgrounds on paper, which left
  pale text on white), wraps long code lines inside the right margin instead of
  cutting them off, and keeps code blocks, figures, callouts and table rows from
  breaking across pages.
- **Licence.** The copyright line names the GitHub handle `adambeltz2` rather than an
  assumed full name.

## 1.0.4 — 2026-12-07

- **"Your six weeks"** — the schedule the introduction had been promising: what to
  open each week, what "done" looks like, and what to cut when a week goes wrong.
- **"When it breaks"** — a troubleshooting index for the pandas, SQLite and pipeline
  failures that happen after setup, indexed by the message on screen.
- **"Map of the course"** — every heading on the page, generated from the same table
  of contents the contents panel uses, so a 200 KB page without JavaScript is
  navigable and printable.
- **Drift guards.** `_build/test_page.py` checks that each shipped script appears
  verbatim in the page, that every copy is identical, and that the zip matches the
  page; CI rebuilds from the Markdown with the committed build date pinned and fails
  on any diff.
- Favicon and Open Graph metadata, an issue link in the footer, and the MIT licence.

## 1.0.3 — 2026-12-07

- GitHub Pages is named as the live site, now that the Freebuff preview is offline.
- The hero's "As of" date comes from the build rather than being typed by hand, so it
  cannot drift from the footer stamp.

## 1.0.2 — 2026-12-07

- The hero links the one-zip download, so a reader landing on the page can take the
  whole course with them.
- README's live URL corrected, and the footer no longer claims the scripts sit beside
  the page when online they live in `etl-course/`.

## 1.0.1 — 2026-12-06

- The header labels the page a single-file edition rather than an offline one, and the
  Freebuff tag is gone from the byline.

## 1.0.0 — 2026-12-06

- First stamped release: the footer records the version and build date on every
  generated copy, so a reader can say which copy they have.
