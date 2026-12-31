# A daily crossword that learns from play

The creator chooses eight connected entries from one day's reporting. Three fixed readers try the same grid. A score of **5 or 6** is a success. An 8 is too easy.

## Quick start

Use Python 3.12 in the repository root. The demo uses fictional news, needs no key and exercises the complete five-round training and three-day evaluation path.

~~~sh
python -m pip install -r requirements.txt
python -m unittest -v
python main.py demo
python report.py runs/demo
~~~

Inspect `runs/demo/improvement_log.json` and open `runs/demo/one_page.html`. Demo files use example.invalid and must never be submitted.

## Live experiment

Set GEMINI_API_KEY in the local environment or a private, ignored file named `.env` containing a single line `GEMINI_API_KEY=your_key_here`. Set GEMINI_MODEL in the environment to override the default gemini-3.1-flash-lite. The live run sends headlines and up to 2,400 body characters per article to Gemini. It normally makes one generation request per uncached day, subject to retries and API charges.

~~~sh
python main.py train --submit 2027-01-01
~~~

This single command runs all five training rounds. To run the entire experiment from scratch or replay cached training and continue with three held-out days, use:

~~~sh
python main.py final --submit 2027-01-01
python report.py runs/2027-01-01/final
~~~

Change the date to the actual submission date in India. For January 1 the training window is December 24-28 and the test window is December 29-31. Future news dates are rejected. Use a completed day where possible. The runner automatically invokes the supplied checker on all eight puzzles. To recheck the three final files:

~~~sh
python check_puzzle.py runs/2027-01-01/final/final/final-1.json runs/2027-01-01/final/final/final-2.json runs/2027-01-01/final/final/final-3.json
~~~

Under `runs/2027-01-01/final/` find the three puzzle files in `final/`, the five-entry `improvement_log.json`, the fitted counts in `frozen_policy.json`, paired results in `evaluation.json`, and the printable report. Print the HTML on A4 without browser headers. Inspect clues against linked sources before submission. A valid evidence span establishes answer occurrence, not the truth or uniqueness of every clue.

## How the loop works

1. **Source.** news.py reads The Indian Express [dated archive](https://indianexpress.com/archive/2026/12/24/), filters by section, verifies publication timestamps in IST and keeps article text locally. Gemini proposes several clues per story. Reject unverifiable evidence, short answers, leaked answers and duplicates.
2. **Construct.** grid.py seeds a horizontal entry, extends across matching letters and backtracks on conflicts, parallel contact or blocked ends. Search up to 240 distinct entry sets with eight stories, all three topics and at most four entries per topic. A bounded search may miss valid solutions.
3. **Choose.** For each reader, classify entries by headline visibility and clue overlap, or by whether a body detail falls within their specialty. Each group starts with a Beta(2,2) prior. Sum the eight estimated solve probabilities per reader. Minimize summed squared deviations from 5.5 plus the worst squared deviation, a topic imbalance penalty and a small preference for longer answers.
4. **Play.** player.py sees headlines from every story and full extracted text only in the reader's specialty. It ranks candidate tokens using inverse document frequency, headline and capitalization bonuses, word length and confirmed crossings. The referee supplies only ID, clue and pattern. After each guess it reveals correct letters, discards the attempted clue and enforces consecutive miss limits of 3, 4 and 6. No reader state survives a puzzle.
5. **Learn.** Only the selected training puzzle updates the counts. Each entry gives one opportunity per reader. Unreached clues count as unsolved because the objective includes abandonment. The log records these separately as unseen. Posterior means are (hits + 2)/(opportunities + 4). The estimator pools similar examples across readers and ignores dependence between crossings.
6. **Evaluate.** The initial policy and learned policy choose from identical date-seeded layouts. Neither sees guesses before choosing. Baseline plays never enter training. After round five, all three new days use the same counts. Compare in-band frequency and mean distance to [5,6]. Do not select the best run after observing held-out scores.

## Reproduction and failure handling

Cache files live in `cache/YYYY-MM-DD/`. Keep articles.json and proposals.json together to replay the exact inputs offline. Input fingerprints appear in the logs. Regeneration can differ as websites and models change. No article bodies or credentials are committed.

If the archive is unavailable or markup changes, supply legally accessible full articles in articles.json as a JSON array of objects with title, url, published_date (YYYY-MM-DD in IST), body and topic (sports, entertainment or current_affairs). Aim for seven per topic. Use original publication dates and distinct URLs. The program stops on insufficient candidates or no valid layout. It never substitutes fictional news. For a model error, verify key, quota and model availability before retrying.

## Interview walkthrough

Start with one puzzle's plays, then compare the before and after probabilities in the corresponding log entry. Show the same day's baseline and explain a changed selection. End with the held-out metrics and the limitations of lexical matching, single attempts and a small test set.
