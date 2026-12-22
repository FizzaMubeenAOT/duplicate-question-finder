"""
ranker.py  (RABBANIA)

Cosine similarity between two TF-IDF vectors, ranking of the
candidates, the duplicate / not-duplicate threshold decision,
and the evidence shown in the app.

Code will be added step by step.
"""

import math

from src.tfidf import tfidf_vector, tokenise

# The "duplicate" line. A score AT or ABOVE this number means "duplicate".
# Our starting guess was 0.5. On 2026-12-21 we TUNED it with eval/tune.py on
# 2000 other labelled pairs (NOT the test cases): 0.40 gave the best F1 (0.761).
DEFAULT_THRESHOLD = 0.40

# How much the final score trusts TF-IDF (the rest comes from the trigram score).
# Our starting guess was 0.5 (half and half). Tuned together with the threshold:
# 0.3 TF-IDF + 0.7 trigram gave the best F1 on the tuning pairs.
TFIDF_WEIGHT = 0.3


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


# final_score(cosine_score, trigram_score, tfidf_weight)
# In:  the TF-IDF cosine score (0 to 1), the trigram score (0 to 1, or None if we
#      do not have one), and how much to trust TF-IDF (default TFIDF_WEIGHT = 0.3).
#      The trigram score is the "overlap" from Fizza's find_candidates:
#      2 x shared trigrams / (trigrams in the user's question + trigrams in the candidate).
# Out: the final score (0 to 1):
#      tfidf_weight x cosine + (1 - tfidf_weight) x trigram.
#      If trigram_score is None, it gives back the cosine score unchanged.
# Why: TF-IDF alone scores "reset my password" almost the same against
#      "change my password" (0.566) and "reset my router" (0.565). The trigram score
#      sees that the long shared word "password" matches more letters than "reset"
#      (overlap 0.645 vs 0.500), so mixing them separates the two (0.621 vs 0.520 with weight 0.3).
# Example: final_score(0.566, 0.645) -> 0.6213   (0.3 x 0.566 + 0.7 x 0.645)
#          final_score(0.566, None)  -> 0.566
def final_score(cosine_score, trigram_score=None, tfidf_weight=TFIDF_WEIGHT):
    if trigram_score is None:
        return cosine_score
    return tfidf_weight * cosine_score + (1 - tfidf_weight) * trigram_score


# score_of(result)
# In:  one result dictionary from rank_candidates.
# Out: its score. Used only to tell Python's sort() what to sort by.
# Example: score_of({'id': 7, 'text': 'change my password', 'score': 0.54}) -> 0.54
def score_of(result):
    return result["score"]


# rank_candidates(query_text, candidates, idf, trigram_scores)
# In:  query_text     = the question the user typed,
#      candidates     = a list of (question_id, question_text) pairs
#                       (from Fizza's trigram index),
#      idf            = the IDF dictionary for the whole dataset (from compute_idf),
#      trigram_scores = OPTIONAL dictionary {question_id: trigram score 0 to 1},
#                       the "overlap" of each candidate from Fizza's find_candidates.
#                       Leave it out for TF-IDF only.
# Out: a list of results, one per candidate, sorted from HIGHEST score to lowest.
#      Each result is a dictionary: {'id': ..., 'text': ..., 'score': ...}
#      where score = final_score(cosine, trigram). A candidate missing from
#      trigram_scores gets trigram 0.0. No candidates gives back an empty list [].
# Example: rank_candidates("reset my password",
#                          [(2, "reset my router"), (1, "change my password")], idf)
#          -> [{'id': 1, 'text': 'change my password', 'score': 0.566},
#              {'id': 2, 'text': 'reset my router', 'score': 0.565}]   (real Quora IDF)
#          With trigram_scores={1: 0.645, 2: 0.5} the scores become 0.621 and 0.520.
def rank_candidates(query_text, candidates, idf, trigram_scores=None):
    query_vector = tfidf_vector(tokenise(query_text), idf)

    results = []
    for question_id, question_text in candidates:
        candidate_vector = tfidf_vector(tokenise(question_text), idf)
        cosine = cosine_similarity(query_vector, candidate_vector)
        if trigram_scores is None:
            score = cosine
        else:
            score = final_score(cosine, trigram_scores.get(question_id, 0.0))
        results.append({"id": question_id, "text": question_text, "score": score})

    # Highest score first. If two scores are equal, they keep their original order.
    results.sort(key=score_of, reverse=True)
    return results


# is_duplicate(score, threshold)
# In:  a cosine score (0.0 to 1.0) and the threshold (default: DEFAULT_THRESHOLD = 0.40).
# Out: True if the score is AT or ABOVE the threshold ("duplicate"), otherwise False.
# Example: is_duplicate(0.87) -> True,  is_duplicate(0.40) -> True,  is_duplicate(0.18) -> False
def is_duplicate(score, threshold=DEFAULT_THRESHOLD):
    # Round to 6 decimals first, so a tiny computer rounding effect
    # (0.4999999999999999 instead of 0.5) does not change the answer.
    return round(score, 6) >= threshold


# apply_threshold(results, threshold)
# In:  the sorted results from rank_candidates, and the threshold (default DEFAULT_THRESHOLD = 0.40).
# Out: the same list, where every result also has 'is_duplicate': True or False.
#      An empty list gives back an empty list [].
# Example: apply_threshold([{'id': 5, 'text': 'reset password', 'score': 0.87}])
#          -> [{'id': 5, 'text': 'reset password', 'score': 0.87, 'is_duplicate': True}]
def apply_threshold(results, threshold=DEFAULT_THRESHOLD):
    for result in results:
        result["is_duplicate"] = is_duplicate(result["score"], threshold)
    return results


# find_unknown_words(tokens, idf)
# In:  the word list of one question, and the IDF dictionary.
# Out: the words that are NOT in the IDF dictionary (words we have never seen),
#      each listed once, in the order they appear.
# Example: with idf = {'reset': 1.29, 'my': 1.0, 'password': 1.29}
#          find_unknown_words(['reset', 'my', 'wifi', 'password'], idf) -> ['wifi']
def find_unknown_words(tokens, idf):
    unknown = []
    for word in tokens:
        if word not in idf and word not in unknown:
            unknown.append(word)
    return unknown


# product_of(item)
# In:  one shared-word dictionary from find_shared_words.
# Out: its product. Used only to tell Python's sort() what to sort by.
# Example: product_of({'word': 'my', 'query_weight': 0.3, 'candidate_weight': 0.3, 'product': 0.09}) -> 0.09
def product_of(item):
    return item["product"]


# find_shared_words(query_vector, candidate_vector)
# In:  two TF-IDF vectors (the user's question and one candidate).
# Out: a list with one dictionary per word found in BOTH vectors:
#      {'word': ..., 'query_weight': ..., 'candidate_weight': ..., 'product': ...}
#      where product = query_weight x candidate_weight.
#      Sorted so the word that helps the score MOST comes first.
#      No shared words gives back an empty list [].
# Example: find_shared_words({'reset': 0.43, 'my': 0.33, 'password': 0.43},
#                            {'change': 0.56, 'my': 0.33, 'password': 0.43})
#          -> [{'word': 'password', ..., 'product': 0.184},
#              {'word': 'my', ..., 'product': 0.111}]
def find_shared_words(query_vector, candidate_vector):
    shared = []
    for word, query_weight in query_vector.items():
        if word in candidate_vector:
            candidate_weight = candidate_vector[word]
            shared.append({
                "word": word,
                "query_weight": query_weight,
                "candidate_weight": candidate_weight,
                "product": query_weight * candidate_weight,
            })
    shared.sort(key=product_of, reverse=True)
    return shared


# build_evidence(query_text, candidate_text, idf, threshold, trigram_score)
# In:  the user's question, one candidate question, the IDF dictionary,
#      the threshold (default 0.40), and OPTIONALLY the trigram score for this pair
#      (the "overlap" from Fizza's find_candidates; leave it out for TF-IDF only).
# Out: a dictionary with everything the app must show for this pair:
#      'shared_words'  : shared words with both TF-IDF weights, and 'part_of_score'
#                        (how much of the COSINE score this word gave; together they add up to cosine_score)
#      'unknown_words' : words in the user's question we have never seen
#      'cosine_score'  : the TF-IDF cosine score
#      'trigram_score' : the trigram similarity we were given (or None)
#      'score'         : the final score = final_score(cosine_score, trigram_score)
#      'threshold'     : the threshold used
#      'is_duplicate'  : True if score >= threshold
# Example: build_evidence("reset my password", "change my password", idf, trigram_score=0.645)
#          -> {'shared_words': [password ..., my ...], 'unknown_words': [],
#              'cosine_score': 0.566, 'trigram_score': 0.645, 'score': 0.621,
#              'threshold': 0.4, 'is_duplicate': True}          (real Quora IDF)
def build_evidence(query_text, candidate_text, idf, threshold=DEFAULT_THRESHOLD, trigram_score=None):
    query_tokens = tokenise(query_text)
    query_vector = tfidf_vector(query_tokens, idf)
    candidate_vector = tfidf_vector(tokenise(candidate_text), idf)

    cosine = cosine_similarity(query_vector, candidate_vector)
    score = final_score(cosine, trigram_score)
    shared = find_shared_words(query_vector, candidate_vector)

    # Each shared word's part of the cosine score: its product divided by the two lengths
    # (the same division cosine_similarity does). If there are shared words,
    # neither vector is empty, so the lengths are never 0 here.
    lengths = vector_length(query_vector) * vector_length(candidate_vector)
    for item in shared:
        item["part_of_score"] = item["product"] / lengths

    return {
        "shared_words": shared,
        "unknown_words": find_unknown_words(query_tokens, idf),
        "cosine_score": cosine,
        "trigram_score": trigram_score,
        "score": score,
        "threshold": threshold,
        "is_duplicate": is_duplicate(score, threshold),
    }
