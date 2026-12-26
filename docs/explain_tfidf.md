# Explaining TF-IDF (Rabbania's part)

File: `src/tfidf.py`

## What this feature does

It turns a question into a list of **words with weights**.
A word that is rare in the whole dataset gets a high weight, because it tells us more
about the question. Later, `ranker.py` compares these weights to score two questions.

It is written by hand in plain Python (`re`, `math`, `collections`). No scikit-learn.

## Main functions

| Function | In | Out |
|---|---|---|
| `tokenise(text)` | a question | a list of small-letter words |
| `compute_idf(all_token_lists)` | the word lists of all questions | `{word: IDF weight}` |
| `term_frequency(tokens)` | the word list of one question | `{word: TF}` |
| `tfidf_vector(tokens, idf)` | one question's words + the IDF dictionary | `{word: TF-IDF weight}` |

---

## Step 1: `tokenise(text)`

### What it does
Splits a question into words so we can count them.

### How it works (4 steps)
1. **Not text?** If the input is not text (for example `None`, or an empty cell from the CSV),
   give back `[]` straight away, so nothing crashes.
2. **Small letters.** `text.lower()` makes "Password" and "password" the same word.
3. **Remove apostrophes.** `"can't"` becomes `"cant"`, so it stays one word.
4. **Find the words.** The pattern `[a-z0-9]+` means "one or more letters or digits in a row".
   Spaces and punctuation (`! ? , .`) are not part of the pattern, so they split the words
   and are thrown away.

### Worked example
Input: `"Reset my Password!"`

| Step | Value |
|---|---|
| Input | `"Reset my Password!"` |
| After `.lower()` | `"reset my password!"` |
| After removing apostrophes | `"reset my password!"` (no change, there were none) |
| After finding words | `['reset', 'my', 'password']` |

Second example: `"Can't log in"` → `"can't log in"` → `"cant log in"` → `['cant', 'log', 'in']`

### Edge cases (never crash)

| Input | Output | Why |
|---|---|---|
| `""` (empty) | `[]` | no letters at all |
| `"   "` (only spaces) | `[]` | spaces are not letters |
| `"?!?"` (only punctuation) | `[]` | punctuation is not letters |
| `None` | `[]` | not text, so we stop early |
| `"hi"` (very short) | `['hi']` | short words are still fine |

The app will check for an empty list and show a friendly message like
"Please type a question with some words in it."

### One limitation (good to mention in the video)
Letters outside a–z are dropped. For example `"café"` becomes `['caf']`.
Almost all Quora questions are in English, so this rarely matters.

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise; print(tokenise('Reset my Password!')); print(tokenise('   ')); print(tokenise('?!?'))"
```
You should see:
```
['reset', 'my', 'password']
[]
[]
```

---

## Step 2: `compute_idf(all_token_lists)`

### What it does
Gives every word a weight that says **how rare** it is in the whole dataset.
IDF means "inverse document frequency". A "document" here is one question.

- A word in **almost every** question ("the", "what", "is") tells us little, so it gets a **low** weight.
- A word in **only a few** questions ("router", "reset") tells us a lot, so it gets a **high** weight.

### The formula
```
IDF(word) = log( (1 + number of questions) / (1 + questions that have the word) ) + 1
```
- `log` is the natural logarithm (`math.log`). It squeezes big numbers into small ones,
  so a word that is 1000 times rarer does not get a weight 1000 times bigger.
- The first two `+ 1`s mean we never divide by zero.
- The last `+ 1` means even a word that is in **every** question still has weight 1, not 0.

### How it works
1. Count the questions: `total_questions`.
2. **Document frequency**: for each question, take its **set** of words (each word once),
   and add 1 to each word's count. So `"password password"` adds only 1 for "password".
3. For each word, put its count into the formula.

### Worked example (3 tiny questions)

| Question | Words after `tokenise` |
|---|---|
| Q1 | `['reset', 'my', 'password']` |
| Q2 | `['change', 'my', 'password']` |
| Q3 | `['reset', 'my', 'router']` |

`total_questions = 3`

| Word | In how many questions | Calculation | IDF |
|---|---|---|---|
| my | 3 | log(4 / 4) + 1 = 0 + 1 | **1.00** (in every question, so the lowest) |
| reset | 2 | log(4 / 3) + 1 = 0.288 + 1 | **1.29** |
| password | 2 | log(4 / 3) + 1 | **1.29** |
| change | 1 | log(4 / 2) + 1 = 0.693 + 1 | **1.69** (rarest, so the highest) |
| router | 1 | log(4 / 2) + 1 | **1.69** |

### Real numbers from our Quora dataset
The 50,000 questions in our database, 25,024 different words. The app uses these numbers.

| Word | IDF |
|---|---|
| the | 1.97 (the most common word, so the lowest weight) |
| how | 2.34 |
| my | 3.59 |
| change | 6.06 |
| password | 6.70 |
| reset | 7.85 |
| router | 9.11 |

### Edge cases (never crash)

| Input | Output | Why |
|---|---|---|
| `[]` (no questions) | `{}` | nothing to count |
| `[[], []]` (questions with no words) | `{}` | no words to count |
| `[['password', 'password'], ['router']]` | both weights 1.41 | "password" is counted once per question |

A word that is **not** in the dictionary (a word we never saw) is handled in the next step,
`tfidf_vector`, so the app does not crash on new words.

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, compute_idf; qs = [tokenise('reset my password'), tokenise('change my password'), tokenise('reset my router')]; print(compute_idf(qs))"
```
You should see (numbers shortened here):
```
{'reset': 1.287..., 'my': 1.0, 'password': 1.287..., 'change': 1.693..., 'router': 1.693...}
```
The order of the words may be different. That is fine.

---

## Step 3: `term_frequency(tokens)`

### What it does
Says how important each word is **inside one question**.
TF means "term frequency". A word that is repeated takes up more of the question,
so it gets a bigger TF.

### The formula
```
TF(word) = (times the word appears in this question) / (total words in this question)
```
All the TF values of one question add up to **1**.

Why divide by the total? So long and short questions are fair. One "password" in a
3-word question (TF 0.33) matters more than one "password" in a 20-word question (TF 0.05).

### How it works
1. Count the words in the question: `total_words`.
2. If there are **no** words, give back `{}` straight away (so we never divide by zero).
3. `Counter(tokens)` counts how many times each word appears.
4. Divide each count by `total_words`.

### Worked example 1
Input: `['reset', 'my', 'password']`, so `total_words = 3`

| Word | Count | TF |
|---|---|---|
| reset | 1 | 1 / 3 = **0.333** |
| my | 1 | 1 / 3 = **0.333** |
| password | 1 | 1 / 3 = **0.333** |

### Worked example 2 (repeated words)
Input: `"my password my password reset"`, so `total_words = 5`

| Word | Count | TF |
|---|---|---|
| my | 2 | 2 / 5 = **0.4** |
| password | 2 | 2 / 5 = **0.4** |
| reset | 1 | 1 / 5 = **0.2** |

Total = 0.4 + 0.4 + 0.2 = **1.0**

### TF vs IDF (easy to mix up)

| | TF | IDF |
|---|---|---|
| Looks at | **one** question | **all** questions |
| Question it answers | "How much of THIS question is this word?" | "How rare is this word in the dataset?" |
| Function | `term_frequency` | `compute_idf` |

### Edge cases (never crash)

| Input | Output | Why |
|---|---|---|
| `[]` (empty, only spaces, or only punctuation) | `{}` | no words, so we stop before dividing by zero |
| `['hi']` (one short word) | `{'hi': 1.0}` | the only word is the whole question |

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, term_frequency; print(term_frequency(tokenise('reset my password'))); print(term_frequency(tokenise('my password my password reset'))); print(term_frequency(tokenise('?!?')))"
```
You should see:
```
{'reset': 0.3333333333333333, 'my': 0.3333333333333333, 'password': 0.3333333333333333}
{'my': 0.4, 'password': 0.4, 'reset': 0.2}
{}
```

---

## Step 4: `tfidf_vector(tokens, idf)`

### What it does
Puts TF and IDF together. For each word in **one** question:
```
TF-IDF(word) = TF(word) x IDF(word)
```
- **TF** asks: how much of THIS question is the word?
- **IDF** asks: how rare is the word in the whole dataset?
- **TF-IDF** is high only when the word is **both** important in this question **and** rare.

The result is called a **vector**: a dictionary of words and their weights.
`ranker.py` will compare two vectors to score two questions.

### How it works
1. Get the TF of every word with `term_frequency(tokens)`.
2. For each word, check: **is it in the IDF dictionary?**
   - **Yes:** multiply TF x IDF and keep it.
   - **No** (a word we have never seen): **skip it.** This is how we never crash on unknown words.
3. Give back the dictionary.

### Worked example (same 3 tiny questions as Step 2)
IDF: `my = 1.00`, `reset = 1.29`, `password = 1.29`, `change = 1.69`, `router = 1.69`

Question: `"reset my password"`

| Word | TF | IDF | TF-IDF = TF x IDF |
|---|---|---|---|
| reset | 1/3 = 0.333 | 1.29 | **0.429** |
| my | 1/3 = 0.333 | 1.00 | **0.333** |
| password | 1/3 = 0.333 | 1.29 | **0.429** |

"my" gets the lowest weight because it is in every question.

### Worked example with an unknown word
Question: `"reset my wifi password"`. "wifi" is **not** in the IDF dictionary.

| Word | TF | In IDF? | TF-IDF |
|---|---|---|---|
| reset | 1/4 = 0.25 | yes (1.29) | **0.322** |
| my | 1/4 = 0.25 | yes (1.00) | **0.25** |
| wifi | 1/4 = 0.25 | **no** | *skipped* |
| password | 1/4 = 0.25 | yes (1.29) | **0.322** |

Note: TF still divides by **4** words, because "wifi" really is part of the question.
We only leave it out of the final vector, because we have no IDF weight for it.

### Real numbers from our Quora dataset
Question: `"reset my password"` (TF = 1/3 for each word)

| Word | IDF (real) | TF-IDF |
|---|---|---|
| reset | 7.85 | **2.617** |
| my | 3.59 | **1.198** |
| password | 6.70 | **2.234** |

### Edge cases (never crash)

| Input | Output | Why |
|---|---|---|
| only unknown words (`"pizza pasta"` with the tiny IDF) | `{}` | every word is skipped |
| no words (`""`, `"   "`, `"?!?"`) | `{}` | TF is already `{}` |
| empty IDF dictionary `{}` | `{}` | no word is known |

When the vector is `{}`, the app will show a friendly message like
"None of these words are in our dataset. Please try other words."

### Check it yourself
```powershell
.venv\Scripts\python.exe -c "from src.tfidf import tokenise, compute_idf, tfidf_vector; idf = compute_idf([tokenise('reset my password'), tokenise('change my password'), tokenise('reset my router')]); print(tfidf_vector(tokenise('reset my password'), idf)); print(tfidf_vector(tokenise('reset my wifi password'), idf)); print(tfidf_vector(tokenise('pizza pasta'), idf))"
```
You should see:
```
{'reset': 0.42922735748392693, 'my': 0.3333333333333333, 'password': 0.42922735748392693}
{'reset': 0.3219205181129452, 'my': 0.25, 'password': 0.3219205181129452}
{}
```
