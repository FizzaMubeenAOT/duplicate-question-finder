"""
test_answer_box.py  (RABBANIA)

Automated tests for the answer box, the example buttons and the tabs of app.py.
Streamlit's AppTest opens the page without a browser and clicks like a real user.

Run them with:  python -m pytest tests/test_answer_box.py -v
"""
import os
import re
import tomllib

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from streamlit.util import calc_hash

from src import db
from src.ranker import DEFAULT_THRESHOLD

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


# small_database
# What goes in:  a temporary folder and monkeypatch (both come from pytest).
# What comes out: nothing. The app uses a tiny database with 4 questions, not our real one.
@pytest.fixture
def small_database(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    questions = []
    texts = ["change my password", "reset my router", "how to cook rice", "is $5 or $6 *cheap*?"]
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


def open_page():
    return AppTest.from_file(APP_FILE, default_timeout=60).run()


def search_page(text):
    page = open_page()
    page.text_input[0].set_value(text)
    return page.button[0].click().run()


# marked
# What goes in:  the page, and which of the two questions we want (0 = yours, 1 = the match).
# What comes out: the HTML of that question, with its marked words.
def marked(page, number):
    return re.findall(r'<p class="question">.*?</p>', all_html(page))[number]


# all_html
# What goes in:  the page.
# What comes out: all the HTML that app.py draws, in one string.
def all_html(page):
    return "".join(item.proto.body for item in page.get("html"))


# match_rows
# What goes in:  the page.
# What comes out: the "More matches" list (it starts at number 2): one (bar length, score, decision) for each line.
def match_rows(page):
    rows = []
    for item in page.get("html"):
        rows += re.findall(r'class="fill" style="width: ([\d.]+)%.*?class="match-score">([\d.]+)<'
                           r'.*?class="decision \w+">([^<]+)<', item.proto.body)
    return rows


def test_answer_box_shows_the_best_match_first(small_database):
    page = search_page("reset my password")
    assert not page.exception
    assert "Yes, we found a duplicate" in page.subheader[0].value
    assert ring(page)[1] == f"{page.dataframe[1].value['Final score'][0]:.3f}"
    assert '<mark class="different">change</mark>' in marked(page, 1)


def test_answer_box_says_when_there_is_no_duplicate(small_database):
    page = search_page("where can i cook fish and chips tonight")
    assert not page.exception
    assert page.dataframe[1].value["Duplicate?"][0] == "no"
    assert "No duplicate found" in page.subheader[0].value
    assert "Closest question" in all_html(page) and "Best match" not in all_html(page)


def test_no_answer_box_when_all_words_are_unknown(small_database):
    page = search_page("passwrdz")
    assert not page.exception
    assert match_rows(page) == []
    assert not any("duplicate" in subheader.value for subheader in page.subheader)


def test_example_button_fills_the_box_and_searches(small_database):
    page = open_page()
    assert len(page.header) == 0                      # nothing is searched yet
    page = page.button[1].click().run()               # button[0] is Search
    assert not page.exception
    assert page.text_input[0].value == "reset my password"
    assert '<mark class="same">password</mark>' in marked(page, 1)


def test_special_signs_in_a_question_are_not_formatting(small_database):
    page = search_page("reset my router $5 or $6")            # the $ question is number 2
    assert not page.exception
    assert '<span class="match-question">is $5 or $6 *cheap*?</span>' in all_html(page)

    page = search_page("is $5 or $6 cheap")                   # now it is the best match
    assert '*<mark class="same">cheap</mark>*?' in marked(page, 1)


def test_html_in_a_question_is_only_shown_as_text(small_database):
    page = search_page('change my <img src="x"> password')
    assert not page.exception
    assert "<img" not in marked(page, 0)
    assert "&lt;" in marked(page, 0)


def test_new_search_shows_the_evidence_for_the_best_match(small_database):
    page = search_page("reset my password")
    page = page.selectbox[1].select_index(1).run()    # look at the second result
    page.text_input[0].set_value("change my router")   # also 2 results, in another order
    page = page.button[0].click().run()               # now a new search
    assert not page.exception
    assert page.selectbox[1].index == 0


# lines_with
# What goes in:  the page and a label.
# What comes out: the text of every line on the page that starts with that label.
def lines_with(page, label):
    return [item.value for item in page.markdown if item.value.startswith(label)]


def test_shared_and_different_words_are_shown(small_database):
    page = search_page("reset my password")
    assert not page.exception
    assert marked(page, 0) == ('<p class="question"><mark class="different">reset</mark> '
                               '<mark class="same">my</mark> <mark class="same">password</mark></p>')
    assert "[reset]" in lines_with(page, "Only in your question")[0]
    assert "[change]" in lines_with(page, "Only in this question")[0]


def test_different_words_follow_the_picked_result(small_database):
    page = search_page("reset my password")
    page = page.selectbox[1].select_index(1).run()    # "reset my router"
    assert "change" in marked(page, 1)                # the answer box: still the best match
    assert "[router]" in lines_with(page, "Only in this question")[0]


def test_same_question_has_no_different_words(small_database):
    page = search_page("Change my password")
    assert not page.exception
    assert lines_with(page, "Only in your question")[0].endswith("none")
    assert not any("purple words" in caption.value for caption in page.caption)
    assert "different" not in marked(page, 0) + marked(page, 1)


# ring
# What goes in:  the page.
# What comes out: two texts from the score ring: how full it is (in %), and the score.
def ring(page):
    return re.search(r'class="ring \w+" style="--fill: ([\d.]+)%".*?class="ring-number">([\d.]+)<',
                     all_html(page)).groups()


def test_the_three_cards_are_in_order(small_database):
    page = search_page("reset my password")
    assert len(page.tabs) == 0
    assert [header.value for header in page.header] == [
        "More matches", "From 4 questions to the answer", "Why this score?"]
    assert [expander.label for expander in page.expander] == [
        "Show all pieces and the overlap calculation", "Show all scores and word weights"]


def test_all_the_evidence_is_inside_the_two_boxes_that_open(small_database):
    pieces, scores = search_page("reset my password").expander
    assert len(pieces.code) == 2                      # all pieces, and the shared pieces
    assert list(pieces.dataframe[0].value) == ["Rank", "Question", "Shared pieces", "Overlap"]
    assert "Final score" in scores.dataframe[0].value
    assert "TF-IDF weight in yours" in scores.dataframe[1].value
    assert "threshold" in scores.success[0].value


def test_the_sum_on_the_card_gives_the_final_score(small_database):
    page = search_page("reset my password")
    best = page.dataframe[1].value.iloc[0]
    numbers = re.findall(r'number-label">([^<]+)</span><span class="number-value">([^<]+)<',
                         all_html(page))
    assert numbers == [
        ("Duplicates", str(list(page.dataframe[1].value["Duplicate?"]).count("yes"))),
        ("Word score x 0.3", f"{best['TF-IDF cosine']:.3f}"),
        ("Letter score x 0.7", f"{best['Trigram overlap']:.3f}"),
        ("Final score", f"{best['Final score']:.3f}")]
    assert 'Words that helped most: <mark class="same">password</mark>' in all_html(page)


def test_best_matches_agree_with_the_scoring_table(small_database):
    page = search_page("reset my password")
    assert not page.exception
    table = page.dataframe[1].value
    rows = match_rows(page)                           # number 1 is in the answer
    assert [float(score) for bar, score, decision in rows] == list(table["Final score"])[1:]
    assert [decision == "Duplicate" for bar, score, decision in rows] == [
        answer == "yes" for answer in table["Duplicate?"]][1:]
    for bar, score, decision in rows:
        assert float(bar) == pytest.approx(float(score) * 100, abs=0.1)


def test_the_black_line_is_at_our_threshold(small_database):
    page = search_page("where can i cook fish and chips tonight")
    lines = re.findall(r'class="line" style="left: ([\d.]+)%', all_html(page))
    assert len(lines) == len(page.dataframe[1].value) - 1  # every line of the list has one
    assert {float(line) for line in lines} == {DEFAULT_THRESHOLD * 100}
    assert "rotate(144deg)" in all_html(page)              # the ring: 0.40 x 360 degrees
    for bar, score, decision in match_rows(page):
        assert (float(score) >= DEFAULT_THRESHOLD) == (decision == "Duplicate")


def test_same_question_gives_a_full_ring_and_no_crash(small_database):
    page = search_page("change my password")
    assert not page.exception
    assert ring(page) == ("100.0", "1.000")


@pytest.mark.parametrize("text", ["zzzqqq", "passwrdz"])
def test_no_empty_cards_when_there_are_no_scores(small_database, text):
    page = search_page(text)
    assert not page.exception
    assert len(page.info) + len(page.warning) == 1    # one message that says why
    hidden = sum(len(box.info) + len(box.warning) for box in page.expander)
    assert hidden == 0                                # it is not inside a closed box
    assert [header.value for header in page.header] == [
        "Your question in pieces" if text == "zzzqqq" else "From 4 questions to the answer"]


def test_header_says_how_many_questions_we_search(small_database):
    page = open_page()
    assert not page.exception
    assert page.title[0].value == "Duplicate Question Finder"
    assert any("Search 4 real questions" in item.value for item in page.markdown)
    assert page.text_input[0].label == "Your question"   # hidden, but screen readers need it


def test_the_files_for_the_look_are_there():
    folder = os.path.dirname(APP_FILE)
    assert os.path.exists(os.path.join(folder, "style.css"))
    assert os.path.exists(os.path.join(folder, "logo.svg"))
    with open(os.path.join(folder, ".streamlit", "config.toml"), "rb") as file:
        assert tomllib.load(file)["theme"]["primaryColor"] == "#C2326F"


def test_the_search_is_still_there_after_a_visit_to_evaluation(small_database):
    page = search_page("reset my password")
    score = marked(page, 1)
    page._page_hash = calc_hash("evaluation")      # go to the Evaluation page
    page = page.run()
    assert len(page.text_input) == 0
    page._page_hash = calc_hash("search")          # and come back
    page = page.run()
    assert not page.exception
    assert page.text_input[0].value == "reset my password"
    assert marked(page, 1) == score


def test_start_page_says_how_it_works_until_the_first_search(small_database):
    assert "How it works" in all_html(open_page())
    assert "How it works" not in all_html(search_page("reset my password"))


def test_only_four_more_matches_are_shown_before_the_click(tmp_path, monkeypatch):
    db_path = str(tmp_path / "many.db")
    conn = db.connect(db_path)
    db.create_tables(conn)
    db.save_questions(conn, [
        {"question_id": n, "source_pair_id": n, "source_column": "question1", "source_qid": n,
         "original_text": f"change my password {n}", "clean_text": f"change my password {n}"}
        for n in range(1, 13)])
    conn.close()
    monkeypatch.setattr(db, "DEFAULT_DB_PATH", db_path)
    st.cache_resource.clear()

    page = search_page("change my password")
    assert not page.exception
    assert len(match_rows(page)) == 9                 # numbers 2 to 10
    assert page.expander[0].label == "Show 5 more"
    hidden = "".join(item.proto.body for item in page.expander[0].get("html"))
    assert re.findall(r'class="rank">(\d+)<', hidden) == ["6", "7", "8", "9", "10"]
