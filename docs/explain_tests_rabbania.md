# Explaining my tests (Rabbania's part)

## What tests are
A **test** is a tiny program that runs my code with an input and **checks** the answer.
If someone changes the code later and breaks it, the test fails and tells us straight away.
The teacher asks for at least 8 tests for the project, covering normal inputs, edge cases and
persistence. Fizza's tests cover import, trigrams and persistence; mine cover TF-IDF, ranking and my app panel.

We use **pytest**. A test is a function whose name starts with `test_`, and it uses `assert`:
```python
def test_tokenise_makes_small_letters_and_drops_punctuation():
    assert tokenise("Reset my Password!") == ["reset", "my", "password"]
```
`assert` means "this must be true". If it is not, the test fails.

## My 3 test files (46 tests)

| File | Tests | What they check |
|---|---|---|
| `tests/test_tfidf.py` | 18 | `tokenise`, `compute_idf`, `term_frequency`, `tfidf_vector` |
| `tests/test_ranker.py` | 24 | cosine, `final_score`, ranking, threshold, evidence, and the "reset vs change" acceptance check |
| `tests/test_ranking_panel.py` | 4 | my panel in the real app (Streamlit's `AppTest`, no browser needed) |

(pytest counts each row of a `parametrize` table as its own test, so 46 in total.)

## Two pytest tools we use

- **`pytest.approx`**: decimal numbers have tiny rounding errors, so we check "about equal":
  `assert idf["my"] == pytest.approx(1.0)`
- **`@pytest.mark.parametrize`**: runs the same test with many inputs, like a table:
  ```python
  @pytest.mark.parametrize("text", ["", "   ", "?!?", None, 42])
  def test_tokenise_gives_empty_list_when_there_are_no_words(text):
      assert tokenise(text) == []
  ```
  This is 5 tests in one: empty, only spaces, only punctuation, `None`, and not text.

## Normal inputs (examples)
- `tokenise("Reset my Password!")` -> `['reset', 'my', 'password']`
- `term_frequency` of "my password my password reset" -> `{'my': 0.4, 'password': 0.4, 'reset': 0.2}`
- `rank_candidates` puts "reset password" (0.868) first and "how to cook rice" (0.0) last
- **Acceptance check** (`test_trigram_overlap_lifts_change_my_password_above_reset_my_router`):
  with TF-IDF only the two scores tie; with **Fizza's real `find_candidates` overlap**,
  "change my password" comes first and wins by more than 0.05.

## Edge cases (never crash)
- `tokenise` with `""`, `"   "`, `"?!?"`, `None`, `42` -> `[]`
- `compute_idf([])` -> `{}`;  `term_frequency([])` -> `{}`
- `tfidf_vector` with only unknown words, no words, or an empty IDF -> `{}`
- `cosine_similarity` with no shared words or empty vectors -> `0.0`
- `is_duplicate(0.4999999999999999, 0.5)` -> `True` (rounding effect)
- `build_evidence` with `"?!?"`, unknown words, an empty candidate, or `None` -> score 0.0, no crash
- In the app: `"reset my passwrdz"` shows "We skipped these words ...", and `"passwrdz"` shows
  "None of your words are in our dataset ..."

## How the app tests work
`AppTest` opens `app.py` without a browser. Like Fizza's `test_app.py`, my `small_database`
fixture makes a tiny database with 3 questions ("change my password", "reset my router",
"how to cook rice") so the test is fast and always gives the same answer.
Then the test types a question, clicks **Search**, and checks the tables and messages.
Fizza's table is `dataframe[0]`; my results table is `dataframe[1]` and my evidence table is `dataframe[2]`.

## Run them yourself
Only my tests:
```powershell
.venv\Scripts\python.exe -m pytest tests/test_tfidf.py tests/test_ranker.py tests/test_ranking_panel.py -v
```
All the project's tests (Fizza's + mine):
```powershell
.venv\Scripts\python.exe -m pytest
```
You should see `109 passed` (63 of Fizza's + 46 of mine).
