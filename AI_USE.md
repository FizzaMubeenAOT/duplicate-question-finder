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
