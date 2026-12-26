# Evaluation results: Duplicate Question Finder (Group 8)

Written by Rabbania Akhter (23SP-064-CS) for CIC-401 NLP.

## 1. Setup

| Item | Value |
|---|---|
| Test cases | `eval/test_cases.csv`: **56 unseen pairs** (28 duplicates + 28 not), made and committed **before** tuning. Fizza's import kept these questions out of the index |
| IDF | from the **50,000 questions** in our SQLite database (the same IDF the app uses) |
| Baseline | **exact match**: duplicate only if `q1.lower().strip() == q2.lower().strip()` |
| Our method | **TF-IDF + trigram**: final score = 0.3 x TF-IDF cosine + 0.7 x trigram overlap; duplicate if final >= **0.40** |
| How the settings were chosen | `eval/tune.py` on **2000 other labelled pairs** from `questions.csv` (1000 + 1000, seed 8), none using a test-case question (checked by id and by text). We never chose a setting by looking at the test cases |

Reproduce:
```powershell
.venv\Scripts\python.exe -m eval.tune
```
```powershell
.venv\Scripts\python.exe -m eval.evaluate
```

## 2. Scores on the 56 test cases

| Method | TP | FP | FN | TN | Precision | Recall | **F1** |
|---|---|---|---|---|---|---|---|
| **Exact match (baseline)** | 0 | 0 | 28 | 28 | 0.000 | 0.000 | **0.000** |
| **TF-IDF + trigram (our method)** | 23 | 13 | 5 | 15 | 0.639 | 0.821 | **0.719** |
| TF-IDF only (for comparison, threshold 0.32) | 27 | 18 | 1 | 10 | 0.600 | 0.964 | 0.740 |

- **Precision** = TP / (TP + FP): when we said "duplicate", how often we were right.
- **Recall** = TP / (TP + FN): how many of the real duplicates we found.
- **F1** = 2 x precision x recall / (precision + recall).

**Our method beats the baseline by a large margin (F1 0.719 vs 0.000).**
Exact match never says "duplicate" here, because no test pair has exactly the same text.
People ask the same thing in different words, so we need methods that measure *how similar*
two questions are, not *whether they are identical*.

## 3. Two mistakes our method made

### Mistake 1: case 41, said "duplicate", but the human says NOT (a false positive)
- Q1: *How does the form of government in Jamaica differs from the one in **Canada**?*
- Q2: *How does the form of government in Jamaica differs from the one in **Australia**?*

| | Value |
|---|---|
| TF-IDF cosine | 0.884 |
| Trigram overlap | 0.889 (60 shared trigrams; 66 in Q1, 69 in Q2) |
| Final score | **0.887**, far above 0.40 |
| Shared words that gave the most | differs 0.244, jamaica 0.199, form 0.113, government 0.091 |

**Why it went wrong:** the two questions share almost every word and letter. Only **one** word differs,
"Canada" vs "Australia", but that word changes the whole meaning. Both TF-IDF and trigrams only
**add up what is shared**; they never **punish what is different**. "canada" (IDF 7.12) and
"australia" (IDF 7.28) are rare, important words, but because they are not shared, they only
make the vectors a little longer and cannot pull the score down enough.

### Mistake 2: case 3, missed a real duplicate (a false negative)
- Q1: *How do I **hack** a WhatsApp **account** without having access to victim **phone**?*
- Q2: *How can I **read** someone else's WhatsApp **messages** without using his/her **phone**?*

| | Value |
|---|---|
| TF-IDF cosine | 0.275 |
| Trigram overlap | 0.368 (25 shared trigrams; 65 in Q1, 71 in Q2) |
| Final score | **0.340**, below 0.40 |
| Shared words | whatsapp 0.103, phone 0.078, without 0.067, i 0.015, how 0.013 |

**Why it went wrong:** both questions **mean** the same (secretly getting into someone's WhatsApp),
but they use **different words** for it: "hack ... account" vs "read ... messages".
Our methods only see words and letters that match exactly. They do not know that "hack an account"
and "read someone's messages" are about the same goal. Only the topic words (whatsapp, phone, without)
are shared, so the score stays low.

(Other mistakes of the same two kinds: case 40, "laptop under **70k**" vs "under **40k**", is mistake 1 again,
and case 30, "**reduce** weight" vs "**losing** weight", is mistake 2 again.)

## 4. Improvement we tried: mixing in the trigram overlap

**The problem.** With TF-IDF alone, the demo pair almost tied:
"reset my password" scored **0.544** vs "change my password" and **0.543** vs "reset my router".
"reset" is a rare word, so sharing it counted as much as sharing "password".

**What we tried** (all hand-written, measured on the real data):

| Method | change my password | reset my router | Result |
|---|---|---|---|
| TF-IDF only | 0.544 | 0.543 | almost a tie |
| Remove common words ("my", "the", ...) | 0.481 | 0.496 | worse: the wrong one wins |
| Hand-made synonym list (change = reset) | 1.000 | 0.543 | works, but only for words on our list |
| **Mix with the trigram overlap (chosen)** | **0.615** | **0.513** | clear gap; works for every question |

The trigram overlap (Fizza's formula: 2 x shared trigrams / all trigrams of both) sees that the long
word "password" shares many more letters than the short word "reset" (overlap 0.645 vs 0.500).

**Did it help? An honest answer:**

| | TF-IDF only | TF-IDF + trigram |
|---|---|---|
| Demo pair: right order with a clear gap? | no (0.001 gap) | **yes** (0.101 gap) |
| F1 on the 2000 tuning pairs | 0.738 | **0.761** |
| F1 on the 56 test cases | **0.740** | 0.719 |
| Precision on the 56 test cases | 0.600 | **0.639** |

- It fixed the demo and helped on the tuning pairs.
- On the 56 test cases, F1 is a little **lower** (0.719 vs 0.740) but precision is **higher**:
  our method makes fewer false alarms (13 vs 18), and finds fewer duplicates (23 vs 27).
- With only 56 cases, a 0.02 difference in F1 is about one or two cases, so on the test set the two
  are about equal. We chose the mix **before** seeing the test results and did not change it afterwards.

## 5. An improvement we propose next

**Punish important words that are NOT shared** (this targets mistake 1).
Today the score only rewards shared words. We could add a "difference penalty":
if both questions contain a **rare** word (high IDF) that the other one does not have
(like "canada" vs "australia", or "70k" vs "40k"), lower the final score, for example:
```
final = final - 0.1 x (number of such rare unshared word pairs)
```
This is still hand-written with our own IDF, and must be tuned on the tuning pairs, not on the test cases.

For mistake 2 (same meaning, different words), a small hand-made synonym list built from the
**training** pairs (word pairs that often appear in duplicate questions, like hack/read or
reduce/lose) could help, but only if it is checked on the tuning pairs first.
