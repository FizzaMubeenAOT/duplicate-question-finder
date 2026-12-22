"""
make_test_cases.py  (SHARED - written with Fizza)

Makes eval/test_cases.csv from the 60 holdout pairs in our database
(minus the 4 in EXCLUDED_PAIR_IDS, so 56 test cases).
These pairs are UNSEEN: the import kept them out of the index.

IMPORTANT: this file is made ONE time, before the threshold is tuned.
After that nobody changes it. So the script refuses to overwrite it.

Run it with:  python -m eval.make_test_cases
"""
import csv
import os

from src import db


TEST_CASES_PATH = os.path.join("eval", "test_cases.csv")
COLUMNS = ["case_id", "pair_id", "question1", "question2", "expected"]

# Holdout pairs we leave out of the test cases, and why.
# We decided this on 2026-12-21, BEFORE any tuning, after reading all 60 pairs.
# Reason: sexual language that is not suitable for a class file and our videos.
# It is NOT about how easy or hard they are. 2 are duplicates and 2 are not,
# so the test cases stay balanced (28 + 28).
EXCLUDED_PAIR_IDS = [1770, 104088, 303600, 327206]


# make_test_cases
# What goes in:  the holdout pairs from db.load_holdout.
# What comes out: a list of test cases. "expected" is the human label:
#                 1 = duplicate, 0 = not a duplicate.
#                 Pairs in EXCLUDED_PAIR_IDS are left out.
# Tiny example:  [{"id": 7, "question1": "A?", "question2": "B?", "is_duplicate": 1, ...}]
#                -> [{"case_id": 1, "pair_id": 7, "question1": "A?",
#                     "question2": "B?", "expected": 1}]
def make_test_cases(holdout_pairs):
    test_cases = []
    for pair in holdout_pairs:
        if pair["id"] in EXCLUDED_PAIR_IDS:
            continue                          # skip it (see the reason at the top)
        test_cases.append({
            "case_id": len(test_cases) + 1,   # 1, 2, 3 ... with no gaps
            "pair_id": pair["id"],            # the original record ID in questions.csv
            "question1": pair["question1"],
            "question2": pair["question2"],
            "expected": pair["is_duplicate"],
        })
    return test_cases


# save_test_cases
# What goes in:  the test cases and the path of the CSV file.
# What comes out: nothing. It writes the file, but never over an existing one.
# Tiny example:  save_test_cases(test_cases, "eval/test_cases.csv")
def save_test_cases(test_cases, path=TEST_CASES_PATH):
    if os.path.exists(path):
        raise FileExistsError(
            f"'{path}' already exists. The test cases must not change after tuning starts, "
            "so it was NOT overwritten."
        )
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(test_cases)


# main
# What goes in:  nothing.
# What comes out: nothing. It makes the file and prints how many cases it has.
def main():
    conn = db.connect()
    db.create_tables(conn)
    holdout_pairs = db.load_holdout(conn)
    conn.close()

    if not holdout_pairs:
        print("No holdout pairs found. Please run this first: python -m src.import_data")
        return

    test_cases = make_test_cases(holdout_pairs)
    try:
        save_test_cases(test_cases)
    except FileExistsError as error:
        print(error)
        return

    duplicates = sum(case["expected"] for case in test_cases)
    print(f"Saved {len(test_cases)} test cases to {TEST_CASES_PATH}: "
          f"{duplicates} duplicate, {len(test_cases) - duplicates} not duplicate.")


if __name__ == "__main__":
    main()
