"""
test_evaluate.py  (RABBANIA)

Automated tests for eval/evaluate.py.

Run them with:  python -m pytest tests/test_evaluate.py -v
"""
import pytest

from eval.evaluate import (
    count_outcomes,
    exact_match,
    load_test_cases,
    precision_recall_f1,
    trigram_overlap,
)
from src.trigram_index import build_index, count_pieces, find_candidates


def test_exact_match_ignores_case_and_outer_spaces_only():
    assert exact_match("Reset my password ", "  reset MY password") is True
    assert exact_match("reset my password", "change my password") is False
    assert exact_match("reset my password?", "reset my password") is False   # punctuation counts


def test_trigram_overlap_is_the_same_as_fizzas_overlap():
    index = build_index([{"question_id": 1, "clean_text": "change my password"}])
    candidates, _ = find_candidates("reset my password", index, count_pieces(index))
    assert trigram_overlap("reset my password", "change my password") == pytest.approx(
        candidates[0]["overlap"])


@pytest.mark.parametrize("question1, question2", [("", ""), ("hi", "?!"), ("", "reset")])
def test_trigram_overlap_never_crashes_on_short_or_empty_text(question1, question2):
    assert trigram_overlap(question1, question2) == 0.0


def test_count_outcomes_counts_all_four_kinds():
    counts = count_outcomes([True, True, False, False], [1, 0, 1, 0])
    assert counts == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}


def test_precision_recall_f1_normal_case():
    precision, recall, f1 = precision_recall_f1({"tp": 19, "fp": 7, "fn": 9, "tn": 21})
    assert precision == pytest.approx(19 / 26)
    assert recall == pytest.approx(19 / 28)
    assert f1 == pytest.approx(2 * precision * recall / (precision + recall))


def test_precision_recall_f1_when_nothing_is_called_a_duplicate():
    # This is the exact-match baseline on our test cases: no division by zero.
    assert precision_recall_f1({"tp": 0, "fp": 0, "fn": 28, "tn": 28}) == (0.0, 0.0, 0.0)


def test_load_test_cases_reads_the_56_unseen_cases():
    test_cases = load_test_cases()
    assert len(test_cases) == 56
    assert sum(case["expected"] for case in test_cases) == 28
    assert test_cases[0]["case_id"] == 1
