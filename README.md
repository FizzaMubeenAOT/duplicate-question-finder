# duplicate-question-finder
CIC-401 NLP Assignment (Group 8) – Duplicate Question Finder using character trigram index and TF-IDF cosine similarity

## Setup on a fresh computer

You need **Python 3.11 or newer** and **Git**. Check with `python --version` and `git --version`.
All commands below are run in a terminal, from the project folder.
Windows PowerShell commands are shown; the Mac/Linux version is given where it is different.

**1. Get the code**

```
git clone https://github.com/FizzaMubeenAOT/duplicate-question-finder.git
cd duplicate-question-finder
```

(Or download the ZIP from GitHub, unzip it, and open a terminal in that folder.)

**2. Make a virtual environment** (a private folder `.venv` for this project's packages)

```
python -m venv .venv
```

**3. Turn it on** (do this every time you open a new terminal)

```
.venv\Scripts\Activate.ps1
```

Mac/Linux: `source .venv/bin/activate`.
You should now see `(.venv)` at the start of the line.
If Windows says "running scripts is disabled", run this once and try again:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**4. Install the packages** (pandas, streamlit, pytest; versions are pinned in `requirements.txt`)

```
python -m pip install -r requirements.txt
```

**5. Check it works**

```
python -m pytest
```

You should see `123 passed`. The tests do not need the Kaggle file.

**Then:** download the dataset, import it, and run the app (the next three sections, in order).

## Dataset

| Item | Value |
|---|---|
| Name | Question Pairs Dataset (published by Quora on Kaggle) |
| URL | https://www.kaggle.com/datasets/quora/question-pairs-dataset |
| Version | Version 2 |
| File | `questions.csv` (60.75 MB, 404,351 rows) |
| License | Subject to Quora's Terms of Service, allowing for non-commercial use |

**Fields**

| Field | Meaning |
|---|---|
| `id` | the id for each question pair |
| `qid1` | the id for question 1 in the pair |
| `qid2` | the id for question 2 in the pair |
| `question1` | the full text for question 1 |
| `question2` | the full text for question 2 |
| `is_duplicate` | 1 if the two questions mean the same thing, 0 if not |

**How to get it:** sign in to Kaggle, open the URL above, click **Download**, unzip,
and put `questions.csv` in the `data/` folder. The data is never committed to Git.

## Import the data

From the project folder, with the virtual environment active:

```
python -m src.import_data
```

This reads `data/questions.csv`, keeps 60 labelled pairs aside as unseen test cases,
collects up to 50,000 single questions, and saves everything in `data/questions.db` (SQLite).
It takes about 15 seconds and prints this report:

| Count | Value |
|---|---|
| Pairs read from CSV | 404,351 |
| Pairs kept aside (holdout, unseen test cases) | 60 (30 duplicate, 30 not) |
| Pairs left for the index | 403,866 |
| Question slots read (2 per pair, until the limit) | 53,821 |
| **Questions accepted** | **50,000** |
| Skipped: blank | 0 |
| Skipped: no letters or digits | 4 |
| Skipped: exact duplicate (same cleaned text) | 3,817 |

The counts are also saved in the `import_stats` table.
Each question keeps its original text and a separate cleaned copy, plus `source_pair_id`
and `source_column` (the original record in the CSV).

## Run the app

Run the import first (see above), then:

```
python -m streamlit run app.py
```

Your browser opens the page. Type a question and click **Search**.
The first start takes a few seconds, because the app builds the trigram index.
Press Ctrl+C in the terminal to stop the app.

## Test cases

`eval/test_cases.csv` is already in the project. It was made one time, before tuning, from the
holdout pairs with `python -m eval.make_test_cases`. Do not change it. The questions come from
the Quora dataset above and follow the same license.

## Evaluation (our method vs the baseline)

Run the import first (see above), then:

```
python -m eval.evaluate
```

This scores the 56 unseen pairs in `eval/test_cases.csv` (28 duplicates, 28 not) with three methods
and prints precision, recall and F1 for each, followed by the pairs our method got wrong:

| Method | Precision | Recall | F1 |
|---|---|---|---|
| Exact match (baseline: same text after lowercase + strip) | 0.000 | 0.000 | **0.000** |
| TF-IDF only (cosine >= 0.32) | 0.600 | 0.964 | 0.740 |
| **TF-IDF + trigram (our method)**: 0.3 x cosine + 0.7 x trigram overlap >= 0.40 | 0.639 | 0.821 | **0.719** |

**How the settings were chosen.** The threshold (0.40) and the TF-IDF weight (0.3) were tuned with:

```
python -m eval.tune
```

It uses 2000 *other* labelled pairs from `questions.csv` (1000 duplicates + 1000 not, fixed seed 8),
and never a test-case question. It tries every weight from 0.0 to 1.0 and every threshold from
0.20 to 0.95 and keeps the best F1. It takes a few seconds, because it reads the whole CSV.
The test cases were made before tuning and were never used to choose a setting.

**Full write-up:** [`eval/results.md`](eval/results.md) has the scores, two mistakes our method
made (with why), the improvement we tried, and one we propose.
A plain-English explanation is in [`docs/explain_evaluate.md`](docs/explain_evaluate.md).

## Run the tests

```
python -m pytest -v
```

The tests use small made-up data, so they work without the Kaggle file.
