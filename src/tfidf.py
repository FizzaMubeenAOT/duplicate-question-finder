"""
tfidf.py  (RABBANIA)

Splits text into words (tokens), works out IDF for each word,
and builds a TF-IDF vector for each question.

Written by hand in plain Python. No scikit-learn.

Code will be added step by step.
"""

import math
import re
from collections import Counter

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


# compute_idf(all_token_lists)
# In:  a list with one word list per question (each word list comes from tokenise).
# Out: a dictionary {word: IDF weight}. A rare word gets a HIGH weight,
#      a word found in almost every question gets a LOW weight (but never below 1).
#      An empty list of questions gives back an empty dictionary {}.
# Formula: IDF = log( (1 + number of questions) / (1 + questions that have the word) ) + 1
# Example: compute_idf([['reset', 'my', 'password'], ['reset', 'my', 'router']])
#          -> {'reset': 1.0, 'my': 1.0, 'password': 1.405..., 'router': 1.405...}
def compute_idf(all_token_lists):
    total_questions = len(all_token_lists)

    # Document frequency: in how many questions does each word appear?
    # We use set() so a word is counted only ONCE per question,
    # even if that question repeats it ("password password" counts as 1).
    document_frequency = Counter()
    for tokens in all_token_lists:
        document_frequency.update(set(tokens))

    idf = {}
    for word, count in document_frequency.items():
        idf[word] = math.log((1 + total_questions) / (1 + count)) + 1
    return idf


# term_frequency(tokens)
# In:  the word list of ONE question (from tokenise).
# Out: a dictionary {word: TF}, where TF = (times the word appears) / (total words).
#      So all the TF values of one question add up to 1.
#      An empty word list gives back an empty dictionary {}.
# Example: term_frequency(['reset', 'my', 'password'])
#          -> {'reset': 0.333..., 'my': 0.333..., 'password': 0.333...}
def term_frequency(tokens):
    total_words = len(tokens)
    if total_words == 0:
        return {}

    word_counts = Counter(tokens)

    tf = {}
    for word, count in word_counts.items():
        tf[word] = count / total_words
    return tf


# tfidf_vector(tokens, idf)
# In:  the word list of ONE question (from tokenise), and the IDF dictionary
#      for the whole dataset (from compute_idf).
# Out: a dictionary {word: TF-IDF weight}, where TF-IDF = TF x IDF.
#      Words that are NOT in the IDF dictionary (words we have never seen)
#      are skipped, so they never cause a crash.
#      If no word is known (or there are no words), it gives back {}.
# Example: with idf = {'reset': 1.29, 'my': 1.0, 'password': 1.29}
#          tfidf_vector(['reset', 'my', 'password'], idf)
#          -> {'reset': 0.43, 'my': 0.333..., 'password': 0.43}
def tfidf_vector(tokens, idf):
    tf = term_frequency(tokens)

    vector = {}
    for word, tf_value in tf.items():
        if word in idf:
            vector[word] = tf_value * idf[word]
    return vector
