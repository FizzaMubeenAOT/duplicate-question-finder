# Video script: Fizza Mubeen Siddiqui (23SP-070-CS)

**Length:** about 3 to 3½ minutes (about 490 words). **Style:** presentation, recorded on your
phone, webcam only. No screen is needed, because the team demo video already shows the app.

This video comes **after** the team demo video and **before** Rabbania's video, so it starts with
a short summary of the project and ends by handing over to Rabbania.

All numbers are real: they come from our import report, our database and our tests.

Rabbania's final script is at the end of this file, so both scripts are in one place.

---

## Before you press record (checklist)

- [ ] Phone in **landscape** (sideways), at eye level, about one arm away. Your face and shoulders in the picture.
- [ ] Light in front of you (a window or a lamp), not behind you.
- [ ] A quiet room. Turn on "Do not disturb" on the phone.
- [ ] Read the script out loud once with a timer. If you go over 3½ minutes, skip the sentences in **[brackets]**.
      If you are under 3 minutes, slow down a little and pause between the parts.
- [ ] Keep the **cue card** (at the end) next to the phone, so you can glance at it instead of reading.

How to say the roll number: "twenty-three S P, zero seventy, C S".

---

## Part 1: Hello (about 10 seconds)

> Assalam-o-Alaikum. I am **Fizza Mubeen Siddiqui**, roll number **23SP-070-CS**, from Group 8.
> I will explain our project in short, and then the parts that I built.

## Part 2: The project in short (about 35 seconds)

> Many people ask the same question in different words, like "reset my password" and
> "change my password". Our app, the **Duplicate Question Finder**, finds these duplicates.
> A user types a question, and the app searches **50,000 real Quora questions** from Kaggle.
> It shows the best matches, decides which ones are duplicates, and shows the evidence for every answer.
> It works in two steps: **my trigram index** makes a quick shortlist, and **Rabbania's TF-IDF
> and cosine similarity** scores and ranks it. We wrote both methods by hand, in plain Python.

## Part 3: My first part, the data import (about 40 seconds)

> My first part is the **data import**. It reads about **404,000 question pairs** from the Quora file.
> First, it keeps **60 labelled pairs aside** for testing. They never go into the index,
> so our test is fair.
> Then it cleans each question: small letters and tidy spaces. But it keeps the original text too.
> It skips blank questions, text with no letters, and exact duplicates, and counts each reason.
> **[We skipped 3,817 duplicates and 4 texts with no letters.]**
> In the end we accepted **50,000 questions**, saved in **SQLite**, so they survive a restart.

## Part 4: My main part, the trigram index (about 60 seconds)

> My main part is the **character trigram index**. A trigram is a piece of **3 characters**.
> For example, "reset" becomes "r-e-s", "e-s-e" and "s-e-t".
> I cut every question into these pieces, and built an **inverted index**: for each piece,
> a list of the questions that contain it, like the index at the back of a book.
> So we never check all 50,000 questions. We only look up the pieces.
> For example, "reset my password" has **15 pieces**, and **16,891** questions share at least one.
> For each one, I count the shared pieces and turn that into an **overlap** from 0 to 1:
> two times the shared pieces, divided by the pieces in both questions.
> The best one, "How do I reset my email password?", shares 14 pieces, so its overlap is **0.62**.
> The **500** questions with the highest overlap become the **candidates**.
> **[In my test, this shortlist of 500 still had about 95 percent of the real duplicates.]**
> Trigrams also help with **spelling mistakes**, because a misspelled word still shares most of its pieces.

## Part 5: My other work (about 30 seconds)

> In the app, I built the **candidate card**, which shows this evidence: the candidates,
> the shared pieces and the overlap.
> I also wrote the **friendly messages for bad input**, like an empty box or text shorter than 3 letters,
> so the app never crashes.
> I made our **56 unseen test cases** from the pairs we kept aside, before any tuning,
> and I wrote **54 automated tests** for my code.

## Part 6: What I learned, and hand over (about 15 seconds)

> I learned that a search is fast when you first make a small shortlist, and only then score carefully.
> That is my part. Next, **Rabbania** will explain how she scores and ranks the candidates. Thank you!

---

## Cue card (keep this next to the phone)

1. **Hello:** name, 23SP-070-CS, Group 8
2. **Project:** same question, different words (reset / change my password) · 50,000 Quora questions ·
   best matches + duplicate or not + evidence · my trigrams = shortlist, Rabbania's TF-IDF = score and rank
3. **Import:** 404,000 pairs → 60 pairs kept aside (fair test) → clean, keep original + record ID →
   skip blank / no letters / duplicates → **50,000** accepted → SQLite (survives restart)
4. **Trigrams:** reset → res, ese, set · inverted index = index of a book ·
   "reset my password": 15 pieces → 16,891 share one → overlap = 2 × shared / both →
   best: 14 shared, 0.62 → top **500** candidates · (95% kept) · helps with typos
5. **Other:** candidate card (evidence) · friendly messages · 56 test cases · 54 tests
6. **Learned:** shortlist first, then careful scoring · **hand over** to Rabbania

---

## Where the numbers come from (in case the teacher asks)

| Number | Where it comes from |
|---|---|
| 404,351 pairs read, 60 kept aside, 50,000 accepted, 3,817 duplicates and 4 no-letter texts skipped | the import report (`python -m src.import_data`), also in the README and the `import_stats` table |
| "reset my password": 15 pieces, 16,891 share a piece, best has 14 shared, overlap 2 x 14 / (15 + 30) = 0.62 | `docs/explain_trigram.md` and the app's Step by step page |
| 500 candidates | `MAX_CANDIDATES` in `src/trigram_index.py` |
| about 95% of duplicates kept (95.4%) | the shortlist test in `docs/explain_trigram.md` |
| 56 test cases (60 minus 4 removed for unsuitable language, 28 + 28) | `docs/explain_test_cases.md` |
| 54 tests | `python -m pytest --collect-only tests/test_import.py tests/test_trigram.py tests/test_make_test_cases.py` (some tests run several examples, so 36 test functions give 54 tests) |

---

# Rabbania's script: Rabbania Akhter (23SP-064-CS)

Her video comes **after** mine. This is her final script, copied exactly as she wrote it.

## 1. My intro

> "Assalam-o-Alaikum. My name is Rabbania Akhter, and my roll number is 23SP-064-CS. I am from Group 8,
> and my partner is Fizza Mubeen Siddiqui. Our project is the Duplicate Question Finder."

## 2. About the project

> "People often ask the same question in different words. For example, 'How can I learn English quickly?'
> and 'How do I learn English quickly?' mean the same thing.
>
> Our app finds these questions. You type a question, and it searches thousands of real questions from
> Kaggle. Then it shows the best matches, says which ones are duplicates, and shows the evidence.
>
> Fizza's part finds similar questions, called candidates. My part scores them and decides."

## 3. The features I built

> "My first feature is TF-IDF. It gives every word a weight. TF is the count of the word, divided by all
> words in the question. IDF shows how rare the word is in all our questions. Then we multiply TF and IDF.
> So a rare word like 'quickly' gets a big weight, and a common word like 'how' gets a small one.
>
> My second feature is cosine similarity. It compares the word weights of two questions. We multiply the
> weights of the shared words and add them up. Then we divide by the lengths of the two weight lists.
> A high score means they use almost the same important words.
>
> My third feature is ranking. I mix my word score with Fizza's letter score, and the best match comes
> first. If the final score reaches our limit, the app says it is a duplicate.
>
> I also show the evidence: the shared words, their weights and the scores.
>
> Then I did the evaluation on unseen test cases. I compared our method with simple exact matching,
> using the F1 score. Our method was much better."

## 4. Extra features

> "We also added some extras. The first is the Compare page. You type your question and two other
> questions, and it shows which one is closer to yours. For example, 'reset my password' is closer to
> 'change my password' than to 'reset my router'.
>
> The second is the Step by step page. It shows how the app gets its answer, from cleaning the words, to
> the word weights, to the final score. So anyone can see and check our calculation.
>
> We also have spelling help, History, Saved answers, Settings and a login. Everything is saved in SQLite,
> so it is still there after a restart."

## 5. Ending

> "We used AI help, and wrote it down in our AI_USE file. Thank you."
