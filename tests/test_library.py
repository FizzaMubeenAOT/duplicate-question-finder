"""
test_library.py  (RABBANIA)

Automated tests for the history, the saved answers and the Right / Wrong buttons: the
functions in src/library.py, and the pages in app.py.

Run them with:  python -m pytest tests/test_library.py -v
"""
import os
import re
from datetime import date

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from src import db, library

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


# small_database
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: the path of a tiny database with 3 questions. The app uses it.
@pytest.fixture
def small_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    texts = ["change my password", "reset my router", "is $5 *cheap*?"]
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, [
        {"question_id": n, "source_pair_id": n, "source_column": "question1", "source_qid": n,
         "original_text": text, "clean_text": text} for n, text in enumerate(texts, start=1)])
    conn.close()
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()
    return db_path


# from_database
# What goes in:  the path of the database and a function from library.py.
# What comes out: what the function gives back. It opens the file again, like after a restart.
def from_database(db_path, function, *values):
    conn = db.connect(db_path)
    result = function(conn, *values)
    conn.close()
    return result


def start_app():
    return AppTest.from_file(APP_FILE, default_timeout=60).run()


def search(page, text):
    page._page_hash = calc_hash("search")
    page = page.run()
    page.text_input[0].set_value(text)
    page = page.button[0].click().run()
    assert not page.exception
    return page


def open_page(page, address):
    page._page_hash = calc_hash(address)
    page = page.run()
    assert not page.exception
    return page


def click(page, key):
    page = page.button(key=key).click().run()
    assert not page.exception
    return page


# questions_on
# What goes in:  the History page or the Saved page.
# What comes out: the questions on it, from top to bottom.
def questions_on(page):
    return [button.label for button in page.button if (button.key or "").startswith("open-")]


# --- The functions in src/library.py ---

def test_history_is_newest_first_and_has_no_double_questions(tmp_path):
    conn = db.connect(str(tmp_path / "test.db"))
    db.create_tables(conn)
    library.add_to_history(conn, "first", "a", 0.5, True)
    library.add_to_history(conn, "second", "b", 0.3, False)
    library.add_to_history(conn, "first", "c", 0.6, True)          # searched again
    rows = library.load_history(conn)
    assert [(row["question"], row["best_match"], row["score"]) for row in rows] == [
        ("first", "c", 0.6), ("second", "b", 0.3)]
    conn.close()


def test_each_person_has_their_own_library(tmp_path):
    conn = db.connect(str(tmp_path / "test.db"))
    db.create_tables(conn)
    for name in ("sara", db.GUEST):
        library.add_to_history(conn, "q", "m", 0.5, True, name)
        library.save_result(conn, "q", "m", 0.5, True, name)
        library.set_feedback(conn, "q", "m", "right", name)
    library.delete_history(conn)
    library.remove_saved(conn, {"question": "q", "best_match": "m"})
    library.set_feedback(conn, "q", "m", None)
    assert library.load_history(conn) == [] == library.load_saved(conn)
    assert library.load_feedback(conn) == {}
    assert len(library.load_history(conn, "sara")) == len(library.load_saved(conn, "sara")) == 1
    assert library.load_feedback(conn, "sara") == {("q", "m"): "right"}
    conn.close()


@pytest.mark.parametrize("time, name", [
    ("2026-12-26 00:00:01", "Today"), ("2026-12-25 23:59:59", "Yesterday"),
    ("2026-12-04 09:00:00", "4 December 2026"),
])
def test_day_name(time, name):
    assert library.day_name(time, date(2026, 12, 26)) == name


# --- History ---

def test_a_search_is_in_the_history_after_a_restart(small_database):
    page = search(start_app(), "reset my password")
    score = page.dataframe[1].value["Final score"][0]

    new_page = open_page(start_app(), "history")               # like starting the app again
    assert questions_on(new_page) == ["reset my password"]
    body = "".join(item.proto.body for item in new_page.main.get("html"))
    assert "change my password" in body and f"{score:.3f}" in body
    assert "Today" in [caption.value for caption in new_page.caption]


def test_one_search_is_saved_only_once(small_database):
    page = search(start_app(), "reset my password")
    time = from_database(small_database, library.load_history)[0]["time"]
    page = page.selectbox[1].select_index(1).run()             # a click runs the page again
    page = open_page(open_page(page, "compare"), "search")
    rows = from_database(small_database, library.load_history)
    assert len(rows) == 1 and rows[0]["time"] == time


def test_a_removed_search_does_not_come_back(small_database):
    page = search(search(start_app(), "reset my password"), "reset my router")
    page = open_page(page, "history")
    assert questions_on(page) == ["reset my router", "reset my password"]
    page = click(page, "remove-history-0")
    assert questions_on(page) == ["reset my password"]
    page = open_page(open_page(page, "search"), "history")     # the box still has the text
    assert questions_on(page) == ["reset my password"]


@pytest.mark.parametrize("text", ["", "  ", "?!", "ab", "zzzqqq", "passwrdz"])
def test_searches_without_an_answer_are_not_saved(small_database, text):
    search(start_app(), text)
    assert from_database(small_database, library.load_history) == []


def test_a_click_on_a_question_searches_it_again(small_database):
    search(start_app(), "is $5 *cheap*?")
    page = open_page(start_app(), "history")
    assert questions_on(page) == [r"is \$5 \*cheap\*\?"]        # signs are not formatting
    page = click(page, "open-history-0")
    assert page.text_input[0].value == "is $5 *cheap*?"
    assert any("Yes, we found a duplicate" in item.value for item in page.subheader)


def test_history_can_be_turned_off(small_database):
    page = open_page(start_app(), "settings")
    page = page.segmented_control(key="setting_history").set_value("Off").run()
    page = search(page, "reset my password")
    assert from_database(small_database, library.load_history) == []
    page = open_page(page, "history")
    assert any("History is off" in caption.value for caption in page.caption)


def test_delete_history_keeps_the_saved_answers(small_database):
    page = click(search(start_app(), "reset my password"), "save")
    page = open_page(page, "settings")
    delete, = [button for button in page.button if button.label == "Yes, delete my history"]
    page = delete.click().run()
    assert not page.exception
    assert from_database(small_database, library.load_history) == []
    assert len(from_database(small_database, library.load_saved)) == 1
    assert any("Your history is empty" in caption.value for caption in page.caption)


def test_only_the_newest_50_are_shown(small_database):
    conn = db.connect(small_database)
    for number in range(60):
        library.add_to_history(conn, f"question {number}", "a", 0.5, True)
    conn.close()
    page = open_page(start_app(), "history")
    assert len(questions_on(page)) == 50 and questions_on(page)[0] == "question 59"
    assert any("newest 50 searches of 60" in caption.value for caption in page.caption)


# --- Saved, Right and Wrong ---

def test_save_and_take_it_back(small_database):
    page = click(search(start_app(), "reset my password"), "save")
    assert page.button(key="save").label == "Saved"
    saved_page = open_page(start_app(), "saved")               # after a restart
    assert questions_on(saved_page) == ["reset my password"]

    page = click(page, "save")
    assert page.button(key="save").label == "Save"
    assert from_database(small_database, library.load_saved) == []


def test_remove_on_the_saved_page(small_database):
    page = click(search(start_app(), "reset my password"), "save")
    page = click(open_page(page, "saved"), "remove-saved-0")
    assert questions_on(page) == []
    assert any("Nothing here yet" in item.value for item in page.markdown)


def test_right_and_wrong(small_database):
    answer = ("reset my password", "change my password")
    page = click(search(start_app(), "reset my password"), "wrong")
    assert from_database(small_database, library.load_feedback) == {answer: "wrong"}
    page = click(page, "right")                                # a new choice replaces the old one
    assert from_database(small_database, library.load_feedback) == {answer: "right"}
    body = "".join(item.proto.body for item in open_page(page, "history").main.get("html"))
    assert "(you said: right)" in body
    click(search(page, "reset my password"), "right")          # a second click takes it back
    assert from_database(small_database, library.load_feedback) == {}


def test_feedback_never_changes_a_score(small_database):
    page = search(start_app(), "reset my password")
    before = page.dataframe[1].value
    page = click(click(page, "wrong"), "save")
    assert page.dataframe[1].value.equals(before)


def test_html_in_the_history_is_only_shown_as_text(small_database):
    conn = db.connect(small_database)
    library.add_to_history(conn, "a <b>b</b>", "<img src=x>", 0.5, True)
    conn.close()
    page = open_page(start_app(), "history")
    body = "".join(item.proto.body for item in page.main.get("html"))
    assert "<img" not in body and "&lt;img" in body


# --- The database ---

def test_an_older_database_and_a_new_import_are_no_problem(small_database):
    conn = db.connect(small_database)
    for table in ("history", "saved_results", "feedback"):
        conn.execute(f"DROP TABLE {table}")                    # like last week's database
    conn.commit()
    conn.close()
    click(search(start_app(), "reset my password"), "save")

    conn = db.connect(small_database)
    db.create_tables(conn)
    db.save_questions(conn, [])                                # the import starts like this
    assert len(library.load_history(conn)) == len(library.load_saved(conn)) == 1
    conn.close()


@pytest.mark.parametrize("address", ["history", "saved"])
def test_no_database_gives_a_message(tmp_path, monkeypatch, address):
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", str(tmp_path / "missing.db"))
    page = open_page(start_app(), address)
    assert "python -m src.import_data" in page.error[0].value
    assert not os.path.exists(tmp_path / "missing.db")
