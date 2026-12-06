# Python for ETL: from zero to a working pipeline

*As of 2026-11-29 · Freebuff*

You have never written a line of code. Six weeks from now you can build a program that reads a folder of messy spreadsheets, cleans them, throws out the broken rows with a written reason, and loads the good ones into a database — safely, so that running it twice does not duplicate anything. That is the job. This course is the shortest honest path to it.

Every code block in this document was run before it was written here (Python 3.12, pandas 3.1). Type them in yourself anyway.

## What "ETL" actually means

ETL is three words for one job:

| Letter | Word | What it means in practice |
| --- | --- | --- |
| **E** | Extract | Get data out of somewhere: a CSV export, an API, a database, a folder an accountant drops files into |
| **T** | Transform | Fix it: strip stray spaces, parse dates, convert "1,200.50" to a number, drop duplicates, join to a lookup table |
| **L** | Load | Put the result somewhere queryable: a database table, a warehouse, a clean file for the next system |

<figure class="fig">
<svg viewBox="0 0 420 404" role="img" aria-label="Diagram: source files go into extract, then transform, then load, then a warehouse. Bad rows branch off after transform into a rejects file.">
  <defs>
    <marker id="f1a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path class="arrowhead" d="M0 0 L10 5 L0 10 Z"/>
    </marker>
  </defs>
  <rect class="box" x="16" y="10" width="252" height="56" rx="10"/>
  <text class="t" x="32" y="35">Where the data lives</text>
  <text class="s" x="32" y="54">CSV exports, APIs, databases</text>
  <path class="arrow" d="M142 66 V88" marker-end="url(#f1a)"/>
  <rect class="step" x="16" y="92" width="252" height="56" rx="10"/>
  <text class="t" x="32" y="117">EXTRACT</text>
  <text class="s" x="32" y="136">read it exactly as it arrives</text>
  <path class="arrow" d="M142 148 V170" marker-end="url(#f1a)"/>
  <rect class="step" x="16" y="174" width="252" height="56" rx="10"/>
  <text class="t" x="32" y="199">TRANSFORM</text>
  <text class="s" x="32" y="218">strip, parse, validate, join</text>
  <path class="arrow" d="M268 202 H284" marker-end="url(#f1a)"/>
  <rect class="bad" x="286" y="168" width="118" height="86" rx="10"/>
  <text class="mono" x="298" y="192">rejects.csv</text>
  <text class="s" x="298" y="212">bad rows, each</text>
  <text class="s" x="298" y="230">with a reason</text>
  <path class="arrow" d="M142 230 V252" marker-end="url(#f1a)"/>
  <rect class="step" x="16" y="256" width="252" height="56" rx="10"/>
  <text class="t" x="32" y="281">LOAD</text>
  <text class="s" x="32" y="300">upsert into the warehouse</text>
  <path class="arrow" d="M142 312 V334" marker-end="url(#f1a)"/>
  <rect class="box" x="16" y="338" width="252" height="56" rx="10"/>
  <text class="t" x="32" y="363">Warehouse</text>
  <text class="s" x="32" y="382">one clean table you can query</text>
</svg>
<figcaption>The whole course in one picture. The dashed box is the part most tutorials leave out: bad rows do not vanish, they go somewhere with a reason attached.</figcaption>
</figure>

The part nobody warns you about is that 80% of the work is not the three letters. It is the edges: the file that arrives empty, the date written as `2026-13-45`, the job that runs twice and doubles your revenue, the run that fails silently at 3am and nobody notices for a week. This course teaches those too, from the start, because they are the difference between a script that works on your laptop and a pipeline that works.

## What you will be able to do at the end

- Read and write Python confidently enough to look things up instead of memorising them
- Read a messy CSV into a table, clean it, and explain *why* each cleaning step exists
- Join and aggregate data without writing loops
- Load into a database without duplicating rows when the job is re-run
- Log what happened, fail loudly when the data is wrong, and exit with a sensible status code
- Read someone else's pipeline and know what to ask about it

## The route

| Part | You learn | You can then | Pace |
| --- | --- | --- | --- |
| **Setup** | Installing Python, running a file | Run your first program | 1 hour |
| **1 · Basics** | Values, lists, dicts, loops, functions | Write small programs that reshape data | ~1 week |
| **2 · Files** | CSV, JSON, paths, errors, logging | Read a folder of files and write results out | ~1 week |
| **3 · pandas** | DataFrames, cleaning, joins, aggregates | Clean a messy export reliably | ~2 weeks |
| **4 · Databases** | SQL, SQLite, upserts, incremental loads | Load data without corrupting it | ~1 week |
| **5 · Capstone** | The whole pipeline, end to end | Ship something you can schedule | ~1 week |
| **6 · Next steps** | Testing, orchestration, dbt, Docker | Grow from scripts into engineering | ongoing |

Roughly 8–10 hours a week. If you only have 45 minutes a day, that is fine — it is better than one heroic Sunday.

## Setup, step by step

You need two things: a Python interpreter and a text editor. Nothing else.

> [!IMPORTANT]
> A phone is for **reading** this course. The code needs a real computer — Windows, macOS or Linux — because you have to install Python and run files. If a phone is all you have today, read Parts 0 and 1 anyway; they are pure explanation.

### 0. Open a terminal and find out where you are

Everything in this course happens in a terminal (also called a shell or a command line). It is a window where you type a command, press Enter, and read the answer. That is all it is.

- **Windows 11**: press the Windows key, type `terminal`, press Enter. (Not "Command Prompt" — same idea, but Terminal is the one to use.)
- **macOS**: press Cmd + Space, type `terminal`, press Enter.
- **Linux**: Ctrl + Alt + T, or find Terminal in your applications menu.

A window opens with a line of text and a blinking cursor. That line is the **prompt**. It tells you who you are and which folder you are in, and it waits for you to type. Yours will look something like this, not exactly this:

```text
you@laptop ~ % _
```

Nothing happens until you press **Enter**. If you type something wrong, press `Ctrl + C` (that works on macOS too) and you get your prompt back. You cannot break your computer by typing a command you understand; you can only get an error message.

Two commands you will use constantly. Type them one at a time:

```bash
pwd      # print working directory: which folder am I in?
ls       # list what is in this folder   (Windows: dir)
```

Now make the folder this whole course lives in, and go into it:

```bash
cd ~            # go to your home folder, the one with Desktop and Documents in it
mkdir etl-course
cd etl-course
pwd
```

```text
/Users/you/etl-course        (macOS)
/home/you/etl-course         (Linux)
C:\Users\you\etl-course      (Windows)
```

If the last line ends in `etl-course`, you are in the right place. Every command from here on is typed from inside this folder. If you ever get lost, `pwd` tells you where you are and `cd ~/etl-course` takes you back.

### 1. Install Python

Pick **Python 3.14** (released October 2025, a full year of bug fixes, and every library you need ships wheels for it). Python 3.15 is also fine if you prefer the newest. Do not use anything 3.10 or older: it stopped getting security fixes in October 2026.

- **Windows**: download from [python.org/downloads](https://www.python.org/downloads/) and tick **"Add python.exe to PATH"** on the first screen of the installer. Or run `winget install Python.Python.3.14`.
- **macOS**: `brew install python@3.14`, or download the installer from python.org.
- **Linux**: `sudo apt install python3 python3-venv` (or your distro's equivalent).
- **Any OS, easiest**: install [uv](https://docs.astral.sh/uv/) and run `uv python install 3.14`. uv can install Python, manage projects and run scripts, and it never touches the Python your operating system owns.

Check it worked. Open a terminal (Windows: "Terminal" or "PowerShell"; macOS: "Terminal"; Linux: your terminal) and type:

```bash
python3 --version
```

```text
Python 3.14.3
```

On Windows the command is usually `python --version`. If you get "command not found", the installer did not add Python to your PATH — reinstall and tick that box, or use `py --version`.

### 2. Install an editor

**VS Code** with the official Python extension. That is all you need: syntax colouring, a run button, and red squiggles under mistakes. Any plain text editor works, but not Word, not Google Docs, and not Notepad-with-formatting — a `.py` file is plain text.

### 2b. Your editor, click by click

1. Open VS Code. Choose **File → Open Folder** (macOS: **File → Open…**) and pick the `etl-course` folder. If it asks whether you trust the authors of the files, choose **Yes** — it is your own folder.
2. Make a new file: click the **New File** icon in the Explorer panel on the left, or press `Ctrl + N` / `Cmd + N`. Save it immediately with `Ctrl + S` / `Cmd + S` and name it `hello.py`. Saving first matters: the `.py` ending is what turns on syntax colouring and the red squiggles.
3. Type the code into the empty file.
4. Save again, then run it in the terminal with `python3 hello.py`.

> [!TIP]
> No Explorer panel on the left? Press `Ctrl + B` / `Cmd + B` to show it. If VS Code offers to install a Python extension, accept — it underlines mistakes before you run anything, which is worth a lot when you are starting.

### 3. The five terminal commands you need

| Command | What it does |
| --- | --- |
| `pwd` | Print the folder you are currently in |
| `ls` (Windows: `dir`) | List what is in this folder |
| `cd some-folder` | Change into a folder (`cd ..` goes up one) |
| `python3 hello.py` | Run a Python file |
| `Ctrl + C` | Stop whatever is currently running |

That is genuinely the whole vocabulary for this course. Everything else you can look up when you need it.

### 4. Create the project's virtual environment

You already made the `etl-course` folder in step 0, and you should still be inside it (`pwd` ends in `etl-course`). Every project you ever build gets its own folder, and its own virtual environment.

```bash
python3 -m venv .venv
```

Nothing is printed if it worked. Check that a folder appeared:

```bash
ls -a          # Windows: dir
```

```text
.  ..  .venv
```

A **virtual environment** is a private copy of Python's package folder for this project only. Without it, every project shares one global pile of libraries and version conflicts become your life. Activate it:

```bash
source .venv/bin/activate      # macOS / Linux
.venv\Scripts\activate         # Windows
```

Your prompt now starts with `(.venv)`. That is how you know it is on. You need to activate it again in every new terminal window — annoying, but it prevents a whole category of pain.

> [!TIP]
> If you installed uv, you can skip venv entirely: `uv init --python 3.14 etl-course`, then `uv add pandas pyarrow`, then run scripts with `uv run python pipeline.py`. uv handles the environment for you. The rest of this course works either way.

### 5. Install the two libraries you will use

We need pandas (the data-table library) and pyarrow (fast file format, and the engine behind pandas' string type):

```bash
pip install pandas pyarrow
```

While you are at it, freeze what you installed so a future you — or a colleague — can rebuild it:

```bash
pip freeze > requirements.txt
```

If you later move to another machine: `pip install -r requirements.txt`.

### 6. Your first program

Create a file called `hello.py` in `etl-course/` (step 2b showed you how):

```python
order_id = 1001
amount = 25.0
currency = "GBP"

print(f"Order {order_id}: {amount:.2f} {currency}")
```

Run it:

```bash
python3 hello.py
```

```text
Order 1001: 25.00 GBP
```

You just did a tiny ETL: three values, formatted, printed. The rest is scale, care, and edge cases.

### 7. When a step does not work

You will hit most of these in the first week. None of them mean you are bad at this — they are the normal friction of setting up a computer to write code.

Each entry below is a message you may see, what it means, and exactly what to type. Find your message, do the fix, try again.

#### `python3: command not found`

Python is not installed, or it is installed somewhere your terminal cannot see. Reinstall from [python.org](https://www.python.org/downloads/) (tick **"Add python.exe to PATH"** on Windows), or `brew install python@3.14`, then close the terminal window and open a **new** one. The old window will never see the new install.

#### `'python3' is not recognized as an internal or external command`

That is the Windows version of the same problem: on Windows the command is usually `python`, not `python3`. Try `python --version`, then `py --version`.

#### `python3: can't open file 'hello.py'`

You are in the wrong folder, or the file is named something else. Type `pwd` to see where you are, `ls` to see what is in there, then `cd` into the folder that actually contains `hello.py`. If `ls` does not list `hello.py`, the file was saved elsewhere.

#### `ModuleNotFoundError: No module named 'pandas'`

The virtual environment is not active. Look at the very start of your prompt: it should begin with `(.venv)`. If it does not, run the activate line again — in this window, not another one.

#### `source: no such file or directory: .venv/bin/activate`

The venv was never created, or you are one folder too high. `ls -a` should list `.venv`. If it does not, run `python3 -m venv .venv`. If it does, `cd etl-course` and try again.

#### `... cannot be loaded because running scripts is disabled on this system`

Windows PowerShell blocks activate scripts by default. Run this once in the same window, then activate again:

```bash
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

#### `pip: command not found`

pip is not on your PATH, which is common on macOS. Always use the module form instead — it cannot fail if Python runs:

```bash
python3 -m pip install pandas pyarrow
```

#### `IndentationError: unexpected indent`

Your leading spaces are inconsistent. Every line inside the same block must start at the same column. Use 4 spaces per level, and never mix tabs with spaces — turn on "render whitespace" in VS Code so you can see them.

#### `SyntaxError: invalid syntax`

Almost always a missing quote, a missing bracket, or a missing colon. Count the quotes on that line (they come in pairs), count the brackets, and check that lines starting `if`, `elif`, `else`, `for`, `while` and `def` end with `:`.

#### Your editor still shows `hello.txt`

It saved a text file, not a Python file. Turn on "file name extensions" in Explorer (View tab) or Finder (Settings → Advanced), then rename the file to `hello.py`.

#### `>>>` appears and nothing else happens

You started Python's interactive prompt by typing `python3` on its own. That prompt is useful later, but it is not running your file. Type `exit()` and press Enter, then run `python3 hello.py`.

#### The terminal prints `^C` and the command stops

You pressed Ctrl + C, which cancels whatever is running. Nothing is broken. Press the up arrow to bring the last command back.

## How to use this course

1. **Type the code. Do not copy-paste.** Copying builds the illusion of understanding; typing forces you to notice the quotes, the brackets, the indentation. Muscle memory is real.
2. **Predict the output before you run it.** Being wrong is the fastest way to learn what a line does.
3. **Break things on purpose.** Delete a quote and read the error. Change `25.0` to `"25.0"` and see what happens. Errors are instructions, not judgments.
4. **Do the exercises.** Reading code feels like learning and is not. The exercises are where the knowledge sticks.
5. **Finish each part before moving on**, even if you are impatient. pandas makes no sense if lists of dictionaries do not.

> [!IMPORTANT]
> An error message is the most useful text on your screen. Read the **last line** first (that is the actual error), then the line number above it. `IndentationError` has nothing to do with your code being wrong — it means your spacing is off.

## A note on what this course is not

It is not a computer-science degree, a machine-learning course, or a pandas API tour. It skips classes, inheritance and decorators, which you can go years without writing as a data person. It teaches the small, boring, high-leverage subset of Python that actually moves data from A to B, and the habits that stop it from moving it wrongly.
