"""
app.py  (SHARED)

The Streamlit web app.
- Answer box:       the best match, its final score and duplicate / not, at the top.
- Fizza's part:     the trigram index finds candidate questions (the shortlist).
- Rabbania's part:  TF-IDF + cosine scores the candidates, mixes in the trigram
                    overlap, ranks them, decides duplicate / not, and shows the evidence.
- Compare page:     which of two questions is closer to yours, and why.
- Evaluation page:  the results saved in SQLite by eval/evaluate.py.

Run it with:  python -m streamlit run app.py
"""
import html
import os
from pathlib import Path

import streamlit as st

from src import db
from src.ranker import (
    DEFAULT_THRESHOLD,
    TFIDF_WEIGHT,
    apply_threshold,
    build_evidence,
    find_unknown_words,
    mark_words,
    rank_candidates,
    trigram_overlap,
)
from src.tfidf import compute_idf, tfidf_vector, tokenise
from src.trigram_index import (
    MAX_CANDIDATES,
    build_index,
    count_pieces,
    find_candidates,
    input_problem,
    make_trigrams,
    shared_trigrams,
)


# How many candidates we show in the table (the shortlist itself can have 500).
ROWS_TO_SHOW = 10

# How many matches we show before "Show 5 more".
MATCHES_TO_SHOW = 5

# The questions on the example buttons. The last one has spelling mistakes on purpose.
EXAMPLE_QUESTIONS = ["reset my password", "How can I lose weihgt fastt?"]

# The look of the app. The main colours are in .streamlit/config.toml.
STYLE_FILE = Path(__file__).parent / "style.css"
LOGO_FILE = Path(__file__).parent / "logo.svg"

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


# use_example
# What goes in:  the example question on the button that was clicked.
# What comes out: nothing. It puts the example into the search box, and the page then
#                 searches for it (the box and this function share the name "question").
# Tiny example:  use_example("reset my password")
def use_example(example):
    st.session_state["question"] = example


# show_example_buttons
# What goes in:  nothing.
# What comes out: nothing. It draws one button for each question in EXAMPLE_QUESTIONS.
# Tiny example:  show_example_buttons()
def show_example_buttons():
    with st.container(key="examples", horizontal=True, horizontal_alignment="center",
                      vertical_alignment="center"):
        st.markdown("Try", width="content")
        for example in EXAMPLE_QUESTIONS:
            st.button(example, on_click=use_example, args=(example,))


# show_search_box
# What goes in:  how many questions are in our data.
# What comes out: two things: the text the user typed, and True if Search was clicked.
#                 It draws the search box and the example buttons.
# Tiny example:  text, clicked = show_search_box(50000)
def show_search_box(question_count):
    st.markdown(f"Has your question been asked before? Search {question_count:,} real questions.",
                text_alignment="center")
    # The form has a Search button, so we also notice a search with an empty box.
    with st.form("search"):
        box_side, button_side = st.columns([5, 1], vertical_alignment="center")
        text = box_side.text_input("Your question", placeholder="Type your question here",
                                   key="question", label_visibility="collapsed",
                                   persist_state="session")   # keep it when the page changes
        clicked = button_side.form_submit_button("Search", type="primary", width="stretch")
    show_example_buttons()
    return text, clicked


# show_words
# What goes in:  a label, a list of words, and a colour.
# What comes out: nothing. It draws the label and the words on one line, each word on a
#                 coloured background. If the list is empty, it writes "none".
# Tiny example:  show_words("Only in your question", ["reset"], "violet")
def show_words(label, words, color):
    if words:
        coloured = "  ".join(f":{color}-background[{word}]" for word in words)
    else:
        coloured = "none"
    st.markdown(f"{label}: {coloured}")


# show_different_words  (RABBANIA)
# What goes in:  the evidence of one result (from build_evidence).
# What comes out: nothing. It draws the words that are in only ONE of the two questions.
#                 If there are any, it asks the user to check them.
# Tiny example:  show_different_words(evidence)
#                -> Only in your question: reset    Only in this question: change
def show_different_words(evidence):
    show_words("Only in your question", evidence["only_in_query"], "violet")
    show_words("Only in this question", evidence["only_in_candidate"], "violet")
    if evidence["only_in_query"] or evidence["only_in_candidate"]:
        st.caption("Please check the purple words: one different word can change the meaning.")


# HOW IT LOOKS: small helpers that give back HTML (the code of web pages).

# bar_html
# What goes in:  a score from 0 to 1, True if it is a duplicate, and True to draw the black
#                line at our threshold.
# What comes out: a bar as long as the score, as HTML. Decimal numbers can end up a tiny bit
#                 above 1 (like 1.0000000000000002), so we keep the bar between 0 and 100%.
# Tiny example:  bar_html(0.615, True) -> a pink bar that is 61.5% full, with a line at 40%
def bar_html(score, is_duplicate, show_line=True):
    length = min(max(score, 0.0), 1.0) * 100
    kind = "yes" if is_duplicate else "no"
    line = f'<span class="line" style="left: {DEFAULT_THRESHOLD * 100:.1f}%"></span>'
    return (f'<span class="bar {kind}"><span class="fill" style="width: {length:.1f}%"></span>'
            f'{line if show_line else ""}</span>')


# ring_html
# What goes in:  the final score, and True if it is a duplicate.
# What comes out: a ring as HTML. It is as full as the score, with a black mark at our
#                 threshold (0.40 of a full turn of 360 degrees = 144 degrees).
# Tiny example:  ring_html(0.919, True) -> a pink ring that is 91.9% full
def ring_html(score, is_duplicate):
    fill = min(max(score, 0.0), 1.0) * 100
    kind = "yes" if is_duplicate else "no"
    return (f'<div class="ring {kind}" style="--fill: {fill:.1f}%">'
            f'<span class="ring-line" style="transform: rotate({DEFAULT_THRESHOLD * 360:.0f}deg)"></span>'
            f'<span class="ring-number">{score:.3f}</span></div>'
            f'<p class="ring-text">needs {DEFAULT_THRESHOLD:.2f}</p>')


# number_html
# What goes in:  a label, and the number to show (as text).
# What comes out: the label with the number big under it, as HTML.
# Tiny example:  number_html("Duplicates", "129")
def number_html(label, number):
    return (f'<div class="number"><span class="number-label">{label}</span>'
            f'<span class="number-value">{number}</span></div>')


# marked_html
# What goes in:  a question, and the word list of the other question.
# What comes out: the question as HTML (the code of web pages). Each word is inside a
#                 <mark> with the class "same" or "different", and style.css colours them.
#                 html.escape makes signs like < and & safe, so they are only shown as text.
# Tiny example:  marked_html("my cat", ["my", "dog"])
#                -> '<mark class="same">my</mark> <mark class="different">cat</mark>'
def marked_html(text, other_tokens):
    result = ""
    for piece, kind in mark_words(text, other_tokens):
        if kind:
            result += f'<mark class="{kind}">{html.escape(piece)}</mark>'
        else:
            result += html.escape(piece)
    return result


# show_two_questions  (RABBANIA)
# What goes in:  the user's text, the text of the best match, and its evidence.
# What comes out: nothing. It draws the two questions, with the same words in pink and the
#                 different words in purple with a line under them.
# Tiny example:  show_two_questions("reset my password", "change my password", evidence)
def show_two_questions(text, best_text, evidence):
    match_label = "Best match" if evidence["is_duplicate"] else "Closest question"
    for label, question, other in [("Your question", text, best_text),
                                   (match_label, best_text, text)]:
        st.html(f'<p class="question-label">{label}</p>'
                f'<p class="question">{marked_html(question, tokenise(other))}</p>')

    if evidence["only_in_query"] or evidence["only_in_candidate"]:
        st.html('<p class="legend"><mark class="same">same word</mark> '
                '<mark class="different">different word</mark> '
                'Please check the different words: one can change the meaning.</p>')
    else:
        st.html('<p class="legend">Both questions use the same words.</p>')


# show_answer  (RABBANIA)
# What goes in:  the user's text, the text of the best match, and its evidence (from
#                build_evidence).
# What comes out: nothing. It draws the answer: the score ring, the decision, and the two
#                 questions.
# Tiny example:  show_answer("reset my password", "change my password", evidence)
def show_answer(text, best_text, evidence):
    with st.container(border=True, key="card-answer"):
        ring_side, text_side = st.columns([1, 3], vertical_alignment="center")
        ring_side.html(ring_html(evidence["score"], evidence["is_duplicate"]))
        with text_side:
            if evidence["is_duplicate"]:
                st.subheader(":primary[:material/favorite:] Yes, we found a duplicate",
                             anchor=False)
            else:
                st.subheader(":violet[:material/cancel:] No duplicate found", anchor=False)
            show_two_questions(text, best_text, evidence)


# match_row_html
# What goes in:  the rank, the question, its final score, and True if it is a duplicate.
# What comes out: one line of the list "More matches" as HTML: the question, a bar with the
#                 black line (see bar_html), the score and the decision.
# Tiny example:  match_row_html(2, "change my password", 0.615, True)
def match_row_html(rank, question, score, is_duplicate):
    kind, decision = ("yes", "Duplicate") if is_duplicate else ("no", "Not a duplicate")
    return (f'<div class="match">'
            f'<span class="rank">{rank}</span>'
            f'<span class="match-question">{html.escape(question)}</span>'
            f'{bar_html(score, is_duplicate)}'
            f'<span class="match-score">{score:.3f}</span>'
            f'<span class="decision {kind}">{decision}</span></div>')


# show_matches  (RABBANIA)
# What goes in:  the best results and their evidence (both from show_ranking_panel).
# What comes out: nothing. It draws the card "More matches". Number 1 is already in the
#                 answer, so the list starts at number 2. After number 5, the rest opens
#                 with a click.
# Tiny example:  show_matches(top_results, evidence_list)
def show_matches(top_results, evidence_list):
    rows = []
    for rank, (result, evidence) in enumerate(zip(top_results, evidence_list), start=1):
        rows.append(match_row_html(rank, result["text"], evidence["score"],
                                   evidence["is_duplicate"]))
    first_rows, other_rows = rows[1:MATCHES_TO_SHOW], rows[MATCHES_TO_SHOW:]
    if not first_rows:
        return                           # only one result, and it is already in the answer

    with st.container(border=True, key="card-matches"):
        st.header("More matches", anchor=False)
        st.caption(f"The black line is {DEFAULT_THRESHOLD:.2f}. "
                   "A bar that reaches it is a duplicate.")
        st.html("".join(first_rows))
        if other_rows:
            with st.expander(f"Show {len(other_rows)} more"):
                st.html("".join(other_rows))


# show_candidate_panel  (FIZZA)
# What goes in:  the user's text, the three things from load_search_data, and the place
#                at the top of the page for messages.
# What comes out: two things: the list of candidates, and the empty place next to the
#                 three numbers (Rabbania's part writes the number of duplicates there).
#                 It also draws the card "From 50,000 questions to the answer": the numbers,
#                 and (after a click) the pieces, the table and the evidence.
# Tiny example:  candidates, duplicates_place = show_candidate_panel(
#                    "reset my password", questions, index, piece_counts, answer_place)
def show_candidate_panel(text, questions, index, piece_counts, answer_place):
    query_trigrams = make_trigrams(text)
    candidates, total_matches = find_candidates(text, index, piece_counts)

    with st.container(border=True, key="card-found"):
        st.header(f"From {len(questions):,} questions to the answer" if candidates
                  else "Your question in pieces", anchor=False)
        st.caption("Step 1: the trigram index. It finds questions that share pieces of "
                   "3 characters with yours.")
        if not candidates:
            answer_place.info("No question in our data shares any piece with yours. "
                              "Try other words.")
            show_query_pieces(query_trigrams)
            return candidates, None

        left, middle, right, duplicates_place = st.columns(4)
        left.metric("Questions in the index", f"{len(questions):,}")
        middle.metric("Share at least 1 piece", f"{total_matches:,}")
        right.metric("Candidates (shortlist)", f"{len(candidates):,}")

        with st.expander("Show all pieces and the overlap calculation"):
            show_query_pieces(query_trigrams)
            top_candidates = candidates[:ROWS_TO_SHOW]
            show_candidate_table(top_candidates, questions)
            show_evidence(text, query_trigrams, top_candidates, questions, piece_counts)
    return candidates, duplicates_place


# show_query_pieces  (FIZZA)
# What goes in:  the trigrams of the user's question.
# What comes out: nothing. It draws the pieces.
# Tiny example:  show_query_pieces(["_my", "my_"])
def show_query_pieces(query_trigrams):
    st.write(f"Your question was cut into **{len(query_trigrams)}** pieces "
             "of 3 characters (_ means a space):")
    st.code(show_pieces(query_trigrams), language=None, wrap_lines=True)


# show_candidate_table  (FIZZA)
# What goes in:  the best candidates and the questions (question_id -> question).
# What comes out: nothing. It draws the table with the shared pieces and the overlap.
# Tiny example:  show_candidate_table(candidates[:10], questions)
def show_candidate_table(top_candidates, questions):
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
    st.caption("Overlap picks the shortlist. It is also part of the final score in Step 2 "
               f"({1 - TFIDF_WEIGHT:.1f} x overlap).")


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
# What goes in:  the user's text, the candidates from Fizza's part, the questions
#                (question_id -> question), the IDF dictionary, the empty place at the top
#                of the page for the answer, and the empty place for the number of duplicates.
# What comes out: two lists: the best results and their evidence (for "More matches").
#                 It scores EVERY candidate (TF-IDF cosine mixed with the trigram
#                 overlap), ranks them, decides duplicate / not duplicate, fills the
#                 answer box, and draws the card "Why this score?".
#                 If there is nothing to score, both lists are empty and there is no card.
# Tiny example:  top_results, evidence_list = show_ranking_panel(
#                    "reset my password", candidates, questions, idf, answer_place,
#                    duplicates_place)
def show_ranking_panel(text, candidates, questions, idf, answer_place, duplicates_place):
    if not candidates:
        return [], []                    # Fizza's part has already told the user why

    # 1. Words we have never seen are skipped. If ALL words are unknown, we cannot score.
    #    These messages go to the top of the page, next to the answer.
    query_tokens = tokenise(text)
    unknown_words = find_unknown_words(query_tokens, idf)
    if not tfidf_vector(query_tokens, idf):
        answer_place.warning("None of your words are in our dataset, so TF-IDF cannot score them: "
                             + ", ".join(unknown_words) + ". Please try other words.")
        return [], []
    if unknown_words:
        answer_place.info("We skipped these words because they are not in our dataset: "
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

    # 4. The evidence for the best results. Then draw the answer box and the scores card.
    top_results = results[:ROWS_TO_SHOW]
    evidence_list = []
    for result in top_results:
        evidence_list.append(build_evidence(text, result["text"], idf,
                                            trigram_score=trigram_scores[result["id"]]))
    with answer_place:
        show_answer(text, top_results[0]["text"], evidence_list[0])
    duplicates_place.html(number_html("Duplicates", f"{duplicate_count:,}"))
    show_scores_card(top_results, evidence_list)
    return top_results, evidence_list


# show_scores_card  (RABBANIA)
# What goes in:  the best results and their evidence (from build_evidence).
# What comes out: nothing. It draws the card "Why this score?": how the best match got its
#                 score, and (after a click) the table with all scores and the word weights.
# Tiny example:  show_scores_card(top_results, evidence_list)
def show_scores_card(top_results, evidence_list):
    with st.container(border=True, key="card-scored"):
        st.header("Why this score?", anchor=False)
        st.caption("Step 2: TF-IDF + cosine gives the word score. Rare words count more. "
                   "Then we mix in the letter score (the trigram overlap).")
        st.html(score_sum_html(evidence_list[0]))
        with st.expander("Show all scores and word weights"):
            show_score_table(top_results, evidence_list)
            show_word_evidence(top_results, evidence_list)


# score_sum_html
# What goes in:  the evidence of one result (from build_evidence).
# What comes out: HTML with the word score, the letter score and the final score, and the
#                 3 shared words that add the most to the word score.
# Tiny example:  word score x 0.3 = 0.544,  letter score x 0.7 = 0.645,  final score = 0.615
def score_sum_html(evidence):
    numbers = (number_html(f"Word score x {TFIDF_WEIGHT:.1f}", f"{evidence['cosine_score']:.3f}")
               + number_html(f"Letter score x {1 - TFIDF_WEIGHT:.1f}",
                             f"{evidence['trigram_score']:.3f}")
               + number_html("Final score", f"{evidence['score']:.3f}"))
    if evidence["shared_words"]:
        words = " ".join(f'<mark class="same">{html.escape(shared["word"])}</mark>'
                         for shared in evidence["shared_words"][:3])
        words = f"Words that helped most: {words}"
    else:
        words = "No shared words, so the word score is 0."
    return f'<div class="numbers">{numbers}</div><p class="helped">{words}</p>'


# show_score_table  (RABBANIA)
# What goes in:  the best results and their evidence (from build_evidence).
# What comes out: nothing. It draws the table with all three scores and the decision.
# Tiny example:  show_score_table(top_results, evidence_list)
def show_score_table(top_results, evidence_list):
    rows = []
    for rank, (result, evidence) in enumerate(zip(top_results, evidence_list), start=1):
        rows.append({
            "Rank": rank,
            "Question": result["text"],
            "TF-IDF cosine": round(evidence["cosine_score"], 3),
            "Trigram overlap": round(evidence["trigram_score"], 3),
            "Final score": round(evidence["score"], 3),
            "Duplicate?": "yes" if evidence["is_duplicate"] else "no",
        })
    st.subheader(f"Top {len(rows)} after ranking")
    # A fixed width for the question, so a long question does not push the scores off the screen.
    st.dataframe(rows, hide_index=True,
                 column_config={"Question": st.column_config.Column(width="medium")})


# show_weight_table  (RABBANIA)
# What goes in:  the evidence of one pair of questions (from build_evidence), and True for
#                short column names (the cards on the Compare page are small).
# What comes out: nothing. It draws the shared words with their TF-IDF weights.
# Tiny example:  show_weight_table(evidence)
def show_weight_table(evidence, small=False):
    if not evidence["shared_words"]:
        st.write("No shared words, so the TF-IDF cosine is 0. "
                 "The score comes only from the trigram overlap.")
        return
    yours, this_one, part = ("Yours", "This one", "Adds") if small else (
        "TF-IDF weight in yours", "TF-IDF weight in this one", "Part of the cosine")
    rows = []
    for shared in evidence["shared_words"]:
        rows.append({
            "Word": shared["word"],
            yours: round(shared["query_weight"], 3),
            this_one: round(shared["candidate_weight"], 3),
            part: round(shared["part_of_score"], 3),
        })
    st.dataframe(rows, hide_index=True)


# show_word_evidence  (RABBANIA)
# What goes in:  the results in the table and their evidence (from build_evidence).
# What comes out: nothing. The user picks one result, and we draw its shared words
#                 with their TF-IDF weights, its different words, the score calculation
#                 and the decision.
# Tiny example:  show_word_evidence(top_results, evidence_list)
def show_word_evidence(top_results, evidence_list):
    st.subheader("Evidence: which words are shared, and which are different?")
    # No key= here on purpose: with a key, a NEW search kept the old choice (like result 3).
    rank = st.selectbox(
        "Pick a result",
        range(len(top_results)),
        format_func=lambda i: f"{i + 1}. {top_results[i]['text']}",
    )
    evidence = evidence_list[rank]

    show_weight_table(evidence)
    show_different_words(evidence)

    st.write(f"Final score = {TFIDF_WEIGHT} x {evidence['cosine_score']:.3f} (cosine) + "
             f"{1 - TFIDF_WEIGHT} x {evidence['trigram_score']:.3f} (overlap) = "
             f"**{evidence['score']:.3f}**")
    if evidence["is_duplicate"]:
        st.success(f"{evidence['score']:.3f} is at or above the threshold "
                   f"{evidence['threshold']}, so this is a DUPLICATE.")
    else:
        st.warning(f"{evidence['score']:.3f} is below the threshold "
                   f"{evidence['threshold']}, so this is NOT a duplicate.")


# show_saved_evaluation
# What goes in:  the path of the database file.
# What comes out: nothing. On the Evaluation page, it draws the results that
#                 eval/evaluate.py saved in SQLite (table evaluation_results): one bar for
#                 the F1 score of each method, and (after a click) precision and recall.
#                 They are read from the database every time, so they are still
#                 there after the app restarts. If none are saved yet, it says how to make them.
# Tiny example:  show_saved_evaluation("data/questions.db")
def show_saved_evaluation(db_path):
    conn = db.connect(db_path)
    db.create_tables(conn)               # an older database may not have the table yet
    results = db.load_evaluation(conn)
    conn.close()

    st.header("F1 score on 56 unseen test cases", anchor=False)
    if not results:
        st.caption("No evaluation saved yet. Run: `python -m eval.evaluate`")
        return
    st.caption("A longer bar is better. These results are saved in the database. "
               f"Last run: {results[0]['run_at']}")
    st.html("".join(method_row_html(result["method"], result["f1"]) for result in results))
    with st.expander("Show precision and recall"):
        show_evaluation_table(results)


# method_row_html
# What goes in:  the name of a method and its F1 score.
# What comes out: one line as HTML: the name, a bar as long as the F1 score, and the number.
# Tiny example:  method_row_html("Exact match (baseline)", 0.0) -> an empty bar and 0.000
def method_row_html(method, f1):
    kind = "ours" if "(ours)" in method else "other"
    return (f'<div class="method {kind}"><span>{html.escape(method)}</span>'
            f'{bar_html(f1, True, show_line=False)}'
            f'<span class="match-score">{f1:.3f}</span></div>')


# show_evaluation_table
# What goes in:  the saved results (from db.load_evaluation).
# What comes out: nothing. It draws the table, and says what the three numbers mean.
# Tiny example:  show_evaluation_table(results)
def show_evaluation_table(results):
    rows = []
    for result in results:
        rows.append({
            "Method": result["method"],
            "Precision": f"{result['precision']:.3f}",
            "Recall": f"{result['recall']:.3f}",
            "F1": f"{result['f1']:.3f}",
        })
    st.table(rows)
    st.markdown("- **Precision:** of the pairs we called duplicates, how many really are?\n"
                "- **Recall:** of the real duplicates, how many did we find?\n"
                "- **F1:** one score that mixes both. 1 is perfect, 0 is the worst.")


# show_compare_form
# What goes in:  nothing.
# What comes out: the three texts in the boxes. At the start, they hold the example
#                 from our assignment.
# Tiny example:  text, question_a, question_b = show_compare_form()
def show_compare_form():
    with st.container(key="compare-form"), st.form("compare"):
        text = st.text_input("Your question", value="reset my password", key="compare_text",
                             persist_state="session")
        left, right = st.columns(2)
        question_a = left.text_input("Question A", value="change my password", key="compare_a",
                                     persist_state="session")
        question_b = right.text_input("Question B", value="reset my router", key="compare_b",
                                      persist_state="session")
        st.form_submit_button("Compare", type="primary", width="stretch")
    return text, question_a, question_b


# closer_question  (RABBANIA)
# What goes in:  the final scores of question A and question B.
# What comes out: "A", "B", or "" when they look the same on the screen (3 decimals).
# Tiny example:  closer_question(0.615, 0.513) -> "A"
def closer_question(score_a, score_b):
    if round(score_a, 3) == round(score_b, 3):
        return ""
    return "A" if score_a > score_b else "B"


# threshold_sentence  (RABBANIA)
# What goes in:  True or False for A and for B: is it a duplicate?
# What comes out: one sentence about the black line.
# Tiny example:  threshold_sentence(True, False)
#                -> "... Only question A reaches it, so only A is called a duplicate."
def threshold_sentence(a_is_duplicate, b_is_duplicate):
    start = f"The black line is {DEFAULT_THRESHOLD:.2f}. "
    if a_is_duplicate and b_is_duplicate:
        return start + "Both bars reach it, so our method calls both of them duplicates."
    if not a_is_duplicate and not b_is_duplicate:
        return start + "No bar reaches it, so our method calls none of them a duplicate."
    letter = "A" if a_is_duplicate else "B"
    return start + f"Only question {letter} reaches it, so only {letter} is called a duplicate."


# show_compare_card  (RABBANIA)
# What goes in:  "A" or "B", the user's text, the other question, its evidence, and True if
#                it is the closer one.
# What comes out: nothing. It draws one card: the marked words, the scores, the shared
#                 pieces, and (after a click) the word weights.
# Tiny example:  show_compare_card("A", "reset my password", "change my password", evidence, True)
def show_compare_card(letter, text, question, evidence, is_closer):
    pieces = shared_trigrams(text, question)
    tag = '<span class="decision yes">Closer</span>' if is_closer else ""
    with st.container(border=True, key=f"card-{'closer' if is_closer else 'compare'}-{letter}"):
        st.html(f'<div class="compare-top"><span>Question {letter}</span>{tag}</div>'
                f'<p class="question">{marked_html(question, tokenise(text))}</p>'
                f'<p class="compare-score">{evidence["score"]:.3f}</p>'
                f'{bar_html(evidence["score"], evidence["is_duplicate"])}'
                f'<div class="sum first"><span>Word score (TF-IDF cosine)</span>'
                f'<span>{evidence["cosine_score"]:.3f}</span></div>'
                f'<div class="sum"><span>Letter score (trigram overlap)</span>'
                f'<span>{evidence["trigram_score"]:.3f}</span></div>'
                f'<div class="sum"><span>Shared pieces</span><span>{len(pieces)}</span></div>'
                f'<p class="pieces">{html.escape(show_pieces(pieces)) or "none"}</p>')
        with st.expander("Show the word weights"):
            show_weight_table(evidence, small=True)
            st.caption("TF-IDF weights. The numbers under \"Adds\" make the word score.")


# show_header
# What goes in:  the name of the page that is open.
# What comes out: the header (the pink band at the top), so a page can draw more inside it.
#                 It has the menu, the logo and the project name.
# Tiny example:  header = show_header("Search")   -> "Search" is marked in the menu
def show_header(open_page):
    header = st.container(key="header")
    with header:
        with st.container(key="menu", horizontal=True, horizontal_alignment="right"):
            for page in make_pages():
                # The key gives the open page its own look (see style.css).
                key = "open-page" if page.title == open_page else None
                with st.container(key=key, width="content"):
                    st.page_link(page, width="content")
        with st.container(horizontal_alignment="center"):
            st.image(str(LOGO_FILE), width=84)
        st.title("Duplicate Question Finder", anchor=False, text_alignment="center")
    return header


# make_pages
# What goes in:  nothing.
# What comes out: the three pages of the app, in the order of the menu.
# Tiny example:  make_pages() -> [the Search page, the Compare page, the Evaluation page]
def make_pages():
    return [st.Page(show_search_page, title="Search", url_path="search", default=True),
            st.Page(show_compare_page, title="Compare", url_path="compare"),
            st.Page(show_evaluation_page, title="Evaluation", url_path="evaluation")]


# load_data_or_explain
# What goes in:  nothing.
# What comes out: the three things from load_search_data. If the database is missing or
#                 empty, it tells the user what to run and gives back None.
# Tiny example:  data = load_data_or_explain()
def load_data_or_explain():
    if not os.path.exists(db.DEFAULT_DB_PATH):
        st.error(NO_QUESTIONS_MESSAGE)
        return None
    data = load_search_data(db.DEFAULT_DB_PATH)
    if not data[0]:
        load_search_data.clear()     # forget the empty result, so a reload tries again
        st.error(NO_QUESTIONS_MESSAGE)
        return None
    return data


# show_compare_page
# What goes in:  nothing.
# What comes out: nothing. It draws the Compare page: which of two questions is closer to
#                 the user's question, and why.
def show_compare_page():
    with show_header("Compare"):
        st.markdown("Which question is closer to yours?", text_alignment="center")
        text, question_a, question_b = show_compare_form()
    if load_data_or_explain() is None:
        return

    for label, question in [("Your question", text), ("Question A", question_a),
                            ("Question B", question_b)]:
        problem = input_problem(question)
        if problem:
            st.warning(f"{label}: {problem}")
            return

    idf = load_idf(db.DEFAULT_DB_PATH)
    unknown_words = find_unknown_words(tokenise(f"{text} {question_a} {question_b}"), idf)
    if unknown_words:
        st.info("These words are not in our dataset, so they do not count in the word score: "
                + ", ".join(unknown_words))

    evidence_a, evidence_b = [
        build_evidence(text, question, idf, trigram_score=trigram_overlap(text, question))
        for question in (question_a, question_b)]
    closer = closer_question(evidence_a["score"], evidence_b["score"])
    st.header(f"Question {closer} is closer to yours" if closer
              else "Both questions are equally close to yours",
              anchor=False, text_alignment="center")
    left, right = st.columns(2)
    with left:
        show_compare_card("A", text, question_a, evidence_a, closer == "A")
    with right:
        show_compare_card("B", text, question_b, evidence_b, closer == "B")
    st.caption(threshold_sentence(evidence_a["is_duplicate"], evidence_b["is_duplicate"]),
               text_alignment="center")


# show_evaluation_page
# What goes in:  nothing.
# What comes out: nothing. It draws the Evaluation page.
def show_evaluation_page():
    header = show_header("Evaluation")
    header.markdown("How good is our method? We tested it on questions it had never seen.",
                    text_alignment="center")
    if os.path.exists(db.DEFAULT_DB_PATH):
        with st.container(border=True, key="card-evaluation"):
            show_saved_evaluation(db.DEFAULT_DB_PATH)
    else:
        st.error(NO_QUESTIONS_MESSAGE)


# show_how_it_works
# What goes in:  how many questions are in our data.
# What comes out: nothing. It draws the three small cards on the start page.
# Tiny example:  show_how_it_works(50000)
def show_how_it_works(question_count):
    steps = [
        ("Cut into pieces", "Your question becomes small pieces of 3 letters.",
         '<span class="pieces">res&nbsp; ese&nbsp; set</span>'),
        ("Find candidates", f"We keep the {MAX_CANDIDATES} questions with the closest pieces.",
         f'<span class="pieces">{question_count:,} → {min(MAX_CANDIDATES, question_count)}</span>'),
        ("Score and decide", f"Rare words count more. {DEFAULT_THRESHOLD:.2f} or more is a duplicate.",
         bar_html(0.68, True)),
    ]
    cards = ""
    for number, (title, text, picture) in enumerate(steps, start=1):
        cards += (f'<div class="step"><span class="step-number">{number}</span><h3>{title}</h3>'
                  f'<p>{text}</p>{picture}</div>')
    st.html(f'<h2 class="how">How it works</h2><div class="steps">{cards}</div>')


# show_search_page
# What goes in:  nothing.
# What comes out: nothing. It draws the Search page from top to bottom.
def show_search_page():
    header = show_header("Search")

    data = load_data_or_explain()
    if data is None:
        return
    questions, index, piece_counts = data

    with header:
        text, clicked = show_search_box(len(questions))
    if text == "" and not clicked:
        show_how_it_works(len(questions))    # the page was just opened
        return

    problem = input_problem(text)
    if problem:
        st.warning(problem)
        return

    # The answer and "More matches" go at the top, but we only know them after scoring.
    # So we keep two empty places here, and fill them later.
    answer_place = st.container()
    matches_place = st.container()

    candidates, duplicates_place = show_candidate_panel(text, questions, index, piece_counts,
                                                        answer_place)
    top_results, evidence_list = show_ranking_panel(text, candidates, questions,
                                                    load_idf(db.DEFAULT_DB_PATH), answer_place,
                                                    duplicates_place)
    if top_results:
        with matches_place:
            show_matches(top_results, evidence_list)


# main
# What goes in:  nothing.
# What comes out: nothing. It loads our look (style.css) and draws the page that the
#                 user picked in the menu.
def main():
    st.set_page_config(page_title="Duplicate Question Finder", page_icon="🎀")
    st.html(STYLE_FILE)
    st.navigation(make_pages(), position="hidden").run()     # we draw our own menu


main()
