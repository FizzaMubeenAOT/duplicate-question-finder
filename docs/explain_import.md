# Explain: Data Import (Fizza)

## What this feature does
It reads the Quora file `data/questions.csv`, cleans each question,
counts what was accepted and what was skipped (and why),
and saves the questions into our SQLite database.

We always keep two versions of each question:
- **original text**: exactly as it is in the file. Never changed.
- **cleaned text**: a separate copy that is easier for the computer to compare.

## Main functions
| Function | File | What it does |
|---|---|---|
| `normalise_text(text)` | `src/import_data.py` | makes the cleaned copy of one question |
| `read_pairs(csv_path)` | `src/import_data.py` | loads the CSV and checks it is the right file |
| `split_holdout(pairs)` | `src/import_data.py` | keeps 60 labelled pairs aside as unseen test cases |
| `has_words(text)` | `src/import_data.py` | True if the text has at least one letter or digit |
| `collect_questions(pairs)` | `src/import_data.py` | turns pairs into single questions, skips blanks, no-word texts and duplicates, counts everything |
| `run_import()` | `src/import_data.py` | runs all the steps and saves the result in SQLite |
| `connect`, `create_tables`, `save_*`, `load_*` | `src/db.py` | open the database, make the tables, save and read rows |
| *(more functions will be added step by step)* | | |

---

## Step 1: `normalise_text`

### What it does, in 3 small steps
1. **Lowercase**, so "RESET" and "reset" become the same.
2. **Squeeze spaces**, so many spaces, tabs or new lines become one space.
3. **Strip**, which removes spaces at the start and the end.

If the cell is empty in the CSV, pandas gives us `NaN` (not a number) instead of text.
We return `""` (empty text) for that, so the program never crashes.

### Worked example (good for the video)
Input: `"  How do I   RESET my Password? "`

| Step | Value |
|---|---|
| start | `"  How do I   RESET my Password? "` |
| after `lower()` | `"  how do i   reset my password? "` |
| after squeezing spaces | `" how do i reset my password? "` |
| after `strip()` | `"how do i reset my password?"` |

A real example from our dataset:
`"What is the story of Kohinoor (Koh-i-Noor) Diamond?"`
-> `"what is the story of kohinoor (koh-i-noor) diamond?"`

### Edge cases
| Input | Output | Why |
|---|---|---|
| `"   "` (only spaces) | `""` | strip removes everything, so later we count it as **blank** |
| `NaN` (empty cell) | `""` | not text, so it is treated as empty; there are 3 of these in our file |
| `"?!"` (only punctuation) | `"?!"` | we do not remove punctuation here |
| `"hi"` (shorter than 3 characters) | `"hi"` | still fine; the trigram step will deal with short text |

### Why we keep punctuation here
Cleaning only needs to make "the same text" look the same.
Splitting into words and trigrams happens later, in the trigram and TF-IDF steps.

---

## Step 2: `read_pairs`

### What it does, in 4 small steps
1. **Checks that the file exists.** If not, it stops with a clear message telling the user to
   download `questions.csv` and put it in `data/`.
2. **Loads the CSV** into a pandas table (a DataFrame). pandas is allowed, but only for loading.
3. **Checks the columns.** All 6 must be there: `id, qid1, qid2, question1, question2, is_duplicate`.
   If any are missing, we probably have the wrong file, so it stops with a clear message.
4. **Turns the table into a plain Python list.** Each item is a dictionary (one pair).
   The teacher allows pandas **only for loading**, so everything after this uses plain Python.

### Important: one row = one PAIR
Each row holds **two** questions (`question1` and `question2`) and a label `is_duplicate`.
So 404,351 rows means 808,702 question "slots". Many slots repeat the same question.
In step 4 we turn the pairs into a list of single questions.

### Worked example (good for the video)
```
pairs = read_pairs("data/questions.csv")
len(pairs)  -> 404351          <- this is our "rows read" number
```
The first pair, `pairs[0]`:
```
{"id": 0, "qid1": 1, "qid2": 2,
 "question1": "What is the step by step guide to invest in share market in india?",
 "question2": "What is the step by step guide to invest in share market?",
 "is_duplicate": 0}
```

Loading the whole file takes about 2 to 4 seconds.

### Edge cases
| Situation | What happens |
|---|---|
| File not in `data/` | `FileNotFoundError: Could not find 'data/questions.csv'. Download questions.csv from Kaggle and put it in the data/ folder (see README).` |
| Wrong CSV (other columns) | `ValueError: The file ... is missing these columns: [...]` |
| A question cell is empty | pandas puts `NaN` there; `normalise_text` turns it into `""` later. No crash. |

---

## Step 3: `split_holdout`

### Why we need it
The teacher says our test cases must be **unseen**: they must come from labelled pairs
that are **NOT loaded into the index**. If a test question were also in the index,
the app would just find itself, and our score would look better than it really is.
That is like seeing the exam questions before the exam.

So **before** we build anything, we put some labelled pairs aside. These are the "holdout" pairs.

### What it does, in 6 small steps
1. **Skip pairs with a blank question.** A test case needs two real questions.
2. **Make two groups:** duplicate pairs (`is_duplicate` = 1) and not-duplicate pairs (0).
3. **Shuffle both groups** with a fixed **seed** (42). A seed makes "random" give the
   **same** result every run, so our test cases never change by accident.
4. **Take 30 from each group**, giving 60 holdout pairs. Balanced means half yes, half no.
5. **Remember the holdout questions** by their **id** and by their **cleaned text**.
6. **Build `index_pairs`:** all pairs that use **none** of the holdout questions.

### Why we check the text, not only the id
In our first try we only checked ids. The id overlap was 0, but **54 of the 120 holdout
question texts were still in the index under a different id.** In this dataset the same question
sometimes appears again with a new id. So we also compare the cleaned text.
After the fix, both the id overlap and the text overlap are **0**.

### Worked example (tiny, good for the video)
5 made-up pairs, `holdout_size=2`, `seed=1`:

| id | qid1 | qid2 | question1 | question2 | is_duplicate |
|---|---|---|---|---|---|
| 0 | 1 | 2 | reset my password | change my password | 1 |
| 1 | 3 | 4 | reset my router | buy a router | 0 |
| 2 | 1 | 5 | reset my password | forgot password | 1 |
| 3 | 6 | 7 | best pizza | pizza places | 1 |
| 4 | 8 | 9 | *(blank)* | hello | 0 |

- Step 1: pair 4 has a blank question, so it cannot be a test case.
- Step 2: duplicates = pairs 0, 2, 3. Not-duplicates = pair 1.
- Steps 3-4: after the shuffle, the holdout = **pair 2** (duplicate) + **pair 1** (not duplicate).
- Step 5: holdout ids = {1, 5, 3, 4}. Holdout texts = {"reset my password", "forgot password", "reset my router", "buy a router"}.
- Step 6: pair 0 uses id 1 ("reset my password"), so it is **removed**. Pairs 3 and 4 are kept.
- Result: `index_pairs` = pairs **3, 4**. `holdout_pairs` = pairs **2, 1**.

### Real result on our file
| Number | Value |
|---|---|
| pairs read | 404,351 |
| holdout pairs | 60 (30 duplicate + 30 not duplicate) |
| index pairs | 403,866 |
| extra pairs removed (they shared a holdout question) | 425 |
| id overlap between holdout and index | 0 |
| text overlap between holdout and index | 0 |
| same holdout on a second run? | yes |

It takes about 12 seconds, because it cleans the text of every pair.

### Edge cases
| Situation | What happens |
|---|---|
| A pair has a blank question | it is never picked for the holdout |
| `holdout_size` is odd (e.g. 61) | `61 // 2 = 30`, so we get 30 + 30 = 60 |
| We run it again | the same 60 pairs, because the seed is fixed |

---

## Step 4: `collect_questions`

### What it does
Our index needs **single questions**, not pairs. Each pair has **two slots**
(`question1` and `question2`). We go through the slots one by one, in file order:

| What we see | What we do | Counted as |
|---|---|---|
| cleaned text is `""` | skip | `skipped_blank` |
| no letters or digits at all (`"?"`, `"."`) | skip | `skipped_no_words` |
| cleaned text was already accepted | skip | `skipped_duplicate` |
| anything else | keep it | `accepted` |

We **stop** as soon as we have `MAX_QUESTIONS` (50,000) accepted questions.

Every slot we look at lands in exactly **one** box, so:
`slots_read = accepted + skipped_blank + skipped_no_words + skipped_duplicate`

### What we store for each question
| Field | Example | Why |
|---|---|---|
| `question_id` | `1` | **our own** number 1, 2, 3 ... always unique |
| `source_pair_id` | `0` | the `id` of the CSV row it came from (the original record ID) |
| `source_column` | `"question1"` | which of the two slots |
| `source_qid` | `1` | the `qid` from the CSV, only for reference |
| `original_text` | `"What is the step by step guide..."` | exactly as in the file, never changed |
| `clean_text` | `"what is the step by step guide..."` | our separate cleaned copy |

### Why we make our own `question_id`
We first used the CSV's `qid` as the ID. But we found 50,000 questions with only 49,865
different `qid`s. When we checked the whole file, **13,698 `qid`s are used for two different
questions**. For example, `qid` 902 is both "who are all of the quora employees?" and
"is it possible to travel faster than light?". So `qid` is **not** a safe unique ID in this
dataset. We give each accepted question our own number, and keep `source_pair_id` +
`source_column` to point back to the exact place in the original file.

### Worked example (tiny, good for the video)
Two pairs:

| id | qid1 | qid2 | question1 | question2 |
|---|---|---|---|---|
| 0 | 1 | 2 | `Reset my password` | `reset my  password` |
| 1 | 3 | 4 | *(empty cell)* | `Buy a router` |

| Slot | Clean text | Result |
|---|---|---|
| pair 0, question1 | `"reset my password"` | **accepted**, question_id 1 |
| pair 0, question2 | `"reset my password"` | already seen, so `skipped_duplicate` |
| pair 1, question1 | `""` | `skipped_blank` |
| pair 1, question2 | `"buy a router"` | **accepted**, question_id 2 |

Stats: `slots_read 4, accepted 2, skipped_blank 1, skipped_duplicate 1`.

### Real result on our file (after the holdout is removed)
| Count | Value |
|---|---|
| slots read | 53,821 |
| accepted | **50,000** |
| skipped: blank | 0 |
| skipped: no letters or digits | 4 (e.g. `"."`, `"?"`) |
| skipped: exact duplicate | 3,817 |
| stopped at the limit? | yes |
| holdout questions that got in | 0 |

**Without the limit** (measured before we added the "no words" rule): 807,732 slots,
537,005 accepted, 3 blank, 270,724 exact duplicates.

The 3 blank cells are far down in the file, so with the 50,000 limit we stop before reaching them.
Our pytest tests will check the blank rule with small made-up data.

### Edge cases
| Situation | What happens |
|---|---|
| empty cell (`NaN`) or only spaces | `skipped_blank` |
| same text with different capitals or spaces | `skipped_duplicate` (the clean texts match) |
| same `qid`, different text | both are kept as separate questions with their own `question_id` |
| fewer questions than the limit | we use them all; `stopped_at_limit` stays `False` |

### Added later: the "no words" rule
Some questions in the file are only punctuation or broken symbols, like `"."`, `"?"` or `"��.."`.
They are not blank, but they are not real questions either. The teacher wants **usable** records.
So `has_words(text)` checks for **at least one letter or digit** (in any language),
and if there is none, we count it as `skipped_no_words`.

| Input | `has_words` |
|---|---|
| `"reset my password?"` | `True` |
| `"?!.."` | `False` |
| `"hh"` | `True` (short, but it has letters) |
| `"é"` | `True` (letters from other languages count) |

---

## Step 5: Saving to SQLite (`run_import` + `src/db.py`)

### What is SQLite?
A database that lives in **one file**: `data/questions.db`. It is built into Python
(`import sqlite3`), so there is nothing to install. Because it is a file on the disk,
the data is **still there after the app is closed and opened again**. The teacher requires this.
The file is in `data/`, and `*.db` is in `.gitignore`, so it is never committed.

### Our 3 tables
| Table | One row = | Columns |
|---|---|---|
| `questions` | one accepted question | `question_id` (our unique number), `source_pair_id`, `source_column`, `source_qid`, `original_text`, `clean_text` |
| `holdout_pairs` | one unseen test pair | `pair_id`, `qid1`, `qid2`, `question1`, `question2`, `is_duplicate` |
| `import_stats` | one count | `name`, `value` (e.g. `accepted`, `50000`) |

### What `run_import` does
1. `read_pairs` -> 404,351 pairs
2. `split_holdout` -> 60 holdout pairs + 403,866 index pairs
3. `collect_questions` -> 50,000 questions + the counts
4. saves questions, holdout pairs and counts into `data/questions.db`
5. prints the report

Run it with:
```
python -m src.import_data
```
It takes about 15 seconds and prints:
```
=== Import report ===
Pairs read from CSV:          404,351
Pairs kept aside (holdout):   60
Pairs left for the index:     403,866
Question slots read:          53,821
Questions accepted:           50,000
Skipped - blank:              0
Skipped - no letters/digits:  4
Skipped - exact duplicate:    3,817
Stopped at the limit of 50,000 questions.
Saved to: data\questions.db
```

### Why "DELETE first, then INSERT"
Each `save_*` function first empties its table, then adds the new rows.
So if we run the import **twice**, we still have 50,000 questions, not 100,000.
(We checked this: after a second run, the counts are still 50,000 and 60.)

### Proof that it survives a restart
We ran the import, then started a **brand new** Python program that only opened the database:
```
questions: 50000 | holdout: 60 (30 duplicates)
first: question_id 1, "What is the step by step guide to invest in share market in india?"
```
The data was still there.

### Edge cases
| Situation | What happens |
|---|---|
| `data/` folder missing | `connect` creates it |
| import run twice | old rows removed first, no double copies |
| `True`/`False` in the stats | saved as `1`/`0` (SQLite has no True/False) |

---

## Step 6: Automated tests (`tests/test_import.py`)

### What is a test?
A small function that runs our code on a tiny input and checks the answer with `assert`.
`assert` means "this must be true". If it is not true, the test fails and pytest shows us where.
The tests use made-up data, so they do not need the Kaggle file and never touch `data/questions.db`.

Run them with:
```
python -m pytest -v
```

### What we test (13 test functions, shown as 17 results)
One function runs 5 times with 5 different empty inputs, so pytest shows 17 results.

| Group | What is checked |
|---|---|
| Normal inputs (4) | cleaning, the counts, original text and source kept, balanced and repeatable holdout |
| Edge cases (7) | empty inputs, punctuation only, short text, holdout never in the index, the limit, repeated `qid`, missing file, wrong columns |
| Persistence (2) | data is still there after reopening the database, saving twice makes no copies |

### Worked example
```
def test_normalise_text_cleans_capitals_and_spaces():
    assert normalise_text("  How do I   RESET my Password? ") == "how do i reset my password?"
```
Left side: what our function really gives. Right side: what we expect. Same -> PASSED.

### How we know the tests are useful
We broke a copy of the code on purpose in 9 ways (for example: no lowercase, no duplicate check,
holdout checked by id only). Every time, at least one test failed. So the tests do catch mistakes.
