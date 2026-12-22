"""
trigram_index.py  (FIZZA)

Splits text into 3-character pieces (trigrams), builds an
inverted index (trigram -> list of question IDs), and uses it
to find CANDIDATE questions quickly.

Written by hand in plain Python. No outside similarity libraries.
"""
import re

from src.import_data import has_words, normalise_text


# The most candidates we keep on the shortlist (500 out of 50,000 questions = 1%).
MAX_CANDIDATES = 500


# make_trigrams
# What goes in:  one text (it can also be empty or missing).
# What comes out: a list of its 3-character pieces, in order, each piece only once.
#                 Spaces between words count as characters. Punctuation is ignored.
#                 If fewer than 3 characters are left, the list is empty.
# Tiny example:  make_trigrams("My pass?") -> ["my ", "y p", " pa", "pas", "ass"]
def make_trigrams(text):
    # 1. Clean the text, then turn punctuation into spaces and tidy the spaces again.
    #    [\W_]+ means "one or more characters that are not a letter or a digit".
    clean_text = normalise_text(text)
    clean_text = re.sub(r"[\W_]+", " ", clean_text).strip()

    # 2. Slide a window of 3 characters over the text, one step at a time.
    trigrams = []
    seen = set()
    for start in range(len(clean_text) - 2):
        piece = clean_text[start:start + 3]
        if piece not in seen:          # keep each piece only once
            seen.add(piece)
            trigrams.append(piece)
    return trigrams


# build_index
# What goes in:  the list of questions (from db.load_questions).
# What comes out: the inverted index, a dictionary:
#                 trigram -> list of the question_ids that contain it
# Tiny example:  questions 1 "my cat" and 2 "my car"
#                -> {"my ": [1, 2], "y c": [1, 2], " ca": [1, 2], "cat": [1], "car": [2]}
def build_index(questions):
    index = {}
    for question in questions:
        for trigram in make_trigrams(question["clean_text"]):
            if trigram not in index:
                index[trigram] = []                        # first time we see this piece
            index[trigram].append(question["question_id"])
    return index


# count_pieces
# What goes in:  the index from build_index.
# What comes out: a dictionary: question_id -> how many different pieces it has.
#                 find_candidates needs this to be fair to short and long questions.
# Tiny example:  {"cat": [1], "my ": [1, 2]} -> {1: 2, 2: 1}
def count_pieces(index):
    piece_counts = {}
    for question_ids in index.values():
        for question_id in question_ids:
            piece_counts[question_id] = piece_counts.get(question_id, 0) + 1
    return piece_counts


# find_candidates
# What goes in:  the user's text, the index, the piece counts, and the shortlist size.
# What comes out: two things:
#                 - candidates: the shortlist, best first. Each one is a dictionary:
#                   question_id, shared_count (how many pieces it shares) and
#                   overlap (0 to 1, where 1 means exactly the same pieces)
#                 - total_matches: how many questions share at least one piece
#                 Empty or too short text gives an empty list and 0.
# Tiny example:  text "my cat", questions 1 "my cat" and 2 "my car"
#                -> [{"question_id": 1, "shared_count": 4, "overlap": 1.0},
#                    {"question_id": 2, "shared_count": 3, "overlap": 0.75}], 2
def find_candidates(text, index, piece_counts, max_candidates=MAX_CANDIDATES):
    query_trigrams = make_trigrams(text)

    # 1. Look up each piece, and give one point to every question on its list.
    shared_counts = {}
    for trigram in query_trigrams:
        for question_id in index.get(trigram, []):    # unknown piece -> empty list
            shared_counts[question_id] = shared_counts.get(question_id, 0) + 1

    # 2. Turn the points into an overlap from 0 to 1, so long questions
    #    do not win only because they are long.
    candidates = []
    for question_id, shared_count in shared_counts.items():
        total_pieces = len(query_trigrams) + piece_counts[question_id]
        candidates.append({
            "question_id": question_id,
            "shared_count": shared_count,
            "overlap": 2 * shared_count / total_pieces,
        })

    # 3. Best overlap first. If two are equal, the smaller question_id comes first.
    candidates.sort(key=lambda c: (-c["overlap"], c["question_id"]))
    return candidates[:max_candidates], len(candidates)


# shared_trigrams
# What goes in:  two texts.
# What comes out: the list of pieces that are in BOTH texts (our evidence in the app).
# Tiny example:  shared_trigrams("my cat", "my car") -> ["my ", "y c", " ca"]
def shared_trigrams(text_a, text_b):
    pieces_b = set(make_trigrams(text_b))
    return [piece for piece in make_trigrams(text_a) if piece in pieces_b]


# input_problem
# What goes in:  the text the user typed.
# What comes out: a friendly message if we cannot search for it, or "" if it is fine.
# Tiny example:  input_problem("?!") -> "I only see punctuation. ..."
#                input_problem("reset my password") -> ""
def input_problem(text):
    if normalise_text(text) == "":
        return "Please type a question first."
    if not has_words(text):
        return "I only see punctuation. Please type a question with some words."
    if make_trigrams(text) == []:
        return "That is too short. Please type at least 3 letters or numbers."
    return ""
