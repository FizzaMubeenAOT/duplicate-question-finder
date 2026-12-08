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

### What it does, in 3 small steps
1. **Checks that the file exists.** If not, it stops with a clear message telling the user to
   download `questions.csv` and put it in `data/`.
2. **Loads the CSV** into a pandas table (a DataFrame). pandas is allowed, but only for loading.
3. **Checks the columns.** All 6 must be there: `id, qid1, qid2, question1, question2, is_duplicate`.
   If any are missing, we probably have the wrong file, so it stops with a clear message.

### Important: one row = one PAIR
Each row holds **two** questions (`question1` and `question2`) and a label `is_duplicate`.
So 404,351 rows means 808,702 question "slots". Many slots repeat the same question.
In step 4 we turn the pairs into a list of single questions.

### Worked example (good for the video)
```
pairs = read_pairs("data/questions.csv")
len(pairs)  -> 404351          <- this is our "rows read" number
```
First row of the table:

| id | qid1 | qid2 | question1 | question2 | is_duplicate |
|---|---|---|---|---|---|
| 0 | 1 | 2 | What is the step by step guide to invest in share market in india? | What is the step by step guide to invest in share market? | 0 |

Loading the whole file takes about 2 seconds.

### Edge cases
| Situation | What happens |
|---|---|
| File not in `data/` | `FileNotFoundError: Could not find 'data/questions.csv'. Download questions.csv from Kaggle and put it in the data/ folder (see README).` |
| Wrong CSV (other columns) | `ValueError: The file ... is missing these columns: [...]` |
| A question cell is empty | pandas puts `NaN` there; `normalise_text` turns it into `""` later. No crash. |
