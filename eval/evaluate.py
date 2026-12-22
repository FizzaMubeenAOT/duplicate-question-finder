"""
evaluate.py  (RABBANIA)

Runs our method and the exact-match baseline on eval/test_cases.csv
and reports precision, recall and F1 for both.

Three methods are compared on the SAME 56 test cases:
- Baseline: exact match (after lowercase + strip)
- TF-IDF only: TF-IDF cosine >= its own tuned threshold (TFIDF_ONLY_THRESHOLD)
- TF-IDF + trigram (our final method): TFIDF_WEIGHT x cosine + (1 - TFIDF_WEIGHT) x trigram
  overlap >= DEFAULT_THRESHOLD

Both thresholds and TFIDF_WEIGHT were tuned with eval/tune.py on OTHER labelled pairs,
never on these test cases.

Written by hand in plain Python. No scikit-learn.

Run it with:  python -m eval.evaluate
"""
import csv
import os
from datetime import datetime

from src import db
from src.ranker import (
    DEFAULT_THRESHOLD,
    TFIDF_WEIGHT,
    cosine_similarity,
    final_score,
    is_duplicate,
)
from src.tfidf import compute_idf, tfidf_vector, tokenise
from src.trigram_index import make_trigrams, shared_trigrams

TEST_CASES_PATH = os.path.join("eval", "test_cases.csv")

# The best threshold for "TF-IDF only" (TFIDF_WEIGHT 1.0), found by eval/tune.py
# on 2000 other labelled pairs. Each method gets its OWN tuned threshold, so the
# comparison is fair.
TFIDF_ONLY_THRESHOLD = 0.32


# load_test_cases
# What goes in:  the path of the test cases CSV file.
# What comes out: a list of test cases, each a dictionary with case_id, pair_id,
#                 question1, question2 and expected (1 = duplicate, 0 = not).
# Tiny example:  load_test_cases("eval/test_cases.csv")[0]["expected"] -> 0
def load_test_cases(path=TEST_CASES_PATH):
    test_cases = []
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            row["case_id"] = int(row["case_id"])
            row["expected"] = int(row["expected"])
            test_cases.append(row)
    return test_cases


# exact_match
# What goes in:  two questions.
# What comes out: True if they are exactly the same after lowercase + strip (the baseline).
# Tiny example:  exact_match("Reset my password ", "reset my password") -> True
#                exact_match("reset my password", "change my password") -> False
def exact_match(question1, question2):
    return question1.lower().strip() == question2.lower().strip()


# trigram_overlap
# What goes in:  two questions.
# What comes out: the trigram overlap from 0 to 1, the SAME formula as Fizza's
#                 find_candidates: 2 x shared trigrams / (trigrams in 1 + trigrams in 2).
#                 If neither question has trigrams, it gives back 0.0.
# Tiny example:  trigram_overlap("reset my password", "change my password") -> 0.645
def trigram_overlap(question1, question2):
    total = len(make_trigrams(question1)) + len(make_trigrams(question2))
    if total == 0:
        return 0.0
    return 2 * len(shared_trigrams(question1, question2)) / total


# pair_scores
# What goes in:  two questions and the IDF dictionary.
# What comes out: two scores for the pair: the TF-IDF cosine, and our final
#                 score (cosine mixed with the trigram overlap).
# Tiny example:  pair_scores("reset my password", "change my password", idf)
#                -> (0.566, 0.605)        (with the real IDF)
def pair_scores(question1, question2, idf):
    cosine = cosine_similarity(tfidf_vector(tokenise(question1), idf),
                               tfidf_vector(tokenise(question2), idf))
    return cosine, final_score(cosine, trigram_overlap(question1, question2))


# count_outcomes
# What goes in:  the predictions (True/False) and the expected answers (1/0), in the same order.
# What comes out: a dictionary with 4 counts:
#                 tp = said duplicate, and it IS one     (true positive)
#                 fp = said duplicate, but it is NOT     (false positive)
#                 fn = said not duplicate, but it IS one (false negative)
#                 tn = said not duplicate, and it is NOT (true negative)
# Tiny example:  count_outcomes([True, True, False], [1, 0, 1]) -> {tp: 1, fp: 1, fn: 1, tn: 0}
def count_outcomes(predictions, expected):
    counts = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    for predicted, answer in zip(predictions, expected):
        if predicted and answer == 1:
            counts["tp"] += 1
        elif predicted and answer == 0:
            counts["fp"] += 1
        elif not predicted and answer == 1:
            counts["fn"] += 1
        else:
            counts["tn"] += 1
    return counts


# precision_recall_f1
# What goes in:  the 4 counts from count_outcomes.
# What comes out: (precision, recall, f1), each from 0 to 1.
#                 precision = tp / (tp + fp): when we said "duplicate", how often were we right?
#                 recall    = tp / (tp + fn): of the real duplicates, how many did we find?
#                 f1        = 2 x precision x recall / (precision + recall)
#                 If a division would be by zero, that number is 0.0 (no crash).
# Tiny example:  precision_recall_f1({"tp": 1, "fp": 1, "fn": 1, "tn": 0}) -> (0.5, 0.5, 0.5)
def precision_recall_f1(counts):
    said_duplicate = counts["tp"] + counts["fp"]
    real_duplicates = counts["tp"] + counts["fn"]
    precision = counts["tp"] / said_duplicate if said_duplicate > 0 else 0.0
    recall = counts["tp"] / real_duplicates if real_duplicates > 0 else 0.0
    if precision + recall == 0:
        return precision, recall, 0.0
    return precision, recall, 2 * precision * recall / (precision + recall)


# load_idf_from_database
# What goes in:  nothing (it uses our database, data/questions.db).
# What comes out: the IDF dictionary for all questions in the index, the same IDF the app uses.
#                 The test cases are NOT in the index (Fizza's import kept them out).
# Tiny example:  idf = load_idf_from_database();  idf["password"] -> about 7.9
def load_idf_from_database():
    conn = db.connect()
    db.create_tables(conn)
    questions = db.load_questions(conn)
    conn.close()
    return compute_idf([tokenise(question["original_text"]) for question in questions])


# make_result
# What goes in:  the method name, its threshold and TF-IDF weight (None if it has none),
#                its predictions, the expected answers, and the date and time of the run.
# What comes out: one dictionary with everything we save for that method:
#                 the 4 counts, precision, recall, f1, and the settings.
# Tiny example:  make_result("TF-IDF only", 0.32, 1.0, [True, False], [1, 1], "2026-12-21 22:10")
#                -> {"method": "TF-IDF only", "threshold": 0.32, "tfidf_weight": 1.0,
#                    "tp": 1, "fp": 0, "fn": 1, "tn": 0, "precision": 1.0, "recall": 0.5,
#                    "f1": 0.667, "run_at": "2026-12-21 22:10"}
def make_result(method, threshold, tfidf_weight, predictions, expected, run_at):
    counts = count_outcomes(predictions, expected)
    precision, recall, f1 = precision_recall_f1(counts)
    result = {"method": method, "threshold": threshold, "tfidf_weight": tfidf_weight,
              "precision": precision, "recall": recall, "f1": f1, "run_at": run_at}
    result.update(counts)
    return result


# save_results_to_database
# What goes in:  the list of results from make_result, and the database path.
# What comes out: nothing. It saves them in the evaluation_results table, so they are
#                 still there after the app (or the computer) restarts.
# Tiny example:  save_results_to_database([result1, result2, result3])
def save_results_to_database(results, db_path=None):
    conn = db.connect(db_path or db.DEFAULT_DB_PATH)
    db.create_tables(conn)
    db.save_evaluation(conn, results)
    conn.close()


# main
# What goes in:  nothing.
# What comes out: nothing. It scores every test case with the 3 methods, prints
#                 precision, recall and F1 for each, saves them in SQLite, and prints
#                 the mistakes of our method.
def main():
    if not os.path.exists(db.DEFAULT_DB_PATH):
        print("No database found. Please run this first: python -m src.import_data")
        return
    idf = load_idf_from_database()
    if not idf:
        print("The database has no questions. Please run this first: python -m src.import_data")
        return

    test_cases = load_test_cases()
    expected = [case["expected"] for case in test_cases]

    baseline, tfidf_only, ours = [], [], []
    for case in test_cases:
        cosine, score = pair_scores(case["question1"], case["question2"], idf)
        case["cosine"], case["score"] = cosine, score
        baseline.append(exact_match(case["question1"], case["question2"]))
        tfidf_only.append(is_duplicate(cosine, TFIDF_ONLY_THRESHOLD))
        ours.append(is_duplicate(score, DEFAULT_THRESHOLD))

    print(f"{len(test_cases)} test cases ({sum(expected)} duplicates). Tuned settings: "
          f"TF-IDF only threshold {TFIDF_ONLY_THRESHOLD}; ours TFIDF_WEIGHT {TFIDF_WEIGHT}, "
          f"threshold {DEFAULT_THRESHOLD}\n")
    run_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    results = [
        make_result("Exact match (baseline)", None, None, baseline, expected, run_at),
        make_result("TF-IDF only", TFIDF_ONLY_THRESHOLD, 1.0, tfidf_only, expected, run_at),
        make_result("TF-IDF + trigram (ours)", DEFAULT_THRESHOLD, TFIDF_WEIGHT, ours, expected, run_at),
    ]

    print(f"{'Method':28} {'TP':>3} {'FP':>3} {'FN':>3} {'TN':>3} {'Precision':>10} {'Recall':>7} {'F1':>6}")
    for r in results:
        print(f"{r['method']:28} {r['tp']:>3} {r['fp']:>3} {r['fn']:>3} {r['tn']:>3} "
              f"{r['precision']:>10.3f} {r['recall']:>7.3f} {r['f1']:>6.3f}")

    save_results_to_database(results)
    print(f"\nSaved to {db.DEFAULT_DB_PATH} (table evaluation_results), so the app can show them.")

    print("\nMistakes of our method (TF-IDF + trigram):")
    for case, predicted in zip(test_cases, ours):
        if predicted != (case["expected"] == 1):
            kind = "said duplicate, but NOT" if predicted else "missed a duplicate"
            print(f"  case {case['case_id']:>2} | {kind:24} | cosine {case['cosine']:.3f} "
                  f"| final {case['score']:.3f}")
            print(f"           Q1: {case['question1']}")
            print(f"           Q2: {case['question2']}")


if __name__ == "__main__":
    main()
