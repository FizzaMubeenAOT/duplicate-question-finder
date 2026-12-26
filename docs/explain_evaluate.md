# Explaining the evaluation (Rabbania's part)

File: `eval/evaluate.py`  ·  Run it with: `python -m eval.evaluate`

## What it does
It checks how good our method is on Fizza's **56 unseen test cases** (`eval/test_cases.csv`):
28 pairs that humans called duplicates and 28 that they did not.
It compares 3 methods on the **same** cases:

| Method | Says "duplicate" when ... |
|---|---|
| **Exact match** (baseline) | both questions are exactly the same after lowercase + strip |
| **TF-IDF only** | TF-IDF cosine >= threshold |
| **TF-IDF + trigram** (our final method) | 0.5 x cosine + 0.5 x trigram overlap >= threshold |

The IDF comes from the 50,000 questions in our database, the same IDF the app uses.
The test questions are **not** in the database (Fizza's import kept them out), so they are truly unseen.

## Main functions

| Function | What it does |
|---|---|
| `load_test_cases(path)` | reads the CSV into a list of dictionaries |
| `exact_match(q1, q2)` | the baseline: `q1.lower().strip() == q2.lower().strip()` |
| `trigram_overlap(q1, q2)` | (in `src/ranker.py`, the Compare page uses it too) Fizza's overlap formula for one pair: 2 x shared / (trigrams in 1 + trigrams in 2) |
| `pair_scores(q1, q2, idf)` | gives (cosine, final score) for one pair |
| `count_outcomes(predictions, expected)` | counts TP, FP, FN, TN |
| `precision_recall_f1(counts)` | turns the counts into precision, recall and F1 |

## The four counts

| | Human says **duplicate** (1) | Human says **not** (0) |
|---|---|---|
| We say **duplicate** | **TP** (true positive) ✅ | **FP** (false positive) ❌ |
| We say **not** | **FN** (false negative) ❌ | **TN** (true negative) ✅ |

## Precision, recall, F1
- **Precision** = TP / (TP + FP): *when we said "duplicate", how often were we right?*
- **Recall** = TP / (TP + FN): *of all the real duplicates, how many did we find?*
- **F1** = 2 x precision x recall / (precision + recall): one number that is only high when **both** are high.

If a division would be by zero (for example, a method that never says "duplicate"), the number is 0.0, not a crash.

## Step 1 results (threshold 0.5, NOT tuned yet)

| Method | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Exact match (baseline) | 0 | 0 | 28 | 28 | 0.000 | 0.000 | **0.000** |
| TF-IDF only | 19 | 7 | 9 | 21 | 0.731 | 0.679 | **0.704** |
| TF-IDF + trigram (ours) | 16 | 7 | 12 | 21 | 0.696 | 0.571 | **0.627** |

### Worked example: TF-IDF only
- TP = 19, FP = 7, FN = 9
- Precision = 19 / (19 + 7) = 19 / 26 = **0.731**
- Recall = 19 / (19 + 9) = 19 / 28 = **0.679**
- F1 = 2 x 0.731 x 0.679 / (0.731 + 0.679) = 0.993 / 1.410 = **0.704**

### What the results say
1. **The baseline finds nothing.** No test pair has exactly the same text, so exact match never says
   "duplicate": F1 = 0. Both our methods are much better.
2. **At threshold 0.5, adding the trigram overlap is WORSE on the test cases** (F1 0.627 vs 0.704).
   The overlap is usually **lower** than the cosine for real questions, so mixing it in pulls
   the final scores down, and more real duplicates fall under 0.5 (recall 0.571 vs 0.679).
   This is not a fair comparison yet: **each method needs its own tuned threshold**.
   The mix was chosen for the demo pair *before* we saw these results, and we must not change our
   choice or the threshold by looking at the test cases (that would be cheating).
   Next step: tune the threshold for each method on **other** labelled pairs, then run this once more.

## Examples of mistakes (our method, threshold 0.5)

| Case | Mistake | Final | Why |
|---|---|---|---|
| 41 | "government in Jamaica ... **Canada**" vs "... **Australia**": said duplicate, but NOT | 0.886 | almost all words and letters are the same; only one word differs, but it changes the meaning |
| 3 | "**hack** a WhatsApp **account**" vs "**read** someone else's WhatsApp **messages**": missed a duplicate | 0.322 | same meaning with **different words**; TF-IDF and trigrams only see matching words/letters |
| 25 | "translate this **picture**" vs "translate this **image**": said duplicate, but NOT | 0.733 | the human label is 0, even though the meaning looks the same (labels are not perfect) |

## Edge cases (never crash)
- No database: prints "No database found. Please run this first: python -m src.import_data"
- A method that never says duplicate (the baseline): precision, recall and F1 are 0.0
- Empty or very short text in `trigram_overlap`: 0.0

## Check it yourself
```powershell
.venv\Scripts\python.exe -m eval.evaluate
```
You should see the table above, then the list of mistakes of our method.

---

## Step 2: tuning (`eval/tune.py`) and the final results

### Why we need tuning
The threshold 0.5 and `TFIDF_WEIGHT` 0.5 were only guesses. But we are **not allowed** to pick them
by looking at the 56 test cases: that would be like seeing the exam answers before the exam.
So we use a **different** set of labelled pairs: the **tuning set**.

### The tuning set
- **2000 pairs** from `questions.csv`: 1000 duplicates + 1000 not (balanced, like the test file)
- picked at random with a fixed seed (`TUNING_SEED = 8`), so every run picks the same pairs
- **no** pair that uses a test-case question, checked by question **id** and by **text**
  (the same rule Fizza's import uses), and no pair with a blank question

### What we try
- `TFIDF_WEIGHT` from 0.0 to 1.0 (1.0 = TF-IDF only, 0.0 = trigram only)
- for each weight, every threshold from 0.20 to 0.95
- we keep the setting with the **highest F1** on the tuning set

### Tuning results (on the 2000 tuning pairs)

| TFIDF_WEIGHT | Best threshold | Precision | Recall | F1 |
|---|---|---|---|---|
| 0.0 (trigram only) | 0.37 | 0.633 | 0.931 | 0.754 |
| 0.1 | 0.36 | 0.630 | 0.949 | 0.757 |
| 0.2 | 0.37 | 0.636 | 0.942 | 0.760 |
| **0.3 (chosen)** | **0.40** | 0.653 | 0.911 | **0.761** |
| 0.4 | 0.40 | 0.653 | 0.906 | 0.759 |
| 0.5 | 0.39 | 0.648 | 0.917 | 0.759 |
| 0.6 | 0.37 | 0.636 | 0.929 | 0.755 |
| 0.7 | 0.37 | 0.633 | 0.922 | 0.751 |
| 0.8 | 0.33 | 0.614 | 0.945 | 0.744 |
| 0.9 | 0.33 | 0.613 | 0.934 | 0.740 |
| 1.0 (TF-IDF only) | 0.32 | 0.610 | 0.934 | 0.738 |

So we set `TFIDF_WEIGHT = 0.3` and `DEFAULT_THRESHOLD = 0.40` in `src/ranker.py`,
and `TFIDF_ONLY_THRESHOLD = 0.32` in `eval/evaluate.py` (so TF-IDF only also gets a fair, tuned threshold).
On the tuning set, mixing in the trigram overlap is a little better than TF-IDF only (0.761 vs 0.738).

### Final results on the 56 test cases (run ONCE, after tuning)

| Method | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Exact match (baseline) | 0 | 0 | 28 | 28 | 0.000 | 0.000 | **0.000** |
| TF-IDF only (threshold 0.32) | 27 | 18 | 1 | 10 | 0.600 | 0.964 | **0.740** |
| TF-IDF + trigram, ours (0.3 / 0.40) | 23 | 13 | 5 | 15 | 0.639 | 0.821 | **0.719** |

### What the final results say
1. Both methods are **far better than exact match** (F1 0.72 to 0.74 vs 0.00).
2. On the test cases, TF-IDF only has a slightly **higher F1** (0.740 vs 0.719), while ours has a
   higher **precision** (0.639 vs 0.600): ours says "duplicate" less often, and is right more often
   when it does. TF-IDF only finds more duplicates (recall 0.964) but makes 18 false alarms.
3. On the tuning set, ours was a little better (0.761 vs 0.738). With only 56 test cases, a difference
   of 0.02 in F1 is about **one or two cases**, so the two methods are really **about equal** here.
   We report this honestly and do **not** change our choice after seeing the test results.
4. The low thresholds (0.32 and 0.40) mean F1 rewards finding most duplicates (high recall),
   even with some false alarms.

### Check it yourself
```powershell
.venv\Scripts\python.exe -m eval.tune
```
```powershell
.venv\Scripts\python.exe -m eval.evaluate
```
`eval.tune` takes a few seconds (it reads all of `questions.csv`). You should see the two tables above.

---

## Step 3: saving the results in SQLite (so they survive a restart)

Teacher's rule 3: *"Save processed data and results in SQLite so they survive an app restart."*
Printing the scores is not enough: when the terminal closes, they are gone.
So `python -m eval.evaluate` now also saves them in our database file, `data/questions.db`.

### The new table: `evaluation_results` (in `src/db.py`)
One row per method:

| method | threshold | tfidf_weight | tp | fp | fn | tn | precision | recall | f1 | run_at |
|---|---|---|---|---|---|---|---|---|---|---|
| TF-IDF only | 0.32 | 1.0 | 27 | 18 | 1 | 10 | 0.600 | 0.964 | 0.740 | 2026-12-21 22:13 |
| TF-IDF + trigram (ours) | 0.4 | 0.3 | 23 | 13 | 5 | 15 | 0.639 | 0.821 | 0.719 | 2026-12-21 22:13 |
| Exact match (baseline) | (none) | (none) | 0 | 0 | 28 | 28 | 0.000 | 0.000 | 0.000 | 2026-12-21 22:13 |

The baseline has no threshold or weight, so SQLite stores `NULL` there (Python's `None`).

### Main functions

| Function | File | What it does |
|---|---|---|
| `make_result(method, threshold, tfidf_weight, predictions, expected, run_at)` | `eval/evaluate.py` | one dictionary per method: counts, precision, recall, F1, settings |
| `save_results_to_database(results)` | `eval/evaluate.py` | opens the database, makes sure the table is there, saves |
| `save_evaluation(conn, results)` | `src/db.py` | deletes the old rows, then inserts the new ones (never double copies) |
| `load_evaluation(conn)` | `src/db.py` | reads them back, best F1 first |
| `show_saved_evaluation(db_path)` | `app.py` | draws them on the **Evaluation** page |

### Worked example
1. Run `python -m eval.evaluate`. The last lines say:
   `Saved to data\questions.db (table evaluation_results), so the app can show them.`
2. Start the app and click **Evaluation** in the menu at the top (no search needed). It shows the 3 methods with precision, recall, F1 and "Last run".
3. Stop the app (Ctrl+C) and start it again: the page still shows them, because the app
   **reads them from the database file** every time, not from memory.

### Edge case
- **The evaluation was never run** (or the database is older and has no table yet):
  the app does not crash. The page says *"No evaluation saved yet. Run: `python -m eval.evaluate`"*.
  (`create_tables` uses `CREATE TABLE IF NOT EXISTS`, so it adds the missing table safely.)

### Tests (`tests/test_save_results.py`)
- save, **close the database, open it again**: the rows are still there (the "restart" test)
- saving twice keeps only the latest run
- empty before any run
- `make_result` counts correctly
- the app shows the saved results after a fresh start, and the friendly message when there are none
