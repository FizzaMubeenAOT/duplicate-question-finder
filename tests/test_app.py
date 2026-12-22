"""
test_app.py  (FIZZA)

Automated tests for Fizza's panel in app.py. Streamlit's AppTest opens the page
without a browser, types into the box and clicks the button, like a real user.

Run them with:  python -m pytest tests/test_app.py -v
"""
import os

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import db

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


# small_database
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: the path of a tiny database. The app uses it instead of our real one.
@pytest.fixture
def small_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    questions = []
    for number, text in enumerate(["change my password", "reset my router"], start=1):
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


def test_search_shows_numbers_and_best_candidate(small_database):
    page = search_page("reset my password")

    assert not page.exception
    assert [metric.value for metric in page.metric] == ["2", "2", "2"]
    table = page.dataframe[0].value
    assert list(table["Question"]) == ["change my password", "reset my router"]
    assert list(table["Shared pieces"]) == [10, 7]


def test_evidence_changes_with_the_picked_candidate(small_database):
    page = search_page("reset my password")
    assert "ssw" in page.code[1].value           # shared with "change my password"

    page = page.selectbox[0].select_index(1).run()
    assert not page.exception
    assert page.code[1].value == "res  ese  set  et_  t_m  _my  my_"


@pytest.mark.parametrize("text, expected_words", [
    ("", "type a question"),
    ("   ", "type a question"),
    ("?!..", "only see punctuation"),
    ("hi", "too short"),
])
def test_bad_input_shows_a_friendly_message(small_database, text, expected_words):
    page = search_page(text)
    assert not page.exception
    assert expected_words in page.warning[0].value


def test_unknown_words_show_a_friendly_message(small_database):
    page = search_page("zzzqqq")
    assert not page.exception
    assert "No question in our data" in page.info[0].value


def test_missing_database_tells_the_user_what_to_run(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", str(tmp_path / "not_here.db"))
    page = AppTest.from_file(APP_FILE, default_timeout=60).run()
    assert not page.exception
    assert "python -m src.import_data" in page.error[0].value


def test_empty_database_tells_the_user_what_to_run(tmp_path, monkeypatch):
    db_path = str(tmp_path / "empty.db")
    db.connect(db_path).close()
    open(db_path, "a").close()                   # make sure the file really exists
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()
    page = AppTest.from_file(APP_FILE, default_timeout=60).run()
    assert not page.exception
    assert "python -m src.import_data" in page.error[0].value
