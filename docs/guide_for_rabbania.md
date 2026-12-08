# Start-Up Guide for Rabbania

Hi Rabbania! This guide takes you from an empty laptop to writing your first function.
Follow the parts in order. Do not skip steps.

**Project:** CIC-401 NLP Assignment, Group 8, Duplicate Question Finder
**Team:** Fizza Mubeen Siddiqui (23SP-070-CS) and Rabbania Akhter (23SP-064-CS)
**Deadline:** Thursday 31 December 2026, 11:59 PM PKT

---

## Part 1: What we are building (2-minute read)

A small web app. A user types a question. The app finds questions in our dataset
that **mean the same thing**, ranks them, and says which ones are duplicates.
It also shows the **evidence** behind every answer.

It works in two stages:

| Stage | Owner | What it does |
|---|---|---|
| 1. Trigram index | **Fizza** | Splits text into 3-letter pieces ("pas", "ass", "ssw"...) and quickly finds **candidate** questions that share many pieces. |
| 2. TF-IDF + cosine | **You** | Gives each word a weight (rare words matter more), then scores each candidate from 0 to 1. A score at or above our **threshold** means "duplicate". |

**Our dataset:** the Quora Question Pairs dataset on Kaggle (about 404,000 pairs of questions,
each labelled 1 = duplicate or 0 = not duplicate).

**The demo must show:** "reset my password" scores **high** with "change my password"
and **lower** with "reset my router".

---

## Part 2: The teacher's most important rules

The full rules are in `CLAUDE.md`. These matter most for your part:

1. **Write TF-IDF and cosine similarity BY HAND** in plain Python (`math`, `collections`, `re`).
   You are **NOT allowed** to use scikit-learn (TfidfVectorizer, cosine_similarity), gensim,
   nltk similarity tools, sentence-transformers, any pretrained model, or any AI API.
2. **Never crash** on empty input, only spaces, only punctuation, very short text,
   or words that are not in our vocabulary. Show a friendly message instead.
3. **Always show evidence:** shared words with their TF-IDF weights, the cosine score,
   and whether it crossed the threshold.
4. **Evaluation:** compare our method with an "exact match" baseline using precision,
   recall and F1 on at least 30 **unseen** test cases.
5. **At least 8 pytest tests** in total for the project (you write the ones for TF-IDF and ranker).
6. **Never commit the data file** (`data/` is already blocked by `.gitignore`).

---

## Part 3: Install the tools (one time only)

### 3.1 Python
- Download Python **3.11 or newer** from **python.org/downloads**.
- During install, **tick the box "Add python.exe to PATH"** on the first screen. This is important.
- Check it worked. Open PowerShell and run:
```powershell
python --version
```
You should see `Python 3.11.x` or higher.

### 3.2 Git
- Download from **git-scm.com/download/win** and install with the default options.
- Check:
```powershell
git --version
```
You should see something like `git version 2.x.x`.

### 3.3 GitHub account
- You need a GitHub account. Send your **GitHub username** to Fizza.
- Fizza adds you as a **collaborator**. You get an email: click **Accept invitation**.
  Without this you cannot upload (push) your work.

### 3.4 Kaggle account
- Make a free account at **kaggle.com** (needed to download the data).

### 3.5 Claude Code
- Install the Claude desktop app and open the **Code** tab (or use Claude Code in your editor).

---

## Part 4: Get the project onto your laptop

Open PowerShell and go to the folder where you keep your university work, for example:
```powershell
cd $HOME\Documents
```

### 4.1 Download (clone) the project
```powershell
git clone https://github.com/FizzaMubeenAOT/duplicate-question-finder.git
```
```powershell
cd duplicate-question-finder
```
"Clone" means: copy the whole project from GitHub to your laptop.

### 4.2 Tell Git who you are (for this project only)
Use your GitHub username, and your private GitHub email.
Find the private email at GitHub, then **Settings**, then **Emails**. It looks like
`12345678+yourname@users.noreply.github.com`. This keeps your real email hidden.
```powershell
git config user.name "YOUR-GITHUB-USERNAME"
```
```powershell
git config user.email "YOUR-NOREPLY-EMAIL"
```

### 4.3 Make your own branch
A **branch** is your own safe copy of the project. Your work stays separate from Fizza's
until you both decide to join (merge) it into `main`.
```powershell
git switch -c rabbania-tfidf
```
Check you are on it:
```powershell
git branch
```
You should see `* rabbania-tfidf` (the star shows where you are).

### 4.4 Make a virtual environment and install the libraries
A **virtual environment** (`.venv`) is a private box for this project's libraries,
so they do not mix with other projects.
```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\Activate.ps1
```
You should now see `(.venv)` at the start of the PowerShell line.

> If you see a red error saying **"running scripts is disabled on this system"**, that is a
> Windows safety setting. You do not have to change it. Instead of activating, just put
> `.venv\Scripts\python.exe` in front of commands, like this:
> `.venv\Scripts\python.exe -m pip install -r requirements.txt`

Install the 3 libraries we use (pandas, streamlit, pytest):
```powershell
pip install -r requirements.txt
```

**Every time** you open a new PowerShell window to work on the project,
go to the project folder and run `.venv\Scripts\Activate.ps1` again.

### 4.5 Download the dataset
The data is **not** on GitHub (on purpose), so you must download it yourself:
1. Sign in to Kaggle and open **kaggle.com/datasets/quora/question-pairs-dataset**
2. Click **Download**, then unzip the file.
3. Put **`questions.csv`** inside the project's **`data`** folder.

Check:
```powershell
Get-ChildItem data
```
You should see `questions.csv`, about **60.7 MB** (60,747,409 bytes).

### 4.6 Check the app runs
```powershell
streamlit run app.py
```
Your browser opens a page titled **"Duplicate Question Finder"**.
Press **Ctrl + C** in PowerShell to stop it.

If you got this far: setup is done!

---

## Part 5: The project files and who owns them

```
app.py                 shared    the web app (Fizza's panel + your panel)
src/db.py              shared    SQLite (database) helpers
src/import_data.py     Fizza     load the CSV, clean, count, save
src/trigram_index.py   Fizza     trigrams + inverted index
src/tfidf.py           YOU       split into words, IDF, TF-IDF vectors
src/ranker.py          YOU       cosine similarity, ranking, threshold, evidence
eval/evaluate.py       YOU       our method vs exact-match baseline, F1
eval/test_cases.csv    both      30+ unseen test cases
tests/                 both      you write tests for tfidf + ranker
docs/explain_*.md      both      plain-English explanation for our videos
README.md, AI_USE.md   both
```

**Only change your own files.** For shared files (`app.py`, `src/db.py`, `README.md`),
tell Fizza first.

---

## Part 6: Start working with Claude Code

1. Open the **`duplicate-question-finder`** folder in Claude Code.
2. Claude automatically reads `CLAUDE.md` (the teacher's rules).
3. Your first message can be:

> I'm Rabbania. Read CLAUDE.md. I'm on the rabbania-tfidf branch.
> Show me the plan for src/tfidf.py, one small function at a time. Start with the tokenise function.

Claude will show a plan first and wait for your OK. Then it writes **one function at a time**,
explains it line by line, gives you a tiny example with the in-between values,
and gives you a command to check it yourself.

### Suggested order for your work
1. `src/tfidf.py`
   - `tokenise(text)`: text to a list of words
   - compute IDF for each word (rare word = high weight)
   - build a TF-IDF vector for one question
2. `src/ranker.py`
   - `cosine_similarity(vector_a, vector_b)`: a score from 0 to 1
   - rank the candidates, decide "duplicate" using the threshold, collect the evidence
3. Tests for both in `tests/`
4. `eval/evaluate.py`: **wait** for this one, see below.

You can test `tfidf.py` and `ranker.py` with tiny made-up questions like
"reset my password" and "change my password". You do **not** need Fizza's code for that.

### What you must wait for
- **The test cases (`eval/test_cases.csv`):** these come from labelled pairs that Fizza's
  import keeps **out** of the index (so they are truly "unseen"). Fizza will tell you when they are ready.
- **Real questions from the database:** Fizza's import saves them in SQLite. Until then,
  use small made-up examples.

---

## Part 7: Saving and uploading your work (Git)

Do this after each finished function, **only after** you ran the check and it worked.

See what changed:
```powershell
git status
```
Add your changed files (example):
```powershell
git add src/tfidf.py docs/explain_tfidf.md AI_USE.md
```
Save a snapshot (commit) with a clear message:
```powershell
git commit -m "Add tokenise function to tfidf.py"
```
Upload your branch to GitHub (the first time):
```powershell
git push -u origin rabbania-tfidf
```
After the first time, just:
```powershell
git push
```

**Never** use `git add .` without checking `git status` first, and never commit anything in `data/`.

---

## Part 8: The AI_USE.md log (very important)

The teacher allows AI help but wants an honest record. After each task, Claude adds an entry
to `AI_USE.md` like this:

```
## 2026-12-10 — Rabbania — tfidf step 1: tokenise
- What we asked AI: Write tokenise() and explain it.
- Files changed: src/tfidf.py, docs/explain_tfidf.md, AI_USE.md
- How we verified: (we fill this in)
```

**"How we verified" is YOUR job.** Claude leaves it empty on purpose.
After you run the check command yourself, replace `(we fill this in)` with what you did and what you saw:

```
- How we verified: Ran the check command. tokenise("Reset my Password!") printed
  ['reset', 'my', 'password'], as expected. Also tried "" and got [] with no crash.
```

This proves to the teacher that **you** checked and understood the code, not only the AI.
It also helps you prepare for your video.

Always add new entries **at the bottom** of `AI_USE.md`. That way Git can easily combine
your entries with Fizza's.

---

## Part 9: Your video (4 to 6 minutes, webcam on, screen visible)

1. Say your name, roll number (23SP-064-CS) and your contribution (TF-IDF + cosine ranking + evaluation).
2. Run your feature on a **new** example (not one from the docs).
3. Open your function and follow the input through it.
4. Show how an in-between value (e.g. the TF-IDF weights) leads to the score on screen.
5. Change the input to an edge case (e.g. empty text, or a word not in the vocabulary) and explain what happens.

Your `docs/explain_tfidf.md` and `docs/explain_ranker.md` files are your script helpers.

---

## Part 10: If something goes wrong

| Problem | What to do |
|---|---|
| `python` is not recognised | Reinstall Python and tick "Add python.exe to PATH". Close and reopen PowerShell. |
| `git push` says permission denied | Check you accepted Fizza's collaborator invitation (email). |
| "running scripts is disabled" | Use `.venv\Scripts\python.exe` in front of commands (see 4.4). |
| `ModuleNotFoundError: No module named 'pandas'` | You forgot to activate `.venv`. Run `.venv\Scripts\Activate.ps1`. |
| Anything else | Copy the full error into Claude Code and ask it to explain in simple English. |
