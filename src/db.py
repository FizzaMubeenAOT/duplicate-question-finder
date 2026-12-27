"""
db.py  (SHARED - Fizza and Rabbania)

SQLite helpers: open the database file, create the tables,
save rows and read them back. Every other file uses this one
to talk to the database, so the data survives an app restart.

SQLite stores the whole database in ONE file: data/questions.db
(the data/ folder and *.db files are in .gitignore, so it is never committed).
"""
import os
import sqlite3


DEFAULT_DB_PATH = os.path.join("data", "questions.db")


# connect
# What goes in:  the path of the database file (default: data/questions.db).
# What comes out: an open connection to that SQLite database.
#                 If the file does not exist yet, SQLite creates it.
# Tiny example:  conn = connect("data/questions.db")
def connect(db_path=DEFAULT_DB_PATH):
    folder = os.path.dirname(db_path)
    if folder:
        os.makedirs(folder, exist_ok=True)   # make sure the folder exists
    return sqlite3.connect(db_path)


# create_tables
# What goes in:  an open connection.
# What comes out: nothing. It makes our 9 tables if they are not there yet:
#                 questions          - one row per accepted question
#                 import_stats       - the counts from the import (name -> number)
#                 holdout_pairs      - the unseen test pairs (kept OUT of the index)
#                 evaluation_results - the scores from eval/evaluate.py (one row per method)
#                 app_settings       - the choices on the Settings page (one row per choice)
#                 history, saved_results, feedback - what the user did (see library.py)
#                 users              - the accounts, with scrambled passwords (see login.py)
# Tiny example:  create_tables(conn)   # safe to call many times
def create_tables(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            question_id    INTEGER PRIMARY KEY,
            source_pair_id INTEGER NOT NULL,
            source_column  TEXT    NOT NULL,
            source_qid     INTEGER NOT NULL,
            original_text  TEXT    NOT NULL,
            clean_text     TEXT    NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS import_stats (
            name  TEXT PRIMARY KEY,
            value INTEGER NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS holdout_pairs (
            pair_id      INTEGER PRIMARY KEY,
            qid1         INTEGER NOT NULL,
            qid2         INTEGER NOT NULL,
            question1    TEXT    NOT NULL,
            question2    TEXT    NOT NULL,
            is_duplicate INTEGER NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS evaluation_results (
            method       TEXT    PRIMARY KEY,
            threshold    REAL,
            tfidf_weight REAL,
            tp           INTEGER NOT NULL,
            fp           INTEGER NOT NULL,
            fn           INTEGER NOT NULL,
            tn           INTEGER NOT NULL,
            precision    REAL    NOT NULL,
            recall       REAL    NOT NULL,
            f1           REAL    NOT NULL,
            run_at       TEXT    NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            user_name TEXT NOT NULL,
            name      TEXT NOT NULL,
            value     TEXT NOT NULL,
            PRIMARY KEY (user_name, name)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_name     TEXT PRIMARY KEY,
            shown_name    TEXT NOT NULL,
            salt          TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at    TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS history (
            user_name    TEXT    NOT NULL,
            question     TEXT    NOT NULL,
            best_match   TEXT    NOT NULL,
            score        REAL    NOT NULL,
            is_duplicate INTEGER NOT NULL,
            searched_at  TEXT    NOT NULL,
            PRIMARY KEY (user_name, question)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS saved_results (
            user_name    TEXT    NOT NULL,
            question     TEXT    NOT NULL,
            best_match   TEXT    NOT NULL,
            score        REAL    NOT NULL,
            is_duplicate INTEGER NOT NULL,
            saved_at     TEXT    NOT NULL,
            PRIMARY KEY (user_name, question, best_match)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            user_name  TEXT NOT NULL,
            question   TEXT NOT NULL,
            best_match TEXT NOT NULL,
            feedback   TEXT NOT NULL,
            given_at   TEXT NOT NULL,
            PRIMARY KEY (user_name, question, best_match)
        )
    """)
    conn.commit()


# save_questions
# What goes in:  an open connection and the list of questions from collect_questions.
# What comes out: nothing. Old rows are removed first, so running the import
#                 again never makes double copies.
# Tiny example:  save_questions(conn, [{"question_id": 1, "source_pair_id": 0,
#                    "source_column": "question1", "source_qid": 1,
#                    "original_text": "Reset my password", "clean_text": "reset my password"}])
def save_questions(conn, questions):
    rows = []
    for q in questions:
        rows.append((q["question_id"], q["source_pair_id"], q["source_column"],
                     q["source_qid"], q["original_text"], q["clean_text"]))
    conn.execute("DELETE FROM questions")
    conn.executemany("INSERT INTO questions VALUES (?, ?, ?, ?, ?, ?)", rows)
    conn.commit()


# save_stats
# What goes in:  an open connection and a dictionary of counts.
# What comes out: nothing. True/False are saved as 1/0.
# Tiny example:  save_stats(conn, {"accepted": 50000, "skipped_blank": 0})
def save_stats(conn, stats):
    conn.execute("DELETE FROM import_stats")
    for name, value in stats.items():
        conn.execute("INSERT INTO import_stats VALUES (?, ?)", (name, int(value)))
    conn.commit()


# save_holdout
# What goes in:  an open connection and the holdout pairs from split_holdout.
# What comes out: nothing.
# Tiny example:  save_holdout(conn, [{"id": 7, "qid1": 13, "qid2": 14,
#                    "question1": "...", "question2": "...", "is_duplicate": 1}])
def save_holdout(conn, holdout_pairs):
    rows = []
    for p in holdout_pairs:
        rows.append((p["id"], p["qid1"], p["qid2"],
                     p["question1"], p["question2"], p["is_duplicate"]))
    conn.execute("DELETE FROM holdout_pairs")
    conn.executemany("INSERT INTO holdout_pairs VALUES (?, ?, ?, ?, ?, ?)", rows)
    conn.commit()


# load_questions
# What goes in:  an open connection.
# What comes out: the list of questions, in question_id order, as dictionaries
#                 (the same shape that save_questions takes).
# Tiny example:  load_questions(conn)[0]["clean_text"] -> "reset my password"
def load_questions(conn):
    cursor = conn.execute(
        "SELECT question_id, source_pair_id, source_column, source_qid, "
        "original_text, clean_text FROM questions ORDER BY question_id"
    )
    questions = []
    for row in cursor:
        questions.append({
            "question_id": row[0],
            "source_pair_id": row[1],
            "source_column": row[2],
            "source_qid": row[3],
            "original_text": row[4],
            "clean_text": row[5],
        })
    return questions


# load_stats
# What goes in:  an open connection.
# What comes out: a dictionary of the saved counts.
# Tiny example:  load_stats(conn)["accepted"] -> 50000
def load_stats(conn):
    cursor = conn.execute("SELECT name, value FROM import_stats")
    return {name: value for name, value in cursor}


# load_holdout
# What goes in:  an open connection.
# What comes out: the holdout pairs as dictionaries, in pair_id order.
# Tiny example:  len(load_holdout(conn)) -> 60
def load_holdout(conn):
    cursor = conn.execute(
        "SELECT pair_id, qid1, qid2, question1, question2, is_duplicate "
        "FROM holdout_pairs ORDER BY pair_id"
    )
    pairs = []
    for row in cursor:
        pairs.append({
            "id": row[0], "qid1": row[1], "qid2": row[2],
            "question1": row[3], "question2": row[4], "is_duplicate": row[5],
        })
    return pairs


# The columns of one evaluation result, in the order they are saved.
EVALUATION_COLUMNS = ["method", "threshold", "tfidf_weight", "tp", "fp", "fn", "tn",
                      "precision", "recall", "f1", "run_at"]


# save_evaluation
# What goes in:  an open connection and a list of results, one dictionary per method,
#                with the keys in EVALUATION_COLUMNS (threshold and tfidf_weight may be None).
# What comes out: nothing. Old rows are removed first, so the table always holds the
#                 LATEST run, and running the evaluation again never makes double copies.
# Tiny example:  save_evaluation(conn, [{"method": "Exact match (baseline)", "threshold": None,
#                    "tfidf_weight": None, "tp": 0, "fp": 0, "fn": 28, "tn": 28,
#                    "precision": 0.0, "recall": 0.0, "f1": 0.0, "run_at": "2026-12-21 22:10"}])
def save_evaluation(conn, results):
    rows = []
    for result in results:
        rows.append(tuple(result[column] for column in EVALUATION_COLUMNS))
    conn.execute("DELETE FROM evaluation_results")
    conn.executemany("INSERT INTO evaluation_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    conn.commit()


# load_evaluation
# What goes in:  an open connection.
# What comes out: the saved results as dictionaries (the same shape save_evaluation takes),
#                 best F1 first. An empty list if the evaluation was never run.
# Tiny example:  load_evaluation(conn)[0]["f1"] -> 0.740
def load_evaluation(conn):
    cursor = conn.execute(
        "SELECT " + ", ".join(EVALUATION_COLUMNS) + " FROM evaluation_results ORDER BY f1 DESC"
    )
    return [dict(zip(EVALUATION_COLUMNS, row)) for row in cursor]


# The name we save things under when nobody is logged in.
GUEST = "guest"


# save_setting
# What goes in:  an open connection, the name of a setting, its value, and whose setting it is.
# What comes out: nothing. If this setting was saved before, the new value replaces the old one.
# Tiny example:  save_setting(conn, "colour", "Blue")
def save_setting(conn, name, value, user_name=GUEST):
    conn.execute("INSERT OR REPLACE INTO app_settings VALUES (?, ?, ?)",
                 (user_name, name, str(value)))
    conn.commit()


# load_settings
# What goes in:  an open connection, and whose settings we want.
# What comes out: the saved settings as a dictionary. The values are text.
# Tiny example:  load_settings(conn) -> {"colour": "Blue", "results": "20"}
def load_settings(conn, user_name=GUEST):
    cursor = conn.execute("SELECT name, value FROM app_settings WHERE user_name = ?",
                          (user_name,))
    return {name: value for name, value in cursor}
