# Explaining the Ranker (Rabbania's part)

File: `src/ranker.py`

## What this feature does

It takes the TF-IDF vectors from `tfidf.py` and:
1. gives every candidate question a **score from 0 to 1** (cosine similarity),
2. **ranks** the candidates, highest score first,
3. says **duplicate / not duplicate** using our threshold,
4. collects the **evidence** shown in the app.

It is written by hand in plain Python (`math`). No scikit-learn.

## Main functions

| Function | In | Out |
|---|---|---|
| `vector_length(vector)` | one TF-IDF vector | its length (a number) |
| `cosine_similarity(vector_a, vector_b)` | two TF-IDF vectors | a score from 0.0 to 1.0 |
| `final_score(cosine_score, trigram_score, tfidf_weight)` | the cosine score + the trigram score | the mixed final score (Step 5) |
| `rank_candidates(query_text, candidates, idf, trigram_scores)` | the user's question, a list of `(id, text)` candidates, the IDF dictionary, optional trigram scores | the candidates with scores, highest first |
| `is_duplicate(score, threshold)` | one score and the threshold | `True` or `False` |
| `apply_threshold(results, threshold)` | the sorted results | the same results, each with `'is_duplicate'` added |
| `find_unknown_words(tokens, idf)` | one question's words + the IDF dictionary | the words we have never seen |
| `find_shared_words(query_vector, candidate_vector)` | two TF-IDF vectors | the shared words with both weights, most helpful first |
| `mark_words(text, other_tokens)` | the original text of one question + the words of the other | the text in pieces, each marked same / different (Step 11) |
| `find_extra_words(tokens, other_tokens, idf)` | two word lists + the IDF dictionary | the words that are only in the first question, rarest first (Step 8) |
| `build_evidence(query_text, candidate_text, idf, threshold)` | the user's question + one candidate | everything the app shows for this pair |

---

## Step 1: `cosine_similarity(vector_a, vector_b)`

### What it does
Asks: **"Do these two questions put their weight on the same words?"**
- **1.0** means the same words with the same balance (the same question)
- **0.0** means no shared words at all

### The formula
```
cosine = (dot product) / (length of A x length of B)

dot product = add up  weight_in_A x weight_in_B  for every word that is in BOTH
length      = square root of (every weight squared, all added up)
```

### Why divide by the lengths?
Without it, long questions with many words would always get bigger scores.
Dividing by the lengths makes the score **fair** and keeps it between 0 and 1.

### How it works
1. `vector_length` works out the length of each vector.
2. If either length is **0** (an empty vector `{}`), give back **0.0** straight away.
   This stops a divide-by-zero crash.
3. Go through the words of A. If a word is **also in B**, multiply the two weights and add them up.
   Words that are only in one question add nothing.
4. Divide the dot product by `length_a x length_b`.

### Worked example (tiny dataset of 3 questions, IDF from `tfidf.py` step 2)

TF-IDF vectors:

| Question | reset | my | password | change | router |
|---|---|---|---|---|---|
| Q: reset my password | 0.429 | 0.333 | 0.429 | | |
| A: change my password | | 0.333 | 0.429 | 0.564 | |
| B: reset my router | 0.429 | 0.333 | | | 0.564 |

**Q vs A** (shared words: my, password)

| Step | Value |
|---|---|
| dot product | (0.333 x 0.333) + (0.429 x 0.429) = 0.111 + 0.184 = **0.295** |
| length of Q | sqrt(0.429² + 0.333² + 0.429²) = **0.693** |
| length of A | sqrt(0.564² + 0.333² + 0.429²) = **0.784** |
| cosine | 0.295 / (0.693 x 0.784) = **0.544** |

**Q vs B** (shared words: my, reset) also gives **0.544**, exactly the same.
In this tiny example "reset" and "password" have the same IDF, so the two scores tie.

### Real numbers from our Quora dataset
(IDF from the 50,000 questions in our database. The tiny example above also gives 0.544; that is only by chance.)

| Q: "reset my password" vs | Shared words | Score |
|---|---|---|
| change my password | my, password | **0.544** |
| reset my router | my, reset | **0.543** |
| how to cook rice | none | **0.0** |

⚠️ **Known problem:** "change my password" wins by only **0.001**. TF-IDF does not know that
"reset" and "change" mean nearly the same thing here, and "reset" is a rare word (high IDF).
We will fix this later in the ranker and report it in `eval/results.md` as our improvement.

### Edge cases (never crash)

| Input | Output | Why |
|---|---|---|
| A question compared with **itself** | **1.0** | the same words, the same balance |
| No shared words ("how to cook rice") | **0.0** | the dot product is 0 |
| One or both vectors empty `{}` | **0.0** | length is 0, so we stop before dividing |

Tiny rounding: Python may print `0.4999999999999999` instead of `0.5`.
That is normal for decimal numbers on computers. The app will round scores to 3 decimals.

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, compute_idf, tfidf_vector; from src.ranker import cosine_similarity; idf = compute_idf([tokenise('reset my password'), tokenise('change my password'), tokenise('reset my router')]); q = tfidf_vector(tokenise('reset my password'), idf); a = tfidf_vector(tokenise('change my password'), idf); print(cosine_similarity(q, a)); print(cosine_similarity(q, q)); print(cosine_similarity(q, {}))"
```
You should see:
```
0.5443283851010369
1.0
0.0
```

---

## Step 2: `rank_candidates(query_text, candidates, idf)`

### What it does
Fizza's trigram index gives us a list of **candidate** questions that look similar.
This function scores **every** candidate against the user's question with
`cosine_similarity`, then **sorts** them so the best match is at the top.

### What goes in
- `query_text`: the question the user typed, e.g. `"reset my password"`
- `candidates`: a list of `(question_id, question_text)` pairs, e.g.
  `[(2, "change my password"), (3, "reset my router")]`
- `idf`: the IDF dictionary from `compute_idf`

### What comes out
A list of dictionaries, highest score first:
```
[{'id': 2, 'text': 'change my password', 'score': 0.544},
 {'id': 3, 'text': 'reset my router',    'score': 0.543}]
```

### How it works
1. Turn the user's question into a TF-IDF vector **once** (`tokenise`, then `tfidf_vector`).
2. For **each** candidate:
   - turn its text into a TF-IDF vector,
   - score it with `cosine_similarity`,
   - save `{'id', 'text', 'score'}` in the `results` list.
3. Sort `results` by score, highest first (`reverse=True`).
   The small helper `score_of(result)` tells `sort()` to look at the score.
   If two scores are equal, they keep the order they came in.

### Worked example (tiny dataset of 4 questions)
Dataset for IDF: `reset my password`, `change my password`, `reset my router`, `how to cook rice`

User types: `"reset my password"`

| Candidate (in the order Fizza gives them) | Shared words | Score |
|---|---|---|
| 4: how to cook rice | none | 0.000 |
| 2: change my password | my, password | 0.562 |
| 3: reset my router | my, reset | 0.562 |
| 5: reset password | reset, password | 0.868 |

After sorting (the result):

| Rank | Candidate | Score |
|---|---|---|
| 1 | 5: reset password | **0.868** |
| 2 | 2: change my password | **0.562** |
| 3 | 3: reset my router | **0.562** (a tie with rank 2, so it keeps its original order) |
| 4 | 4: how to cook rice | **0.000** |

### Edge cases (never crash)

| Input | Output | Why |
|---|---|---|
| No candidates `[]` | `[]` | nothing to score |
| User types `"?!?"` (no words) | every candidate gets **0.0** | the user's vector is `{}`, so cosine gives 0.0 |
| User types only unknown words (`"pizza"`) | every candidate gets **0.0** | same reason |

The app will see that all scores are 0.0 and show a friendly message instead of a list.

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, compute_idf; from src.ranker import rank_candidates; idf = compute_idf([tokenise('reset my password'), tokenise('change my password'), tokenise('reset my router'), tokenise('how to cook rice')]); cands = [(4, 'how to cook rice'), (2, 'change my password'), (3, 'reset my router'), (5, 'reset password')]; [print(r) for r in rank_candidates('reset my password', cands, idf)]"
```
You should see:
```
{'id': 5, 'text': 'reset password', 'score': 0.8678558321573171}
{'id': 2, 'text': 'change my password', 'score': 0.5622829957377211}
{'id': 3, 'text': 'reset my router', 'score': 0.5622829957377211}
{'id': 4, 'text': 'how to cook rice', 'score': 0.0}
```

---

## Step 3: the threshold decision (`is_duplicate` and `apply_threshold`)

> **Update after tuning (2026-12-21):** the threshold is now **0.40** and `TFIDF_WEIGHT` is **0.3**, chosen by `eval/tune.py` on 2000 other labelled pairs (not the test cases). See `docs/explain_evaluate.md`. The examples below still use the starting guess 0.5.

### What it does
A score alone (like 0.562) does not answer the question "is this a duplicate?".
The **threshold** is the line we draw:
```
score >= threshold   ->  duplicate      (True)
score <  threshold   ->  not duplicate  (False)
```

### Our threshold
`DEFAULT_THRESHOLD = 0.5`, written at the top of `ranker.py`.

This is only a **starting guess**. The teacher's rule: first make and commit
`eval/test_cases.csv` (30+ unseen cases), **then** tune the threshold.
So we will change this number later, during evaluation, and explain why.

### The two functions
- `is_duplicate(score, threshold)` decides for **one** score.
- `apply_threshold(results, threshold)` goes through the ranked results and adds
  `'is_duplicate': True/False` to **each** one, using `is_duplicate`.

Both use 0.5 if you do not give a threshold. You can also give your own, e.g. `apply_threshold(results, 0.7)`.

### Why round to 6 decimals?
Computers store decimal numbers with tiny errors. A score that should be exactly `0.5`
can come out as `0.4999999999999999`. Without rounding:
```
0.4999999999999999 >= 0.5   ->  False   (wrong!)
```
With `round(score, 6)` it becomes `0.5`, so:
```
0.5 >= 0.5   ->  True   (right)
```
We tested this: cosine of `{'reset': 1, 'password': 1}` and `{'change': 1, 'password': 1}`
gives `0.4999999999999999`. A plain `>=` says False, and `is_duplicate` says True.

### Worked example (same tiny dataset and candidates as Step 2)
User types `"reset my password"`.

| Rank | Candidate | Score | >= 0.5? | `is_duplicate` |
|---|---|---|---|---|
| 1 | reset password | 0.868 | yes | **True** |
| 2 | change my password | 0.562 | yes | **True** |
| 3 | reset my router | 0.562 | yes | **True** ⚠️ |
| 4 | how to cook rice | 0.000 | no | **False** |

⚠️ "reset my router" is called a duplicate, which is **wrong**. This is the
"reset vs change" problem again. We fix it in a later step.

### Same example with threshold 0.7

| Candidate | Score | `is_duplicate` |
|---|---|---|
| reset password | 0.868 | **True** |
| change my password | 0.562 | **False** |
| reset my router | 0.562 | **False** |
| how to cook rice | 0.000 | **False** |

A **higher** threshold is **stricter**: fewer "duplicate" answers.
That means fewer wrong "yes" answers (better precision), but also more missed real duplicates
(worse recall). Choosing the threshold is a trade-off, and evaluation will help us choose.

### Edge cases (never crash)

| Input | Output |
|---|---|
| score `0.0` | `False` |
| score `1.0` | `True` |
| score exactly at the threshold (`0.5`) | `True` ("at or above") |
| `0.4999999999999999` (rounding effect) | `True` |
| empty results `[]` | `[]` |

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, compute_idf; from src.ranker import rank_candidates, apply_threshold; idf = compute_idf([tokenise('reset my password'), tokenise('change my password'), tokenise('reset my router'), tokenise('how to cook rice')]); cands = [(4, 'how to cook rice'), (2, 'change my password'), (3, 'reset my router'), (5, 'reset password')]; [print(r) for r in apply_threshold(rank_candidates('reset my password', cands, idf))]"
```
You should see:
```
{'id': 5, 'text': 'reset password', 'score': 0.8678558321573171, 'is_duplicate': True}
{'id': 2, 'text': 'change my password', 'score': 0.5622829957377211, 'is_duplicate': True}
{'id': 3, 'text': 'reset my router', 'score': 0.5622829957377211, 'is_duplicate': True}
{'id': 4, 'text': 'how to cook rice', 'score': 0.0, 'is_duplicate': False}
```

---

## Step 4: evidence (`find_unknown_words`, `find_shared_words`, `build_evidence`)

### What it does
The teacher's rule 5: the app must always show **why** it gave an answer.
For one pair (the user's question + one candidate), `build_evidence` collects:

| Key | What it shows |
|---|---|
| `shared_words` | each shared word, its TF-IDF weight in **both** questions, and its **part of the score** |
| `unknown_words` | words in the user's question we have never seen (they were skipped) |
| `score` | the cosine score |
| `threshold` | the threshold used |
| `is_duplicate` | did the score cross the threshold? |

(The trigram evidence, i.e. shared trigrams and the number of candidates, is Fizza's part.)

### The three functions
1. `find_unknown_words(tokens, idf)`: goes through the words. If a word is **not** in the IDF
   dictionary (and not already listed), it is added to the list.
2. `find_shared_words(query_vector, candidate_vector)`: for every word in **both** vectors, saves
   the word, both weights, and `product = weight x weight`. Then sorts so the **most helpful**
   word comes first. (The helper `product_of` tells `sort()` to look at the product.)
3. `build_evidence(...)`: makes both vectors, gets the score, the shared words, the unknown words
   and the decision, and puts them in one dictionary.

### What is "part of the score"?
Cosine = (sum of the products) / (length A x length B).
So each shared word gives **its own product / (length A x length B)** of the score.
All the parts **add up to the score**. This shows which word did the most work.

### Worked example (tiny dataset of 4 questions)
User: `"reset my password"`. Candidate: `"change my password"`

| Shared word | Weight in user's question | Weight in candidate | Part of score |
|---|---|---|---|
| password | 0.504 | 0.504 | **0.340** |
| my | 0.408 | 0.408 | **0.223** |
| | | **Total = score** | **0.562** |

Unknown words: none. Score 0.562 >= 0.5, so **duplicate: True**.

### Real Quora numbers (this explains the "reset vs change" problem!)

User: `"reset my password"`

| Candidate | Shared word | Part of score | Score |
|---|---|---|---|
| change my password | password | 0.423 | |
| | my | 0.121 | **0.544** |
| reset my router | reset | **0.449** | |
| | my | 0.094 | **0.543** |

"reset" (IDF 7.85) gives **more** than "password" (IDF 6.70), because it is a rarer word.
That is why "reset my router" almost catches up. The evidence makes the problem easy to see.

### Example with an unknown word
User: `"reset my wifi password"`. Candidate: `"change my password"`

- `unknown_words`: `['wifi']`. The app can say: *"We skipped these words because they are not in our dataset: wifi"*
- The score is still **0.562**. Because "wifi" is skipped, the other words keep the same balance,
  and cosine only cares about the balance.

### Edge cases (never crash)

| Input | Score | shared_words | unknown_words |
|---|---|---|---|
| user types `"?!?"` | 0.0 | `[]` | `[]` |
| user types only unknown words (`"pizza pasta"`) | 0.0 | `[]` | `['pizza', 'pasta']` |
| empty candidate `""` | 0.0 | `[]` | `[]` |
| `None` for both texts | 0.0 | `[]` | `[]` |
| no shared words (`"how to cook rice"`) | 0.0 | `[]` | `[]` |

The "part of score" division is safe: if there is at least one shared word, neither vector is
empty, so the lengths are never 0.

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, compute_idf; from src.ranker import build_evidence; idf = compute_idf([tokenise('reset my password'), tokenise('change my password'), tokenise('reset my router'), tokenise('how to cook rice')]); ev = build_evidence('reset my wifi password', 'change my password', idf); print('score:', round(ev['score'], 3), '| duplicate:', ev['is_duplicate'], '| unknown words:', ev['unknown_words']); [print(s['word'], round(s['query_weight'], 3), round(s['candidate_weight'], 3), round(s['part_of_score'], 3)) for s in ev['shared_words']]"
```
You should see (word, weight in user's question, weight in candidate, part of score):
```
score: 0.562 | duplicate: True | unknown words: ['wifi']
password 0.378 0.504 0.34
my 0.306 0.408 0.223
```

---

## Step 5: the fix: mixing in the trigram score (`final_score`)

> **Update after tuning (2026-12-21):** tuning chose **0.3 x cosine + 0.7 x overlap**. For the demo pair that gives **0.615** (change my password) vs **0.513** (reset my router): still clearly in the right order. The examples below use the starting weight 0.5.

### The problem
With TF-IDF alone, on the real Quora data:

| "reset my password" vs | TF-IDF cosine |
|---|---|
| change my password (should be HIGH) | 0.544 |
| reset my router (should be LOWER) | 0.543 |

Almost a tie. TF-IDF only sees whole words: "password" and "reset" are both rare,
so sharing either one counts about the same. (Step 4's evidence shows this.)

### Fixes we tried (on the real data)

| Method | change my password | reset my router | Result |
|---|---|---|---|
| TF-IDF only (before) | 0.544 | 0.543 | almost a tie ❌ |
| Remove common words ("my", "the", "how", ...) | 0.481 | **0.496** | worse: router wins ❌ |
| Hand-made synonym list (change → reset) | 1.000 | 0.543 | works, but only for words on our list ⚠️ |
| **Mix TF-IDF with Fizza's trigram overlap (chosen)** | **0.595** | **0.522** | clear gap, works for all questions ✅ |

We chose the mix because it works for **every** question, not only the demo, and it makes
**both** required methods (trigrams and TF-IDF) work together.

### The formula
```
final score = 0.5 x TF-IDF cosine  +  0.5 x trigram overlap
```
- `TFIDF_WEIGHT = 0.5` (top of `ranker.py`) says how much we trust TF-IDF. The rest is the trigram score.
- The **trigram overlap** comes from **Fizza's `find_candidates`**. Every candidate already has it:
  ```
  overlap = 2 x shared trigrams / (trigrams in the user's question + trigrams in the candidate)
  ```
  It is a number from 0 to 1 (1 = exactly the same trigrams). We reuse it, so we do not count trigrams twice.

### Why trigrams fix it
Trigrams look at **letters**, not whole words. "password" is a **long** word (8 letters), so sharing
it means sharing **many** trigrams. "reset" is short (5 letters), so it gives fewer.

"reset my password" has **15** trigrams.

| "reset my password" vs | Its trigrams | Shared trigrams | Overlap |
|---|---|---|---|
| change my password | 16 | 10 (` my`, `my `, `y p`, ` pa`, `pas`, `ass`, `ssw`, `swo`, `wor`, `ord`) | 2 x 10 / (15 + 16) = **0.645** |
| reset my router | 13 | 7 (`res`, `ese`, `set`, `et `, `t m`, ` my`, `my `) | 2 x 7 / (15 + 13) = **0.500** |

### Worked example (real Quora data)

| "reset my password" vs | Cosine | Overlap | Final = 0.5 x cosine + 0.5 x overlap |
|---|---|---|---|
| change my password | 0.544 | 0.645 | 0.272 + 0.323 = **0.595** |
| reset my router | 0.543 | 0.500 | 0.272 + 0.250 = **0.522** |

"change my password" is now **clearly higher** (a gap of 0.073 instead of 0.001), so it is ranked first. ✅

⚠️ With our starting threshold of **0.5**, both are still above the line, so both are called
"duplicate". The **ranking** is fixed; the **threshold** gets tuned during evaluation.
(For example, any threshold between 0.53 and 0.59 would separate these two.)
We do not change it now: the teacher's rule says we tune only after the test cases are committed,
and Fizza's notes say we must not choose it by looking at the test cases.

### How the code uses it
- `final_score(cosine, trigram)`: does the formula. If there is **no** trigram score (`None`),
  it gives back the cosine score unchanged.
- `rank_candidates(..., trigram_scores)`: the **optional** input is a dictionary
  `{question_id: overlap}`. Without it, ranking works exactly like before (TF-IDF only).
- `build_evidence(..., trigram_score=...)`: the evidence also shows `cosine_score`,
  `trigram_score` and the final `score`, so the app can show all three numbers.

### Fitting Fizza's candidates to our ranker
Fizza's `find_candidates` gives a list of dictionaries like
`{"question_id": 1, "shared_count": 10, "overlap": 0.645}` (no text).
In the app we turn them into what `rank_candidates` needs:
- **candidates**: `(question_id, original_text)` pairs; the text comes from her `questions` dictionary
- **trigram_scores**: `{question_id: overlap}`

### Edge cases (never crash)

| Input | Output |
|---|---|
| no trigram scores given | final score = cosine (same as before) |
| a candidate missing from `trigram_scores` | its trigram score counts as 0.0 |
| cosine 0.0 and trigram 0.0 (e.g. user types `"?!?"`) | 0.0 |
| cosine 1.0 and trigram 1.0 | 1.0 |

### For evaluation (`eval/results.md`)
This is our **improvement**. During evaluation we will compare F1 for
"TF-IDF only" vs "TF-IDF + trigram mix" on the 56 test cases, and tune
`TFIDF_WEIGHT` and `DEFAULT_THRESHOLD` without looking at those test cases.

### Check it yourself
The numbers `{2: 0.645, 3: 0.5}` are the overlaps Fizza's `find_candidates` gives for these two questions.
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, compute_idf; from src.ranker import rank_candidates, apply_threshold; idf = compute_idf([tokenise('reset my password'), tokenise('change my password'), tokenise('reset my router'), tokenise('how to cook rice')]); cands = [(2, 'change my password'), (3, 'reset my router')]; trigram = {2: 0.645, 3: 0.5}; print('TF-IDF only:'); [print(r) for r in apply_threshold(rank_candidates('reset my password', cands, idf))]; print('With trigram:'); [print(r) for r in apply_threshold(rank_candidates('reset my password', cands, idf, trigram))]"
```
You should see:
```
TF-IDF only:
{'id': 2, 'text': 'change my password', 'score': 0.5622829957377211, 'is_duplicate': True}
{'id': 3, 'text': 'reset my router', 'score': 0.5622829957377211, 'is_duplicate': True}
With trigram:
{'id': 2, 'text': 'change my password', 'score': 0.6036414978688606, 'is_duplicate': True}
{'id': 3, 'text': 'reset my router', 'score': 0.5311414978688606, 'is_duplicate': True}
```
With TF-IDF only the two scores are **exactly equal**. With the trigram overlap, "change my password" is clearly ahead.

---

## Step 6: my panel in the app (`app.py`)

### What it does
Under Fizza's card **"From 50,000 questions to the answer"** (Step 1), the app shows my card **"Why this score?"** (Step 2).
It takes Fizza's shortlist (up to 500 candidates), scores **every** candidate, ranks them,
decides duplicate / not duplicate, and shows the evidence.

### The functions (in `app.py`, marked RABBANIA)

| Function | What it does |
|---|---|
| `load_idf(db_path)` | works out the IDF for all questions in the database **once** (`@st.cache_resource` remembers it) |
| `show_ranking_panel(text, candidates, questions, idf, answer_place, duplicates_place)` | checks for unknown words, turns Fizza's candidates into `(id, text)` pairs + `{id: overlap}`, ranks, applies the threshold, draws the answer box and the card "Why this score?", and gives back the best results with their evidence |
| `show_word_evidence(top_results, evidence_list)` | the user picks one result; it shows the shared words with TF-IDF weights, the final-score sum and the decision |

### How it works
1. **Unknown words.** If **none** of the user's words are in our data, show a friendly warning and stop.
   If only **some** are unknown, list them ("We skipped these words ...") and go on.
2. **Fit Fizza's candidates.** For each candidate: `(question_id, original_text)` goes into `pairs`,
   and its `overlap` goes into `trigram_scores`.
3. **Score, rank, decide.** `apply_threshold(rank_candidates(text, pairs, idf, trigram_scores))`.
4. **Table.** The top 10 with **TF-IDF cosine**, **Trigram overlap**, **Final score** and **Duplicate?**
5. **Evidence.** Pick a result to see its shared words, the sum, and the decision (pink = duplicate).

### Real example from the app: `"reset my password"`
24 of the 500 candidates are duplicates (final score >= 0.40, the tuned threshold). The top 3:

| Rank | Question | TF-IDF cosine | Trigram overlap | Final score | Duplicate? |
|---|---|---|---|---|---|
| 1 | How do I reset my email password? | 0.805 | 0.622 | 0.677 | yes |
| 2 | How do I reset my Gmail Password? | 0.800 | 0.622 | 0.676 | yes |
| 3 | How do I reset my Gmail account password? | 0.735 | 0.528 | 0.590 | yes |

Evidence for rank 1:

| Word | TF-IDF weight in yours | TF-IDF weight in this one | Part of the cosine |
|---|---|---|---|
| reset | 2.617 | 1.121 | 0.415 |
| password | 2.234 | 0.957 | 0.303 |
| my | 1.198 | 0.513 | 0.087 |

Final score = 0.3 x 0.805 (cosine) + 0.7 x 0.622 (overlap) = **0.677**, which is at or above 0.40, so it is a **DUPLICATE**.

Notice: the parts 0.415 + 0.303 + 0.087 = **0.805**, the cosine. "reset" is the most helpful word.
The weights are different from the tiny examples because the IDF now comes from the 50,000 questions in our database.

### Edge cases (never crash)

| User types | What the app shows |
|---|---|
| `""`, `"   "`, `"?!.."`, `"hi"` | Fizza's friendly warning (before my panel) |
| `"zzzqqq"` (no shared trigrams) | Fizza's "No question in our data ..." message; my panel stays hidden |
| `"passwrd"` (a typo: shares trigrams, but the word is unknown) | *"None of your words are in our dataset, so TF-IDF cannot score them: passwrd. Please try other words."* |
| `"reset my passwrdz"` (one unknown word) | *"We skipped these words because they are not in our dataset: passwrdz"*, then the results |

### Check it yourself
```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```
Type `reset my password` and click **Search**. Scroll down to the card **"Why this score?"**.
You should see "24 of the 500 candidates are duplicates" and "How do I reset my email password?" at rank 1 with final score 0.677.
Then try `reset my passwrdz` to see the "skipped words" message.

---

## Step 7: the answer box and the example buttons (`app.py`)

### What it does
The user sees the **answer first**: "Yes, we found a duplicate" or "No duplicate found", the
final score, and the best match. The evidence (Step 1 and Step 2) is still below it. Two example buttons
search with one click. The scoring did not change.

### The functions

| Function | What it does |
|---|---|
| `show_answer(text, best_text, evidence)` | draws the answer box |
| `show_example_buttons()` | draws one button for each question in `EXAMPLE_QUESTIONS` |
| `use_example(example)` | puts the clicked example into the search box |

### How can the answer be at the top, if we only know it after scoring?
`show_search_page()` first makes an **empty place** at the top: `answer_place = st.container()`.
Then it draws Step 1 and Step 2. When the scores are ready, `show_ranking_panel` puts the
answer into that empty place.

### Worked example: the button "How can I lose weihgt fastt?"
1. `use_example` puts the text into the search box, and the page searches.
2. "weihgt" and "fastt" are not in our data, so a pink message says we skipped them.
   (The app also asks "Did you mean...?". See `docs/explain_spelling.md`.)
3. The best result is "How can I lose weight ?":
   0.3 x 0.787 + 0.7 x 0.727 = **0.745**
4. 0.745 >= 0.40, so the box says **"Yes, we found a duplicate"**, and "66 of the 500 candidates are duplicates".

### Edge cases
| Situation | What the user sees |
|---|---|
| The best score is below 0.40 | "No duplicate found", and the match is called "Closest question" |
| All words are unknown (`weihgtt fastt`) | the friendly warning at the top, and no answer box |
| A new search after picking result 3 | the evidence goes back to result 1 (this was a bug: it stayed on result 3) |

---

## Step 8: the different words (`find_extra_words`)

### What it does
In the card "Why this score?" (click "Show all scores and word weights"), the app shows the shared words in a table, and also the words
that are in **only one** of the two questions (purple). One different word can change the meaning, so the user can check it.
This does **not** change the score or the decision.

### The functions

| Function | File | What it does |
|---|---|---|
| `find_extra_words(tokens, other_tokens, idf)` | `src/ranker.py` | finds the words that are not in the other question, rarest first |
| `build_evidence(...)` | `src/ranker.py` | calls it two times: `only_in_query` and `only_in_candidate` |
| `show_words(label, words, color)` | `app.py` | draws the words on one line, with a colour |
| `show_different_words(evidence)` | `app.py` | draws both purple lines |

### Worked example
Your question: "How can I travel from Turkey to Japan?"  Best match: "How can I travel time?"

1. Your words: `how, can, i, travel, from, turkey, to, japan`
2. Its words: `how, can, i, travel, time`
3. Remove the shared words (`how, can, i, travel`). Left in yours: `from, turkey, to, japan`
4. Sort by IDF, the rarest first: turkey 8.45, japan 7.34, from 4.10, to 2.50
5. The app shows: only in your question: **turkey, japan, from, to**. Only in this question: **time**.

The final score is 0.528, so our method says "Duplicate". That is a **mistake**: the questions do
not mean the same thing. The purple words help the user to see it.

### Edge cases
| Situation | What happens |
|---|---|
| Both questions have the same words | both purple lines say "none", and there is no "please check" sentence |
| A word we have never seen (`weihgt`) | it counts as the rarest word, so it comes first |
| The same word two times | it is shown once |

---

## Step 9: the three cards and the score bars (`app.py`)

### What it does
Under the answer box, the page has three cards. Each card shows only the most important numbers.
The big tables open with a click, so the page is easy to read and all the evidence is still there:

| Card | What you see first | After a click |
|---|---|---|
| **More matches** | the best questions from number 2 (number 1 is in the answer), each with a score bar and Duplicate / Not a duplicate | numbers 6 to 10 |
| **From 50,000 questions to the answer** | Fizza's part: three numbers. I add the number of duplicates | all trigrams, the table, the shared pieces and the overlap |
| **Why this score?** | my part: the two scores, the final score, and the 3 words that helped most | all scores, the TF-IDF weights and the threshold decision |

The cards are drawn after a search. The scoring did not change.

### The functions

| Function | What it does |
|---|---|
| `bar_html(score, is_duplicate)` | makes a bar as long as the score, with the black line |
| `show_matches(top_results, evidence_list)` | draws the card "More matches" (one line for each result, see Step 12) |
| `show_scores_card(top_results, evidence_list)` | draws the card "Why this score?" |
| `score_sum_html(evidence)` | makes the three big numbers (word score x 0.3, letter score x 0.7, final score) and the words that helped most |
| `show_score_table(top_results, evidence_list)` | draws the table with all scores (inside the box that opens) |

### Worked example: "How can I travel from Turkey to Japan?"
1. Word score (cosine) = 0.464.
2. Letter score (overlap) = 0.556.
3. Final score = 0.3 x 0.464 + 0.7 x 0.556 = **0.528**. This is the number in the ring.

### "More matches" is above the other cards. Why is it filled last?
It needs the scores. So `show_search_page()` first draws Fizza's card (candidates), then
my card (scores), and then gives the results to "More matches".

### Edge cases
| Situation | What the user sees |
|---|---|
| No shared trigrams, or all words unknown | one friendly message at the top, and Fizza's card with the pieces. There are no scores, so we do not draw the other two cards |
| Two questions with the same words | the cosine can be 1.0000000000000002 on a computer. A bar longer than 1 would crash, so we stop it at 1 |

---

## Step 10: the new look (`style.css` and `.streamlit/config.toml`)

### What it does
The page has its own colours and a pink header with the search box inside. This changes only how
the page **looks**. The scoring did not change.

| File or function | What it does |
|---|---|
| `.streamlit/config.toml` | the colours and text sizes. Streamlit reads it by itself when the app starts |
| `style.css` | the look of the pink header (CSS is the code that styles web pages) |
| `show_search_box(question_count)` in `app.py` | draws the search box, the button and the examples, and gives back the text |

### How it works
1. `st.container(key="header")` makes a box with the name "header".
2. In `style.css`, `.st-key-header h1 { color: var(--dark); }` means: give the big name in the box named "header" the colour called "dark". In Pink that is dark pink (see Step 16).
3. `st.html(STYLE_FILE)` loads `style.css` into the page.

### Edge case
Start the app from the project folder (like in the README), because Streamlit looks for
`.streamlit/config.toml` there. After you change this file, stop the app and start it again.

---

## Step 11: the two questions side by side (`mark_words`)

### What it does
The answer box shows the user's question and the best match next to each other. Inside the sentences,
the **same** words are pink and the **different** words are purple with a line under them (for
people who cannot see the colours well). The score did not change.

### The functions

| Function | File | What it does |
|---|---|---|
| `mark_words(text, other_tokens)` | `src/ranker.py` | cuts the original text into pieces and marks each word "same" or "different" |
| `marked_html(text, other_tokens)` | `app.py` | puts each marked word into a `<mark>`, so `style.css` can colour it |
| `show_two_questions(text, best_text, evidence)` | `app.py` | draws the two questions side by side |

### Worked example
Your question: "How can I lose weight fast?"  Best match: "How can I lose my weight fast?"

1. The words of your question: `how, can, i, lose, weight, fast`
2. `mark_words` looks at each word of the best match:
   How -> same, can -> same, I -> same, lose -> same, **my -> different**, weight -> same, fast -> same
3. Spaces and the "?" are not words, so they get no colour.

### Why do we use `tokenise` again on each word?
The score compares "How" as "how" and "Can't" as "cant". The colours must follow the same rule, or
a word could be purple although the score counted it as shared. The screen still shows the original text.

### Edge cases
| Situation | What happens |
|---|---|
| Both questions have the same words | everything is pink, and the app says "Both questions use the same words." |
| A question has signs like `<` or `&` | `html.escape` makes them safe, so they are only shown as text |
| Only punctuation or empty text | nothing is marked, and nothing crashes |

---

## Step 12: the black line at 0.40 (`match_row_html`)

### What it does
In "More matches", every bar has a black line at our threshold. A bar that reaches the line is a
**duplicate** (pink). A bar that stops before the line is **not a duplicate** (purple).
The user can see the decision without reading any number. The score did not change.

### The function
`match_row_html(rank, question, score, is_duplicate)` in `app.py` makes one line of the list:
the question, the bar, the black line, the score and the decision.

### Worked example: "How can I travel from Turkey to Japan?"

| Rank | Question | Final score | Bar | The line is at | Decision |
|---|---|---|---|---|---|
| 9 | How can I find job in Japan? | 0.411 | 41.1% | 40% | reaches the line: **Duplicate** |
| 10 | How can I find an IT job in Japan? | 0.381 | 38.1% | 40% | stops before it: **Not a duplicate** |

The place of the line is `DEFAULT_THRESHOLD * 100`. So if we change the threshold, the line moves too.

### Why is there no line on the word score and letter score bars?
The threshold is only for the **final** score, not for each of the two scores.

### Edge case
A score can be a tiny bit above 1 (like 1.0000000000000002). The bar stops at 100%, so it never
goes out of its box.

---

## Step 13: the project name, the logo and the pages (`app.py`)

### What it does
The project name is now the biggest text on the page, with our logo above it. The app has
separate pages: **Search**, **Compare** (see Step 15), **Step by step** (see
`docs/explain_steps.md`), **Evaluation** and **Settings** (see Step 16).
The scores did not change.

### The functions

| Function | What it does |
|---|---|
| `make_pages()` | makes the pages, in groups for the side panel |
| `show_side_panel(groups, open_page)` | draws the menu on the left (see Step 16) |
| `show_header()` | draws the band at the top: logo and project name, the same on every page |
| `show_search_page()` | draws the Search page |
| `show_evaluation_page()` | draws the Evaluation page |
| `main()` | loads our look and runs the page that the user picked |

### Worked example
1. The user searches "reset my password" and then clicks **Evaluation** in the menu.
2. `st.navigation(make_pages())` sees the new page, so `show_evaluation_page()` runs.
3. `show_side_panel(groups, "Evaluation")` marks "Evaluation" in the menu.
4. The user clicks **Search**. The search is still there, because the search box has
   `persist_state="session"` (Streamlit remembers its text until the browser tab is closed).

### Edge case
If the database is missing, both pages show a message that says which command to run.

---

## Step 14: the score ring and the start page (`app.py`)

### What it does
The final score is inside a ring. The ring is as full as the score, and a black mark shows our
threshold. Before the first search, the page shows three small cards that say how the app works.

### The functions

| Function | What it does |
|---|---|
| `ring_html(score, is_duplicate)` | makes the ring: pink for a duplicate, purple for no duplicate |
| `number_html(label, number)` | makes one big number with a small label |
| `show_how_it_works(question_count)` | draws the three cards on the start page |

### Worked example: "How can I lose weight fast?"
1. The final score is 0.919, so the ring is 91.9% full.
2. A full ring is 360 degrees. The black mark is at 0.40 x 360 = **144 degrees**.
3. The pink part goes past the mark, so it is a duplicate.

### Edge case
The same question gives a score of 1. The ring is 100% full, and never more.

---

## Step 15: the Compare page (`app.py`)

### What it does
You type your question and two other questions, A and B. The page says which one is closer to yours
and shows the evidence for both. This is the example from our assignment.

### The functions

| Function | Where | What it does |
|---|---|---|
| `show_compare_page()` | `app.py` | draws the page |
| `trigram_overlap(q1, q2)` | `src/ranker.py` | the letter score of one pair |
| `build_evidence(...)` | `src/ranker.py` | the word score, the final score and the shared words |
| `closer_question(score_a, score_b)` | `app.py` | gives back "A", "B", or "" if the scores are equal |
| `threshold_sentence(a, b)` | `app.py` | says which bars reach the black line |

### Worked example: "reset my password"

| | A: change my password | B: reset my router |
|---|---|---|
| Shared words | password 0.423 + my 0.121 | reset 0.449 + my 0.094 |
| Word score | 0.544 | 0.543 |
| Shared pieces | 10 | 7 |
| Letter score | 2 x 10 / (15 + 16) = 0.645 | 2 x 7 / (15 + 13) = 0.500 |
| **Final score** | 0.3 x 0.544 + 0.7 x 0.645 = **0.615** | 0.3 x 0.543 + 0.7 x 0.500 = **0.513** |

The word scores are almost the same. The **letter score** makes A win, because the long word
"password" has many pieces.

### What our method gets wrong here
0.513 is also above 0.40, so our method calls B a duplicate too. But resetting a router is not the
same as resetting a password. The order is right, but the decision for B is wrong.

### Edge cases

| Situation | What the user sees |
|---|---|
| One box is empty, or has only punctuation | a message with the name of the box, like "Question A: ..." |
| A and B have the same score | "Both questions are equally close to yours" |
| A word is not in our dataset | a message that this word does not count in the word score |

---

## Step 16: the side panel and the Settings page (`app.py`, `src/settings.py`, `src/db.py`)

### What it does
The menu is now a **side panel** on the left. It has groups: **Find** (Search, Compare),
**Library** (History, Saved, see `docs/explain_library.md`) and **Learn** (Step by step, Evaluation).
**Settings** and **Log in** (see `docs/explain_login.md`) are at the bottom. The open page is marked.

On the **Settings** page the user picks the colour (Pink, Lavender, Blue), the text size (Normal,
Large), how many results we show (5, 10, 20) and if we save the history (On, Off). Every click is saved in SQLite, so the choice is
still there after a restart.

### The functions

| Function | File | What it does |
|---|---|---|
| `show_side_panel(groups, open_page)` | `app.py` | draws the menu and marks the open page |
| `show_settings_page()` | `app.py` | draws the choices |
| `change_setting(name)` | `app.py` | runs after a click: uses the new choice and saves it |
| `get_settings()` | `app.py` | reads the choices from the database one time, then remembers them |
| `clean_settings(saved)` | `src/settings.py` | replaces missing or wrong choices with the defaults |
| `settings_css(settings)` | `src/settings.py` | turns the choices into CSS (the code that styles web pages) |
| `save_setting(conn, name, value)` | `src/db.py` | saves one choice in the table `app_settings` |
| `load_settings(conn)` | `src/db.py` | reads the saved choices |

### Worked example: the user clicks "Blue"
1. `change_setting("colour")` runs.
2. `save_setting(conn, "colour", "Blue")` saves this row: `guest | colour | Blue`.
   ("guest" means that nobody is logged in.)
3. `settings_css(...)` gives `:root { font-size: 16px; --main: #185FA5; ... }`.
4. In `style.css`, a button has the colour `var(--main)`. This means "use the colour called main",
   so it becomes blue.
5. After a restart, `load_settings(conn)` gives `{"colour": "Blue"}`, and the app is blue again.

### Why the threshold is not a setting
We measured our F1 score with the threshold 0.40. With another number, the app would not match our
results in `eval/results.md`. So the settings only change how the app looks and how many results it
shows. They never change a score or a decision.

### Edge cases

| Situation | What happens |
|---|---|
| The database has a wrong value, like colour "Rainbow" | the app uses the default, Pink |
| The database is older and has no table `app_settings` | the app makes the table |
| There is no database file yet | the choice works until the page is closed, and no empty database is made |
| The user runs the import again | the questions are replaced, but the settings stay |
