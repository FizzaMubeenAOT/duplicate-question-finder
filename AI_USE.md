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

## 2026-12-17 — Rabbania — tfidf step 1: tokenise
- What we asked AI: Explain my part of the project (TF-IDF, cosine, ranking, evaluation), then
  write tokenise() in src/tfidf.py, explain it line by line, and start docs/explain_tfidf.md.
- Files changed: src/tfidf.py, docs/explain_tfidf.md, AI_USE.md

- How we verified: Ran the check command in VS Code. tokenise("Reset my Password!")
  printed ['reset', 'my', 'password']. Only spaces and "?!?" both gave [] with no crash.
  I also tried "How do I LEARN Python?" and got ['how', 'do', 'i', 'learn', 'python'].

## 2026-12-17 — Rabbania — tfidf step 2: compute_idf
- What we asked AI: Write compute_idf() in src/tfidf.py, explain it line by line, test it on a tiny
  example and on the real Quora data, and add step 2 to docs/explain_tfidf.md.
- Files changed: src/tfidf.py, docs/explain_tfidf.md, AI_USE.md

- How we verified: Ran the check command in VS Code with "reset my password",
  "change my password" and "reset my router". "my" got 1.0 (in every question),
  "change" and "router" got 1.69 (the rarest). Then I added "forgot my password"
  as a 4th question: "password" went down to 1.22 and "reset" went up to 1.51.

## 2026-12-17 — Rabbania — tfidf step 3: term_frequency
- What we asked AI: Write term_frequency() in src/tfidf.py, explain it line by line, test it on
  examples and edge cases, and add step 3 to docs/explain_tfidf.md.
- Files changed: src/tfidf.py, docs/explain_tfidf.md, AI_USE.md

- How we verified: Ran the check command. "reset my password" gave 0.333 for each word.
  Then I tried "help help help me": I guessed help = 3/4 = 0.75 and me = 0.25, and the
  output matched. "?!?" gave {} with no crash.

## 2026-12-17 — Rabbania — tfidf step 4: tfidf_vector
- What we asked AI: Write tfidf_vector() in src/tfidf.py (TF x IDF, skipping unknown words),
  explain it line by line, test it on examples and edge cases, and add step 4 to docs/explain_tfidf.md.
- Files changed: src/tfidf.py, docs/explain_tfidf.md, AI_USE.md
- How we verified: Ran the check command. "reset my password" gave reset 0.429,
  my 0.333, password 0.429. "pizza pasta" gave {} with no crash. Then I tried
  "How to reset my laptop password?": how, to and laptop were skipped (unknown words),
  and reset, my, password got 0.215, 0.167, 0.215 because TF is now 1/6.

## 2026-12-17 — Rabbania — ranker step 1: cosine_similarity
- What we asked AI: Write vector_length() and cosine_similarity() in src/ranker.py, explain them
  line by line, test them on a tiny example, edge cases and the real Quora IDF, and start
  docs/explain_ranker.md.
- Files changed: src/ranker.py, docs/explain_ranker.md, AI_USE.md

- How we verified: Ran the check command. "reset my password" vs "change my password"
  gave 0.544, a question vs itself gave 1.0, and vs an empty vector gave 0.0 (no crash).
  Then I tried "change my router": I guessed lower, and got 0.185 (only "my" is shared).
  "reset password" gave 0.877 (higher, both heavy words shared).

## 2026-12-17 — Rabbania — ranker step 2: rank_candidates
- What we asked AI: Write rank_candidates() (and the small helper score_of) in src/ranker.py,
  explain them line by line, test them on examples and edge cases, and add step 2 to
  docs/explain_ranker.md.
- Files changed: src/ranker.py, docs/explain_ranker.md, AI_USE.md

- How we verified: Ran the check command. For "reset my password", "reset password"
  was ranked 1st (0.868) and "how to cook rice" last (0.0). Then I changed the question
  to "how to cook": now "how to cook rice" was 1st (0.866) and the others got 0.0.

## 2026-12-20 — Rabbania — ranker step 3: threshold decision
- What we asked AI: Add DEFAULT_THRESHOLD (0.5, a starting guess to tune after the test cases
  are committed), is_duplicate() and apply_threshold() to src/ranker.py, explain them line by line,
  test them on examples and edge cases, and add step 3 to docs/explain_ranker.md.
- Files changed: src/ranker.py, docs/explain_ranker.md, AI_USE.md

- How we verified: Ran the check command with threshold 0.5: "reset password",
  "change my password" and "reset my router" were True, "how to cook rice" was False.
  Then I tried 0.7: I guessed 1 True, and only "reset password" (0.868) was True.
  A higher threshold fixed "reset my router" but also missed "change my password".

## 2026-12-20 — Rabbania — ranker step 4: evidence
- What we asked AI: Write find_unknown_words(), find_shared_words() (with helper product_of) and
  build_evidence() in src/ranker.py, explain them line by line, test them on tiny data, edge cases
  and the real Quora IDF, and add step 4 to docs/explain_ranker.md.
- Files changed: src/ranker.py, docs/explain_ranker.md, AI_USE.md

- How we verified: Ran the check command. "reset my wifi password" vs "change my password"
  gave score 0.562, duplicate True, unknown words ['wifi']. Shared words: password 0.34
  and my 0.223, which add up to the score. Then I changed the candidate to "reset my router":
  now "reset" was at the top with 0.34 and the score was the same 0.562, which shows the
  "reset vs change" problem.

## 2026-12-20 — Rabbania — ranker step 5: fix with trigram score mixing
- What we asked AI: Fix the "reset my password" vs "reset my router" near-tie. AI tested three
  allowed fixes on the real data (remove common words, synonym list, mix with trigram score);
  we chose the trigram mix. AI added TFIDF_WEIGHT and final_score() and an optional trigram
  score input to rank_candidates() and build_evidence() in src/ranker.py, and added step 5 to
  docs/explain_ranker.md. After Fizza finished her trigram index, AI changed the examples and
  notes to use her "overlap" score from find_candidates (2 x shared / (a + b)) as the trigram score.
- Files changed: src/ranker.py, docs/explain_ranker.md, AI_USE.md

- How we verified: Ran the new check command with overlap scores {2: 0.645, 3: 0.5}.
  With TF-IDF only, "change my password" and "reset my router" both scored 0.562 (a tie).
  With the trigram overlap, "change my password" scored 0.604 and "reset my router" 0.531,
  so "change my password" is now clearly ranked first. Both are still True at threshold 0.5,
  so the threshold must be tuned during evaluation. I also counted trigrams by hand:
  "cat" vs "cats" = 1 shared / 2 all = 0.5, and "my cat" vs "my cats" = 4/5 = 0.8.

## 2026-12-21 — Rabbania — app panel: Step 2 score and rank
- What we asked AI: Add my panel to app.py under Fizza's candidate panel: load_idf() (cached IDF
  for all questions in the database), show_ranking_panel() (scores, ranks and decides for all
  candidates, using Fizza's overlap as the trigram score) and show_word_evidence() (shared words
  with TF-IDF weights, the final-score sum and the decision). Checked that Fizza's 63 tests still
  pass, and added step 6 to docs/explain_ranker.md.
- Files changed: app.py, docs/explain_ranker.md, AI_USE.md

- How we verified: Ran the app and searched "reset my password": Step 2 showed 16 of 500
  candidates as duplicates, rank 1 "How do I reset my email password?" with final score 0.714.
  The evidence showed reset 0.415 + password 0.303 + my 0.087 = 0.805 (the cosine).
  "reset my passwrdz" showed "We skipped these words ... passwrdz" and did not crash.
  My own question "How can I learn Python quickly?" ranked "How can I learn German quickly?"
  as a duplicate (0.707), which is a mistake to write about in results.md.

## 2026-12-21 — Rabbania — pytest tests for tfidf, ranker and my app panel
- What we asked AI: Write pytest tests for src/tfidf.py, src/ranker.py and my panel in app.py
  (normal inputs, edge cases, and the "reset vs change" acceptance check using Fizza's real
  find_candidates), explain them, and write docs/explain_tests_rabbania.md.
- Files changed: tests/test_tfidf.py, tests/test_ranker.py, tests/test_ranking_panel.py,
  docs/explain_tests_rabbania.md, AI_USE.md

- How we verified: Ran my 3 test files: 46 passed. Ran all tests: 109 passed
  (63 of Fizza's + 46 of mine). Then I changed >= to > in is_duplicate on purpose:
  2 tests failed (test_is_duplicate_with_threshold_half with 0.5 and 0.4999999999999999,
  "assert False is True"). I changed it back to >= and all tests passed again.

## 2026-12-21 — Rabbania — evaluate step 1: baseline vs our method (P/R/F1)
- What we asked AI: Write eval/evaluate.py (load the 56 test cases, exact-match baseline, TF-IDF
  only, TF-IDF + trigram, counts, precision, recall, F1, list of mistakes), tests in
  tests/test_evaluate.py, and docs/explain_evaluate.md. Threshold is still the untuned 0.5.
- Files changed: eval/evaluate.py, tests/test_evaluate.py, docs/explain_evaluate.md, AI_USE.md

- How we verified: Ran python -m eval.evaluate on the 56 test cases (threshold 0.5, not
  tuned): exact match F1 0.000 (it found no duplicates), TF-IDF only F1 0.704, TF-IDF +
  trigram F1 0.627. I checked TF-IDF only by hand: precision 19/26 = 0.731, recall
  19/28 = 0.679. I read the mistakes, e.g. case 41 (Jamaica vs Canada / Australia) was
  called a duplicate because only one word differs. Ran pytest: 118 passed.

## 2026-12-21 — Rabbania — evaluate step 2: tuning on other labelled pairs
- What we asked AI: Tune the threshold and TFIDF_WEIGHT without using the test cases. AI wrote
  eval/tune.py (2000 balanced labelled pairs from questions.csv, none using a test-case question by
  id or text, fixed seed 8; tries every weight 0.0-1.0 and threshold 0.20-0.95, keeps the best F1)
  and tests/test_tune.py. Tuning chose TFIDF_WEIGHT 0.3 and threshold 0.40 (F1 0.761); TF-IDF only
  got threshold 0.32. We set these in src/ranker.py and eval/evaluate.py, then ran the 56 test cases
  once: TF-IDF only F1 0.740, ours F1 0.719, baseline 0.000. Updated docs/explain_evaluate.md and
  notes in docs/explain_ranker.md, and one test in tests/test_ranker.py for the new default weight.
- Files changed: eval/tune.py, eval/evaluate.py, src/ranker.py, tests/test_tune.py,
  tests/test_ranker.py, docs/explain_evaluate.md, docs/explain_ranker.md, AI_USE.md

- How we verified: Ran python -m eval.tune: it used 2000 pairs (1000 duplicates), none from
  the test cases. Best setting: TFIDF_WEIGHT 0.3 with threshold 0.40 (F1 0.761); TF-IDF only
  was best at 0.32 (F1 0.738). Then ran python -m eval.evaluate once: baseline F1 0.000,
  TF-IDF only 0.740, ours 0.719 (precision 0.639 vs 0.600). I checked ours by hand:
  precision 23/36 = 0.639, recall 23/28 = 0.821. Ran pytest: 123 passed.

## 2026-12-21 — Rabbania — evaluate step 3: eval/results.md
- What we asked AI: Write eval/results.md: the setup, baseline vs our method scores (with TF-IDF
  only for comparison), two mistakes with their evidence and why (case 41 Jamaica/Canada/Australia,
  case 3 hack/read WhatsApp), the improvement we tried (trigram mix, with honest numbers), and one
  improvement we propose (a penalty for rare words that are not shared).
- Files changed: eval/results.md, AI_USE.md

- How we verified: Read eval/results.md and checked the scores match python -m eval.evaluate
  (baseline 0.000, TF-IDF only 0.740, ours 0.719). Tested mistake 1 in the app with the
  Jamaica/Canada question: it called "Turkey ... Japan" a duplicate (0.421) and the evidence
  shows only shared words (government, does, one), not the country names.

## 2026-12-21 — Rabbania — README step 1: setup on a fresh computer
- What we asked AI: Add a "Setup on a fresh computer" section to README.md (Python 3.11+, git clone,
  make and turn on .venv, pip install -r requirements.txt, check with pytest), and change the app
  command to python -m streamlit run app.py. Fizza's sections were not changed otherwise.
  AI tested the steps in a fresh copy: 123 tests passed without the data; then import, evaluate
  and the app also worked there.
- Files changed: README.md, AI_USE.md

- How we verified: Read the new setup section in VS Code preview (Ctrl+Shift+V); the steps
  are clear and in the right order. Ran python -m pytest: 123 passed. Ran the new command
  python -m streamlit run app.py and the app started at http://localhost:8501.

## 2026-12-21 — Rabbania — README step 2: evaluation section
- What we asked AI: Add an "Evaluation" section to README.md: the command python -m eval.evaluate,
  the results table (baseline, TF-IDF only, our method), how the settings were tuned with
  python -m eval.tune on other labelled pairs, and links to eval/results.md and
  docs/explain_evaluate.md. AI ran both commands and the numbers match the table.
- Files changed: README.md, AI_USE.md

- How we verified: Read the evaluation section in the preview; the results.md link opens. Ran python -m eval.evaluate: the numbers match the README table (0.000, 0.740, 0.719).

## 2026-12-21 — Rabbania — README step 3: team, how it works, project layout
- What we asked AI: Add three sections at the top of README.md: Team (names, roll numbers,
  contributions), How it works (trigram index, TF-IDF + cosine, final score, threshold, evidence,
  and the "reset my password" acceptance check with real numbers), and Project layout (what each
  file does). Fizza's sections were not changed.
- Files changed: README.md, AI_USE.md

- How we verified: Read the new sections in the preview; names, roll numbers and file list are correct. Checked the acceptance numbers match docs/explain_ranker.md (0.621 vs 0.520). Ran python -m pytest: 123 passed.

## 2026-12-21 — Rabbania — save evaluation results in SQLite
- What we asked AI: Save the evaluation results in SQLite so they survive a restart (teacher's
  rule 3). AI added the evaluation_results table and save_evaluation / load_evaluation to
  src/db.py (shared; Fizza's tables and functions not changed), make_result and
  save_results_to_database to eval/evaluate.py, and a sidebar box "Evaluation results (saved in
  the database)" to app.py (shared). New tests in tests/test_save_results.py (7 tests, including
  close-and-reopen). Updated README (test count, db tables, evaluation note) and
  docs/explain_evaluate.md (Step 3). All 130 tests pass.
- Files changed: src/db.py, eval/evaluate.py, app.py, tests/test_save_results.py, README.md,
  docs/explain_evaluate.md, AI_USE.md

- How we verified: Ran python -m eval.evaluate: it printed "Saved to data\questions.db
  (table evaluation_results)". Opened the app: the sidebar box showed the 3 methods
  (F1 0.740, 0.719, 0.000). Stopped the app with Ctrl+C and started it again: the results
  were still there. Ran python -m pytest: 130 passed.

## 2026-12-26 — Rabbania & Fizza — Extra: redesign of the app 
- What we asked AI: Make the app nicer and easier to use. We chose the pink look, the pages and
  their names, and AI wrote the code: side panel, Compare, Step by step, "Did you mean...?",
  History, Saved, Right / Wrong buttons, Settings and Log in. The scoring, the threshold and the
  test cases did not change.
- Files changed: app.py, style.css, logo.svg, .streamlit/config.toml, src/db.py, src/ranker.py,
  src/library.py, src/login.py, src/settings.py, src/spelling.py, eval/evaluate.py, eval/tune.py,
  eval/results.md, tests/, docs/, README.md

- How we verified: AI ran these checks for us on 2026-12-27. python -m pytest: 323 passed. The app
  started with the Log in page. "How can I lose weihgt fastt?" scored 0.745, and 0.919 after a
  click on the suggestion. After a restart and a new login, both searches were still in History.

## 2026-12-21 — Fizza — Check Rabbania's work, pull latest main, re-run evaluation
- What we asked AI: Summarise what Rabbania pushed to GitHub and how much of the project is
  done; pull the latest main onto my laptop. AI ran all tests on GitHub's main (130 passed)
  and checked that no forbidden libraries are used.
- Files changed: none (only git pull)
- How we verified: Ran the app and searched "reset my password": Step 1 showed 15 pieces,
  16,891 matches, 500 candidates. Ran python -m eval.evaluate on my laptop: F1 0.000
  (exact match), 0.740 (TF-IDF only), 0.719 (ours), the same as eval/results.md, and it
  printed "Saved to data\questions.db".

## 2026-12-27 — Fizza & Rabbania — Team demo video (with captions)
- What we asked AI: Make the team demonstration video of our app running. AI wrote the captions
  script (we read it first) and a small robot that runs our real app in a browser and records the
  screen, then added the captions. The first version had an AI voice-over; we asked AI to remove it
  because it sounded fake, and to make the video shorter (now 3 min 29 s, no sound). We also asked
  AI to add a "Who built what" card and to name the builder in the captions. Every number in
  the video comes from our real app and database. Our two webcam videos are recorded by us and
  are not made by AI.
- Files changed: video/demo_script.md, video/cards.html, video/make_captions.py, video/record.js,
  video/build.js, video/README.md, .gitignore (the video tools and the finished video are not in Git)
- How we verified: Fizza watched the first version and asked for changes (no voice, faster, and who
  built what). AI ran these checks for us: it looked at pictures from the finished video (1920 x 1080,
  3 min 29 s), compared the numbers in the captions with the app, and ran python -m pytest: 323 passed.

## 2026-12-31 — Fizza — Script for my own video
- What we asked AI: Write a 3 to 3½ minute script for my own webcam video (presentation style,
  recorded on my phone): a short summary of the project, then my parts (data import, trigram index,
  input checks, test cases and tests), with a cue card. The numbers come from our import report,
  database and tests.
- Files changed: docs/video_script_fizza.md
- How we verified: Fizza then recorded her own video; it is 3 min 15 s long. AI ran these
  checks for us: it compared the numbers with docs/explain_trigram.md, the import report and the
  database, and counted the tests in Fizza's three test files with pytest: 54 (the script first said 36).

## 2026-12-31 — Fizza — Project report (Word)
- What we asked AI: Write a report of the whole project as a Word file, following the pattern of our
  earlier UIT assignment (cover page with logo, table of contents, purpose, numbered chapters, tables,
  references). AI took every number from our own files (README, eval/results.md, docs/explain_*.md)
  and from the database, and checked the worked examples by running our code.
- Files changed: docs/Duplicate_Question_Finder_Report.pdf (new; made from our Word file)
- How we verified: AI ran these checks for us on 2026-12-31: the import counts are the same as in the
  database, the worked examples give the same scores when our code runs (0.677, 0.615 and 0.513), and
  python -m pytest: 323 passed. It also looked at all 14 pages of the PDF.
