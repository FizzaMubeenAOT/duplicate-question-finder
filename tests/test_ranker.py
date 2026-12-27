"""
test_ranker.py  (RABBANIA)

Automated tests for src/ranker.py.

Run them with:  python -m pytest tests/test_ranker.py -v
"""
import pytest

from src.ranker import (
    TFIDF_WEIGHT,
    apply_threshold,
    build_evidence,
    cosine_similarity,
    final_score,
    find_extra_words,
    find_shared_words,
    find_unknown_words,
    is_duplicate,
    mark_words,
    rank_candidates,
    vector_length,
)
from src.tfidf import compute_idf, tokenise
from src.trigram_index import build_index, count_pieces, find_candidates

# A tiny dataset for the IDF, the same as in docs/explain_ranker.md.
TINY_IDF = compute_idf([tokenise(text) for text in [
    "reset my password", "change my password", "reset my router", "how to cook rice",
]])

CANDIDATES = [(4, "how to cook rice"), (2, "change my password"),
              (3, "reset my router"), (5, "reset password")]


# ---------- vector_length and cosine_similarity ----------

def test_vector_length():
    assert vector_length({"a": 3.0, "b": 4.0}) == pytest.approx(5.0)
    assert vector_length({}) == 0.0


def test_cosine_of_a_question_with_itself_is_one():
    vector = {"reset": 0.43, "my": 0.33, "password": 0.43}
    assert cosine_similarity(vector, vector) == pytest.approx(1.0)


def test_cosine_uses_only_shared_words():
    score = cosine_similarity({"reset": 1.0, "password": 1.0}, {"change": 1.0, "password": 1.0})
    assert score == pytest.approx(0.5)


@pytest.mark.parametrize("vector_a, vector_b", [
    ({"reset": 1.0}, {"router": 1.0}),               # no shared words
    ({}, {"router": 1.0}),                           # one vector empty
    ({}, {}),                                        # both empty
])
def test_cosine_is_zero_without_shared_words_and_never_crashes(vector_a, vector_b):
    assert cosine_similarity(vector_a, vector_b) == 0.0


# ---------- final_score ----------

def test_final_score_mixes_cosine_and_trigram():
    assert final_score(0.566, 0.645, tfidf_weight=0.5) == pytest.approx(0.6055)
    assert final_score(0.4, 0.8, tfidf_weight=0.25) == pytest.approx(0.7)


def test_final_score_uses_the_tuned_weight_by_default():
    expected = TFIDF_WEIGHT * 0.566 + (1 - TFIDF_WEIGHT) * 0.645
    assert final_score(0.566, 0.645) == pytest.approx(expected)


def test_final_score_without_trigram_is_the_cosine():
    assert final_score(0.566, None) == 0.566


# ---------- rank_candidates ----------

def test_rank_candidates_puts_the_highest_score_first():
    results = rank_candidates("reset my password", CANDIDATES, TINY_IDF)
    assert [result["id"] for result in results] == [5, 2, 3, 4]
    assert results[0]["score"] == pytest.approx(0.8679, abs=0.0001)
    assert results[-1]["score"] == 0.0


def test_rank_candidates_with_no_candidates_or_no_words():
    assert rank_candidates("reset my password", [], TINY_IDF) == []
    for result in rank_candidates("?!?", CANDIDATES, TINY_IDF):
        assert result["score"] == 0.0


def test_trigram_overlap_lifts_change_my_password_above_reset_my_router():
    # The acceptance check from CLAUDE.md, using Fizza's real trigram code.
    questions = [{"question_id": 2, "clean_text": "change my password"},
                 {"question_id": 3, "clean_text": "reset my router"}]
    index = build_index(questions)
    candidates, _ = find_candidates("reset my password", index, count_pieces(index))
    overlaps = {candidate["question_id"]: candidate["overlap"] for candidate in candidates}
    pairs = [(2, "change my password"), (3, "reset my router")]

    tfidf_only = rank_candidates("reset my password", pairs, TINY_IDF)
    assert tfidf_only[0]["score"] == pytest.approx(tfidf_only[1]["score"])   # a tie

    mixed = rank_candidates("reset my password", pairs, TINY_IDF, overlaps)
    assert mixed[0]["text"] == "change my password"
    assert mixed[0]["score"] - mixed[1]["score"] > 0.05


# ---------- threshold ----------

@pytest.mark.parametrize("score, expected", [
    (0.87, True),
    (0.5, True),                     # exactly at the threshold counts as duplicate
    (0.4999999999999999, True),      # tiny computer rounding effect
    (0.18, False),
    (0.0, False),
])
def test_is_duplicate_with_threshold_half(score, expected):
    assert is_duplicate(score, 0.5) is expected


def test_apply_threshold_adds_a_decision_to_every_result():
    results = apply_threshold(rank_candidates("reset my password", CANDIDATES, TINY_IDF), 0.7)
    assert [result["is_duplicate"] for result in results] == [True, False, False, False]
    assert apply_threshold([]) == []


# ---------- evidence ----------

def test_find_unknown_words_lists_each_new_word_once():
    assert find_unknown_words(["reset", "wifi", "my", "wifi"], TINY_IDF) == ["wifi"]


def test_find_shared_words_puts_the_most_helpful_word_first():
    shared = find_shared_words({"reset": 0.43, "my": 0.33, "password": 0.43},
                               {"change": 0.56, "my": 0.33, "password": 0.43})
    assert [item["word"] for item in shared] == ["password", "my"]


def test_build_evidence_parts_add_up_to_the_cosine():
    evidence = build_evidence("reset my wifi password", "change my password", TINY_IDF,
                              trigram_score=0.645)
    total = sum(item["part_of_score"] for item in evidence["shared_words"])
    assert total == pytest.approx(evidence["cosine_score"])
    assert evidence["unknown_words"] == ["wifi"]
    assert evidence["score"] == pytest.approx(final_score(evidence["cosine_score"], 0.645))
    assert evidence["is_duplicate"] is True


@pytest.mark.parametrize("query, candidate", [
    ("?!?", "change my password"),
    ("pizza pasta", "change my password"),
    ("reset my password", ""),
    (None, None),
])
def test_build_evidence_never_crashes_on_bad_input(query, candidate):
    evidence = build_evidence(query, candidate, TINY_IDF)
    assert evidence["score"] == 0.0
    assert evidence["shared_words"] == []
    assert evidence["is_duplicate"] is False


# ---------- find_extra_words ----------

def test_find_extra_words_puts_the_rarest_word_first():
    idf = {"my": 3.59, "canada": 7.12, "trip": 6.0}
    assert find_extra_words(["my", "canada", "my", "trip"], ["trip"], idf) == ["canada", "my"]
    assert find_extra_words(["my", "xyzzy", "canada"], [], idf) == ["xyzzy", "canada", "my"]
    assert find_extra_words([], ["trip"], idf) == []
    assert find_extra_words(["trip"], ["trip"], idf) == []


def test_build_evidence_lists_the_different_words_of_both_questions():
    evidence = build_evidence("reset my password", "change my password", TINY_IDF)
    assert evidence["only_in_query"] == ["reset"]
    assert evidence["only_in_candidate"] == ["change"]


def test_every_word_is_either_shared_or_different():
    query, candidate = "reset my wifi password", "change my password now"
    evidence = build_evidence(query, candidate, TINY_IDF)
    shared = {item["word"] for item in evidence["shared_words"]}
    assert shared | set(evidence["only_in_query"]) == set(tokenise(query))
    assert shared | set(evidence["only_in_candidate"]) == set(tokenise(candidate))


# ---------- mark_words ----------

def test_mark_words_marks_same_and_different_words():
    assert mark_words("Reset my cat?", ["my", "dog"]) == [
        ("Reset", "different"), (" ", ""), ("my", "same"), (" ", ""),
        ("cat", "different"), ("?", "")]


@pytest.mark.parametrize("text", [
    "Can't I use 70k-80k laptops?", "What’s   new\n in C++ & <b>?", "?!", "", "'' ok", "café ñ 東京 now"])
def test_mark_words_keeps_the_text_and_agrees_with_tokenise(text):
    marked = mark_words(text, [])
    assert "".join(piece for piece, kind in marked) == text
    words = [word for piece, kind in marked if kind for word in tokenise(piece)]
    assert words == tokenise(text)
    assert all(kind == "same" for piece, kind in mark_words(text, tokenise(text)) if kind)
