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
| `trigram_overlap(q1, q2)` | Fizza's overlap formula for one pair: 2 x shared / (trigrams in 1 + trigrams in 2) |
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

## Results (threshold 0.5, NOT tuned yet)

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
