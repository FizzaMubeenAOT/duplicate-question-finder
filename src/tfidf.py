"""
tfidf.py  (RABBANIA)

Splits text into words (tokens), works out IDF for each word,
and builds a TF-IDF vector for each question.

Written by hand in plain Python. No scikit-learn.

Code will be added step by step.
"""

import re

# A "word" is one or more small letters (a-z) or digits (0-9) next to each other.
# Anything else (spaces, punctuation like ! ? , ') separates words.
WORD_PATTERN = re.compile(r"[a-z0-9]+")


# tokenise(text)
# In:  any text, usually a question. It may also be empty, only spaces,
#      only punctuation, or not text at all (for example None).
# Out: a list of words in small letters, with punctuation removed.
#      If there are no words, it gives back an empty list [].
# Example: tokenise("Reset my Password!") -> ['reset', 'my', 'password']
#          tokenise("Can't log in")       -> ['cant', 'log', 'in']
def tokenise(text):
    if not isinstance(text, str):
        return []
    small_letters = text.lower()
    # Remove apostrophes (straight ' and curly ’) so "can't" stays one word: "cant".
    no_apostrophes = small_letters.replace("'", "").replace("’", "")
    words = WORD_PATTERN.findall(no_apostrophes)
    return words
