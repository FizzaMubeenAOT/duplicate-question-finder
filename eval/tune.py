"""
tune.py  (RABBANIA)

Chooses our settings (the threshold and TFIDF_WEIGHT) WITHOUT looking at the
56 test cases. It uses OTHER labelled pairs from questions.csv: a "tuning set".

Why: the teacher's rule says the test cases are made before tuning and never changed,
and Fizza's notes say we must not choose the threshold by looking at them.
So we tune here, on different pairs, and then run eval/evaluate.py ONCE with the result.

The tuning set:
- 1000 duplicate pairs + 1000 not-duplicate pairs (balanced, like the test file),
  picked at random with a fixed seed, so every run picks the same pairs.
- No pair that uses a test-case question (checked by question id AND by text),
  and no pair with a blank question.

Written by hand in plain Python. No scikit-learn.

Run it with:  python -m eval.tune
"""
import random

from eval.evaluate import count_outcomes, precision_recall_f1, trigram_overlap
from src import db
from src.import_data import normalise_text, read_pairs
from src.ranker import cosine_similarity, final_score, is_duplicate
from src.tfidf import compute_idf, tfidf_vector, tokenise

PAIRS_PER_LABEL = 1000
TUNING_SEED = 8                      # our group number, so it is easy to remember

# The settings we try. TFIDF_WEIGHT 1.0 means "TF-IDF only" (no trigram at all).
WEIGHTS_TO_TRY = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
THRESHOLDS_TO_TRY = [round(0.20 + 0.01 * step, 2) for step in range(76)]   # 0.20 ... 0.95


# blocked_questions
# What goes in:  the holdout pairs (the test cases come from these).
# What comes out: two sets: the question ids and the cleaned texts of every
#                 holdout question. A tuning pair must not use any of them.
# Tiny example:  blocked_questions([{"qid1": 13, "qid2": 14, "question1": "A?", "question2": "B?", ...}])
#                -> ({13, 14}, {"a?", "b?"})
def blocked_questions(holdout_pairs):
    blocked_ids = set()
    blocked_texts = set()
    for pair in holdout_pairs:
        blocked_ids.update([pair["qid1"], pair["qid2"]])
        blocked_texts.update([normalise_text(pair["question1"]), normalise_text(pair["question2"])])
    return blocked_ids, blocked_texts


# can_use_for_tuning
# What goes in:  one pair, and the blocked ids and texts.
# What comes out: True if the pair has two real questions and uses NO test-case question.
# Tiny example:  can_use_for_tuning({"qid1": 1, "qid2": 2, "question1": "A?", "question2": "C?"},
#                                   {13, 14}, {"a?"}) -> False   (the text "a?" is blocked)
def can_use_for_tuning(pair, blocked_ids, blocked_texts):
    text1 = normalise_text(pair["question1"])
    text2 = normalise_text(pair["question2"])
    if text1 == "" or text2 == "":
        return False
    if pair["qid1"] in blocked_ids or pair["qid2"] in blocked_ids:
        return False
    return text1 not in blocked_texts and text2 not in blocked_texts


# pick_tuning_pairs
# What goes in:  all pairs from questions.csv, the holdout pairs, how many pairs
#                of each label we want, and the random seed.
# What comes out: a balanced list: per_label duplicates + per_label not-duplicates.
# Tiny example:  pick_tuning_pairs(pairs, holdout_pairs, per_label=2) -> 4 pairs (2 + 2)
def pick_tuning_pairs(pairs, holdout_pairs, per_label=PAIRS_PER_LABEL, seed=TUNING_SEED):
    blocked_ids, blocked_texts = blocked_questions(holdout_pairs)
    shuffled = list(pairs)
    random.Random(seed).shuffle(shuffled)

    chosen = {0: [], 1: []}
    for pair in shuffled:
        label = int(pair["is_duplicate"])
        if len(chosen[label]) < per_label and can_use_for_tuning(pair, blocked_ids, blocked_texts):
            chosen[label].append(pair)
        if len(chosen[0]) == per_label and len(chosen[1]) == per_label:
            break
    return chosen[1] + chosen[0]


# score_pairs
# What goes in:  the tuning pairs and the IDF dictionary.
# What comes out: one dictionary per pair with its cosine, its trigram overlap and
#                 the expected answer. We work these out ONCE, then try every setting fast.
# Tiny example:  score_pairs([{"question1": "reset my password",
#                             "question2": "change my password", "is_duplicate": 1}], idf)
#                -> [{"cosine": 0.544, "overlap": 0.645, "expected": 1}]
def score_pairs(pairs, idf):
    scored = []
    for pair in pairs:
        cosine = cosine_similarity(tfidf_vector(tokenise(pair["question1"]), idf),
                                   tfidf_vector(tokenise(pair["question2"]), idf))
        scored.append({
            "cosine": cosine,
            "overlap": trigram_overlap(pair["question1"], pair["question2"]),
            "expected": int(pair["is_duplicate"]),
        })
    return scored


# f1_for_setting
# What goes in:  the scored pairs, one TFIDF_WEIGHT and one threshold.
# What comes out: (precision, recall, f1) of our method with that setting.
# Tiny example:  f1_for_setting([{"cosine": 0.8, "overlap": 0.6, "expected": 1}], 0.5, 0.6)
#                -> (1.0, 1.0, 1.0)      (final 0.7 >= 0.6, and it is a duplicate)
def f1_for_setting(scored, weight, threshold):
    predictions = []
    for item in scored:
        score = final_score(item["cosine"], item["overlap"], tfidf_weight=weight)
        predictions.append(is_duplicate(score, threshold))
    expected = [item["expected"] for item in scored]
    return precision_recall_f1(count_outcomes(predictions, expected))


# best_threshold
# What goes in:  the scored pairs and one TFIDF_WEIGHT.
# What comes out: a dictionary with the threshold that gives the HIGHEST F1 for that
#                 weight, and its precision, recall and F1. If two thresholds tie,
#                 the smaller one wins (it is the first one we try).
# Tiny example:  best_threshold(scored, 1.0) -> {"weight": 1.0, "threshold": 0.55, "f1": 0.71, ...}
def best_threshold(scored, weight, thresholds=THRESHOLDS_TO_TRY):
    best = None
    for threshold in thresholds:
        precision, recall, f1 = f1_for_setting(scored, weight, threshold)
        if best is None or f1 > best["f1"]:
            best = {"weight": weight, "threshold": threshold,
                    "precision": precision, "recall": recall, "f1": f1}
    return best


# main
# What goes in:  nothing.
# What comes out: nothing. It picks the tuning pairs, finds the best threshold for
#                 every TFIDF_WEIGHT, and prints them, the best overall, and
#                 the best for "TF-IDF only" (weight 1.0).
def main():
    conn = db.connect()
    db.create_tables(conn)
    questions = db.load_questions(conn)
    holdout_pairs = db.load_holdout(conn)
    conn.close()
    if not questions or not holdout_pairs:
        print("No questions or holdout pairs found. Please run this first: python -m src.import_data")
        return

    idf = compute_idf([tokenise(question["original_text"]) for question in questions])
    tuning_pairs = pick_tuning_pairs(read_pairs(), holdout_pairs)
    scored = score_pairs(tuning_pairs, idf)
    print(f"Tuning set: {len(tuning_pairs)} pairs "
          f"({sum(item['expected'] for item in scored)} duplicates), none from the test cases.\n")

    print(f"{'TFIDF_WEIGHT':>12} {'best threshold':>15} {'Precision':>10} {'Recall':>7} {'F1':>6}")
    results = []
    for weight in WEIGHTS_TO_TRY:
        best = best_threshold(scored, weight)
        results.append(best)
        print(f"{weight:>12} {best['threshold']:>15} {best['precision']:>10.3f} "
              f"{best['recall']:>7.3f} {best['f1']:>6.3f}")

    overall = max(results, key=lambda result: result["f1"])
    tfidf_only = results[-1]
    print(f"\nBest overall:  TFIDF_WEIGHT = {overall['weight']}, "
          f"threshold = {overall['threshold']}  (F1 {overall['f1']:.3f})")
    print(f"TF-IDF only:   threshold = {tfidf_only['threshold']}  (F1 {tfidf_only['f1']:.3f})")


if __name__ == "__main__":
    main()
