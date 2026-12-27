"""
spelling.py  (RABBANIA)

The "Did you mean...?" helper. It looks for spelling mistakes in the user's question and
suggests a common word from our own dataset that is almost the same.

Written by hand in plain Python. No spelling library.
It only SUGGESTS. It never changes the question or the score by itself.
"""
import re
from collections import Counter

# We only suggest a word that is in at least this many questions.
COMMON_WORD = 20

# A word that is in more questions than this is not a mistake. Some mistakes, like
# "goverment", are in our dataset 1 or 2 times, so 0 would be too strict.
RARE_WORD = 2

# Short words have many neighbours (cat, car, can...), so we would often be wrong. We only check
# words with at least this many letters. A word that IS in our dataset needs one letter more.
SHORTEST_WORD = 5

# If the user's word IS in our dataset, the suggested word must be this many times more common.
TIMES_MORE_COMMON = 20


# count_words
# What goes in:  a list with one word list per question (each word list comes from tokenise).
# What comes out: a dictionary {word: how many questions have it}.
# Tiny example:  count_words([["my", "cat"], ["my", "dog"]]) -> {"my": 2, "cat": 1, "dog": 1}
def count_words(all_token_lists):
    counts = Counter()
    for tokens in all_token_lists:
        counts.update(set(tokens))       # set: a word counts one time for each question
    return counts


# count_letter_changes
# What goes in:  two words.
# What comes out: how many changes turn the first word into the second. One change is:
#                 add a letter, remove a letter, replace a letter, or swap two neighbours.
#                 (This is called edit distance.)
# How it works:  we fill a table row by row. The box in row i and column j is the number of
#                 changes from the first i letters of "word" to the first j letters of "other".
#                 The last box is the answer.
# Tiny example:  count_letter_changes("weihgt", "weight") -> 1   (swap h and g)
#                count_letter_changes("fastt", "fast")    -> 1   (remove one t)
def count_letter_changes(word, other):
    table = [list(range(len(other) + 1))]        # from no letters: add every letter
    for i in range(1, len(word) + 1):
        row = [i]                                # to no letters: remove every letter
        for j in range(1, len(other) + 1):
            same = word[i - 1] == other[j - 1]
            changes = min(table[i - 1][j] + 1,                       # remove a letter
                          row[j - 1] + 1,                            # add a letter
                          table[i - 1][j - 1] + (0 if same else 1))  # keep or replace it
            if i > 1 and j > 1 and word[i - 2:i] == other[j - 1] + other[j - 2]:
                changes = min(changes, table[i - 2][j - 2] + 1)      # swap two neighbours
            row.append(changes)
        table.append(row)
    return table[-1][-1]


# find_correction
# What goes in:  one word in small letters, and the word counts from count_words.
# What comes out: the common word that needs the fewest changes, or None if the word looks
#                 fine or nothing is close. If two words are equally close, the one that is
#                 in more questions wins.
#                 Rules: short words are not checked, the first letter must be the same (people
#                 rarely get it wrong), and a missing or extra "s" at the end is no mistake.
# Tiny example:  find_correction("weihgt", counts) -> "weight"
#                find_correction("router", counts) -> None   (we know this word)
def find_correction(word, word_counts):
    count = word_counts.get(word, 0)
    shortest = SHORTEST_WORD if count == 0 else SHORTEST_WORD + 1
    if len(word) < shortest or not word.isalpha() or count > RARE_WORD:
        return None
    # A long word that we have never seen may have two mistakes. Other words only one.
    most_changes = 2 if len(word) >= 8 and count == 0 else 1

    best, best_changes = None, most_changes + 1
    for other, other_count in word_counts.items():
        if other_count < COMMON_WORD or other_count < TIMES_MORE_COMMON * count:
            continue
        if other[0] != word[0] or abs(len(other) - len(word)) > most_changes:
            continue
        if not other.isalpha() or other + "s" == word or word + "s" == other:
            continue
        changes = count_letter_changes(word, other)
        more_common = best is not None and other_count > word_counts[best]
        if changes < best_changes or (changes == best_changes and more_common):
            best, best_changes = other, changes
    return best


# suggest_question
# What goes in:  the ORIGINAL text of the user's question, and the word counts.
# What comes out: the question cut into pieces: a list of (piece, True if we changed it).
#                 The pieces put together are the suggested question. If there is nothing to
#                 suggest, the list is empty. Capital letters stay capital.
# Tiny example:  suggest_question("Lose weihgt?", counts)
#                -> [("Lose", False), (" ", False), ("weight", True), ("?", False)]
def suggest_question(text, word_counts):
    pieces = []
    corrections = {}                             # so a repeated word is checked only once
    for piece in re.split(r"([A-Za-z0-9'’]+)", text):
        word = piece.lower()
        if word not in corrections:
            corrections[word] = find_correction(word, word_counts)
        correction = corrections[word]
        if correction and piece.isupper():
            correction = correction.upper()
        elif correction and piece[0].isupper():
            correction = correction.capitalize()
        if piece:
            pieces.append((correction or piece, correction is not None))
    if not any(changed for _, changed in pieces):
        return []
    return pieces
