"""
test_make_test_cases.py  (SHARED - written with Fizza)

Automated tests for eval/make_test_cases.py and the file eval/test_cases.csv.

Run them with:  python -m pytest tests/test_make_test_cases.py -v
"""
import csv
import os

import pytest

from eval.make_test_cases import EXCLUDED_PAIR_IDS, make_test_cases, save_test_cases

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIR = {"id": 7, "qid1": 1, "qid2": 2, "question1": "A?", "question2": "B, “C”?", "is_duplicate": 1}


# read_csv
# What goes in:  the path of a CSV file.
# What comes out: its rows as a list of dictionaries.
def read_csv(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_make_test_cases_keeps_the_human_label():
    assert make_test_cases([PAIR]) == [
        {"case_id": 1, "pair_id": 7, "question1": "A?", "question2": "B, “C”?", "expected": 1},
    ]



def test_excluded_pairs_are_left_out_and_numbers_have_no_gaps():
    excluded = dict(PAIR, id=EXCLUDED_PAIR_IDS[0])
    other = dict(PAIR, id=8)
    cases = make_test_cases([PAIR, excluded, other])
    assert [case["pair_id"] for case in cases] == [7, 8]
    assert [case["case_id"] for case in cases] == [1, 2]

def test_saved_file_can_be_read_back(tmp_path):
    path = str(tmp_path / "cases.csv")
    save_test_cases(make_test_cases([PAIR]), path)
    assert read_csv(path)[0]["question2"] == "B, “C”?"      # commas and quotes survive


def test_existing_file_is_never_overwritten(tmp_path):
    path = tmp_path / "cases.csv"
    path.write_text("do not touch", encoding="utf-8")
    with pytest.raises(FileExistsError, match="NOT overwritten"):
        save_test_cases(make_test_cases([PAIR]), str(path))
    assert path.read_text(encoding="utf-8") == "do not touch"


def test_real_test_cases_file_follows_the_teachers_rules():
    cases = read_csv(os.path.join(PROJECT_FOLDER, "eval", "test_cases.csv"))
    labels = [case["expected"] for case in cases]

    assert len(cases) >= 30
    assert labels.count("1") == labels.count("0")            # balanced
    assert len({case["pair_id"] for case in cases}) == len(cases)
    assert not {int(case["pair_id"]) for case in cases} & set(EXCLUDED_PAIR_IDS)
    for case in cases:
        assert case["question1"].strip() and case["question2"].strip()
