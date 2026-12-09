# Your six weeks, start to finish

The route table back in *Start here* says how long each part takes. This page turns that into sittings: what to open each week, how to know you actually finished it, and what to do when a week goes sideways.

Five sessions of about 90 minutes is the shape that works for most people. Forty-five minutes most days works just as well — the point is that it is regular, not heroic. Call it 50 hours of work in total, spread over six weeks.

| Week | You work through | You are done when | Hours |
| --- | --- | --- | --- |
| 0 | *Start here*, steps 0–2b | `hello.py` runs and prints `Order 1001: 25.00 GBP` | ~1 |
| 1 | Part 1 · Basics, through lists | You can loop over a list and print every value, without looking anything up | 6–8 |
| 2 | Part 1 · dicts and functions, then Part 2 · Files | You can read a CSV of rows and skip a bad one with a logged reason | 8–10 |
| 3 | Part 3 · pandas, first half | `orders.csv` opens in pandas and you can count the rows with a missing amount | 8–10 |
| 4 | Part 3 · pandas, second half | You clean a messy export and can say why each step exists | 8–10 |
| 5 | Part 4 · Databases, then Part 5 · Capstone | The pipeline loads 15 rows, and running it a second time still leaves 15 | 8–10 |
| 6 | Part 6 · Tests and next steps | `python -m pytest -q` is green and you can read the pipeline top to bottom | 6–8 |

## What a session looks like

1. Open the terminal, `cd ~/etl-course`, and activate the venv. Do this first, every time, before you wonder why something is missing.
2. Re-read the last section you finished, quickly. It takes two minutes and saves twenty.
3. Type the next section's code. Run it. If it fails, read the last line of the error before touching anything.
4. Do the exercises. They are the only part that proves you can do this without the page open.
5. Close the laptop knowing where you stopped. Write it in a file called `notes.txt`; future you will not remember.

> [!TIP]
> Never end a session in the middle of a broken program. Fix it, or revert to the last version that ran, before you stop. Coming back to a red error you no longer remember is the fastest way to skip a week.

## The three checkpoints that matter

These are the moments where the course either worked or it did not. Run each one from inside `etl-course/` with the venv active (your prompt starts with `(.venv)`), and compare the *numbers*, not the exact timestamp.

> [!TIP]
> The commands use `python`, not `python3`. Inside an active venv that is the same program on Windows, macOS and Linux — and on Windows it is the only spelling that exists.

**End of week 2** — you can make the practice data:

```bash
python make_data.py
```

```text
wrote data/raw/orders.csv (20 rows)
```

**End of week 5** — the pipeline loads, and the log line is honest about what it rejected:

```bash
python pipeline.py --run-date 2026-01-06
```

```text
... INFO    transformed: 15 clean, 4 rejected (21% rejected)
... INFO    loaded 15 rows; summary:
```

Run it a second time. It must still say `loaded 15 rows`. If it says 30, the upsert is not working and that is the single most important bug in this whole course.

**End of week 5, part two** — the warehouse reads back:

```bash
python query.py
```

```text
data/warehouse.db: 15 rows, last loaded 2026-11-29T20:59:36+00:00
```

Your `last loaded` will be today. If your row counts are 15 / 4 / 20 at these three checkpoints, you are on track — regardless of which week it is.

## When a week goes wrong

- **You missed the checkpoint.** Stop and go back. The next part assumes the previous one worked; pushing on turns one confused hour into three lost days.
- **You are a week behind.** Cut the exercises, keep the reading, move on. You can come back to the exercises from the Reference.
- **You are two weeks behind.** Merge weeks 1 and 2, then weeks 3 and 4. The course is six parts, not six calendar weeks; nobody is marking this.
- **Life ate a month.** Restart at the last checkpoint rather than the last page. That is why the checkpoints are commands and not feelings.
- **It is taking twice as long as the table says.** Normal, and it says nothing about whether you can do the job. The table is a shape for your week, not a test.

> [!IMPORTANT]
> If you are stuck on a specific error rather than the pace, the next section — *When it breaks* — is indexed by the message you are looking at.
