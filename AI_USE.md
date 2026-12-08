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
