"""
test_tfidf.py  (RABBANIA)

Automated tests for src/tfidf.py.

Run them with:  python -m pytest tests/test_tfidf.py -v
"""
import pytest

from src.tfidf import compute_idf, term_frequency, tfidf_vector, tokenise

# The same 3 tiny questions we use in docs/explain_tfidf.md.
TINY_QUESTIONS = [
    ["reset", "my", "password"],
    ["change", "my", "password"],
    ["reset", "my", "router"],
]


# ---------- tokenise ----------

def test_tokenise_makes_small_letters_and_drops_punctuation():
    assert tokenise("Reset my Password!") == ["reset", "my", "password"]


def test_tokenise_keeps_words_with_apostrophes_together():
    assert tokenise("Can't log in") == ["cant", "log", "in"]
    assert tokenise("What\u2019s up") == ["whats", "up"]     # curly apostrophe


@pytest.mark.parametrize("text", ["", "   ", "?!?", None, 42])
def test_tokenise_gives_empty_list_when_there_are_no_words(text):
    assert tokenise(text) == []


# ---------- compute_idf ----------

def test_compute_idf_gives_rare_words_a_higher_weight():
    idf = compute_idf(TINY_QUESTIONS)
    assert idf["my"] == pytest.approx(1.0)          # in every question -> lowest
    assert idf["reset"] == pytest.approx(1.2877, abs=0.0001)
    assert idf["change"] == pytest.approx(1.6931, abs=0.0001)
    assert idf["change"] > idf["reset"] > idf["my"]


def test_compute_idf_counts_a_word_once_per_question():
    idf = compute_idf([["password", "password"], ["router"]])
    assert idf["password"] == pytest.approx(idf["router"])


def test_compute_idf_with_no_questions_or_no_words_gives_empty_dictionary():
    assert compute_idf([]) == {}
    assert compute_idf([[], []]) == {}


# ---------- term_frequency ----------

def test_term_frequency_counts_repeated_words():
    tf = term_frequency(tokenise("my password my password reset"))
    assert tf == {"my": 0.4, "password": 0.4, "reset": 0.2}


def test_term_frequency_values_add_up_to_one():
    tf = term_frequency(tokenise("How do I reset my password on my phone?"))
    assert sum(tf.values()) == pytest.approx(1.0)


def test_term_frequency_of_no_words_is_empty():
    assert term_frequency([]) == {}


# ---------- tfidf_vector ----------

def test_tfidf_vector_is_tf_times_idf():
    idf = compute_idf(TINY_QUESTIONS)
    vector = tfidf_vector(["reset", "my", "password"], idf)
    assert vector["reset"] == pytest.approx(idf["reset"] / 3)
    assert vector["my"] == pytest.approx(1 / 3)


def test_tfidf_vector_skips_unknown_words():
    idf = compute_idf(TINY_QUESTIONS)
    vector = tfidf_vector(tokenise("reset my wifi password"), idf)
    assert "wifi" not in vector
    assert set(vector) == {"reset", "my", "password"}
    assert vector["my"] == pytest.approx(0.25)      # TF still divides by all 4 words


@pytest.mark.parametrize("tokens, idf", [
    (["pizza", "pasta"], {"reset": 1.0}),            # only unknown words
    ([], {"reset": 1.0}),                            # no words
    (["reset"], {}),                                 # empty IDF dictionary
])
def test_tfidf_vector_gives_empty_vector_when_nothing_is_known(tokens, idf):
    assert tfidf_vector(tokens, idf) == {}
