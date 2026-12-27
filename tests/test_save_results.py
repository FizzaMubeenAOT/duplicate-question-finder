"""
test_save_results.py  (RABBANIA)

Automated tests for saving the evaluation results in SQLite (teacher's rule 3:
"Save processed data and results in SQLite so they survive an app restart").

Run them with:  python -m pytest tests/test_save_results.py -v
"""
import os

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from streamlit.util import calc_hash

from eval.evaluate import make_result, save_results_to_database
from src import db

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")

RESULTS = [
    {"method": "Exact match (baseline)", "threshold": None, "tfidf_weight": None,
     "tp": 0, "fp": 0, "fn": 28, "tn": 28, "precision": 0.0, "recall": 0.0, "f1": 0.0,
     "run_at": "2026-12-21 22:10"},
    {"method": "TF-IDF + trigram (ours)", "threshold": 0.4, "tfidf_weight": 0.3,
     "tp": 23, "fp": 13, "fn": 5, "tn": 15, "precision": 23 / 36, "recall": 23 / 28,
     "f1": 0.719, "run_at": "2026-12-21 22:10"},
]


def test_results_are_still_there_after_reopening_the_database(tmp_path):
    db_path = str(tmp_path / "test.db")
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_evaluation(conn, RESULTS)
    conn.close()                                   # like closing the app

    conn = db.connect(db_path)                     # like opening it again
    saved = db.load_evaluation(conn)
    conn.close()
    assert [result["method"] for result in saved] == ["TF-IDF + trigram (ours)",
                                                      "Exact match (baseline)"]  # best F1 first
    assert saved[0]["precision"] == pytest.approx(23 / 36)
    assert saved[1]["threshold"] is None


def test_saving_again_never_makes_double_copies(tmp_path):
    conn = db.connect(str(tmp_path / "test.db"))
    db.create_tables(conn)
    db.save_evaluation(conn, RESULTS)
    db.save_evaluation(conn, RESULTS[:1])
    assert len(db.load_evaluation(conn)) == 1      # only the latest run
    conn.close()


def test_load_evaluation_is_empty_before_any_run(tmp_path):
    conn = db.connect(str(tmp_path / "test.db"))
    db.create_tables(conn)
    assert db.load_evaluation(conn) == []
    conn.close()


def test_make_result_counts_and_scores_one_method():
    result = make_result("TF-IDF only", 0.32, 1.0, [True, False], [1, 1], "2026-12-21 22:10")
    assert (result["tp"], result["fp"], result["fn"], result["tn"]) == (1, 0, 1, 0)
    assert result["precision"] == 1.0
    assert result["recall"] == 0.5
    assert result["f1"] == pytest.approx(2 / 3)
    assert result["threshold"] == 0.32


def test_save_results_to_database_writes_the_table(tmp_path):
    db_path = str(tmp_path / "new.db")
    save_results_to_database(RESULTS, db_path)
    conn = db.connect(db_path)
    assert len(db.load_evaluation(conn)) == 2
    conn.close()


# ---------- the Evaluation page in the app ----------

# open_evaluation_page
# What goes in:  nothing.
# What comes out: the Evaluation page, after a fresh start of the app.
#                 AppTest has no tool to click on our menu, so we give it the page's id
#                 (Streamlit makes the id from the url_path "evaluation").
def open_evaluation_page():
    page = AppTest.from_file(APP_FILE, default_timeout=60).run()
    page._page_hash = calc_hash("evaluation")
    page = page.run()
    assert not page.exception
    assert len(page.text_input) == 0                  # no search box, so it is the other page
    return page


@pytest.fixture
def app_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / "app.db")
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, [{"question_id": 1, "source_pair_id": 1, "source_column": "question1",
                              "source_qid": 1, "original_text": "change my password",
                              "clean_text": "change my password"}])
    conn.close()
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()
    return db_path


def test_app_shows_the_saved_results_after_a_restart(app_database):
    save_results_to_database(RESULTS, app_database)
    page = open_evaluation_page()
    bars = "".join(item.proto.body for item in page.get("html"))
    assert 'width: 71.9%' in bars and 'width: 0.0%' in bars      # one bar for each F1 score
    table = page.table[0].value
    assert list(table["Method"]) == ["TF-IDF + trigram (ours)", "Exact match (baseline)"]
    assert list(table["F1"]) == ["0.719", "0.000"]


def test_app_says_how_to_make_results_when_none_are_saved(app_database):
    page = open_evaluation_page()
    assert "python -m eval.evaluate" in page.caption[0].value
    assert len(page.table) == 0


def test_evaluation_page_without_a_database_tells_the_user_what_to_run(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", str(tmp_path / "not_here.db"))
    assert "python -m src.import_data" in open_evaluation_page().error[0].value
