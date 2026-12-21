"""
test_import.py  (FIZZA)

Automated tests for src/import_data.py and src/db.py.
They use tiny made-up data, so they are fast and do NOT need the Kaggle file.

Run them with:  python -m pytest tests/test_import.py -v
"""
import pytest

from src import db
from src.import_data import (
    collect_questions,
    has_words,
    normalise_text,
    read_pairs,
    run_import,
    split_holdout,
)


# make_pair
# What goes in:  an id, two question texts and a label.
# What comes out: one pair, in the same shape that read_pairs gives.
# Tiny example:  make_pair(0, "Hi there", "Hello", 1)["qid2"] -> 2
def make_pair(pair_id, question1, question2, is_duplicate=0):
    return {
        "id": pair_id,
        "qid1": pair_id * 2 + 1,
        "qid2": pair_id * 2 + 2,
        "question1": question1,
        "question2": question2,
        "is_duplicate": is_duplicate,
    }


# make_many_pairs
# What goes in:  how many pairs we want.
# What comes out: that many pairs, all with different texts.
#                 Even ids are duplicates (1), odd ids are not (0).
# Tiny example:  len(make_many_pairs(20)) -> 20
def make_many_pairs(count):
    pairs = []
    for i in range(count):
        label = 1 if i % 2 == 0 else 0
        pairs.append(make_pair(i, f"first question {i}", f"second question {i}", label))
    return pairs


# ---------- Normal inputs ----------

def test_normalise_text_cleans_capitals_and_spaces():
    assert normalise_text("  How do I   RESET my Password? ") == "how do i reset my password?"


def test_collect_questions_counts_every_slot():
    pairs = [
        make_pair(0, "Reset my password", "reset my  password"),   # 2nd is an exact duplicate
        make_pair(1, float("nan"), "Buy a router"),                # 1st is blank
        make_pair(2, "?", "Buy a router"),                         # 1st no words, 2nd duplicate
    ]
    questions, stats = collect_questions(pairs)

    assert [q["original_text"] for q in questions] == ["Reset my password", "Buy a router"]
    assert stats["slots_read"] == 6
    assert stats["accepted"] == 2
    assert stats["skipped_blank"] == 1
    assert stats["skipped_no_words"] == 1
    assert stats["skipped_duplicate"] == 2


def test_original_text_and_source_are_kept():
    questions, _ = collect_questions([make_pair(7, "Reset MY  Password?", "Buy a router")])
    first = questions[0]

    assert first["original_text"] == "Reset MY  Password?"     # not changed
    assert first["clean_text"] == "reset my password?"         # separate cleaned copy
    assert first["source_pair_id"] == 7
    assert first["source_column"] == "question1"


def test_holdout_is_balanced_and_repeatable():
    pairs = make_many_pairs(20)
    _, holdout = split_holdout(pairs, holdout_size=6)
    _, holdout_again = split_holdout(pairs, holdout_size=6)

    assert len(holdout) == 6
    assert sum(pair["is_duplicate"] for pair in holdout) == 3   # half are duplicates
    assert holdout == holdout_again                             # same seed, same choice


# ---------- Edge cases ----------

@pytest.mark.parametrize("bad_input", ["", "   ", "\n\t", None, float("nan")])
def test_normalise_text_empty_inputs_do_not_crash(bad_input):
    assert normalise_text(bad_input) == ""


def test_has_words_with_punctuation_and_short_text():
    assert has_words("?!..") is False
    assert has_words("") is False
    assert has_words("hi") is True


def test_holdout_questions_never_reach_the_index():
    pairs = make_many_pairs(20)
    # Copy every text into a new pair with NEW ids. This happens in the real dataset.
    for i in range(20):
        pairs.append(make_pair(100 + i, f"FIRST question {i}", f"another text {i}"))

    index_pairs, holdout = split_holdout(pairs, holdout_size=6)
    holdout_texts = set()
    for pair in holdout:
        holdout_texts.add(normalise_text(pair["question1"]))
        holdout_texts.add(normalise_text(pair["question2"]))

    assert len(index_pairs) > 0
    for pair in index_pairs:
        assert normalise_text(pair["question1"]) not in holdout_texts
        assert normalise_text(pair["question2"]) not in holdout_texts


def test_collect_questions_stops_at_the_limit():
    questions, stats = collect_questions(make_many_pairs(20), max_questions=5)
    assert len(questions) == 5
    assert stats["stopped_at_limit"] is True


def test_same_qid_with_different_text_keeps_both():
    pair_a = make_pair(0, "Who are the Quora employees?", "Buy a router")
    pair_b = make_pair(1, "Can we travel faster than light?", "Learn Python")
    pair_b["qid1"] = pair_a["qid1"]      # the same qid for two different questions

    questions, _ = collect_questions([pair_a, pair_b])
    ids = [q["question_id"] for q in questions]

    assert len(questions) == 4
    assert len(set(ids)) == 4            # our own ids are always unique


def test_read_pairs_missing_file_gives_clear_message(tmp_path):
    with pytest.raises(FileNotFoundError, match="Download questions.csv"):
        read_pairs(str(tmp_path / "not_here.csv"))


def test_read_pairs_wrong_columns_gives_clear_message(tmp_path):
    wrong_file = tmp_path / "wrong.csv"
    wrong_file.write_text("name,age\nAli,20\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing these columns"):
        read_pairs(str(wrong_file))


# ---------- Persistence (data survives closing the database) ----------

# tmp_path is a temporary folder that pytest makes for us.
# So these tests never touch our real data/questions.db.

def test_data_is_still_there_after_reopening(tmp_path):
    csv_path = tmp_path / "small.csv"
    db_path = str(tmp_path / "test.db")
    csv_path.write_text(
        "id,qid1,qid2,question1,question2,is_duplicate\n"
        "0,1,2,Reset my password,reset my  password,1\n"
        "1,3,4,,Buy a router,0\n",
        encoding="utf-8",
    )
    # Pair 0 has two real questions, so it goes to the holdout.
    # Pair 1 has a blank question, so it cannot be a test case. It goes to the index.
    stats = run_import(str(csv_path), db_path)

    conn = db.connect(db_path)           # open the file again, like an app restart
    questions = db.load_questions(conn)
    holdout = db.load_holdout(conn)
    saved_stats = db.load_stats(conn)
    conn.close()

    assert [q["original_text"] for q in questions] == ["Buy a router"]
    assert [pair["question1"] for pair in holdout] == ["Reset my password"]
    assert saved_stats["accepted"] == stats["accepted"] == 1
    assert saved_stats["skipped_blank"] == 1


def test_saving_twice_does_not_make_copies(tmp_path):
    conn = db.connect(str(tmp_path / "test.db"))
    db.create_tables(conn)
    questions, _ = collect_questions(make_many_pairs(3))

    db.save_questions(conn, questions)
    db.save_questions(conn, questions)
    loaded = db.load_questions(conn)
    conn.close()

    assert loaded == questions           # same rows, same order, no extra copies
