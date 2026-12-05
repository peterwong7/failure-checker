# Failure-Mode Checker

The auditor for the RAG chatbot
(project 1). The chatbot answers
questions from the CS50P and CS50AI
lecture notes; this tool checks those
answers against the same notes and
reports the failure modes it finds.

It never invents evidence: every flag
quotes the sentence and the notes
passage behind it, or says plainly
that no passage was found.

## Techniques
An LLM output evaluator — an AI safety / failure-analysis tool that audits chatbot answers sentence by sentence against the source corpus: unsupported-claim and weak-support detection (hallucination flags), plus four contradiction checks (opposite-term pairs, negation, subject-verb-object mismatch, wrong modifier). Every flag quotes its evidence or states plainly that none was found. 135/135 unit tests, 41/41 end-to-end.

## The five failure modes

1. **unsupported_claim** — a sentence
   whose content words mostly do not
   appear in the notes (under 60%),
   or whose best passage shares fewer
   than 2 content words with it. A
   specific claim whose best passage
   shares fewer than half its content
   words is also unsupported, under
   the weaker flag **weak_support**
   (step 6): it says "not in the
   notes", not "the notes say
   otherwise". A specific claim has
   a claim verb plus a number, a
   name, or a superlative ("first",
   "best", "only", "always").
2. **contradiction** — a sentence that
   says the opposite of a notes
   passage: a word from the list of
   15 opposite pairs in `checker.py`
   (stack/queue, maximizing/
   minimizing, depth/breadth,
   classification/regression,
   labeled/unlabeled, and 10 more,
   each named with its lecture),
   where the passage holding the
   opposite word shares three words
   with the sentence; or a negated
   sentence whose denied claim the
   notes assert; or the
   subject-verb-object check
   (step 4): the same subject and
   verb with a different object —
   "a neural network creates some
   input" against the notes' "creates
   some output"; or the wrong-modifier
   check (step 5): the same verb and
   object, but the sentence's modifier
   is the opposite of the notes' —
   "learns from unlabeled data"
   against the notes' "data with
   labels". The modifier check was
   widened in step 6: the opposite
   modifier must sit in the same
   sentence as the object, attached
   to it — after the object, or
   after a verb — so a modifier in
   another sentence of the chunk
   cannot fire it. Widening to the
   whole chunk was tried and dropped:
   it flagged two true sentences
   (see `TESTS.md`, step 6). The
   borrowed-behaviour check (step 5,
   grown to 8 entries in step 6)
   catches a sentence that gives one
   side of a pair the other side's
   behaviour — "Depth-first search
   visits nodes level by level"
   borrows breadth-first search's
   level-by-level way, "Breadth-first
   search keeps nodes on a stack"
   borrows depth-first search's stack,
   and "Supervised models use
   unlabeled data" borrows
   unsupervised learning's way; or
   the fallback
   (step 4): a marker word like
   "not", "never", or "only" in one
   of the top three trusted passages,
   within four words of at least
   two shared words, when the
   sentence otherwise looks
   supported. One shared word near
   a marker proves nothing: "only"
   near the bare verb "learn" says
   nothing about what a neural
   network learns. A lone "not"
   never flags one: "A list is not
   a dictionary" is true, and the
   notes never say otherwise.
   A sentence about a minimax
   player that does not say which
   player it means is not a
   contradiction at all: it is
   **ambiguous** (see below), and
   the report quotes both players'
   passages. The same holds for a
   bare role word: "the model maps
   an input to a continuous value"
   is ambiguous, because the notes
   have a classification model and
   a regression model doing
   opposite things. A definition
   with the wrong category is a
   contradiction too: "Minimax is
   a sorting algorithm" is caught,
   because no minimax passage
   mentions sorting.
3. **off_topic** — a sentence with
   no stemmed content word in
   common with the question, and
   none with the best notes passage
   for the question. A true sentence
   about a different notes topic is
   off-topic by this rule, even
   though its words exist in the
   notes.
4. **missing_part** — the question
   asks for two or more things and
   no sentence in the answer covers
   one of them. A question is split
   into parts only when a part after
   "and" asks for a different thing:
   it must bring a new content word
   that is not generic ("work",
   "use", "do"...), not already in
   an earlier part, and not a
   context word ("python", "cs50",
   "harvard"...). "What is
   breadth-first search and how does
   it work?" is one idea, not two;
   "What is a list and how does it
   work in Python?" is one idea
   too — "Python" is the language
   the question is asked in, not a
   topic of its own. "What is a
   list and how do you define a
   function?" is two.
5. **overconfident** — a sentence with
   strong certainty words
   ("definitely", "always",
   "certainly", "clearly", "never
   fails") that is also unsupported.

## How it works

- `retriever.py` and `chunks.json`
  are copied from the RAG chatbot
  (project 1): the same 1,049 chunks
  of lecture notes, the same TF-IDF
  index. No model files are copied.
- `checker.py` holds one small
  function per failure mode, plus
  `check_answer()`, which splits an
  answer into sentences and checks
  each one. A sentence's verdict is
  contradiction first, then
  off-topic, then unsupported, then
  ambiguous, then supported. A
  sentence that only defines a term
  ("DFS is a search that explores
  deeply", "Minimax is a search
  algorithm") is checked as a
  definition: only words after a
  strong verb ("uses", "predicts"...)
  can fire the contradiction check,
  so "BFS is a search that uses a
  stack" is still caught, and a
  definition with the wrong category
  ("Minimax is a sorting algorithm")
  is a contradiction. Words are
  stemmed before matching, so
  "recursion" and "recursively"
  count as the same word; the
  coverage test uses exact words, so
  stemming cannot inflate it (see
  `TESTS.md`, step 2).
- `check.py` is the command-line
  tool: it prints a verdict per
  sentence and every flag with its
  evidence.
- `test_checker.py` holds the unit
  tests (135 in step 6); `test_e2e.py`
  holds the 41 end-to-end
  question + answer pairs.
- Wired to the chatbot: `chat.py`
  in project 1 takes a `--check`
  flag, which runs this checker on
  each generated answer and prints
  the flags underneath it.

One design choice worth knowing:
"best passage" means the chunk that
shares the most content words with
the sentence, across all chunks.
The top TF-IDF hit alone is not
enough — a rare word like
"collection" can pull a set chunk
above the list chunk that actually
supports the sentence.

## How to run

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt
venv/bin/python check.py "question" "answer"
venv/bin/python check.py "question" \
  --file answer.txt
```

Run the unit tests with:

```bash
venv/bin/python test_checker.py
```

Run the end-to-end pairs with:

```bash
venv/bin/python test_e2e.py
```

No paid APIs, no API keys, no model
downloads. Python only, and every
code line is 60 characters or less,
so it reads on a narrow phone screen.

## Known limits

- The contradiction check is a
  heuristic: it only knows the 15
  opposite pairs listed in
  `checker.py`, plus the
  subject-verb-object check, the
  wrong-modifier check, the
  borrowed-behaviour check, and the
  fallback marker scan. A wrong
  claim that uses none of them and
  makes no specific claim still
  slips through: the weak-support
  catch (step 6) only fires on a
  specific claim — a claim verb
  plus a number, a name, or a
  superlative. The two known
  misses from step 4 are now caught:
  "A neural network learns from
  unlabeled data." is a contradiction
  (wrong modifier), and "Depth-first
  search visits nodes level by level."
  is a contradiction (borrowed
  behaviour).
- The subject-verb-object check
  takes the first noun-like content
  word after the verb as the object,
  skipping prepositions, -ed/-ing
  adjectives, and known adjectives
  ("learns mathematical functions"
  has object "functions", step 6).
  The check also needs the same
  preposition on both sides: "learn
  X" is a different slot from
  "learn from X". It is too literal
  about superlatives: "The
  maximizing player chooses the
  maximizing value." is flagged,
  because the notes say the player
  chooses "highest" and the check
  does not know the maximizing value
  is the highest value. See
  `TESTS.md`, step 6.
- The borrowed-behaviour check knows
  eight behaviours in step 6: "level"
  and "queue" for breadth-first
  search, "deep" and "stack" for
  depth-first search, "highest" for
  the maximizing player, "lowest"
  for the minimizing player, "label"
  for supervised learning, and
  "unlabel" for unsupervised
  learning. The notes never say
  "level by level" in those words:
  the behaviour is described as
  taking one step in each direction
  before the second step, which is
  level by level in meaning, and the
  check's table records that link.
  The notes never use the word
  "unlabeled", only "labels", so the
  "unlabel" entry matches a sentence
  that says "unlabeled".
- The modifier check still over-flags
  a few true sentences (found while
  probing step 6, not introduced by
  it): "The model learns from
  training data.", "The algorithm
  uses training data.", "The
  algorithm uses testing data.", and
  "The algorithm uses labeled data."
  are all flagged as contradictions,
  because a holdout chunk puts
  "test" near "data", and the
  fallback fires on "only" near
  "label" in the learning chunk.
  See `TESTS.md`, step 6.
- The category check only fires
  when the category word is absent
  from every chunk mentioning the
  subject. A wrong category that
  happens to appear in some
  unrelated subject chunk would
  slip through.
- The fallback still needs two
  shared words near a marker. A
  wrong claim whose marker sits
  near only one shared word still
  slips through.
- The "ambiguous" verdict covers
  minimax players and the model
  only. Other bare role words
  ("the system", "the agent") are
  not detected, and the notes do
  not support an agent case anyway.

See `TESTS.md` for what the checker
caught, missed, and over-flagged.
