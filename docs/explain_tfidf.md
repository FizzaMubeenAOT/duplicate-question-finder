# Explaining TF-IDF (Rabbania's part)

File: `src/tfidf.py`

## What this feature does

It turns a question into a list of **words with weights**.
A word that is rare in the whole dataset gets a high weight, because it tells us more
about the question. Later, `ranker.py` compares these weights to score two questions.

It is written by hand in plain Python (`re`, `math`, `collections`). No scikit-learn.

## Main functions

| Function | In | Out |
|---|---|---|
| `tokenise(text)` | a question | a list of small-letter words |
| `compute_idf(...)` | *(coming next)* | |
| `term_frequency(...)` | *(coming later)* | |
| `tfidf_vector(...)` | *(coming later)* | |

---

## Step 1: `tokenise(text)`

### What it does
Splits a question into words so we can count them.

### How it works (4 steps)
1. **Not text?** If the input is not text (for example `None`, or an empty cell from the CSV),
   give back `[]` straight away, so nothing crashes.
2. **Small letters.** `text.lower()` makes "Password" and "password" the same word.
3. **Remove apostrophes.** `"can't"` becomes `"cant"`, so it stays one word.
4. **Find the words.** The pattern `[a-z0-9]+` means "one or more letters or digits in a row".
   Spaces and punctuation (`! ? , .`) are not part of the pattern, so they split the words
   and are thrown away.

### Worked example
Input: `"Reset my Password!"`

| Step | Value |
|---|---|
| Input | `"Reset my Password!"` |
| After `.lower()` | `"reset my password!"` |
| After removing apostrophes | `"reset my password!"` (no change, there were none) |
| After finding words | `['reset', 'my', 'password']` |

Second example: `"Can't log in"` → `"can't log in"` → `"cant log in"` → `['cant', 'log', 'in']`

### Edge cases (never crash)

| Input | Output | Why |
|---|---|---|
| `""` (empty) | `[]` | no letters at all |
| `"   "` (only spaces) | `[]` | spaces are not letters |
| `"?!?"` (only punctuation) | `[]` | punctuation is not letters |
| `None` | `[]` | not text, so we stop early |
| `"hi"` (very short) | `['hi']` | short words are still fine |

The app will check for an empty list and show a friendly message like
"Please type a question with some words in it."

### One limitation (good to mention in the video)
Letters outside a–z are dropped. For example `"café"` becomes `['caf']`.
Almost all Quora questions are in English, so this rarely matters.

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise; print(tokenise('Reset my Password!')); print(tokenise('   ')); print(tokenise('?!?'))"
```
You should see:
```
['reset', 'my', 'password']
[]
[]
```
