# Team demo video: captions script

Group 8: Duplicate Question Finder. About 3 to 3½ minutes. **No voice**: the captions explain
what is on the screen. All numbers are real: they come from our app and our database
(50,000 questions).

**How it works:** every line that starts with `>` is **one caption** on the screen. The longer the
caption, the longer it stays (see `make_captions.py`). `Seconds:` makes a scene stay at least
that long. Keep the scene headings (`## Scene ...`) and the number of captions in a scene as they
are, because the recording robot clicks at the start of each caption. After a change, make the
video again (see `video/README.md`).

---

## Scene title
**Screen:** title card with the project name, the group, our names and roll numbers.
Seconds: 5

> Assalamu Alaikum! This is the team demo of our CIC-401 NLP project.

## Scene idea
**Screen:** a card with the two methods. They appear one by one.

> Type a question. The app finds questions that mean the same thing, ranks them and shows the evidence.
> Our data: 50,000 questions from the Quora Question Pairs dataset on Kaggle.
> Method 1: a character trigram index finds candidate questions fast.
> Method 2: TF-IDF + cosine similarity scores and ranks the candidates.
> We wrote both methods by hand in plain Python.

## Scene team
**Screen:** a card "Who built what". Fizza's part appears, then Rabbania's part.

> Who built what: Fizza built the data import, the trigram index, the input checks and the test cases.
> Rabbania built TF-IDF and cosine similarity, the ranking and evidence, and the evaluation.

## Scene login
**Screen:** the Log in page. Click **Continue as guest**.

> Users can make an account, or continue as a guest.

## Scene search
**Screen:** type "How can I lose weight fast?", click Search. Then scroll to More matches.

> We search: "How can I lose weight fast?"
> Best match: "How can I lose my weight fast?" Final score: 0.919
> The black mark on the ring is our threshold, 0.40. Above it = duplicate.
> Pink words are in both questions. The purple word is only in the match.
> More matches, each with its own score.

## Scene trigrams
**Screen:** the card "From 50,000 questions to the answer", then open "Show all pieces ...".

> Evidence 1: the character trigram index (built by Fizza).
> Our question is cut into 24 pieces of 3 characters.
> 33,402 questions share a piece. The 500 closest become candidates.
> The best match shares 23 pieces, so the trigram overlap is 0.90.

## Scene tfidf
**Screen:** the card "Why this score?", then open "Show all scores and word weights".

> Evidence 2: TF-IDF (built by Rabbania). Rare words get a higher weight.
> Here "fast", "lose" and "weight" have the biggest weights.
> Cosine similarity of the weights gives the word score: 0.959
> Final score = 0.3 x word score + 0.7 x trigram overlap = 0.919
> 0.919 is at or above the threshold 0.40, so this is a duplicate.

## Scene compare
**Screen:** the Compare page: "reset my password" against "change my password" and "reset my router".

> Our acceptance check, on the Compare page:
> "reset my password" vs "change my password": 0.615 (higher)
> "reset my password" vs "reset my router": 0.513 (lower)
> The long shared word "password" gives 10 shared pieces. "reset my router" shares only 7.

## Scene steps
**Screen:** the Step by step page. Scroll through the six steps.

> Step by step follows one question through the whole method:
> clean the words, cut into pieces, find candidates, give TF-IDF weights,
> compare with the best match, and decide.

## Scene edge
**Screen:** search with an empty box, then "???", then "hi", then "xqzvk plorft".

> Bad input never crashes the app (input checks by Fizza).
> Empty box, only punctuation, or fewer than 3 letters: a clear, friendly message.
> Words that are not in our dataset: the app says so, instead of guessing.

## Scene spelling
**Screen:** click the example "How can I lose weihgt fastt?", then click "Did you mean".

> A spelling mistake? The app asks: "Did you mean ...?" (built by Rabbania)
> Before the click: 0.745. After the click: 0.919

## Scene history
**Screen:** the History page.

> Searches, saved answers and settings are stored in SQLite, so they are still there after a restart.

## Scene evaluation
**Screen:** the Evaluation page. Open "Show precision and recall".

> Fizza made 56 unseen test cases (never in the index). Rabbania wrote the evaluation.
> Baseline (exact match): F1 = 0.000
> Our method: F1 = 0.719 (precision 0.639, recall 0.821)
> We also wrote 323 automated tests, and they all pass.

## Scene end
**Screen:** closing card with our names and roll numbers.
Seconds: 5

> Thank you! Next, each of us explains the part we built.
