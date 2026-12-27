"""
test_compare_page.py  (RABBANIA)

Automated tests for the Compare page in app.py. Streamlit's AppTest opens the page
without a browser, types into the boxes and clicks the button, like a real user.

Run them with:  python -m pytest tests/test_compare_page.py -v
"""
import os
import re

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from src import db

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


# small_database
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: nothing. The app uses a tiny database with 3 questions, not our real one.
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


# compare_page
# What goes in:  the three texts, or nothing for the example that is already in the boxes.
# What comes out: the Compare page with the results.
def compare_page(*texts):
    page = AppTest.from_file(APP_FILE, default_timeout=60).run()
    page._page_hash = calc_hash("compare")
    page = page.run()
    if texts:
        for box, text in zip(page.text_input, texts):
            box.set_value(text)
        page = page.button[0].click().run()
    assert not page.exception
    return page


# scores
# What goes in:  the page.
# What comes out: the two big final scores, A and B.
def scores(page):
    body = "".join(item.proto.body for item in page.get("html"))
    return [float(score) for score in re.findall(r'class="compare-score">([\d.]+)<', body)]


def test_the_example_from_the_assignment(small_database):
    page = compare_page()
    assert [box.value for box in page.text_input] == [
        "reset my password", "change my password", "reset my router"]
    assert page.header[0].value == "Question A is closer to yours"
    score_a, score_b = scores(page)
    assert score_a > score_b


def test_the_shared_evidence_is_shown_for_both(small_database):
    page = compare_page()
    body = "".join(item.proto.body for item in page.get("html"))
    assert "_my  my_  y_p  _pa  pas  ass  ssw  swo  wor  ord" in body
    assert "res  ese  set  et_  t_m  _my  my_" in body
    assert set(page.dataframe[0].value["Word"]) == {"my", "password"}
    assert set(page.dataframe[1].value["Word"]) == {"reset", "my"}


def test_question_b_can_win_and_the_same_question_scores_1(small_database):
    page = compare_page("reset my router", "how to cook rice", "Reset my router?")
    assert page.header[0].value == "Question B is closer to yours"
    assert scores(page)[1] == 1.0
    assert "Only question B reaches it" in page.caption[-1].value


def test_two_equal_scores_have_no_winner(small_database):
    page = compare_page("reset my password", "change my password", "change my password")
    assert page.header[0].value == "Both questions are equally close to yours"


@pytest.mark.parametrize("texts, expected", [
    (("", "change my password", "reset my router"), "Your question: Please type a question"),
    (("reset my password", "?!", "reset my router"), "Question A: I only see punctuation"),
    (("reset my password", "change my password", "hi"), "Question B: That is too short"),
])
def test_bad_input_says_which_box_has_the_problem(small_database, texts, expected):
    page = compare_page(*texts)
    assert expected in page.warning[0].value
    assert scores(page) == []


def test_unknown_words_give_a_message_and_no_crash(small_database):
    page = compare_page("zzzqqq", "xxxwww", "reset my router")
    assert "zzzqqq" in page.info[0].value and "xxxwww" in page.info[0].value
    assert scores(page) == [0.0, 0.0]
    assert "none of them" in page.caption[-1].value


def test_missing_database_tells_the_user_what_to_run(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", str(tmp_path / "not_here.db"))
    assert "python -m src.import_data" in compare_page().error[0].value
