"""
app.py  (SHARED)

The Streamlit web app.
- Fizza's panel:    the trigram index finds candidate questions (the shortlist).
- Rabbania's panel: TF-IDF + cosine scores the candidates, mixes in the trigram
                    overlap, ranks them, decides duplicate / not, and shows the evidence.
- Sidebar:          the evaluation results saved in SQLite by eval/evaluate.py.

Run it with:  streamlit run app.py
"""
import os

import streamlit as st

from src import db
from src.ranker import (
    DEFAULT_THRESHOLD,
    TFIDF_WEIGHT,
    apply_threshold,
    build_evidence,
    find_unknown_words,
    rank_candidates,
)
from src.tfidf import compute_idf, tfidf_vector, tokenise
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


# load_idf  (RABBANIA)
# What goes in:  the path of the database file.
# What comes out: the IDF dictionary {word: weight} for all questions in the database.
#                 It uses the questions from load_search_data, and @st.cache_resource
#                 means we work it out only once, not on every search.
# Tiny example:  idf = load_idf("data/questions.db");  idf["password"] -> about 7
@st.cache_resource(show_spinner="Working out the TF-IDF word weights...")
def load_idf(db_path):
    questions = load_search_data(db_path)[0]
    all_token_lists = [tokenise(question["original_text"]) for question in questions.values()]
    return compute_idf(all_token_lists)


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


# show_ranking_panel  (RABBANIA)
# What goes in:  the user's text, the candidates from Fizza's panel, the questions
#                (question_id -> question) and the IDF dictionary.
# What comes out: nothing. It scores EVERY candidate (TF-IDF cosine mixed with the
#                 trigram overlap), ranks them, decides duplicate / not duplicate,
#                 and draws the table and the evidence.
#                 If none of the user's words are in our data, it shows a friendly message.
# Tiny example:  show_ranking_panel("reset my password", candidates, questions, idf)
def show_ranking_panel(text, candidates, questions, idf):
    if not candidates:
        return                       # Fizza's panel has already told the user why

    st.header("Step 2: Score and rank (TF-IDF + cosine)")

    # 1. Words we have never seen are skipped. If ALL words are unknown, we cannot score.
    query_tokens = tokenise(text)
    unknown_words = find_unknown_words(query_tokens, idf)
    if not tfidf_vector(query_tokens, idf):
        st.warning("None of your words are in our dataset, so TF-IDF cannot score them: "
                   + ", ".join(unknown_words) + ". Please try other words.")
        return
    if unknown_words:
        st.info("We skipped these words because they are not in our dataset: "
                + ", ".join(unknown_words))

    # 2. Turn Fizza's candidates into what rank_candidates needs:
    #    (question_id, text) pairs, and {question_id: trigram overlap}.
    pairs = []
    trigram_scores = {}
    for candidate in candidates:
        question_id = candidate["question_id"]
        pairs.append((question_id, questions[question_id]["original_text"]))
        trigram_scores[question_id] = candidate["overlap"]

    # 3. Score, rank and decide.
    results = apply_threshold(rank_candidates(text, pairs, idf, trigram_scores))
    duplicate_count = 0
    for result in results:
        if result["is_duplicate"]:
            duplicate_count += 1

    st.write(f"Final score = {TFIDF_WEIGHT} x TF-IDF cosine + {1 - TFIDF_WEIGHT} x trigram overlap. "
             f"A final score of **{DEFAULT_THRESHOLD}** or more means **duplicate**.")
    st.write(f"**{duplicate_count}** of the {len(results)} candidates are duplicates.")

    # 4. The table: the best results, with all three scores.
    top_results = results[:ROWS_TO_SHOW]
    evidence_list = []
    rows = []
    for rank, result in enumerate(top_results, start=1):
        evidence = build_evidence(text, result["text"], idf,
                                  trigram_score=trigram_scores[result["id"]])
        evidence_list.append(evidence)
        rows.append({
            "Rank": rank,
            "Question": result["text"],
            "TF-IDF cosine": round(evidence["cosine_score"], 3),
            "Trigram overlap": round(evidence["trigram_score"], 3),
            "Final score": round(evidence["score"], 3),
            "Duplicate?": "yes" if evidence["is_duplicate"] else "no",
        })
    st.subheader(f"Top {len(rows)} after ranking")
    st.dataframe(rows, hide_index=True)

    show_word_evidence(top_results, evidence_list)


# show_word_evidence  (RABBANIA)
# What goes in:  the results in the table and their evidence (from build_evidence).
# What comes out: nothing. The user picks one result, and we draw its shared words
#                 with their TF-IDF weights, the score calculation and the decision.
# Tiny example:  show_word_evidence(top_results, evidence_list)
def show_word_evidence(top_results, evidence_list):
    st.subheader("Evidence: which words are shared?")
    rank = st.selectbox(
        "Pick a result",
        range(len(top_results)),
        format_func=lambda i: f"{i + 1}. {top_results[i]['text']}",
        key="ranking_pick",
    )
    evidence = evidence_list[rank]

    if evidence["shared_words"]:
        rows = []
        for shared in evidence["shared_words"]:
            rows.append({
                "Word": shared["word"],
                "TF-IDF weight in yours": round(shared["query_weight"], 3),
                "TF-IDF weight in this one": round(shared["candidate_weight"], 3),
                "Part of the cosine": round(shared["part_of_score"], 3),
            })
        st.dataframe(rows, hide_index=True)
    else:
        st.write("No shared words, so the TF-IDF cosine is 0. "
                 "The score comes only from the trigram overlap.")

    st.write(f"Final score = {TFIDF_WEIGHT} x {evidence['cosine_score']:.3f} (cosine) + "
             f"{1 - TFIDF_WEIGHT} x {evidence['trigram_score']:.3f} (overlap) = "
             f"**{evidence['score']:.3f}**")
    if evidence["is_duplicate"]:
        st.success(f"{evidence['score']:.3f} is at or above the threshold "
                   f"{evidence['threshold']}, so this is a DUPLICATE.")
    else:
        st.info(f"{evidence['score']:.3f} is below the threshold "
                f"{evidence['threshold']}, so this is NOT a duplicate.")


# show_saved_evaluation
# What goes in:  the path of the database file.
# What comes out: nothing. In the sidebar, it draws the evaluation results that
#                 eval/evaluate.py saved in SQLite (table evaluation_results).
#                 They are read from the database every time, so they are still
#                 there after the app restarts. If none are saved yet, it says how to make them.
# Tiny example:  show_saved_evaluation("data/questions.db")
def show_saved_evaluation(db_path):
    conn = db.connect(db_path)
    db.create_tables(conn)               # an older database may not have the table yet
    results = db.load_evaluation(conn)
    conn.close()

    with st.sidebar.expander("Evaluation results (saved in the database)"):
        if not results:
            st.caption("No evaluation saved yet. Run: `python -m eval.evaluate`")
            return
        rows = []
        for result in results:
            rows.append({
                "Method": result["method"],
                "Precision": f"{result['precision']:.3f}",
                "Recall": f"{result['recall']:.3f}",
                "F1": f"{result['f1']:.3f}",
            })
        st.table(rows)
        st.caption(f"On the 56 unseen test cases. Last run: {results[0]['run_at']}")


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

    show_saved_evaluation(db_path)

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

    candidates = show_candidate_panel(text, questions, index, piece_counts)
    show_ranking_panel(text, candidates, questions, load_idf(db_path))


main()
