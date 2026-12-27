"""
test_settings.py  (RABBANIA)

Automated tests for the Settings page and the side panel in app.py, for src/settings.py,
and for saving the settings in SQLite.

Run them with:  python -m pytest tests/test_settings.py -v
"""
import os
import re

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from src import db
from src.settings import CHOICES, COLOURS, DEFAULT_SETTINGS, clean_settings, settings_css

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_FILE = os.path.join(PROJECT, "app.py")


# many_questions
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: the path of a small database with 25 questions. The app uses it instead of
#                 our real one.
@pytest.fixture
def many_questions(tmp_path, monkeypatch):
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
    return db_path


# open_page
# What goes in:  the address of a page, like "settings", and maybe a page that is already open.
# What comes out: that page. Without an open page, it is like starting the app again.
def open_page(address, page=None):
    page = page or AppTest.from_file(APP_FILE, default_timeout=60).run()
    page._page_hash = calc_hash(address)
    page = page.run()
    assert not page.exception
    return page


# choose
# What goes in:  the Settings page, the name of a setting, and the new choice.
# What comes out: the page after the click.
def choose(page, name, choice):
    page = page.segmented_control(key=f"setting_{name}").set_value(choice).run()
    assert not page.exception
    return page


# saved_settings
# What goes in:  the path of the database.
# What comes out: the settings that are in it.
def saved_settings(db_path):
    conn = db.connect(db_path)
    saved = db.load_settings(conn)
    conn.close()
    return saved


# search_after
# What goes in:  the page that is open.
# What comes out: the Search page, after a search that finds all 25 questions.
def search_after(page):
    page = open_page("search", page)
    page.text_input[0].set_value("change my password")
    page = page.button[0].click().run()
    assert not page.exception
    return page


def test_a_new_user_gets_the_defaults(many_questions):
    page = open_page("settings")
    for name, default in DEFAULT_SETTINGS.items():
        assert page.segmented_control(key=f"setting_{name}").value == default


def test_choices_are_still_there_after_a_restart(many_questions):
    page = open_page("settings")
    page = choose(page, "colour", "Blue")
    page = choose(page, "text_size", "Large")
    page = choose(page, "results", 5)
    assert saved_settings(many_questions) == {"colour": "Blue", "text_size": "Large", "results": "5"}

    new_page = open_page("settings")                   # like starting the app again
    assert new_page.segmented_control(key="setting_colour").value == "Blue"
    assert new_page.segmented_control(key="setting_text_size").value == "Large"
    assert new_page.segmented_control(key="setting_results").value == 5


def test_choices_stay_when_the_user_visits_another_page(many_questions):
    page = choose(open_page("settings"), "colour", "Lavender")
    page = open_page("settings", open_page("compare", page))
    assert page.segmented_control(key="setting_colour").value == "Lavender"


@pytest.mark.parametrize("count", CHOICES["results"])
def test_results_shown_changes_the_search_page(many_questions, count):
    page = search_after(choose(open_page("settings"), "results", count))
    assert len(page.dataframe[0].value) == count       # the candidates
    assert len(page.dataframe[1].value) == count       # the ranking


def test_settings_never_change_a_score_or_a_decision(many_questions):
    before = search_after(open_page("settings")).dataframe[1].value
    page = open_page("settings")
    for name, choice in [("colour", "Blue"), ("text_size", "Large"), ("results", 20)]:
        page = choose(page, name, choice)
    after = search_after(page).dataframe[1].value
    assert after.head(10).equals(before)


def test_a_database_without_the_settings_table_still_works(many_questions):
    conn = db.connect(many_questions)
    conn.execute("DROP TABLE app_settings")            # like a database we made last week
    conn.commit()
    conn.close()
    choose(open_page("settings"), "colour", "Blue")
    assert saved_settings(many_questions) == {"colour": "Blue"}


def test_no_database_file_is_no_crash(tmp_path, monkeypatch):
    missing = str(tmp_path / "missing.db")
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", missing)
    page = choose(open_page("settings"), "colour", "Blue")
    assert page.segmented_control(key="setting_colour").value == "Blue"
    assert not os.path.exists(missing)                 # we did not make an empty database


def test_importing_again_keeps_the_settings(many_questions):
    conn = db.connect(many_questions)
    db.save_setting(conn, "colour", "Blue")
    db.create_tables(conn)
    db.save_questions(conn, [])
    assert db.load_settings(conn) == {"colour": "Blue"}
    conn.close()


def test_each_person_has_their_own_settings(tmp_path):
    conn = db.connect(str(tmp_path / "test.db"))
    db.create_tables(conn)
    db.save_setting(conn, "colour", "Blue", "sara")
    db.save_setting(conn, "colour", "Pink")
    db.save_setting(conn, "colour", "Lavender")        # replaces Pink, no double copy
    assert db.load_settings(conn, "sara") == {"colour": "Blue"}
    assert db.load_settings(conn) == {"colour": "Lavender"}
    conn.close()


@pytest.mark.parametrize("saved", [{}, {"colour": "Rainbow", "results": "many"}, {"old": "1"}])
def test_missing_or_wrong_settings_become_the_defaults(saved):
    assert clean_settings(saved) == DEFAULT_SETTINGS


def test_every_colour_name_in_the_style_file_is_known():
    with open(os.path.join(PROJECT, "style.css"), encoding="utf-8") as file:
        used = set(re.findall(r"var\(--([\w-]+)\)", file.read())) - {"fill", "colour"}
    for colour in CHOICES["colour"]:
        assert used <= set(COLOURS[colour])
        css = settings_css({"colour": colour, "text_size": "Large", "results": 10})
        assert "font-size: 18px;" in css and f"--main: {COLOURS[colour]['main']};" in css


def test_side_panel_has_the_groups_and_no_group_called_mine(many_questions):
    page = open_page("settings")
    groups = [item.proto.body for item in page.sidebar.get("html")]
    assert [re.sub("<[^>]+>", "", group) for group in groups] == ["Menu", "Find", "Library", "Learn"]
    links = [link.proto.label for link in page.sidebar.get("page_link")]
    assert links == ["Search", "Compare", "History", "Saved", "Step by step", "Evaluation",
                     "Settings", "Log in"]
