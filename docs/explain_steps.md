# Explain: the "Step by step" page

File: `app.py`. The page does no new scoring. It uses the same functions as the Search page and
shows the numbers in between, so both pages always give the same score.

## What it does
The user types one question and clicks **Show steps**. The page shows the whole method:

| Step | What we see | Whose part | Main function |
|---|---|---|---|
| 1 Clean the words | the words in small letters | Rabbania | `tokenise` |
| 2 Cut into pieces | the trigrams | Fizza | `make_trigrams` |
| 3 Find candidates | 50,000 → shortlist | Fizza | `find_candidates` |
| 4 Give every word a weight | TF, IDF and TF x IDF | Rabbania | `term_frequency`, `compute_idf`, `tfidf_vector` |
| 5 Compare | the word score and the letter score | Rabbania (words), Fizza (letters) | `build_evidence` |
| 6 Mix and decide | the final score and the decision | both | `final_score`, `is_duplicate` |

## The functions in `app.py`

| Function | What it does |
|---|---|
| `show_steps_page()` | draws the page |
| `make_steps(...)` | works out all steps and gives back the cards |
| `score_candidates(...)` | scores and ranks all candidates (the Search page uses it too) |
| `word_weights_html(...)` | the table in step 4 |
| `two_scores_html(...)` | the two sums in step 5 |
| `decision_html(...)` | the bar and the decision in step 6 |
| `step_html(...)`, `chips_html(...)` | draw one card, and the small coloured boxes |

## Worked example: "Reset my password!"

1. Words: `reset`, `my`, `password`
2. 15 pieces: `res ese set et_ t_m _my my_ y_p _pa pas ass ssw swo wor ord`
3. 50,000 questions → 16,891 share a piece → 500 candidates
4. The weights:

| Word | In questions | TF | IDF | Weight |
|---|---|---|---|---|
| reset | 52 | 1 of 3 = 0.333 | 7.850 | 2.617 |
| password | 166 | 1 of 3 = 0.333 | 6.702 | 2.234 |
| my | 3,737 | 1 of 3 = 0.333 | 3.593 | 1.198 |

   "reset" is in the fewest questions, so it gets the biggest weight.

5. Best match: "How do I reset my email password?"
   - Word score: 0.415 (reset) + 0.303 (password) + 0.087 (my) = **0.805**
   - Letter score: 2 x 14 shared pieces / (15 + 30) = **0.622**
6. 0.3 x 0.805 + 0.7 x 0.622 = **0.677**. This reaches 0.40, so it is a duplicate.

## Edge cases

| Situation | What the user sees |
|---|---|
| Empty text, only punctuation, or fewer than 3 letters | one friendly message, and no steps |
| No question shares a piece (`zzzqqq`) | steps 1 to 3, and a message that says why we stop |
| All words are unknown (`weihgtt fastt`) | steps 1 to 4 ("never seen", "skipped"), and why we stop |
| Some words are unknown | these words are "skipped", and the other words are scored |
| Rounding | the screen shows 3 decimals, so a sum can look 0.001 different |
