"""
import_data.py  (FIZZA)

Loads the Kaggle CSV from the data/ folder, cleans the text,
counts rows read / accepted / skipped (blank or exact duplicate),
and saves the accepted questions into SQLite.

Run the whole import with:  python -m src.import_data
"""
import os
import random
import re

import pandas as pd

from src import db


# The most questions we put into the index. The teacher's minimum is 20,000.
# 50,000 keeps the app fast. Change this number if needed.
MAX_QUESTIONS = 50000

# How many labelled pairs we keep OUT of the index, for testing.
# 60 = 30 duplicate pairs + 30 not-duplicate pairs (teacher needs at least 30 test cases).
HOLDOUT_SIZE = 60

# A fixed "seed" makes the random choice the same every time we run the program.
RANDOM_SEED = 42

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


# has_words
# What goes in:  one text.
# What comes out: True if the text has at least one letter or digit, else False.
#                 Works for letters in any language (e.g. "é" or "ب" count as letters).
# Tiny example:  has_words("reset my password?") -> True
#                has_words("?!..")               -> False
def has_words(text):
    # [^\W_] means "a letter or a digit" (\W = not a word character; we also exclude "_").
    return re.search(r"[^\W_]", text) is not None


# read_pairs
# What goes in:  the path to the Kaggle CSV file (default: data/questions.csv).
# What comes out: a plain Python list. One item = one PAIR of questions, stored
#                 as a dictionary with the keys id, qid1, qid2, question1,
#                 question2, is_duplicate.
#                 If the file is missing or has the wrong columns, it stops with
#                 a clear message instead of a confusing crash.
# Tiny example:  pairs = read_pairs("data/questions.csv")
#                len(pairs) -> 404351   (rows read)
#                pairs[0]   -> {"id": 0, "qid1": 1, "qid2": 2,
#                               "question1": "What is the step by step guide ...",
#                               "question2": "What is the step by step guide ...",
#                               "is_duplicate": 0}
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

    # 4. Turn the pandas table into a plain Python list of dictionaries.
    #    The teacher allows pandas ONLY for loading, so from here on we use plain Python.
    return pairs.to_dict("records")


# split_holdout
# What goes in:  the list of pairs from read_pairs.
# What comes out: two lists:
#                 - index_pairs:   pairs we may use to build the index
#                 - holdout_pairs: pairs we keep aside as UNSEEN test cases
#                 Half of the holdout pairs are duplicates (1), half are not (0).
#                 No question in the holdout appears in index_pairs.
# Tiny example:  5 pairs, holdout_size=2
#                holdout_pairs -> 1 duplicate pair + 1 not-duplicate pair
#                index_pairs   -> the other pairs, minus any pair that
#                                 shares a question id with the holdout
def split_holdout(pairs, holdout_size=HOLDOUT_SIZE, seed=RANDOM_SEED):
    # 1. A test case needs two real questions, so skip pairs with a blank question.
    usable = []
    for pair in pairs:
        if normalise_text(pair["question1"]) and normalise_text(pair["question2"]):
            usable.append(pair)

    # 2. Put the usable pairs into two groups by their label.
    duplicates = [pair for pair in usable if pair["is_duplicate"] == 1]
    not_duplicates = [pair for pair in usable if pair["is_duplicate"] == 0]

    # 3. Shuffle both groups. The fixed seed gives the same shuffle every run.
    rng = random.Random(seed)
    rng.shuffle(duplicates)
    rng.shuffle(not_duplicates)

    # 4. Take half of the holdout from each group, so it is balanced.
    half = holdout_size // 2
    holdout_pairs = duplicates[:half] + not_duplicates[:half]

    # 5. Remember every question used in the holdout: its id AND its cleaned text.
    #    (In this dataset the same text sometimes appears again with a NEW id,
    #    so checking the id alone is not enough.)
    holdout_qids = set()
    holdout_texts = set()
    for pair in holdout_pairs:
        holdout_qids.add(pair["qid1"])
        holdout_qids.add(pair["qid2"])
        holdout_texts.add(normalise_text(pair["question1"]))
        holdout_texts.add(normalise_text(pair["question2"]))

    # 6. Keep only pairs that do not use ANY holdout question (by id or by text).
    #    This makes sure the test questions are truly unseen by the index.
    index_pairs = []
    for pair in pairs:
        uses_holdout_id = pair["qid1"] in holdout_qids or pair["qid2"] in holdout_qids
        uses_holdout_text = (normalise_text(pair["question1"]) in holdout_texts
                             or normalise_text(pair["question2"]) in holdout_texts)
        if not uses_holdout_id and not uses_holdout_text:
            index_pairs.append(pair)

    return index_pairs, holdout_pairs


# collect_questions
# What goes in:  the index pairs (from split_holdout) and the most questions to keep.
# What comes out: two things:
#                 - questions: a list of single questions. Each one is a dictionary:
#                   question_id    our own number: 1, 2, 3 ... (always unique)
#                   source_pair_id the "id" of the row in the CSV it came from
#                   source_column  "question1" or "question2"
#                   source_qid     the qid from the CSV (NOT unique in this dataset,
#                                  so we keep it only for reference)
#                   original_text  the text exactly as in the file
#                   clean_text     our separate cleaned copy
#                 - stats: the counts the teacher wants (read, accepted, skipped and why)
#                 Each pair has TWO question "slots" (question1 and question2).
#                 We look at the slots one by one, in file order:
#                   blank text                    -> skipped_blank
#                   no letters or digits ("?")    -> skipped_no_words
#                   clean text already accepted   -> skipped_duplicate
#                   otherwise                     -> accepted
#                 We stop when we have max_questions accepted questions.
# Tiny example:  pairs: ("Reset my password", "reset my  password"), ("", "Buy a router"),
#                       ("?", "Buy a router")
#                -> questions: "Reset my password", "Buy a router"
#                -> stats: slots_read 6, accepted 2, skipped_blank 1,
#                          skipped_no_words 1, skipped_duplicate 2
def collect_questions(pairs, max_questions=MAX_QUESTIONS):
    questions = []
    seen_clean_texts = set()   # clean texts we already accepted (a set is fast to check)
    stats = {
        "slots_read": 0,
        "accepted": 0,
        "skipped_blank": 0,
        "skipped_no_words": 0,
        "skipped_duplicate": 0,
        "stopped_at_limit": False,
    }

    for pair in pairs:
        # Each pair gives us two slots: (column name, qid, text).
        slots = [
            ("question1", pair["qid1"], pair["question1"]),
            ("question2", pair["qid2"], pair["question2"]),
        ]

        for column, qid, original_text in slots:
            # Stop as soon as we have enough questions.
            if stats["accepted"] >= max_questions:
                stats["stopped_at_limit"] = True
                return questions, stats

            stats["slots_read"] += 1
            clean_text = normalise_text(original_text)

            if clean_text == "":
                stats["skipped_blank"] += 1
            elif not has_words(clean_text):
                stats["skipped_no_words"] += 1
            elif clean_text in seen_clean_texts:
                stats["skipped_duplicate"] += 1
            else:
                seen_clean_texts.add(clean_text)
                stats["accepted"] += 1
                questions.append({
                    "question_id": stats["accepted"],  # 1, 2, 3 ... our own unique number
                    "source_pair_id": pair["id"],      # where it came from in the CSV
                    "source_column": column,
                    "source_qid": qid,
                    "original_text": original_text,    # kept exactly as in the file
                    "clean_text": clean_text,          # our separate cleaned copy
                })

    return questions, stats


# run_import
# What goes in:  the CSV path and the database path (both have defaults).
# What comes out: the stats dictionary. Along the way it:
#                 1. reads the pairs           (read_pairs)
#                 2. keeps the holdout aside   (split_holdout)
#                 3. collects single questions (collect_questions)
#                 4. saves questions, holdout pairs and stats into SQLite
#                 5. prints the counts
# Tiny example:  run_import()  -> prints "pairs read: 404351 ... accepted: 50000 ..."
def run_import(csv_path=DEFAULT_CSV_PATH, db_path=db.DEFAULT_DB_PATH,
               max_questions=MAX_QUESTIONS):
    pairs = read_pairs(csv_path)
    index_pairs, holdout_pairs = split_holdout(pairs)
    questions, question_stats = collect_questions(index_pairs, max_questions)

    # All the counts in one dictionary, in the order we want to show them.
    stats = {
        "pairs_read": len(pairs),
        "holdout_pairs": len(holdout_pairs),
        "index_pairs": len(index_pairs),
        "max_questions": max_questions,
    }
    stats.update(question_stats)

    # Save everything into the SQLite file, so it survives a restart.
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, questions)
    db.save_holdout(conn, holdout_pairs)
    db.save_stats(conn, stats)
    conn.close()

    print_report(stats, db_path)
    return stats


# print_report
# What goes in:  the stats dictionary and the database path.
# What comes out: nothing. It prints the counts in a friendly way.
# Tiny example:  print_report({"pairs_read": 2, ...}, "data/questions.db")
def print_report(stats, db_path):
    print("=== Import report ===")
    print(f"Pairs read from CSV:          {stats['pairs_read']:,}")
    print(f"Pairs kept aside (holdout):   {stats['holdout_pairs']:,}")
    print(f"Pairs left for the index:     {stats['index_pairs']:,}")
    print(f"Question slots read:          {stats['slots_read']:,}")
    print(f"Questions accepted:           {stats['accepted']:,}")
    print(f"Skipped - blank:              {stats['skipped_blank']:,}")
    print(f"Skipped - no letters/digits:  {stats['skipped_no_words']:,}")
    print(f"Skipped - exact duplicate:    {stats['skipped_duplicate']:,}")
    if stats["stopped_at_limit"]:
        print(f"Stopped at the limit of {stats['max_questions']:,} questions.")
    print(f"Saved to: {db_path}")


# This part runs only when we start this file directly:
#   python -m src.import_data
if __name__ == "__main__":
    run_import()
