"""
test_login.py  (RABBANIA)

Automated tests for the accounts in src/login.py, and for the Log in page in app.py.
The names and passwords here are made up. They only exist in the small test database.

Run them with:  python -m pytest tests/test_login.py -v
"""
import os
import subprocess
import sys

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from src import db, library, login

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
PASSWORD = "only-for-tests"


# small_database
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: the path of a tiny database with 2 questions. The app uses it.
@pytest.fixture
def small_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, [
        {"question_id": n, "source_pair_id": n, "source_column": "question1", "source_qid": n,
         "original_text": text, "clean_text": text}
        for n, text in enumerate(["change my password", "reset my router"], start=1)])
    conn.close()
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()
    return db_path


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(str(tmp_path / "accounts.db"))
    db.create_tables(connection)
    yield connection
    connection.close()


def start_app():
    return AppTest.from_file(APP_FILE, default_timeout=60).run()


def open_page(page, address):
    page._page_hash = calc_hash(address)
    page = page.run()
    assert not page.exception
    return page


# click
# What goes in:  the open page, and the text on a button.
# What comes out: the page after the click.
def click(page, label):
    button, = [button for button in page.main.button if button.label == label]
    page = button.click().run()
    assert not page.exception
    return page


def fill_login(page, name, password):
    page = open_page(page, "login")
    page.text_input(key="login_name").set_value(name)
    page.text_input(key="login_password").set_value(password)
    return click(page, "Log in")


def new_account(page, name, password=PASSWORD, again=None):
    page = open_page(page, "login")
    page.text_input(key="new_name").set_value(name)
    page.text_input(key="new_password").set_value(password)
    page.text_input(key="new_password_again").set_value(password if again is None else again)
    return click(page, "Create account")


def search(page, text):
    page = open_page(page, "search")
    page.text_input[0].set_value(text)
    page = page.button[0].click().run()
    assert not page.exception
    return page


def history_of(db_path, user_name):
    connection = db.connect(db_path)
    rows = library.load_history(connection, user_name)
    connection.close()
    return [row["question"] for row in rows]


def headers(page):
    return [header.value for header in page.header]


# --- The functions in src/login.py ---

def test_the_real_password_is_never_saved(conn, tmp_path):
    login.create_account(conn, "Sara", PASSWORD)
    conn.close()
    for file in tmp_path.iterdir():
        assert PASSWORD.encode() not in file.read_bytes()


def test_the_same_password_looks_different_for_every_user(conn):
    login.create_account(conn, "Sara", PASSWORD)
    login.create_account(conn, "Hina", PASSWORD)
    hashes = [row[0] for row in conn.execute("SELECT password_hash FROM users")]
    assert len(hashes) == 2 and hashes[0] != hashes[1]


def test_check_login(conn):
    login.create_account(conn, " Sara   Khan ", PASSWORD)
    sara = {"user_name": "sara khan", "shown_name": "Sara Khan"}
    assert login.check_login(conn, "Sara Khan", PASSWORD) == sara
    assert login.check_login(conn, "SARA khan ", PASSWORD) == sara


@pytest.mark.parametrize("name, password", [
    ("Sara", "wrong password"), ("Sara", PASSWORD.upper()), ("Sara", PASSWORD + " "),
    ("Sara", ""), ("Hina", PASSWORD), ("", ""), ("Sara' OR '1'='1", PASSWORD),
    ("Sara", "x" * 100_000),
])
def test_a_wrong_name_or_password_does_not_work(conn, name, password):
    login.create_account(conn, "Sara", PASSWORD)
    assert login.check_login(conn, name, password) is None


def test_a_taken_name_does_not_change_the_old_account(conn):
    assert login.create_account(conn, "Sara", PASSWORD)
    assert not login.create_account(conn, "SARA", "another password")
    assert login.check_login(conn, "sara", PASSWORD)["shown_name"] == "Sara"
    assert login.check_login(conn, "sara", "another password") is None


@pytest.mark.parametrize("name, password, again, words", [
    ("", PASSWORD, PASSWORD, "3 to 20"),
    ("   a   ", PASSWORD, PASSWORD, "3 to 20"),
    ("a" * 21, PASSWORD, PASSWORD, "3 to 20"),
    ("<b>Sara</b>", PASSWORD, PASSWORD, "only letters"),
    ("*Sara*", PASSWORD, PASSWORD, "only letters"),
    ("GUEST", PASSWORD, PASSWORD, "another name"),
    ("Sara", "short", "short", "at least 8"),
    ("Sara", "x" * 101, "x" * 101, "at most 100"),
    ("Sara", PASSWORD, "something else", "not the same"),
])
def test_account_problems(name, password, again, words):
    assert words in login.account_problem(name, password, again)


@pytest.mark.parametrize("name", ["Sara", "Sara Khan 2", "سارہ", "José"])
def test_good_names(name):
    assert login.account_problem(name, PASSWORD, PASSWORD) == ""


# --- The Log in page ---

def test_create_account_logs_in_and_survives_a_restart(small_database):
    page = new_account(start_app(), "Sara")
    assert "Hello, Sara!" in headers(open_page(page, "login"))
    assert [link.label for link in page.sidebar.get("page_link")][-1] == "Sara"

    new_page = start_app()                                    # like starting the app again
    assert [link.label for link in new_page.sidebar.get("page_link")][-1] == "Log in"
    page = fill_login(new_page, "sara", PASSWORD)
    assert "Hello, Sara!" in headers(open_page(page, "login"))


def test_wrong_login_gives_one_message(small_database):
    page = new_account(start_app(), "Sara")
    messages = []
    for name, password in [("Sara", "wrong password"), ("Nobody", PASSWORD), ("", "")]:
        page = fill_login(start_app(), name, password)
        assert "user" not in page.session_state
        messages.append([warning.value for warning in page.warning])
    assert messages == [["The name or the password is not right."]] * 3


def test_taken_name_and_bad_password_give_a_message(small_database):
    new_account(start_app(), "Sara")
    page = new_account(start_app(), "sara")
    assert "already taken" in page.warning[0].value
    page = new_account(page, "Hina", "short")
    assert "at least 8" in page.warning[0].value
    assert "user" not in page.session_state


def test_each_person_sees_only_their_own_history(small_database):
    page = search(start_app(), "reset my password")           # as a guest
    page = search(new_account(page, "Sara"), "reset my router")
    page = click(page, "Save")
    assert history_of(small_database, "sara") == ["reset my router"]
    assert history_of(small_database, db.GUEST) == ["reset my password"]

    page = click(open_page(page, "login"), "Log out")
    page = open_page(page, "history")
    assert [b.label for b in page.button if (b.key or "").startswith("open-")] == ["reset my password"]
    page = open_page(page, "saved")
    assert [b.label for b in page.button if (b.key or "").startswith("open-")] == []


def test_deleting_my_history_keeps_the_others(small_database):
    page = search(start_app(), "reset my password")
    page = search(new_account(page, "Sara"), "reset my router")
    click(open_page(page, "settings"), "Yes, delete my history")
    assert history_of(small_database, "sara") == []
    assert history_of(small_database, db.GUEST) == ["reset my password"]


def test_each_person_has_their_own_settings(small_database):
    page = open_page(new_account(start_app(), "Sara"), "settings")
    page = page.segmented_control(key="setting_colour").set_value("Blue").run()
    page = open_page(click(open_page(page, "login"), "Log out"), "settings")
    assert page.segmented_control(key="setting_colour").value == "Pink"
    page = open_page(fill_login(page, "Sara", PASSWORD), "settings")
    assert page.segmented_control(key="setting_colour").value == "Blue"


@pytest.mark.parametrize("address, key, empty", [
    ("search", "question", ""), ("compare", "compare_text", "reset my password"),
    ("steps", "steps_text", "Reset my password!"),
])
def test_the_next_person_does_not_see_what_i_typed(small_database, address, key, empty):
    page = open_page(new_account(start_app(), "Sara"), address)
    page.text_input(key=key).set_value("my private question")
    page = page.main.button[0].click().run()
    page = open_page(click(open_page(page, "login"), "Log out"), address)
    assert page.text_input(key=key).value == empty
    assert "my private question" not in history_of(small_database, db.GUEST)


def test_a_guest_can_use_everything(small_database):
    page = click(open_page(start_app(), "login"), "Continue as guest")
    page = search(page, "reset my password")
    assert page.dataframe
    assert history_of(small_database, db.GUEST) == ["reset my password"]


def test_an_older_database_gets_the_users_table(small_database):
    connection = db.connect(small_database)
    connection.execute("DROP TABLE users")                    # like last week's database
    connection.commit()
    connection.close()
    assert new_account(start_app(), "Sara").session_state["user"]["shown_name"] == "Sara"


def test_no_database_gives_a_message(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", str(tmp_path / "missing.db"))
    page = open_page(start_app(), "login")
    assert "python -m src.import_data" in page.error[0].value
    assert not os.path.exists(tmp_path / "missing.db")


# --- The app starts with the Log in page ---

# login_first
# What goes in:  monkeypatch (from pytest).
# What comes out: nothing. It turns the real start on again (see conftest.py).
@pytest.fixture
def login_first(monkeypatch):
    monkeypatch.setattr(login, "LOGIN_FIRST", True)


def menu(page):
    return [link.label for link in page.sidebar.get("page_link")]


def is_login_page(page):
    return "Log in" in headers(page) and "Create account" in headers(page) and menu(page) == []


def test_the_real_app_starts_with_the_login():
    code = "from src import login; print(login.LOGIN_FIRST)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            cwd=os.path.dirname(APP_FILE))
    assert result.stdout.strip() == "True"


@pytest.mark.parametrize("address", ["search", "compare", "steps", "history", "saved",
                                     "evaluation", "settings", "login"])
def test_nobody_can_skip_the_login(small_database, login_first, address):
    page = start_app()
    assert is_login_page(page)
    assert is_login_page(open_page(page, address))


def test_login_opens_the_search_page_and_log_out_closes_the_app(small_database, login_first):
    page = new_account(start_app(), "Sara")
    assert not is_login_page(page) and menu(page)[-1] == "Sara"
    assert page.text_input[0].key == "question"               # this is the Search page
    page = click(open_page(page, "login"), "Log out")
    assert is_login_page(page)

    page = fill_login(page, "Sara", "wrong password")
    assert is_login_page(page) and "not right" in page.warning[0].value
    page = fill_login(page, "Sara", PASSWORD)
    assert page.text_input[0].key == "question"
    assert is_login_page(start_app())                         # after a restart


def test_a_guest_opens_the_app_with_one_click(small_database, login_first):
    page = click(start_app(), "Continue as guest")
    assert menu(page)[-1] == "Log in" and page.text_input[0].key == "question"
    assert search(page, "reset my password").dataframe
    page = new_account(page, "Sara")                          # a guest can still make an account
    assert menu(page)[-1] == "Sara"
    page = click(open_page(page, "login"), "Log out")         # now the address is /login
    page = click(page, "Continue as guest")
    assert menu(page)[-1] == "Log in" and page.text_input[0].key == "question"


def test_start_without_a_database_gives_a_message(tmp_path, monkeypatch, login_first):
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", str(tmp_path / "missing.db"))
    assert "python -m src.import_data" in start_app().error[0].value
