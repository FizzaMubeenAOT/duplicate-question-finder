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

| Q: "reset my password" vs | Shared words | Score |
|---|---|---|
| change my password | my, password | **0.566** |
| reset my router | my, reset | **0.565** |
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
[{'id': 2, 'text': 'change my password', 'score': 0.566},
 {'id': 3, 'text': 'reset my router',    'score': 0.565}]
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
| change my password | password | 0.456 | |
| | my | 0.110 | **0.566** |
| reset my router | reset | **0.475** | |
| | my | 0.090 | **0.565** |

"reset" (IDF 8.33) gives **more** than "password" (IDF 7.38), because it is a rarer word.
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

> **Update after tuning (2026-12-21):** tuning chose **0.3 x cosine + 0.7 x overlap**. For the demo pair that gives **0.621** (change my password) vs **0.520** (reset my router): still clearly in the right order. The examples below use the starting weight 0.5.

### The problem
With TF-IDF alone, on the real Quora data:

| "reset my password" vs | TF-IDF cosine |
|---|---|
| change my password (should be HIGH) | 0.566 |
| reset my router (should be LOWER) | 0.565 |

Almost a tie. TF-IDF only sees whole words: "password" and "reset" are both rare,
so sharing either one counts about the same. (Step 4's evidence shows this.)

### Fixes we tried (on the real data)

| Method | change my password | reset my router | Result |
|---|---|---|---|
| TF-IDF only (before) | 0.566 | 0.565 | almost a tie ❌ |
| Remove common words ("my", "the", "how", ...) | 0.513 | **0.522** | worse: router wins ❌ |
| Hand-made synonym list (change → reset) | 1.000 | 0.565 | works, but only for words on our list ⚠️ |
| **Mix TF-IDF with Fizza's trigram overlap (chosen)** | **0.605** | **0.532** | clear gap, works for all questions ✅ |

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
| change my password | 0.566 | 0.645 | 0.283 + 0.323 = **0.605** |
| reset my router | 0.565 | 0.500 | 0.283 + 0.250 = **0.532** |

"change my password" is now **clearly higher** (a gap of 0.073 instead of 0.001), so it is ranked first. ✅

⚠️ With our starting threshold of **0.5**, both are still above the line, so both are called
"duplicate". The **ranking** is fixed; the **threshold** gets tuned during evaluation.
(For example, any threshold between 0.54 and 0.60 would separate these two.)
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
Under Fizza's **"Step 1: Find candidates"**, the app now shows **"Step 2: Score and rank (TF-IDF + cosine)"**.
It takes Fizza's shortlist (up to 500 candidates), scores **every** candidate, ranks them,
decides duplicate / not duplicate, and shows the evidence.

### The functions (in `app.py`, marked RABBANIA)

| Function | What it does |
|---|---|
| `load_idf(db_path)` | works out the IDF for all questions in the database **once** (`@st.cache_resource` remembers it) |
| `show_ranking_panel(text, candidates, questions, idf)` | checks for unknown words, turns Fizza's candidates into `(id, text)` pairs + `{id: overlap}`, ranks, applies the threshold, and draws the table |
| `show_word_evidence(top_results, evidence_list)` | the user picks one result; it shows the shared words with TF-IDF weights, the final-score sum and the decision |

### How it works
1. **Unknown words.** If **none** of the user's words are in our data, show a friendly warning and stop.
   If only **some** are unknown, list them ("We skipped these words ...") and go on.
2. **Fit Fizza's candidates.** For each candidate: `(question_id, original_text)` goes into `pairs`,
   and its `overlap` goes into `trigram_scores`.
3. **Score, rank, decide.** `apply_threshold(rank_candidates(text, pairs, idf, trigram_scores))`.
4. **Table.** The top 10 with **TF-IDF cosine**, **Trigram overlap**, **Final score** and **Duplicate?**
5. **Evidence.** Pick a result to see its shared words, the sum, and the decision (green = duplicate).

### Real example from the app: `"reset my password"`
16 of the 500 candidates are duplicates (final score >= 0.5). The top 3:

| Rank | Question | TF-IDF cosine | Trigram overlap | Final score | Duplicate? |
|---|---|---|---|---|---|
| 1 | How do I reset my email password? | 0.805 | 0.622 | 0.714 | yes |
| 2 | How do I reset my Gmail Password? | 0.800 | 0.622 | 0.711 | yes |
| 3 | How do I reset my Gmail account password? | 0.735 | 0.528 | 0.632 | yes |

Evidence for rank 1:

| Word | TF-IDF weight in yours | TF-IDF weight in this one | Part of the cosine |
|---|---|---|---|
| reset | 2.617 | 1.121 | 0.415 |
| password | 2.234 | 0.957 | 0.303 |
| my | 1.198 | 0.513 | 0.087 |

Final score = 0.5 x 0.805 (cosine) + 0.5 x 0.622 (overlap) = **0.714**, which is at or above 0.5, so it is a **DUPLICATE**.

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
Type `reset my password` and click **Search**. Scroll down to **"Step 2: Score and rank"**.
You should see "16 of the 500 candidates are duplicates" and "How do I reset my email password?" at rank 1 with final score 0.714.
Then try `reset my passwrdz` to see the "skipped words" message.
