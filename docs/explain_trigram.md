# Explain: Trigram Index (Fizza)

## What this feature does
It quickly finds **candidate** questions: questions that look similar to what the user typed.
Checking all 50,000 questions carefully would be slow, so this makes a shortlist first.
Rabbania's part then scores only the shortlist.

## Main functions
| Function | File | What it does |
|---|---|---|
| `make_trigrams(text)` | `src/trigram_index.py` | splits one text into 3-character pieces |
| `build_index(questions)` | `src/trigram_index.py` | makes the list: piece -> which questions contain it |
| `count_pieces(index)` | `src/trigram_index.py` | how many pieces each question has |
| `find_candidates(text, index, piece_counts)` | `src/trigram_index.py` | finds the shortlist for the user's text |
| `shared_trigrams(text_a, text_b)` | `src/trigram_index.py` | the pieces that are in both texts (evidence) |
| `input_problem(text)` | `src/trigram_index.py` | a friendly message if we cannot search for the text |
| `show_candidate_panel(...)`, `show_evidence(...)` | `app.py` | draw Fizza's panel on the web page |

---

## Step 1: `make_trigrams`

### What it does, in 3 small steps
1. **Clean the text** with `normalise_text` (lowercase, tidy spaces).
2. **Turn punctuation into spaces**, so `"password?"` and `"password"` give the same pieces.
3. **Slide a 3-character window** over the text, one step at a time. Keep each piece only once.

A space counts as a character. Below, `_` means a space.

### Worked example (good for the video)
Input: `"My pass?"` -> cleaned: `"my pass"` (7 characters)

| Window starts at | Piece |
|---|---|
| 0 | `my_` |
| 1 | `y_p` |
| 2 | `_pa` |
| 3 | `pas` |
| 4 | `ass` |

7 characters give 7 - 2 = **5** pieces.

### The demo sentences
`"reset my password"` gives 15 pieces:
`res ese set et_ t_m _my my_ y_p _pa pas ass ssw swo wor ord`

| Compared with | Shared pieces | How many |
|---|---|---|
| `"change my password"` | `_my my_ y_p _pa pas ass ssw swo wor ord` | **10** |
| `"reset my router"` | `res ese set et_ t_m _my my_` | **7** |
| `"reset my pasword"` (typo) | all except `ass` and `ssw` | **13** |

The last row shows why pieces are useful: a typo still matches very well.

### Edge cases
| Input | Output | Why |
|---|---|---|
| `""`, `"   "`, `"?!.."`, empty cell | `[]` | no letters or digits are left |
| `"hi"` | `[]` | only 2 characters, and a piece needs 3 |
| `"C++"` | `[]` | `+` is punctuation, so only `"c"` is left |
| `"cat"` | `["cat"]` | exactly 3 characters give 1 piece |
| `"banana"` | `["ban", "ana", "nan"]` | `ana` appears twice but is kept once |

An empty list never crashes the program. The app will show a friendly message for it.

### On our real data
Our 50,000 questions have about 53 different pieces each, on average, and 10,988 different
pieces in total. Only 1 question (`"HH"`) is too short to have any.

---

## Step 2: `build_index`

### What is an inverted index?
It is like the index at the back of a textbook. You look up a word and it tells you the pages.
Here we look up a **trigram** and it tells us the **question ids**.

Normal way: question -> its pieces. Inverted (turned around): piece -> its questions.

### What it does, in 3 small steps
1. Start with an empty dictionary.
2. For each question, get its pieces with `make_trigrams`.
3. For each piece, add the question's id to that piece's list.

### Worked example (good for the video)
Question 1 = `"my cat"`, question 2 = `"my car"` (`_` means a space)

| Piece | Question ids |
|---|---|
| `my_` | 1, 2 |
| `y_c` | 1, 2 |
| `_ca` | 1, 2 |
| `cat` | 1 |
| `car` | 2 |

### Why it is fast
To find questions with `ssw`, we do not read 50,000 questions. We look up `index["ssw"]`
and get the 171 ids straight away.

### On our real data
| Number | Value |
|---|---|
| questions | 50,000 |
| different pieces in the index | 10,988 |
| ids stored in all the lists together | 2,641,133 |
| time to build | about 2 seconds |

| Piece | How many questions | What it tells us |
|---|---|---|
| `ssw` | 171 | rare, so very helpful (it is in "password") |
| `rou` | 886 | quite rare ("router", "group") |
| `_th` | 24,153 | very common, so not very helpful ("the", "that") |

### Why we do not save the index in SQLite
The 50,000 questions are saved in SQLite. The index is made from them in about 2 seconds
when the app starts, so nothing is lost after a restart.

### Edge cases
| Situation | What happens |
|---|---|
| no questions | empty index `{}` |
| a question that is too short (`"hi"`) | it has no pieces, so it is not in the index |
| a piece appears twice in one question (`"banana"`) | the question id is listed once |

---

## Step 3: `find_candidates` (and its helper `count_pieces`)

### What it does, in 4 small steps
1. Cut the user's text into pieces with `make_trigrams`.
2. Look up each piece in the index. Every question on that list gets **1 point**.
3. Turn the points into an **overlap** from 0 to 1.
4. Sort, best first, and keep the top **500** (`MAX_CANDIDATES`).

It also tells us `total_matches`: how many questions share at least one piece.

### The overlap formula
```
overlap = 2 x shared pieces / (pieces in the user's text + pieces in the question)
```
1 means exactly the same pieces. 0 means nothing in common.
`count_pieces` gives us the number of pieces in each question.

### Worked example (good for the video)
The user types `"reset my password"` (15 pieces).

| Question | Its pieces | Shared | Overlap |
|---|---|---|---|
| `"change my password"` | 16 | 10 | 2 x 10 / (15 + 16) = **0.65** |
| `"reset my router"` | 13 | 7 | 2 x 7 / (15 + 13) = **0.50** |

### Why we do not just count shared pieces
A long question has many pieces, so it shares some with everything. When we only counted,
the first result for "reset my router" was a 573-piece story about a marriage!
Dividing by the length makes it fair.

We tested both ways on 500 labelled duplicate pairs from our index (NOT the 60 hidden ones).
How often was the true duplicate on the shortlist?

| Shortlist size | Only counting | With overlap |
|---|---|---|
| 100 | 81.0% | 87.8% |
| 200 | 85.8% | 91.6% |
| 500 | 90.2% | **95.4%** |

On a second group of 500 pairs, the final function found 97.4%.

### On our real data
For `"reset my password"`: 16,891 questions share at least one piece, and we keep the best 500.
The first one is "How do I reset my email password?" (14 shared, overlap 0.62).
One search takes about 0.1 to 0.3 seconds.

### Important: overlap is NOT the final score
It only picks the shortlist. The TF-IDF + cosine score decides what is a duplicate.

### Edge cases
| Situation | What happens |
|---|---|
| empty, only spaces, only punctuation, or under 3 characters | empty list and 0 |
| pieces we have never seen (`"zzzqqq"`) | empty list and 0 |
| two questions with the same overlap | the smaller `question_id` comes first |

### A limit of this method
If two questions mean the same but use very different words, they share few pieces.
Then the true duplicate can miss the shortlist (about 3 to 5 times in 100 in our tests).

---

## Step 4: Fizza's panel in `app.py`

### What the user sees
1. A box to type a question, and a **Search** button.
2. The question cut into pieces (`make_trigrams`).
3. Three numbers: questions in the index, questions that share at least 1 piece,
   and candidates on the shortlist.
4. A table with the top 10 candidates, their shared pieces and overlap (`find_candidates`).
5. **Evidence:** pick one candidate to see the shared pieces (`shared_trigrams`)
   and the overlap calculation.

### Worked example (good for the video)
Type `reset my password`:

| On the screen | Value |
|---|---|
| pieces | 15 |
| Questions in the index | 50,000 |
| Share at least 1 piece | 16,891 |
| Candidates (shortlist) | 500 |
| first candidate | "How do I reset my email password?" |
| its overlap | 2 x 14 / (15 + 30) = **0.62** |

### Why the first search is slower
When the app starts, it loads 50,000 questions and builds the index (a few seconds).
`@st.cache_resource` makes Streamlit remember it, so later searches are fast.
If you run the import again, restart the app to see the new data.

### Edge cases
| The user types | Message |
|---|---|
| nothing, or only spaces | "Please type a question first." |
| `?!..` | "I only see punctuation. Please type a question with some words." |
| `hi` | "That is too short. Please type at least 3 letters or numbers." |
| `zzzqqq` | "No question in our data shares any piece with yours. Try other words." |
| *(the import was never run)* | tells the user to run `python -m src.import_data` |
