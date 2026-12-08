"""
import_data.py  (FIZZA)

Loads the Kaggle CSV from the data/ folder, cleans the text,
counts rows read / accepted / skipped (blank or exact duplicate),
and saves the accepted questions into SQLite.

Code will be added step by step.
"""
import os
import re

import pandas as pd


# The most questions we put into the index. The teacher's minimum is 20,000.
# 50,000 keeps the app fast. Change this number if needed.
MAX_QUESTIONS = 50000

# Where the Kaggle file lives, and the columns it must have.
DEFAULT_CSV_PATH = os.path.join("data", "questions.csv")
REQUIRED_COLUMNS = ["id", "qid1", "qid2", "question1", "question2", "is_duplicate"]


# normalise_text
# What goes in:  one question text (it can also be empty or missing).
# What comes out: a cleaned copy. Lowercase, no spaces at the ends,
#                 and only single spaces between words.
#                 The original text is NOT changed.
# Tiny example:  normalise_text("  How do I   RESET my Password? ")
#                -> "how do i reset my password?"
def normalise_text(text):
    # pandas gives us NaN (a number) or None for an empty cell.
    # If it is not text, treat it as an empty question.
    if not isinstance(text, str):
        return ""

    cleaned = text.lower()                    # "  How do I   RESET ..." -> "  how do i   reset ..."
    cleaned = re.sub(r"\s+", " ", cleaned)    # many spaces/tabs/newlines -> one space
    cleaned = cleaned.strip()                 # remove spaces at the start and end
    return cleaned


# read_pairs
# What goes in:  the path to the Kaggle CSV file (default: data/questions.csv).
# What comes out: a pandas table (DataFrame). One row = one PAIR of questions,
#                 with the columns id, qid1, qid2, question1, question2, is_duplicate.
#                 If the file is missing or has the wrong columns, it stops with
#                 a clear message instead of a confusing crash.
# Tiny example:  pairs = read_pairs("data/questions.csv")
#                len(pairs) -> 404351   (rows read)
def read_pairs(csv_path=DEFAULT_CSV_PATH):
    # 1. Is the file there? If not, tell the user exactly what to do.
    if not os.path.exists(csv_path):
        raise FileNotFoundError(
            f"Could not find '{csv_path}'. Download questions.csv from Kaggle "
            "and put it in the data/ folder (see README)."
        )

    # 2. Load the whole CSV into a table. pandas is allowed here (only for loading).
    pairs = pd.read_csv(csv_path)

    # 3. Check that every column we need is there (protects us from a wrong file).
    missing = [name for name in REQUIRED_COLUMNS if name not in pairs.columns]
    if missing:
        raise ValueError(f"The file '{csv_path}' is missing these columns: {missing}")

    return pairs
