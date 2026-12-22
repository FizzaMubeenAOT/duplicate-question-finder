# AI Use Log

Every time we use AI help, we add an entry here.

## 2026-12-08 — Fizza — Project skeleton, requirements.txt, .gitignore
- What we asked AI: Read CLAUDE.md and set up the project folders, empty starter files,
  requirements.txt and .gitignore, and explain each file.
- Files changed: app.py, requirements.txt, .gitignore, AI_USE.md, src/__init__.py, src/db.py,
  src/import_data.py, src/trigram_index.py, src/tfidf.py, src/ranker.py, eval/evaluate.py,
  tests/__init__.py, tests/conftest.py, docs/.gitkeep, data/.gitkeep
- How we verified: (we fill this in)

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