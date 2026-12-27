# duplicate-question-finder
CIC-401 NLP Assignment (Group 8) – Duplicate Question Finder using character trigram index and TF-IDF cosine similarity

## Team

| Name | Roll number | Contribution |
|---|---|---|
| Fizza Mubeen Siddiqui | 23SP-070-CS | Data import and cleaning (`src/import_data.py`), character trigram index and candidate search (`src/trigram_index.py`), the unseen test cases, the app's candidate panel, and their tests |
| Rabbania Akhter | 23SP-064-CS | TF-IDF (`src/tfidf.py`), cosine similarity, ranking, threshold and evidence (`src/ranker.py`), the app's score-and-rank panel, evaluation and tuning (`eval/`), and their tests |

Shared: `app.py`, `src/db.py`, `README.md`, `AI_USE.md`.

## How it works

A user types a question. The app finds questions in the dataset that mean the same thing,
ranks them, says which ones are duplicates, and shows the evidence. Two methods, both written
by hand in plain Python (no scikit-learn or other similarity libraries):

1. **Character trigram index (find candidates fast).** Each question is cut into 3-character
   pieces (`"reset"` -> `res`, `ese`, `set`). An inverted index maps every piece to the questions
   that contain it, so the app only looks at questions that share pieces with yours
   (up to 500 candidates). Trigram overlap = 2 x shared pieces / (pieces in both questions).
2. **TF-IDF + cosine similarity (score and rank).** Each question becomes a list of word weights:
   TF (how often the word is in the question) x IDF (how rare the word is in all 50,000 questions).
   Cosine similarity compares the two lists (0 = nothing shared, 1 = the same).

**Final score** = 0.3 x TF-IDF cosine + 0.7 x trigram overlap. A score **at or above 0.40** is a
**duplicate**. Both numbers were tuned on separate labelled pairs (see Evaluation).

**Evidence shown in the app:** shared trigrams, number of candidates, shared words with their
TF-IDF weights and how much each word adds to the cosine, the different words, the cosine score, the trigram overlap,
the final score, and whether it crossed the threshold.

**Acceptance check** (with the IDF of our 50,000 questions):

| Your question | Compared with | TF-IDF cosine | Trigram overlap | Final score |
|---|---|---|---|---|
| reset my password | **change my password** | 0.544 | 0.645 | **0.615** (higher) |
| reset my password | reset my router | 0.543 | 0.500 | 0.513 (lower) |

The shared evidence is "my" + "password" for the first pair and "reset" + "my" for the second;
the long shared word "password" matches more trigrams, so the first pair wins.
This is checked automatically by `tests/test_ranker.py` and `tests/test_trigram.py`.

## Project layout

```
app.py                   Streamlit app: a side panel and eight pages: Search (the answer and its
                         evidence), Compare (which of two questions is closer), Step by step
                         (every number of the method), History, Saved, Evaluation, Settings,
                         Log in
style.css                the look of the side panel, the header, the marked words and the cards
logo.svg                 the logo (two speech bubbles that overlap)
.streamlit/config.toml   the start colours of the parts that Streamlit draws
requirements.txt         pinned packages: pandas, streamlit, pytest
src/db.py                SQLite helpers (tables: questions, import_stats, holdout_pairs,
                         evaluation_results, app_settings, history, saved_results, feedback,
                         users)
src/library.py           saves the history, the saved answers and right / wrong
src/login.py             accounts with scrambled (hashed) passwords
src/spelling.py          "Did you mean...?": counts letter changes and suggests a word
src/settings.py          the choices on the Settings page and the three colours
src/import_data.py       load the Kaggle CSV, clean, count accepted/skipped, save to SQLite
src/trigram_index.py     make trigrams, build the inverted index, find candidates
src/tfidf.py             tokenise, IDF, TF, TF-IDF vectors
src/ranker.py            cosine similarity, final score, ranking, threshold, evidence
eval/make_test_cases.py  made eval/test_cases.csv once, before tuning
eval/test_cases.csv      56 unseen labelled pairs (never used for tuning)
eval/tune.py             chooses the threshold and weight on other labelled pairs
eval/evaluate.py         baseline vs our method: precision, recall, F1
eval/results.md          scores, two mistakes with why, improvements
tests/                   323 pytest tests (normal inputs, edge cases, persistence)
docs/explain_*.md        plain-English explanation of each feature
AI_USE.md                log of how we used AI and how we checked its work
data/                    put questions.csv here; data/questions.db is made by the import
                         (neither is committed to Git)
```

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

You should see `323 passed`. The tests do not need the Kaggle file.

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

Your browser opens the **Log in** page. Click **Continue as guest** (no account needed), or create an
account. Then the Search page opens. Type a question and click **Search**, or click one of the examples.
The best match and the decision are at the top, and the evidence is in the three cards below.
Click **Show all ...** in a card to open its tables.

If a word looks like a spelling mistake, the app asks **Did you mean...?** Try "How can I lose weihgt
fastt?" and click the suggestion: the score goes from 0.745 to 0.919.

The **Compare** page (side panel on the left) already has our example in the boxes: "reset my password"
is closer to "change my password" (0.615) than to "reset my router" (0.513).
The **Step by step** page follows one question through the whole method: words, pieces, candidates,
TF-IDF weights, the two scores, and the decision.
Under an answer you can click **Save**, **Right** or **Wrong**. The **History** and **Saved** pages keep
your searches and answers in SQLite, so they are still there after a restart.
With an account you get your own history, saved answers and settings. If you reload the page, you are
logged out, but everything stays saved. This is a small login for a school project, so do not use a real password.
On the **Settings** page you can change the colour, the text size and the number of results. Your
choices are saved in SQLite (table `app_settings`). They never change a score or a decision.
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
and prints precision, recall and F1 for each, followed by the pairs our method got wrong.
The scores are also **saved in SQLite** (table `evaluation_results` in `data/questions.db`),
so they survive a restart: start the app and click **Evaluation**
in the side panel.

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
