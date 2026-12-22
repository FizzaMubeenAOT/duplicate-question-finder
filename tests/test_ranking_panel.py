"""
test_ranking_panel.py  (RABBANIA)

Automated tests for Rabbania's panel in app.py ("Step 2: Score and rank").
Streamlit's AppTest opens the page without a browser, types into the box and
clicks the button, like a real user.

Run them with:  python -m pytest tests/test_ranking_panel.py -v
"""
import os

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import db

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


# small_database
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: the path of a tiny database with 3 questions. The app uses it
#                 instead of our real one. (The same idea as Fizza's test_app.py.)
@pytest.fixture
def small_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    questions = []
    texts = ["change my password", "reset my router", "how to cook rice"]
    for number, text in enumerate(texts, start=1):
        questions.append({
            "question_id": number, "source_pair_id": number, "source_column": "question1",
            "source_qid": number, "original_text": text, "clean_text": text,
        })
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, questions)
    conn.close()

    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()
    return db_path


# search_page
# What goes in:  the text to type.
# What comes out: the page after clicking Search.
def search_page(text):
    page = AppTest.from_file(APP_FILE, default_timeout=60).run()
    page.text_input[0].set_value(text)
    return page.button[0].click().run()


def test_ranking_panel_puts_change_my_password_first(small_database):
    page = search_page("reset my password")

    assert not page.exception
    assert page.header[1].value == "Step 2: Score and rank (TF-IDF + cosine)"
    table = page.dataframe[1].value                   # dataframe[0] is Fizza's table
    assert list(table["Question"]) == ["change my password", "reset my router"]
    assert table["Final score"][0] > table["Final score"][1]
    assert table["TF-IDF cosine"][0] == table["TF-IDF cosine"][1]   # TF-IDF alone ties


def test_ranking_evidence_shows_shared_words_and_decision(small_database):
    page = search_page("reset my password")

    words = page.dataframe[2].value                   # the evidence table
    assert set(words["Word"]) == {"password", "my"}
    assert "DUPLICATE" in page.success[0].value

    page = page.selectbox[1].select_index(1).run()    # selectbox[0] is Fizza's
    assert not page.exception
    assert set(page.dataframe[2].value["Word"]) == {"reset", "my"}


def test_some_unknown_words_are_skipped_with_a_message(small_database):
    page = search_page("reset my passwrdz")

    assert not page.exception
    assert "passwrdz" in page.info[0].value
    assert len(page.dataframe) == 3                   # the results are still shown


def test_only_unknown_words_show_a_friendly_warning(small_database):
    page = search_page("passwrdz")                     # shares trigrams, but the word is unknown

    assert not page.exception
    assert "None of your words are in our dataset" in page.warning[0].value
    assert len(page.dataframe) == 1                   # only Fizza's table
