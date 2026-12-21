"""
test_tune.py  (RABBANIA)

Automated tests for eval/tune.py. The most important one checks that a tuning pair
can NEVER use a test-case question (by id or by text).

Run them with:  python -m pytest tests/test_tune.py -v
"""
from eval.tune import best_threshold, blocked_questions, can_use_for_tuning, pick_tuning_pairs

HOLDOUT = [{"qid1": 13, "qid2": 14, "question1": "Reset my password?", "question2": "Change it?"}]


def make_pair(pair_id, qid1, qid2, question1, question2, label):
    return {"id": pair_id, "qid1": qid1, "qid2": qid2,
            "question1": question1, "question2": question2, "is_duplicate": label}


def test_a_test_case_question_is_blocked_by_id_and_by_text():
    blocked_ids, blocked_texts = blocked_questions(HOLDOUT)
    same_id = make_pair(1, 13, 99, "Something new?", "Other?", 1)
    same_text = make_pair(2, 50, 51, "  RESET my password?", "Other?", 1)   # new id, same text
    fine = make_pair(3, 60, 61, "How do I cook rice?", "How to cook rice?", 1)
    assert can_use_for_tuning(same_id, blocked_ids, blocked_texts) is False
    assert can_use_for_tuning(same_text, blocked_ids, blocked_texts) is False
    assert can_use_for_tuning(fine, blocked_ids, blocked_texts) is True


def test_a_pair_with_a_blank_question_is_not_used():
    blocked_ids, blocked_texts = blocked_questions(HOLDOUT)
    blank = make_pair(4, 70, 71, "How do I cook rice?", float("nan"), 0)   # pandas gives NaN
    assert can_use_for_tuning(blank, blocked_ids, blocked_texts) is False


def test_pick_tuning_pairs_is_balanced_and_skips_test_questions():
    pairs = [make_pair(number, 100 + 2 * number, 101 + 2 * number,
                       f"Question {number} a?", f"Question {number} b?", number % 2)
             for number in range(20)]
    pairs.append(make_pair(99, 13, 300, "Reset my password?", "x?", 1))      # uses a test question
    chosen = pick_tuning_pairs(pairs, HOLDOUT, per_label=3, seed=8)

    assert len(chosen) == 6
    assert sum(pair["is_duplicate"] for pair in chosen) == 3
    assert 99 not in [pair["id"] for pair in chosen]
    assert chosen == pick_tuning_pairs(pairs, HOLDOUT, per_label=3, seed=8)  # same seed, same pairs


def test_best_threshold_finds_the_line_between_the_scores():
    scored = [{"cosine": 0.9, "overlap": 0.9, "expected": 1},
              {"cosine": 0.7, "overlap": 0.7, "expected": 1},
              {"cosine": 0.3, "overlap": 0.3, "expected": 0}]
    best = best_threshold(scored, weight=0.5, thresholds=[0.2, 0.5, 0.8])
    assert best["threshold"] == 0.5          # 0.2 lets in the 0.3 pair, 0.8 misses the 0.7 pair
    assert best["f1"] == 1.0
