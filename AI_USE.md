# AI Use Log

Every time we use AI help, we add an entry here.

## 2026-12-08 — Fizza — Project skeleton, requirements.txt, .gitignore
- What we asked AI: Read CLAUDE.md and set up the project folders, empty starter files,
  requirements.txt and .gitignore, and explain each file.
- Files changed: app.py, requirements.txt, .gitignore, AI_USE.md, src/__init__.py, src/db.py,
  src/import_data.py, src/trigram_index.py, src/tfidf.py, src/ranker.py, eval/evaluate.py,
  tests/__init__.py, tests/conftest.py, docs/.gitkeep, data/.gitkeep
- How we verified: Created .venv and ran pip install -r requirements.txt (pandas 3.1.2,
  streamlit 1.68.0, pytest 9.2.0 installed). Ran streamlit run app.py and saw the
  "Duplicate Question Finder" page. Ran git check-ignore data/questions.csv to confirm
  the data file is ignored by Git.

## 2026-12-09 — Fizza — Choose dataset, add dataset info to README
- What we asked AI: Help pick a Kaggle dataset (Quora Question Pairs), check the downloaded
  file, and write the dataset section of the README (URL, version, license, fields).
- Files changed: README.md
- How we verified: Downloaded questions.csv (60.75 MB) from the Kaggle page and put it in
  data/. Checked on the Kaggle page: Version 2, license "subject to Quora's Terms of
  Service, allowing for non-commercial use". Compared the README dataset section with
  the Kaggle page and they match.

## 2026-12-09 — Fizza — Import step 1: normalise_text
- What we asked AI: Write normalise_text (lowercase, squeeze spaces, strip; empty cell -> "")
  and explain it with a worked example.
- Files changed: src/import_data.py, docs/explain_import.md, AI_USE.md
- How we verified: Ran normalise_text in the VS Code terminal. "  How do I   RESET my
  Password? " became 'how do i reset my password?'. Only spaces "   " became '' with
  no crash.

## 2026-12-09 — Fizza — Setup guide for Rabbania
- What we asked AI: Write a complete start-up guide for Rabbania (install, clone, branch,
  virtual environment, dataset download, how to work with Claude Code, Git, AI_USE log).
- Files changed: docs/guide_for_rabbania.md, AI_USE.md
- How we verified: Read docs/guide_for_rabbania.md from start to end, checked the repo
  link and steps match our project, and sent the file to Rabbania.

## 2026-12-09 — Fizza — Import step 2: read_pairs
- What we asked AI: Write read_pairs (load the CSV with pandas, check the file exists and has
  the 6 needed columns, friendly error otherwise) and explain it.
- Files changed: src/import_data.py, docs/explain_import.md, AI_USE.md
- How we verified: Ran the read_pairs check in VS Code terminal. It printed
  rows read: 404351 and the 6 column names (id, qid1, qid2, question1, question2, is_duplicate).

## 2026-12-14 — Fizza — Import step 3: split_holdout
- What we asked AI: Write split_holdout to keep 60 labelled pairs (30 duplicate, 30 not)
  out of the index as unseen test cases, with a fixed seed. AI found that 54 holdout texts
  were still in the index under different ids, so it also removes matches by cleaned text.
  read_pairs now returns a plain Python list (pandas only for loading).
- Files changed: src/import_data.py, docs/explain_import.md, AI_USE.md
- How we verified: Ran the split_holdout check twice. Both times it printed 60 holdout pairs
  (30 duplicates), 403866 index pairs and first holdout id 26113, so the seed works.

## 2026-12-17 — Fizza — Import step 4: collect_questions
- What we asked AI: Write collect_questions to turn the index pairs into single questions,
  skip blanks and exact duplicates (same clean text), stop at 50,000, and count everything.
  AI found that qid is not unique in this dataset (13,698 qids have two different texts),
  so each question gets our own question_id and keeps source_pair_id, source_column and
  source_qid to point back to the original file.
- Files changed: src/import_data.py, docs/explain_import.md, AI_USE.md
- How we verified: Ran the collect_questions check. It read 53821 slots, accepted 50000 and
  skipped 4 (no words) and 3817 (duplicates). These add up to 53821. The first question
  showed both the original text and the clean text.

## 2026-12-18 — Fizza — Import: "no words" skip reason + step 5 (save to SQLite)
- What we asked AI: Add a skip reason for questions with no letters or digits (has_words),
  write SQLite helpers in src/db.py (shared file: connect, create_tables, save/load for
  questions, holdout pairs and import stats), and run_import that runs all import steps,
  saves to data/questions.db and prints the report. Add the import command to the README.
- Files changed: src/import_data.py, src/db.py, docs/explain_import.md, README.md, AI_USE.md
- How we verified: Ran python -m src.import_data and saw the report (50,000 accepted). Then
  opened the database in a separate command and it still had 50000 questions and 60 holdout pairs.

## 2026-12-20 — Fizza — Import step 6: pytest tests
- What we asked AI: Write automated tests for the import and the database: normal inputs,
  edge cases and persistence. AI also broke a copy of the code in 9 ways to check that
  the tests fail when the code is wrong.
- Files changed: tests/test_import.py, docs/explain_import.md, README.md, AI_USE.md
- How we verified: Ran python -m pytest -v in the VS Code terminal. All tests passed (17 passed).

## 2026-12-20 — Fizza — Trigram index step 1: make_trigrams
- What we asked AI: Write make_trigrams by hand in plain Python (clean the text, ignore
  punctuation, slide a 3-character window, keep each piece once), with tests and video notes.
- Files changed: src/trigram_index.py, tests/test_trigram.py, docs/explain_trigram.md, AI_USE.md
- How we verified: Ran make_trigrams. "My pass?" gave 5 pieces, "hi" gave an empty list,
  and "reset my password" gave 15 pieces.

## 2026-12-20 — Fizza — Trigram index step 2: build_index
- What we asked AI: Write build_index by hand in plain Python (a dictionary: trigram -> list
  of question ids), with tests and video notes.
- Files changed: src/trigram_index.py, tests/test_trigram.py, docs/explain_trigram.md, AI_USE.md
- How we verified: Built the index from our 50,000 questions. It had 10988 pieces, and "ssw"
  was in 171 questions.

## 2026-12-21 — Fizza — Trigram index step 3: find_candidates
- What we asked AI: Write find_candidates (and a small helper, count_pieces) by hand in plain
  Python. AI compared ways to pick the shortlist on labelled pairs from the index (not the 60
  holdout pairs). Overlap worked better than only counting shared pieces, so we use overlap
  and keep the best 500.
- Files changed: src/trigram_index.py, tests/test_trigram.py, docs/explain_trigram.md, AI_USE.md
- How we verified: Searched "reset my password". 16891 questions matched and the shortlist had 500.
  The first result was "How do I reset my email password?". All 43 tests passed.

## 2026-12-21 — Fizza — Candidate panel in app.py
- What we asked AI: Build Fizza's panel (shared file app.py): search box, trigrams, number of
  candidates, top 10 table, shared trigrams as evidence, and friendly messages for bad input.
  Also two small helpers (shared_trigrams, input_problem) and tests that use the page.
- Files changed: app.py, src/trigram_index.py, tests/test_trigram.py, tests/test_app.py,
  docs/explain_trigram.md, README.md, AI_USE.md
- How we verified: Ran the app and searched "reset my password". It showed 15 pieces, 16,891
  matches and 500 candidates. Also tried an empty box, "?!..", "hi" and "zzzqqq", and each
  showed a friendly message with no crash.

## 2026-12-21 — Fizza — Unseen test cases (eval/test_cases.csv)
- What we asked AI: Make the test cases file from the holdout pairs, before the threshold is
  tuned, with a script that never overwrites it, tests and notes. After reading all 60 pairs,
  we decided to leave out 4 with sexual language (2 duplicate, 2 not), so we have 56 cases
  (28 + 28). This was decided before any tuning.
- Files changed: eval/make_test_cases.py, eval/test_cases.csv, tests/test_make_test_cases.py,
  docs/explain_test_cases.md, README.md, AI_USE.md
- How we verified: Read all 60 pairs and chose to leave out 4. The new file has 56 cases
  (28 duplicate, 28 not). Running the script again said "NOT overwritten". All 63 tests passed.
