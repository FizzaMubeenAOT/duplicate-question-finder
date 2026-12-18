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
| ranking | *(coming next)* | |
| threshold decision | *(coming later)* | |
| evidence | *(coming later)* | |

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
