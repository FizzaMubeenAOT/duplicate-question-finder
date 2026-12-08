# CLAUDE.md — CIC-401 NLP Assignment, Group 8: Duplicate Question Finder

Read this whole file before doing anything. These are the teacher's rules. Follow them exactly.

## Who we are
- Fizza Mubeen Siddiqui (23SP-070-CS)
- Rabbania Akhter (23SP-064-CS)
- We are NOT experienced programmers. You will write most of the code, so you must also TEACH us.
- Talk to us in simple, easy English. Short sentences. No jargon without explaining it.

## What we are building
A small web app. A user types a question. The app finds questions in our dataset that mean the same thing,
ranks them, says which ones are duplicates, and shows the evidence behind every answer.

Two NLP methods (both REQUIRED):
1. **Character trigram index** — split text into 3-character pieces, build an inverted index
   (trigram -> list of question IDs), and use it to find CANDIDATE questions quickly.
2. **TF-IDF + cosine similarity** — score each candidate against the user's question and rank them.
   A pair whose score is at or above our threshold is called a duplicate.

Acceptance check (must work in the demo):
"reset my password" should score HIGH with "change my password" and LOWER with "reset my router".
Show the shared evidence for both.

## HARD RULES from the teacher (never break these)
1. Write the trigram index and TF-IDF/cosine BY HAND in plain Python (`collections`, `math`, `re` are fine).
   - FORBIDDEN for these two methods: scikit-learn (TfidfVectorizer, cosine_similarity, NearestNeighbors),
     gensim, rapidfuzz, fuzzywuzzy, nltk similarity tools, Whoosh, Elasticsearch, FAISS, sentence-transformers,
     any pretrained model, any AI/LLM API.
   - Allowed: Python standard library, pandas (only for loading CSV), SQLite, Streamlit, pytest.
2. Dataset from Kaggle with at least 20,000 usable text records AFTER removing blanks and exact duplicates.
   - Keep the original record ID and the original text (never overwrite the original text;
     store a separate cleaned/normalised column).
   - Print and save: rows read, rows accepted, rows skipped (and why: blank / exact duplicate).
   - README must have: dataset URL, version, license, field names, and the exact import command.
3. Save processed data and results in SQLite so they survive an app restart.
4. Never crash on: empty input, only spaces, only punctuation, text shorter than 3 characters,
   words not in our vocabulary. Show a clear, friendly message instead.
5. Always show EVIDENCE in the app: shared trigrams, number of candidates, shared words with their
   TF-IDF weights, the cosine score, and whether it crossed the threshold.
6. Evaluation:
   - `eval/test_cases.csv` = at least 30 UNSEEN cases with expected answers, created and committed
     BEFORE we tune the threshold. Take them from labelled pairs that are NOT loaded into the index.
     Do not change this file after tuning starts.
   - Baseline = exact matching (after lowercase + strip). Compare our method vs baseline using F1
     on the same 30 cases. Also report precision and recall.
   - Save results to `eval/results.md`: both scores, two mistakes our method made (with why),
     and one concrete improvement we tried or propose.
7. At least 8 automated pytest tests covering: normal inputs, edge cases, and persistence (data still
   there after reopening the database).
8. The app must run on a fresh machine using only the README steps.

## Tech stack
- Python 3.11+, Streamlit for the UI, SQLite (via `sqlite3`) for storage, pytest for tests.
- Keep `requirements.txt` small and pinned.
- Kaggle data goes in `data/` and is NEVER committed (make sure `data/` and `*.db` are in .gitignore).

## Folder layout and ownership
```
app.py                 shared   Streamlit app (Fizza's panel + Rabbania's panel)
src/db.py              shared   SQLite helpers
src/import_data.py     FIZZA    load Kaggle CSV, clean, count accepted/skipped, save to DB
src/trigram_index.py   FIZZA    make trigrams, build inverted index, find candidates
src/tfidf.py           RABBANIA tokenise, IDF, TF-IDF vectors
src/ranker.py          RABBANIA cosine similarity, ranking, threshold decision, evidence
eval/test_cases.csv    both     30+ unseen cases (made BEFORE tuning)
eval/evaluate.py       RABBANIA our method vs exact-match baseline, F1
tests/                 both     Fizza: tests for import + trigram; Rabbania: tests for tfidf + ranker
docs/explain_*.md      both     plain-English explanation of each feature for our videos
README.md, AI_USE.md   both
```
Only change files that belong to the person you are working with, unless they ask. Ask
"Am I working with Fizza or Rabbania today?" at the start of a session if it is not clear.

## How you must work with us
1. Work in SMALL steps. One function or one small feature at a time. Show the plan first, then wait.
2. Code style: simple and readable over clever. Short functions. Clear names. A comment above every
   function in simple English saying what goes in, what comes out, and one tiny example.
3. After writing a function, explain it to us line by line in easy English, then give us ONE tiny
   example input and the intermediate values (e.g. the trigram list, the TF-IDF weights) so we can
   explain it in our video.
4. Give us a command to run so we can check it ourselves, and tell us what we should see.
5. Add or update `docs/explain_<feature>.md` with: what the feature does, the main function names,
   a worked example with intermediate values, and one edge case. This is our video script helper.
6. After each task, add an entry to `AI_USE.md` in this format, and leave "How we verified" for us
   to fill in after we run the check:
   ```
   ## <date> — <member name> — <task>
   - What we asked AI:
   - Files changed:
   - How we verified: (we fill this in)
   ```
7. Do not commit or push for us unless we ask. When we ask, use a clear commit message.
8. If something we ask would break a teacher rule above, STOP and tell us why, then suggest the allowed way.

## Video demo reminder (each member, 4–6 minutes, webcam on, screen visible)
State name, roll number and contribution -> run own feature on a NEW example -> open own function and
follow the input through it -> show how an intermediate value leads to the result on screen ->
change input to an edge case and explain what happens.

## Deadline
Thursday 31 December 2026, 11:59 PM PKT. One email per team to mujaved@uitu.edu.pk.
Subject: CIC-401 NLP Assignment | Duplicate Question Finder | 23SP-064-CS, 23SP-070-CS
