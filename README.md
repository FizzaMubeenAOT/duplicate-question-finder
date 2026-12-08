# duplicate-question-finder
CIC-401 NLP Assignment (Group 8) – Duplicate Question Finder using character trigram index and TF-IDF cosine similarity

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

The exact import command will be added here when the import script is ready.
