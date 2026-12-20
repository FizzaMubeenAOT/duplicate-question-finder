"""
app.py  (SHARED)

The Streamlit web app.
- Fizza's panel:    the trigram index finds candidate questions (the shortlist).
- Rabbania's panel: TF-IDF + cosine scores the candidates (will be added in main).

Run it with:  streamlit run app.py
"""
import os

import streamlit as st

from src import db
from src.trigram_index import (
    build_index,
    count_pieces,
    find_candidates,
    input_problem,
    make_trigrams,
    shared_trigrams,
)


# How many candidates we show in the table (the shortlist itself can have 500).
ROWS_TO_SHOW = 10

NO_QUESTIONS_MESSAGE = ("No questions found yet. Please run this first, then reload the page: "
                        "`python -m src.import_data`")


# load_search_data
# What goes in:  the path of the database file.
# What comes out: three things: the questions (question_id -> question), the trigram
#                 index, and the piece counts.
#                 @st.cache_resource means: do this slow work once, then remember it.
# Tiny example:  questions, index, piece_counts = load_search_data("data/questions.db")
@st.cache_resource(show_spinner="Loading the questions and building the index...")
def load_search_data(db_path):
    conn = db.connect(db_path)
    db.create_tables(conn)
    question_list = db.load_questions(conn)
    conn.close()

    questions = {question["question_id"]: question for question in question_list}
    index = build_index(question_list)
    return questions, index, count_pieces(index)


# show_pieces
# What goes in:  a list of trigrams.
# What comes out: one line of text for the screen, with "_" where there is a space.
# Tiny example:  show_pieces(["my ", "y p"]) -> "my_  y_p"
def show_pieces(trigrams):
    return "  ".join(trigram.replace(" ", "_") for trigram in trigrams)


# show_candidate_panel  (FIZZA)
# What goes in:  the user's text and the three things from load_search_data.
# What comes out: the list of candidates (Rabbania's panel can score them).
#                 It also draws the panel: pieces, numbers, table and evidence.
# Tiny example:  candidates = show_candidate_panel("reset my password", questions,
#                                                  index, piece_counts)
def show_candidate_panel(text, questions, index, piece_counts):
    st.header("Step 1: Find candidates (trigram index)")

    query_trigrams = make_trigrams(text)
    st.write(f"Your question was cut into **{len(query_trigrams)}** pieces "
             "of 3 characters (_ means a space):")
    st.code(show_pieces(query_trigrams), language=None, wrap_lines=True)

    candidates, total_matches = find_candidates(text, index, piece_counts)
    if not candidates:
        st.info("No question in our data shares any piece with yours. Try other words.")
        return candidates

    left, middle, right = st.columns(3)
    left.metric("Questions in the index", f"{len(questions):,}")
    middle.metric("Share at least 1 piece", f"{total_matches:,}")
    right.metric("Candidates (shortlist)", f"{len(candidates):,}")

    # The table with the best candidates.
    top_candidates = candidates[:ROWS_TO_SHOW]
    rows = []
    for rank, candidate in enumerate(top_candidates, start=1):
        rows.append({
            "Rank": rank,
            "Question": questions[candidate["question_id"]]["original_text"],
            "Shared pieces": candidate["shared_count"],
            "Overlap": round(candidate["overlap"], 2),
        })
    st.subheader(f"Top {len(rows)} candidates")
    st.dataframe(rows, hide_index=True)
    st.caption("Overlap only picks the shortlist. It does not decide what is a duplicate.")

    show_evidence(text, query_trigrams, top_candidates, questions, piece_counts)
    return candidates


# show_evidence  (FIZZA)
# What goes in:  the user's text, its trigrams, the candidates in the table,
#                the questions and the piece counts.
# What comes out: nothing. The user picks one candidate, and we draw the shared
#                 pieces and the overlap calculation for it.
# Tiny example:  show_evidence("my cat", ["my ", ...], candidates, questions, piece_counts)
def show_evidence(text, query_trigrams, top_candidates, questions, piece_counts):
    st.subheader("Evidence: which pieces are shared?")
    rank = st.selectbox(
        "Pick a candidate",
        range(len(top_candidates)),
        format_func=lambda i: f"{i + 1}. "
        + questions[top_candidates[i]["question_id"]]["original_text"],
    )
    candidate = top_candidates[rank]
    question = questions[candidate["question_id"]]

    st.code(show_pieces(shared_trigrams(text, question["clean_text"])),
            language=None, wrap_lines=True)
    st.write(f"Overlap = 2 x {candidate['shared_count']} shared / "
             f"({len(query_trigrams)} in yours + {piece_counts[candidate['question_id']]} "
             f"in this one) = **{candidate['overlap']:.2f}**")


# main
# What goes in:  nothing.
# What comes out: nothing. It draws the whole page from top to bottom.
def main():
    st.set_page_config(page_title="Duplicate Question Finder")
    st.title("Duplicate Question Finder")
    st.write("Type a question. The app looks for questions that may mean the same thing.")

    # The database must exist and have questions. If not, tell the user what to do.
    db_path = db.DEFAULT_DB_PATH
    if not os.path.exists(db_path):
        st.error(NO_QUESTIONS_MESSAGE)
        return

    questions, index, piece_counts = load_search_data(db_path)
    if not questions:
        load_search_data.clear()     # forget the empty result, so a reload tries again
        st.error(NO_QUESTIONS_MESSAGE)
        return

    # The form has a Search button, so we also notice a search with an empty box.
    with st.form("search"):
        text = st.text_input("Your question", placeholder="reset my password")
        clicked = st.form_submit_button("Search")
    if text == "" and not clicked:
        return                       # the page was just opened, so wait for the user

    problem = input_problem(text)
    if problem:
        st.warning(problem)
        return

    show_candidate_panel(text, questions, index, piece_counts)
    # Rabbania's panel goes here. It can use the candidates that the line above returns.


main()
