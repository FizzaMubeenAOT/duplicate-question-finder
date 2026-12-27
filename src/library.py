"""
library.py  (RABBANIA)

Saves what the user does in SQLite, so it is still there after a restart:
- history:        the questions that the user searched
- saved_results:  the answers that the user saved
- feedback:       what the user said about an answer: right or wrong

The tables are made in db.py (create_tables). These functions never touch the question data,
and they never change a score.
"""
from datetime import date, datetime, timedelta

from src.db import GUEST

# The columns that one line of History or Saved has.
ROW_COLUMNS = ["question", "best_match", "score", "is_duplicate", "time"]


# time_now
# What goes in:  nothing.
# What comes out: the date and time as text. This order also sorts correctly as text.
# Tiny example:  time_now() -> "2026-12-26 18:30:05"
def time_now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# add_to_history
# What goes in:  an open connection, the question, its best match, the final score, and True
#                if it is a duplicate. (user_name = whose history it is.)
# What comes out: nothing. If the same question is already in the history, the new search
#                 replaces it, so every question is there only once.
# Tiny example:  add_to_history(conn, "reset my password", "How do I reset my email password?",
#                               0.677, True)
def add_to_history(conn, question, best_match, score, is_duplicate, user_name=GUEST):
    conn.execute("INSERT OR REPLACE INTO history VALUES (?, ?, ?, ?, ?, ?)",
                 (user_name, question, best_match, score, int(is_duplicate), time_now()))
    conn.commit()


# load_history
# What goes in:  an open connection.
# What comes out: the searched questions as dictionaries (see ROW_COLUMNS), newest first.
# Tiny example:  load_history(conn)[0]["question"] -> "reset my password"
def load_history(conn, user_name=GUEST):
    cursor = conn.execute(
        "SELECT question, best_match, score, is_duplicate, searched_at FROM history "
        "WHERE user_name = ? ORDER BY searched_at DESC, rowid DESC", (user_name,))
    return [dict(zip(ROW_COLUMNS, row)) for row in cursor]


# remove_from_history
# What goes in:  an open connection, and one line of the history.
# What comes out: nothing. It deletes only this line.
def remove_from_history(conn, row, user_name=GUEST):
    conn.execute("DELETE FROM history WHERE user_name = ? AND question = ?",
                 (user_name, row["question"]))
    conn.commit()


# delete_history
# What goes in:  an open connection.
# What comes out: nothing. It deletes the whole history of this user, and nothing else.
def delete_history(conn, user_name=GUEST):
    conn.execute("DELETE FROM history WHERE user_name = ?", (user_name,))
    conn.commit()


# save_result
# What goes in:  the same things as add_to_history.
# What comes out: nothing. The answer is now on the Saved page.
def save_result(conn, question, best_match, score, is_duplicate, user_name=GUEST):
    conn.execute("INSERT OR REPLACE INTO saved_results VALUES (?, ?, ?, ?, ?, ?)",
                 (user_name, question, best_match, score, int(is_duplicate), time_now()))
    conn.commit()


# load_saved
# What goes in:  an open connection.
# What comes out: the saved answers as dictionaries (see ROW_COLUMNS), newest first.
def load_saved(conn, user_name=GUEST):
    cursor = conn.execute(
        "SELECT question, best_match, score, is_duplicate, saved_at FROM saved_results "
        "WHERE user_name = ? ORDER BY saved_at DESC, rowid DESC", (user_name,))
    return [dict(zip(ROW_COLUMNS, row)) for row in cursor]


# remove_saved
# What goes in:  an open connection, and one saved answer.
# What comes out: nothing. It deletes only this answer.
def remove_saved(conn, row, user_name=GUEST):
    conn.execute("DELETE FROM saved_results WHERE user_name = ? AND question = ? AND best_match = ?",
                 (user_name, row["question"], row["best_match"]))
    conn.commit()


# set_feedback
# What goes in:  an open connection, the question, its best match, and "right", "wrong" or
#                None. None takes the feedback back.
# What comes out: nothing. There is only one feedback for each answer.
# Tiny example:  set_feedback(conn, "travel to Japan", "travel time", "wrong")
def set_feedback(conn, question, best_match, feedback, user_name=GUEST):
    conn.execute("DELETE FROM feedback WHERE user_name = ? AND question = ? AND best_match = ?",
                 (user_name, question, best_match))
    if feedback is not None:
        conn.execute("INSERT INTO feedback VALUES (?, ?, ?, ?, ?)",
                     (user_name, question, best_match, feedback, time_now()))
    conn.commit()


# load_feedback
# What goes in:  an open connection.
# What comes out: a dictionary {(question, best match): "right" or "wrong"}.
# Tiny example:  load_feedback(conn) -> {("travel to Japan", "travel time"): "wrong"}
def load_feedback(conn, user_name=GUEST):
    cursor = conn.execute("SELECT question, best_match, feedback FROM feedback "
                          "WHERE user_name = ?", (user_name,))
    return {(question, best_match): feedback for question, best_match, feedback in cursor}


# day_name
# What goes in:  a time from the database (as text), and today's date.
# What comes out: "Today", "Yesterday", or the date in words.
# Tiny example:  day_name("2026-12-24 09:00:00", date(2026, 12, 26)) -> "24 December 2026"
def day_name(time, today=None):
    today = today or date.today()
    day = datetime.strptime(time[:10], "%Y-%m-%d").date()
    if day == today:
        return "Today"
    if day == today - timedelta(days=1):
        return "Yesterday"
    return f"{day.day} {day:%B %Y}"
