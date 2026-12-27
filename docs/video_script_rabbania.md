# Video script: Rabbania Akhter (23SP-064-CS)

**Length:** about 5½ minutes (the teacher wants 4 to 6). Practise once with a timer. **Webcam on, screen visible.**
The teacher's 5 steps are Parts 1 to 5. Part 6 shows the example from our assignment.
Times are a guide, not a rule.

All numbers below are **real**: they come from our database (50,000 questions) with the tuned
settings (weight 0.3, threshold 0.40). Your screen will show the same numbers.

---

## Before you press record (checklist)

- [ ] The app shows the **new pink design** with the side panel (Search, Compare, History, Saved,
      Step by step, Evaluation, Settings, Log in).
      (After the new design is merged on GitHub: `git checkout main` and `git pull`.)
- [ ] Run `.venv\Scripts\python.exe -m eval.evaluate` once (so the Evaluation page has results)
- [ ] Stop the app if it is running (Ctrl + C), so it loads the newest design
- [ ] Start the app: `.venv\Scripts\python.exe -m streamlit run app.py`, wait until it has loaded.
      The **Log in** page comes first: log in, or click **Continue as guest**. Do one test search (the first search is slow; the video one will be fast).
      Then reload the page and log in again (or click **Continue as guest**), so you begin on an
      empty Search page. Do this **before** you record, so the video starts with your NLP work
- [ ] In VS Code, open these tabs in this order: `src/tfidf.py`, `src/ranker.py`
- [ ] Make the VS Code font bigger (**Ctrl + =** two or three times) so the code is readable
- [ ] Open **History**. If it has private searches, delete them in **Settings**
- [ ] Close other apps and notifications. Webcam on.

---

## Part 1: Who I am and what I did (about 20 seconds)

> "Assalam-o-Alaikum. I am **Rabbania Akhter**, roll number **23SP-064-CS**, Group 8.
> Fizza built the trigram index that finds candidate questions. **My part is TF-IDF and cosine
> similarity**: I score and rank the candidates, decide which ones are duplicates and show the
> evidence. I also did the evaluation."

---

## Part 2: Run my feature on a NEW example (about 50 seconds)

On the Search page, type: **`How can I lose weight fast?`** and click **Search**.
Point at the **ring** at the top:

> "The best match is 'How can I lose **my** weight fast?' with a final score of **0.919**. The black
> mark on the ring is our threshold, 0.40. The ring goes past it, so it is a **duplicate**.
> Pink words are in both questions. The purple word, 'my', is only in the match."

Scroll slowly past **More matches** to the card **From 50,000 questions to the answer**:

> "Fizza's index gave me **500 candidates**. I scored all of them, and **129** are duplicates."

Scroll to the card **Why this score?**:

> "The **word score**, 0.959, is my TF-IDF and cosine. The **letter score**, 0.902, comes from
> Fizza's trigrams. Let me show you how my code makes **0.919**."

---

## Part 3: Follow the input through my functions (about 2 minutes)

**Open `src/tfidf.py`.** Scroll to each function as you talk.

**1. `tokenise`:** lowercase, remove apostrophes, keep only letters and digits.
> "'How can I lose weight fast?' becomes six words:
> `how, can, i, lose, weight, fast`. The question mark is gone."

**2. `term_frequency`:** count ÷ total words.
> "Each word appears once in six words, so each TF is **1 ÷ 6 = 0.167**."

**3. `compute_idf`:** `log((1 + N) / (1 + df)) + 1`, where N = 50,000 questions.
> "IDF says how **rare** a word is. Common words get a small IDF, rare words a big one."

| Word | how | can | i | lose | weight | fast |
|---|---|---|---|---|---|---|
| IDF | 2.342 | 3.008 | 2.540 | 6.174 | 6.018 | **7.235** |

> "'how' is in thousands of questions, so its IDF is only 2.3. 'fast' is rare, so it is 7.2."

**4. `tfidf_vector`:** TF × IDF for every word.
> "For 'fast': **0.167 × 7.235 = 1.206**. For 'how': 0.167 × 2.342 = only 0.390.
> So 'fast' counts about **three times more** than 'how'."

**Open `src/ranker.py`.**

**5. `cosine_similarity`:** dot product ÷ (length A × length B).
> "I multiply the weights of the shared words and add them up: that is **3.516**.
> The length of my question's vector is 2.025, the candidate's is 1.810.
> **3.516 ÷ (2.025 × 1.810) = 0.959.** That is the TF-IDF cosine, the **word score** on the screen."

**6. `final_score`:** 0.3 × cosine + 0.7 × trigram overlap.
> "Then I mix in Fizza's trigram overlap, 0.902:
> **0.3 × 0.959 + 0.7 × 0.902 = 0.919.**"

**7. `is_duplicate`:** `round(score, 6) >= threshold`.
> "0.919 is at or above our threshold **0.40**, so it is a **duplicate**. We did not guess 0.40:
> we tuned it on 2000 other labelled pairs, never on our test cases."

---

## Part 4: How an in-between value shows up on screen (about 30 seconds)

**Back to the app.** Click **Step by step** in the side panel. Type **`How can I lose weight fast?`**
and click **Show steps**. Scroll to **step 4** and point at the first row, then at the last row:

| Word | In questions | TF | IDF | Weight |
|---|---|---|---|---|
| **fast** | 97 | 1 of 6 = 0.167 | 7.235 | **1.206** |
| how | 13,066 | 1 of 6 = 0.167 | 2.342 | 0.390 |

> "This is the **1.206** I calculated for 'fast'. Only 97 questions have it, so its weight is big."

Scroll to **step 5**, and then to **step 6**:

> "Here 'fast' adds the most to the word score: **0.340**. 'how' adds only 0.036. All the parts add
> up to **0.959**. Mixed with the letter score, this gives **0.919**, the same as on the Search page."

*(If someone asks: this page uses the same functions as the Search page. It only shows the numbers
in between.)*

---

## Part 5: Edge cases (about 50 seconds)

Click **Search** in the side panel.

**Edge case A: some words we have never seen.** Type: **`How can I lose weihgt fastt?`**

> "I misspelled two words. The app does **not crash**. The pink message says that it skipped them,
> because they are not in our dataset. `tfidf_vector` keeps only words that have an IDF, so only
> four words are left. The score falls from 0.919 to **0.745**, because we lost two important words."

Click the purple box **Did you mean: How can I lose weight fast?**

> "My spelling helper counts letter changes. 'weihgt' to 'weight' is only **one** change: swap h and g.
> One click, and the score is **0.919** again."

**Edge case B: none of the words are known.** Type: **`weihgtt fastt`**
(The purple box suggests "fast". You do not need to click it.)

> "Now `tfidf_vector` gives back an **empty** vector. My code checks for that and shows a friendly
> warning. There is no ring and no meaningless score. Fizza's card still finds candidates, because
> trigrams work on letters, not whole words."

*(If someone asks: `cosine_similarity` also has a safety net. `if length_a == 0 or length_b == 0:
return 0.0` stops a division by zero.)*

---

## Part 6: The example from our assignment (about 40 seconds)

Click **Compare** in the side panel. The three questions are already in the boxes.

> "'reset my password' must be closer to 'change my password' than to 'reset my router'. A gets
> **0.615** and B gets **0.513**, so **A is closer**. The word scores are almost the same,
> **0.544** and **0.543**. The letter score decides: A shares **10 pieces**, and B only **7**."

**Say this honestly:**

> "One weakness: 0.513 is also above 0.40, so our method calls the router question a duplicate too.
> The **order** is right, but that **decision** is wrong. Our method only adds up what is shared."

---

## Part 7 (optional, only if you are under 5 minutes 30): results saved in SQLite (about 25 seconds)

Click **Evaluation** in the side panel.

> "On our 56 unseen test cases, exact match gets F1 **0.000**: it finds no duplicates at all.
> Our method gets **0.719**. TF-IDF alone gets 0.740, which is about the same. These results are saved
> in SQLite, so they are still here after I restart the app."

**End:** "Thank you."

---

## If the teacher asks a question

| Question | Short answer |
|---|---|
| Why TF-IDF, not just counting shared words? | Shared **rare** words ("fast", "password") matter more than common ones ("how", "my"). IDF gives them more weight. |
| Why cosine? | It compares the **direction** of the two word-weight lists, so a long question is not punished just for being long. |
| Why mix in the trigram score? | TF-IDF alone scored "reset my password" almost the same against "change my password" (0.544) and "reset my router" (0.543). Trigrams see that the long word "password" matches more letters. |
| Where does your method go wrong? | It only adds up what is **shared**. "Government of Jamaica vs Canada" and "... vs Australia" score 0.887, even though one country changes the meaning (see `eval/results.md`). |
| Can you show a mistake in the app? | Search "How can I travel from Turkey to Japan?". The ring says 0.528, so the app calls "How can I travel time?" a duplicate. That is wrong. The purple words (turkey, japan / time) help the user to see it. |
| TF-IDF alone has a better F1 (0.740). Why mix? | On 56 cases the two are about equal, and our mix has the better precision (0.639, not 0.600). We chose the mix on 2000 other pairs, before we saw the test results. It also gives the right order for the password and router example. |
| How does "Did you mean" work? | It is edit distance: how many letters must I add, remove, replace or swap? It suggests a common word with the fewest changes. It never changes the question without a click. See `docs/explain_spelling.md`. |
| Did you use any library? | No. Only Python's `math`, `re` and `collections`. No scikit-learn. |
