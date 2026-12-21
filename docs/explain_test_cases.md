# Explain: Unseen Test Cases (shared)

## What this is
`eval/test_cases.csv` is our "exam paper". Each row has two real Quora questions and the
answer a human gave: `expected` = 1 (same meaning) or 0 (not the same).
Later, `eval/evaluate.py` checks how many our app gets right.

## How it was made
`python -m eval.make_test_cases` reads the holdout pairs from our database and writes the file.

| Function | What it does |
|---|---|
| `make_test_cases(holdout_pairs)` | turns each pair into one test case |
| `save_test_cases(test_cases, path)` | writes the CSV, but never over an existing file |

## Worked example
| case_id | pair_id | question1 | question2 | expected |
|---|---|---|---|---|
| 16 | 129716 | How safe is it for girls to travel alone in India? | How safe is it for a woman to travel alone in India? | 1 |
| 40 | 270074 | Which is the best laptop for photo editing under 70k INR? | Which is the best laptop currently for photo editing under 40k? | 0 |

Case 40 is tricky: almost the same words, but a different budget, so the answer is 0.

## Why 56 cases and not 60
The import kept 60 pairs aside. When we read all 60, 4 of them used sexual language that is
not suitable for a class file or our videos. We removed those 4 **before any tuning**, and the
reason is only the language, not how easy or hard they are. 2 were duplicates and 2 were not,
so the file is still balanced: **28 duplicates + 28 not duplicates**.
Their pair ids are listed in `EXCLUDED_PAIR_IDS` in `eval/make_test_cases.py`.

## The rules we follow
1. The cases are **unseen**: the import kept them out of the index (by id and by text).
2. The file is committed **before** the threshold is tuned.
3. After that, **nobody changes it**. The script refuses to overwrite it.
4. We do not choose the threshold by looking at these cases.

## Good to know
- **Exact matching finds none of the duplicates here**, because no pair has the same text
  after lowercase + strip. So the baseline will get F1 = 0.
- **Human labels are not perfect.** Case 25 asks to translate a "picture" and an "image" to
  English. The words mean the same, but the label is 0. We do not change labels.

## Edge case
If the import was never run, the script says: "No holdout pairs found. Please run this first".
