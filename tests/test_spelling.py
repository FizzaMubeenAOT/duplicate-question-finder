"""
test_spelling.py  (RABBANIA)

Automated tests for "Did you mean...?": the functions in src/spelling.py, and the button on
the Search page.

Run them with:  python -m pytest tests/test_spelling.py -v
"""
import os

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import db
from src.spelling import count_letter_changes, count_words, find_correction, suggest_question

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")

# How many questions have each word. "goverment" is a mistake that is in the data 2 times.
COUNTS = {"weight": 300, "fast": 200, "password": 166, "government": 400, "goverment": 2,
          "router": 14, "lose": 250, "engineering": 500, "form": 90, "from": 900,
          "brings": 60, "bring": 80, "2016": 500}


@pytest.mark.parametrize("word, other, changes", [
    ("weihgt", "weight", 1),            # swap two letters
    ("fastt", "fast", 1),               # remove a letter
    ("pasword", "password", 1),         # add a letter
    ("passwird", "password", 1),        # replace a letter
    ("cat", "cat", 0),
    ("cat", "dog", 3),
    ("", "cat", 3), ("cat", "", 3), ("", "", 0),
])
def test_count_letter_changes(word, other, changes):
    assert count_letter_changes(word, other) == changes
    assert count_letter_changes(other, word) == changes      # the same in both directions


def test_count_words_counts_each_question_once():
    assert count_words([["my", "my", "cat"], ["my", "dog"]]) == {"my": 2, "cat": 1, "dog": 1}
    assert count_words([]) == {}


@pytest.mark.parametrize("word, correction", [
    ("weihgt", "weight"),
    ("fastt", "fast"),
    ("goverment", "government"),        # it is in our data, but it is still a mistake
    ("enginering", "engineering"),
])
def test_mistakes_get_a_correction(word, correction):
    assert find_correction(word, COUNTS) == correction


@pytest.mark.parametrize("word", [
    "router",                           # we know this word
    "rabbania", "zzzqqqzz",             # nothing is close
    "frm",                              # too short to be sure
    "eight",                            # another first letter than "weight"
    "routers", "passwords",             # only an extra "s"
    "2017x", "20161", "",
])
def test_words_without_a_correction(word):
    assert find_correction(word, COUNTS) is None


def test_the_more_common_word_wins_when_two_are_equally_close():
    assert find_correction("planx", {"plant": 30, "plane": 90, "plank": 30}) == "plane"


def test_suggestion_keeps_the_rest_of_the_question():
    pieces = suggest_question("Lose WEIHGT, Fastt?!", COUNTS)
    assert "".join(piece for piece, changed in pieces) == "Lose WEIGHT, Fast?!"
    assert [piece for piece, changed in pieces if changed] == ["WEIGHT", "Fast"]


@pytest.mark.parametrize("text", ["", "   ", "?!", "ab", "lose weight fast", "don't", "मेरा weight"])
def test_no_suggestion_when_nothing_is_wrong(text):
    assert suggest_question(text, COUNTS) == []


# common_words
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: nothing. The app uses a small database where "password" is in 25 questions.
@pytest.fixture
def common_words(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, [
        {"question_id": n, "source_pair_id": n, "source_column": "question1", "source_qid": n,
         "original_text": f"change my password {n}", "clean_text": f"change my password {n}"}
        for n in range(1, 26)])
    conn.close()
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()


# search_page
# What goes in:  the text to type.
# What comes out: the page after clicking Search.
def search_page(text):
    page = AppTest.from_file(APP_FILE, default_timeout=60).run()
    page.text_input[0].set_value(text)
    page = page.button[0].click().run()
    assert not page.exception
    return page


# suggestion_buttons
# What goes in:  the page.
# What comes out: the "Did you mean" buttons on it (an empty list if there is none).
def suggestion_buttons(page):
    return [button for button in page.button if button.label.startswith("Did you mean")]


def test_a_click_searches_for_the_suggestion(common_words):
    page = search_page("Change my pasword?")
    button, = suggestion_buttons(page)
    assert button.label == r"Did you mean: Change my **password**\?"
    assert page.text_input[0].value == "Change my pasword?"      # nothing changes by itself

    page = button.click().run()
    assert not page.exception
    assert page.text_input[0].value == "Change my password?"
    assert suggestion_buttons(page) == []


def test_the_button_also_helps_when_no_word_is_known(common_words):
    page = search_page("passwrod")
    assert "None of your words are in our dataset" in page.warning[0].value
    page = suggestion_buttons(page)[0].click().run()
    assert not page.warning
    assert page.text_input[0].value == "password"


def test_signs_in_the_question_are_not_formatting(common_words):
    label = suggestion_buttons(search_page("pasword *now* :smile: [a](b) $5"))[0].label
    assert label == r"Did you mean: **password** \*now\* \:smile\: \[a\]\(b\) \$5"


@pytest.mark.parametrize("text", ["change my password", "", "  ", "?!", "ab"])
def test_no_button_when_there_is_nothing_to_suggest(common_words, text):
    assert suggestion_buttons(search_page(text)) == []
