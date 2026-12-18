"""
ranker.py  (RABBANIA)

Cosine similarity between two TF-IDF vectors, ranking of the
candidates, the duplicate / not-duplicate threshold decision,
and the evidence shown in the app.

Code will be added step by step.
"""

import math


# vector_length(vector)
# In:  one TF-IDF vector, a dictionary {word: weight}.
# Out: its "length" = square root of (each weight squared, all added up).
#      An empty vector {} has length 0.0.
# Example: vector_length({'a': 3.0, 'b': 4.0}) -> 5.0   (because sqrt(9 + 16) = 5)
def vector_length(vector):
    total = 0.0
    for weight in vector.values():
        total += weight * weight
    return math.sqrt(total)


# cosine_similarity(vector_a, vector_b)
# In:  two TF-IDF vectors (from tfidf_vector), each a dictionary {word: weight}.
# Out: a score from 0.0 to 1.0.
#      1.0 = the same words with the same balance; 0.0 = no shared words.
#      If either vector is empty {}, it gives back 0.0 (no crash).
# Formula: (sum of weight_a x weight_b for every SHARED word) / (length_a x length_b)
# Example: cosine_similarity({'reset': 1.0, 'password': 1.0},
#                            {'change': 1.0, 'password': 1.0}) -> 0.5
#          (Python may print 0.4999999999999999: a tiny rounding effect, it is still 0.5)
def cosine_similarity(vector_a, vector_b):
    length_a = vector_length(vector_a)
    length_b = vector_length(vector_b)
    if length_a == 0 or length_b == 0:
        return 0.0

    # Dot product: only words found in BOTH vectors add something.
    dot_product = 0.0
    for word, weight_a in vector_a.items():
        if word in vector_b:
            dot_product += weight_a * vector_b[word]

    return dot_product / (length_a * length_b)
