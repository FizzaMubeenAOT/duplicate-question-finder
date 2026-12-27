# Explain: History, Saved, and the Right / Wrong buttons

Files: `src/library.py` (Rabbania), the tables in `src/db.py`, and the pages in `app.py`.

## What it does
- **History:** every search that gets an answer is saved. A click on a question searches it again.
- **Saved:** the user clicks **Save** under an answer to keep it.
- **Right / Wrong:** the user says if the answer was good.

Everything is in SQLite, so it is still there after a restart. It **never changes a score or the
threshold**. If the app learned from these clicks, our F1 results would not be fair any more.

## The tables

| Table | One row is | Only one row for each |
|---|---|---|
| `history` | one searched question | question |
| `saved_results` | one saved answer | question + best match |
| `feedback` | "right" or "wrong" | question + best match |

Every row also has a `user_name`, so everyone sees only their own rows. Without a login it is
"guest" (see `docs/explain_login.md`).

## The functions

| Function | File | What it does |
|---|---|---|
| `add_to_history`, `load_history`, `remove_from_history`, `delete_history` | `src/library.py` | save, read, remove one, delete all |
| `save_result`, `load_saved`, `remove_saved` | `src/library.py` | the same for saved answers |
| `set_feedback`, `load_feedback` | `src/library.py` | save and read right / wrong |
| `day_name(time)` | `src/library.py` | "Today", "Yesterday" or the date |
| `remember_search(...)` | `app.py` | adds a new search to the history |
| `show_answer_buttons(...)` | `app.py` | draws Save, Right and Wrong |
| `show_history_page()`, `show_saved_page()` | `app.py` | draw the two pages |
| `use_database(function, ...)` | `app.py` | opens the database, runs one function, closes it |

## Worked example: search "How can I travel from Turkey to Japan?" and click Wrong
1. The best match is "How can I travel time?" with the score 0.528.
2. `remember_search` sees a new question, so `add_to_history` saves this row:
   `guest | How can I travel from Turkey to Japan? | How can I travel time? | 0.528 | 1 | time`
   (1 means duplicate.)
3. The user clicks **Wrong**. `set_feedback` saves:
   `guest | How can I travel from Turkey to Japan? | How can I travel time? | wrong | time`
4. The History page shows the search with "(you said: wrong)".

### Why does one search not get saved many times?
Streamlit runs the whole page again after **every** click. So `remember_search` remembers the last
question. If the question is the same, it does nothing.

## Edge cases

| Situation | What happens |
|---|---|
| The same question is searched again later | it moves to the top. It is never there twice |
| Empty text, only punctuation, or all words unknown | there is no answer, so nothing is saved |
| The user clicks Right, and then Wrong | Wrong replaces Right |
| The user clicks the same button again | it is taken back |
| "Delete my history" | the app asks first. Saved answers stay |
| History is turned off in Settings | new searches are not saved |
| More than 50 searches | the page shows the newest 50 |
| The questions are imported again | the history and the saved answers stay |
