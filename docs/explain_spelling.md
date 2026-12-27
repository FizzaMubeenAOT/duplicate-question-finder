# Explain: "Did you mean...?" (the spelling helper)

File: `src/spelling.py` (Rabbania). The button is in `app.py`. We wrote it by hand, with no
spelling library.

## What it does
Before, the app skipped a word with a spelling mistake, so the score went down. Now it also
suggests a better question. One click searches for it.

| Search | Score |
|---|---|
| How can I lose weihgt fastt? | 0.745 |
| After the click: How can I lose weight fast? | **0.919** |

It only **suggests**. It never changes the question without a click, because it can be wrong.
Our F1 results do not use it, so they are the same as before.

## The functions

| Function | What it does |
|---|---|
| `count_words(all_token_lists)` | counts how many questions have each word |
| `count_letter_changes(word, other)` | counts how many changes turn one word into the other |
| `find_correction(word, word_counts)` | finds the common word that needs the fewest changes |
| `suggest_question(text, word_counts)` | puts the corrections into the user's question |
| `show_did_you_mean(text)` (in `app.py`) | draws the button |

## How we count changes
One change is: **add** a letter, **remove** a letter, **replace** a letter, or **swap** two
neighbours. This number is called **edit distance**.

| From | To | Changes |
|---|---|---|
| fastt | fast | 1 (remove one t) |
| pasword | password | 1 (add an s) |
| weihgt | weight | 1 (swap h and g) |

### Worked example: the table for "fastt" and "fast"
`count_letter_changes` fills this table row by row. Each box says how many changes we need from the
letters on the left so far, to the letters at the top so far.

| | (nothing) | f | a | s | t |
|---|---|---|---|---|---|
| (nothing) | 0 | 1 | 2 | 3 | 4 |
| f | 1 | **0** | 1 | 2 | 3 |
| a | 2 | 1 | **0** | 1 | 2 |
| s | 3 | 2 | 1 | **0** | 1 |
| t | 4 | 3 | 2 | 1 | **0** |
| t | 5 | 4 | 3 | 2 | **1** |

The letters f, a, s, t are the same, so we go down with 0 changes. The last t is extra, so we
remove it: 1 change. **The last box is the answer: 1.**

## The rules in `find_correction`
A spelling helper must not bother people who typed correctly, so it is careful:

1. It only checks words that are in 2 questions or fewer. We know "router" (14), so we leave it alone.
2. It only suggests words that are in at least 20 questions.
3. It skips words shorter than 5 letters. Short words have too many neighbours (cat, car, can).
   A rare word that **is** in our data must have 6 letters, and the new word must be 20 times more common.
4. The first letter must be the same. People rarely get it wrong.
5. Only 1 change is allowed. A word we have never seen, with 8 letters or more, may have 2.
6. If two words are equally close, the word that is in more questions wins.

## How good is it?
We tried it on our data (`data/questions.db`):

- **297 mistakes** that a program made in common words: 273 fixed (92%), 7 wrong, 17 with no suggestion.
- **1,500 real questions**: 36 got a suggestion. About 12 of them really had a mistake, like
  "managment" and "moblie". The others were good words that are rare in our data, like
  "Crimea" (it suggested "crime").

## Edge cases

| Situation | What happens |
|---|---|
| Empty text, spaces, only punctuation | the usual friendly message, and no suggestion |
| A name, like "Rabbania" | no suggestion, because no common word is close |
| A number, like 2017 | not checked |
| WEIHGT in capital letters | the suggestion is WEIGHT in capital letters |
| A mistake in a short word, like "teh" | no suggestion (rule 3) |
| Nonsense, like "zzzqqq" | no suggestion |
