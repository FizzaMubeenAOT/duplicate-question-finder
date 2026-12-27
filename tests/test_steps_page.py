"""
test_steps_page.py  (RABBANIA)

Automated tests for the "Step by step" page in app.py. The most important one: its numbers
must be the same as on the Search page.

Run them with:  python -m pytest tests/test_steps_page.py -v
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
# What comes out: nothing. The app uses a tiny database with 4 questions, not our real one.
@pytest.fixture
def small_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    texts = ["change my password", "reset my router", "how to cook rice", "what is <b>bold</b>?"]
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, [
        {"question_id": n, "source_pair_id": n, "source_column": "question1", "source_qid": n,
         "original_text": text, "clean_text": text} for n, text in enumerate(texts, start=1)])
    conn.close()
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()


# steps_page
# What goes in:  the text to type, or nothing for the example that is already in the box.
# What comes out: the Step by step page.
def steps_page(text=None):
    page = AppTest.from_file(APP_FILE, default_timeout=60).run()
    page._page_hash = calc_hash("steps")
    page = page.run()
    if text is not None:
        page.text_input[0].set_value(text)
        page = page.button[0].click().run()
    assert not page.exception
    return page


# cards
# What goes in:  the page.
# What comes out: the HTML of each step card, in order.
def cards(page):
    body = "".join(item.proto.body for item in page.main.get("html"))
    return body.split('<div class="big-step">')[1:]


# titles
# What goes in:  the page.
# What comes out: the titles of the step cards.
def titles(page):
    return [re.search("<h2>(.*?)</h2>", card).group(1) for card in cards(page)]


def test_the_example_shows_all_six_steps(small_database):
    page = steps_page()
    assert page.text_input[0].value == "Reset my password!"
    assert titles(page) == ["Clean the words", "Cut into pieces of 3 letters", "Find candidates",
                            "Give every word a weight", "Compare with the best match",
                            "Mix and decide"]
    assert not page.warning


def test_the_first_three_steps(small_database):
    words, pieces, found = cards(steps_page("Reset my PASSWORD!"))[:3]
    assert re.findall("<mark[^>]*>(.*?)</mark>", words) == ["reset", "my", "password"]
    assert "15 pieces" in pieces and "res  ese  set  et_  t_m" in pieces
    assert re.findall("<mark[^>]*>(.*?)</mark>", found) == [
        "4 questions", "2 share a piece", "2 candidates"]


@pytest.mark.parametrize("text", ["reset my password", "reset my router now", "cook rice zzz",
                                  "where can i cook fish and chips tonight"])
def test_the_score_is_the_same_as_on_the_search_page(small_database, text):
    search = AppTest.from_file(APP_FILE, default_timeout=60).run()
    search.text_input[0].set_value(text)
    best = search.button[0].click().run().dataframe[1].value.iloc[0]

    compare, decide = cards(steps_page(text))[4:]
    assert best["Question"] in compare
    assert f'<td>{best["TF-IDF cosine"]:.3f}</td>' in compare
    assert f'<td>{best["Trigram overlap"]:.3f}</td>' in compare
    assert f'<strong>{best["Final score"]:.3f}</strong>' in decide
    assert ("so it is a duplicate" in decide) == (best["Duplicate?"] == "yes")


def test_the_word_weights_are_tf_times_idf(small_database):
    weights = cards(steps_page("reset my password my"))[3]
    rows = [re.findall("<td>(.*?)</td>", row) for row in re.findall("<tr>(.*?)</tr>", weights)[1:]]
    assert {row[0]: row[2] for row in rows} == {
        "reset": "1 of 4 = 0.250", "my": "2 of 4 = 0.500", "password": "1 of 4 = 0.250"}
    for word, in_questions, tf, idf, weight in rows:
        assert float(tf.split("= ")[1]) * float(idf) == pytest.approx(float(weight), abs=0.001)


def test_a_word_we_have_never_seen_is_skipped(small_database):
    weights = cards(steps_page("reset my passwrdz"))[3]
    assert "<td>passwrdz</td><td>0</td>" in weights
    assert "never seen" in weights and "skipped" in weights


def test_it_stops_after_step_3_when_no_piece_is_shared(small_database):
    page = steps_page("zzzqqq")
    assert len(cards(page)) == 3
    assert "no question in our data shares any piece" in page.warning[0].value


def test_it_stops_after_step_4_when_all_words_are_unknown(small_database):
    page = steps_page("passwrdz")
    assert len(cards(page)) == 4
    assert "none of your words are in our dataset" in page.warning[0].value


@pytest.mark.parametrize("text", ["", "   ", "?!", "ab"])
def test_bad_input_gives_one_message_and_no_steps(small_database, text):
    page = steps_page(text)
    assert cards(page) == []
    assert len(page.warning) == 1


def test_html_in_a_question_is_only_shown_as_text(small_database):
    body = "".join(cards(steps_page("what is <b>bold</b> <img src=x>")))
    assert "&lt;b&gt;bold&lt;/b&gt;" in body
    assert "<b>" not in body and "<img" not in body


@pytest.mark.parametrize("text", ["पासवर्ड कैसे बदलें", "password " * 300])
def test_unusual_text_does_not_crash(small_database, text):
    steps_page(text)


def test_no_database_gives_a_message(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", str(tmp_path / "missing.db"))
    page = steps_page()
    assert "python -m src.import_data" in page.error[0].value
