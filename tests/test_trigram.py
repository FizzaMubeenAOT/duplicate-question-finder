"""
test_trigram.py  (FIZZA)

Automated tests for src/trigram_index.py.

Run them with:  python -m pytest tests/test_trigram.py -v
"""
import pytest

from src.trigram_index import (
    build_index,
    count_pieces,
    find_candidates,
    input_problem,
    make_trigrams,
    shared_trigrams,
)


# ---------- Normal inputs ----------

def test_make_trigrams_gives_pieces_in_order():
    assert make_trigrams("My pass?") == ["my ", "y p", " pa", "pas", "ass"]


def test_password_question_shares_more_than_router_question():
    question = set(make_trigrams("reset my password"))
    shared_with_password = question & set(make_trigrams("change my password"))
    shared_with_router = question & set(make_trigrams("reset my router"))

    assert len(shared_with_password) == 10
    assert len(shared_with_router) == 7


def test_capitals_spaces_and_punctuation_do_not_matter():
    assert make_trigrams("  Reset   my PASSWORD?! ") == make_trigrams("reset my password")


def test_repeated_piece_is_kept_once():
    assert make_trigrams("banana") == ["ban", "ana", "nan"]     # "ana" appears twice


# ---------- Edge cases ----------

@pytest.mark.parametrize("bad_input", ["", "   ", "?!..", "hi", "C++", None, float("nan")])
def test_empty_short_or_punctuation_gives_empty_list(bad_input):
    assert make_trigrams(bad_input) == []


def test_exactly_three_characters_gives_one_piece():
    assert make_trigrams("cat") == ["cat"]


# ---------- build_index ----------

def test_build_index_lists_the_questions_for_each_piece():
    questions = [
        {"question_id": 1, "clean_text": "my cat"},
        {"question_id": 2, "clean_text": "my car"},
    ]
    assert build_index(questions) == {
        "my ": [1, 2], "y c": [1, 2], " ca": [1, 2], "cat": [1], "car": [2],
    }


def test_build_index_lists_a_question_once_per_piece():
    index = build_index([{"question_id": 5, "clean_text": "banana"}])
    assert index["ana"] == [5]           # "ana" is in "banana" twice, but 5 is listed once


def test_build_index_with_nothing_to_index():
    assert build_index([]) == {}
    assert build_index([{"question_id": 1, "clean_text": "hi"}]) == {}


# ---------- count_pieces and find_candidates ----------

# search
# What goes in:  the user's text, a list of question texts, and the shortlist size.
# What comes out: what find_candidates gives. The questions get the ids 1, 2, 3 ...
# Tiny example:  search("my cat", ["my cat", "my car"]) -> (2 candidates, 2)
def search(text, question_texts, max_candidates=500):
    questions = []
    for number, question_text in enumerate(question_texts, start=1):
        questions.append({"question_id": number, "clean_text": question_text})
    index = build_index(questions)
    return find_candidates(text, index, count_pieces(index), max_candidates)


def test_count_pieces():
    assert count_pieces({"cat": [1], "my ": [1, 2]}) == {1: 2, 2: 1}


def test_find_candidates_counts_and_ranks():
    candidates, total_matches = search("my cat", ["my car", "my cat", "blue sky"])
    assert candidates == [
        {"question_id": 2, "shared_count": 4, "overlap": 1.0},
        {"question_id": 1, "shared_count": 3, "overlap": 0.75},
    ]
    assert total_matches == 2            # "blue sky" shares nothing


def test_password_candidate_is_above_router_candidate():
    candidates, _ = search("reset my password", ["reset my router", "change my password"])
    assert [c["question_id"] for c in candidates] == [2, 1]
    assert [c["shared_count"] for c in candidates] == [10, 7]


def test_long_question_does_not_win_only_because_it_is_long():
    long_text = "reset my password please because last week somebody locked the whole account"
    candidates, _ = search("reset my password", [long_text, "reset my passwords"])
    assert candidates[0]["question_id"] == 2


def test_shortlist_size_is_respected():
    candidates, total_matches = search("my cat", ["my cat", "my car", "my cap"], max_candidates=2)
    assert len(candidates) == 2
    assert total_matches == 3            # we still report how many matched


@pytest.mark.parametrize("bad_input", ["", "   ", "?!..", "hi", None, "zzzqqq"])
def test_find_candidates_with_nothing_to_find(bad_input):
    assert search(bad_input, ["my cat", "my car"]) == ([], 0)


# ---------- shared_trigrams and input_problem ----------

def test_shared_trigrams_gives_the_evidence():
    assert shared_trigrams("my cat", "my car") == ["my ", "y c", " ca"]
    assert shared_trigrams("my cat", "") == []


@pytest.mark.parametrize("text, expected_words", [
    ("", "type a question"),
    ("   ", "type a question"),
    ("?!..", "only see punctuation"),
    ("hi", "too short"),
])
def test_input_problem_gives_a_friendly_message(text, expected_words):
    assert expected_words in input_problem(text)


def test_input_problem_is_empty_for_a_good_question():
    assert input_problem("reset my password") == ""
