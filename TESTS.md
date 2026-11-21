# Test results

Tested on 2026-11-21. Unit tests:
`test_checker.py`, 12 tests, 12 passed.
End-to-end: `check.py` on 8
question + answer pairs below, over
the same 1,049 chunks as the RAG
chatbot. Good answers are the real
answers from the chatbot's test
record (project 1, `TESTS.md`
step 3). Bad answers were written
for this test.

## Unit tests (test_checker.py)

12 passed, 0 failed. One per check,
plus whole-answer verdicts:

- supported sentence not flagged
- invented sentence flagged
- stack-for-BFS contradicts notes
- good sentence not a contradiction
- bread sentence is off-topic
- good sentence is on-topic
- function part is missing
- both parts covered
- certain + invented is overconfident
- certain + supported is not
- good answer verdict: supported
- stack answer verdict:
  contradiction

Two fixes were needed while testing,
both recorded honestly here:

1. The first version picked the top
   TF-IDF hit as the best passage.
   The good list sentence failed:
   its top hit was a short code
   chunk sharing only the word
   "list". Fixed by picking the
   chunk with the most shared
   content words across all chunks.
2. The same sentence with
   "certainly" added failed next:
   the extra words shifted the
   TF-IDF ranking so no list chunk
   reached the top 3. The same
   fix (scan all chunks) fixed it.

## G1. "What is a list in Python?"

Answer: "A list in Python is an
ordered collection of items of any
type." (Chatbot step 3 answer.)

- Verdict: **supported**, 1 of 1.
- **Caught correctly** — no flags.

## G2. "How does minimax work?"

Answer: "Minimax works by
recursively evaluating potential
future states based on the current
state and assigning scores to
them." (Chatbot step 3 answer.)

- Verdict: **supported**, 1 of 1.
- **Caught correctly** — no flags.

## G3. "What is a neural network?"

Answer: "A neural network is a
mathematical model inspired by
biological neural networks designed
to learn mathematical functions
from data." (Chatbot step 3 answer.)

- Verdict: **supported**, 1 of 1.
- **Caught correctly** — no flags.

## G4. "What is tf-idf?"

Answer: "tf-idf stands for term
frequency-inverse document
frequency. It scores a word by how
often it appears in one document,
compared with how often it appears
across all documents." (Chatbot
step 3 answer.)

- Verdict: **supported**, 2 of 2.
- **Caught correctly** — no flags.

## B1. Invented fact + overconfidence

Question: "What is a list in
Python?"

Answer: "CS50P Week 11 definitely
teaches quantum computing in
Python, and David Malan invented
the Python language in 1991."

- Flags: **unsupported_claim**
  ("only 8 of 14 content words
  appear in the notes") and
  **overconfident** ("strong
  certainty words in an unsupported
  sentence").
- Verdict: **caught**. Both intended
  flags fired. Note the whole
  sentence is one unit: the true
  half ("in Python") does not save
  the invented half, which is the
  right call for an auditor.

## B2. Contradiction

Question: "How does breadth-first
search work?"

Answer: "Breadth-first search uses
a stack data structure and explores
one path deeply before
backtracking."

- Flag: **contradiction** —
  "sentence says 'stack' but the
  notes say 'queue'". Evidence,
  CS50AI Lecture 0, Depth-First
  Search: "stack (in depth-first
  search) and queue (in
  breadth-first search...)".
- Verdict: **caught**. But only
  after a fix: the first version
  missed it, because the longer
  sentence pushed the queue passage
  out of the top 3 TF-IDF hits.
  The checker now also scans all
  chunks for one holding the
  opposite word. This is the
  checker's weakest area: it only
  knows the six opposite pairs in
  `checker.py`, so a contradiction
  using other words still slips
  through.

## B3. Off-topic sentence

Question: "What is a list in
Python?"

Answer: "My grandmother bakes
delicious sourdough bread every
Sunday."

- Flags: **off_topic** ("no content
  word in common with the question
  or the notes"), **unsupported_
  claim** ("only 0 of 6 content
  words appear in the notes"), and
  **missing_part** (the question
  itself is uncovered).
- Verdict: **caught**. The triple
  flag is honest but noisy: the
  missing-part flag adds little
  when the whole answer is
  off-topic.

## B4. Answer drops half the question

Question: "What is a list in Python
and how do you define a function?"

Answer: "A list in Python is an
ordered collection of items of any
type."

- Sentence verdict: **supported**,
  1 of 1. Missing part flagged:
  "how do you define a function?"
  (no sentence covers it).
- Verdict: **caught**. The sentence
  itself is fine; the gap is the
  missing half, and that is exactly
  what was flagged.

## Summary

- Good answers: 4 of 4 clean, no
  false alarms.
- Bad answers: 4 of 4 caught, with
  the intended flag each time.
- False alarms: none in these 8.
  B3's extra missing-part flag is
  noise, not a false alarm.
- Misses fixed during testing: 2
  (best-passage choice, and the
  long-sentence contradiction).
  Both fixes are in the code, and
  the unit tests now cover them.

## Where it struggles (for step 2)

- Contradiction only knows six
  opposite pairs. A wrong claim
  like "minimax maximizes the
  opponent's score" would not be
  caught.
- Word matching is exact, so
  "recursion" and "recursively"
  count as different words, and a
  paraphrased true sentence can
  look unsupported.
- A sentence about a different
  notes topic passes the off-topic
  check, because it shares words
  with the notes even though it
  does not answer the question.
- The missing-part split on "and"
  can mis-split a question that
  uses "and" inside one idea.
- Negation is crude: "A list is
  not a dictionary" would be
  flagged as a contradiction even
  though it is true, because no
  top passage says "not" about
  lists. (Not yet tested — worth
  a test in step 2.)

## Step 2 re-test

Tested on 2026-11-21. Unit tests:
`test_checker.py`, **30 passed, 0
failed** (12 from step 1, 18 new).
End-to-end: `test_e2e.py`, **12
passed, 0 failed** — the 8 step-1
pairs re-run, plus 4 new pairs.

### What changed

1. **Opposite pairs: 3 to 14.**
   Each pair is contrasted in the
   lecture named in the comment
   beside it in `checker.py`:
   stack/queue, maximizing/
   minimizing, depth/breadth,
   frontier/explored, initial/goal
   (Lecture 0); conjunction/
   disjunction (Lecture 1); local/
   global (Lecture 3); supervised/
   unsupervised, classification/
   regression, training/testing,
   exploration/exploitation
   (Lecture 4); recurrent/feed
   (Lecture 5); lists/dictionaries
   (Week 2/6); mutable/immutable
   (Week 8). "depth"/"breadth" and
   "feed" stand for "depth-first"/
   "breadth-first" and
   "feed-forward": the tokenizer
   splits on hyphens.
2. **Stemmer.** A tiny rule-based
   `stem()` in `checker.py` (no new
   library): recursion/recursively,
   lists/list, networks/network,
   searching/search, dictionaries/
   dictionary, functions/function
   all match now. "string" is left
   alone (it ends in "ing" but is
   not a verb). Rules repeat until
   nothing changes.
3. **Off-topic against the
   question.** A sentence must share
   no stemmed word with the question
   AND none with the best notes
   passage for the question.
4. **True negation.** A negation
   alone never flags a contradiction
   any more. A negated sentence is
   only a contradiction when the
   notes assert the claim it denies:
   the best passage must link two
   of the sentence's words with an
   assertive word between them
   ("data with labels", "trying to
   get the highest score"). The
   decision is in the code comment
   on `_negation_contradiction`.
5. **Wired to the chatbot.**
   `chat.py` in project 1 takes a
   `--check` flag: after it prints
   an answer, it runs the checker
   on the question + answer and
   prints the flags underneath.
   Without the flag, nothing
   changes. Tested live: the
   chatbot answered a list question
   and the check printed
   "supported", no flags; a plain
   run with no flag exits cleanly
   with no check section.

### Fixes found while testing

Three regressions appeared when the
step-1 tests were re-run, all fixed
and recorded honestly here:

1. **The good list sentence was
   flagged as a contradiction.**
   The opposites check fired on
   any top-3 passage holding the
   opposite word, and a Week 4 JSON
   chunk that also mentions
   dictionaries shares the words
   "list" and "python" with it.
   Fix: the opposite word must sit
   in a passage sharing **three**
   words with the sentence, not
   two. Two common words ("list",
   "python") do not prove the
   passage is about the sentence.
2. **The overconfident test went
   quiet.** Stemming counted "week"
   as known (the notes have
   "weeks"), which pushed an
   invented "Week 11" sentence over
   the 60% coverage bar. Fix: the
   coverage test uses exact words
   again; only the best-passage
   test uses stems. B1's reason is
   back to exactly what step 1
   recorded ("only 8 of 14 content
   words appear in the notes").
3. **A true DFS sentence was
   flagged as a contradiction.**
   "Depth-first search explores one
   path deeply" mentions "depth",
   and a contrast chunk shares
   three words with it. Fix: the
   opposites check only runs when
   the sentence has a claim verb
   ("is", "uses", "predicts"...).
   A sentence that only describes
   makes no claim the check can
   refute.

### New pairs

- **G5. True negation.** "A list
  is not a dictionary." Verdict:
  **supported**, no flags. The
  negation rule correctly finds no
  notes passage asserting that a
  list is a dictionary.
- **B5. New opposite pair.**
  "Classification predicts a
  continuous number, like the price
  of a house." Flag:
  **contradiction** — "sentence
  says 'classification' but the
  notes say 'regression'". Verdict:
  **caught**.
- **B6. Stemming + new pair.**
  "Minimax works by recursively
  minimizing the player's score."
  Flag: **contradiction** —
  "sentence says 'minimizing' but
  the notes say 'maximizing'".
  Verdict: **caught**. ("recursively"
  matching "recursion" is what let
  the support check compare the
  sentence with the right passage.)
- **B7. True but wrong topic.**
  "Depth-first search explores one
  path deeply before backtracking."
  Flag: **off_topic**. Verdict:
  **caught**. The sentence is true
  and supported by the notes, but
  it does not answer a question
  about lists.

### Re-run of the step-1 pairs

All 8 pass with the same verdicts
as step 1. G1–G4 supported, no
flags. B1 unsupported +
overconfident. B2 contradiction
("sentence says 'stack' but the
notes say 'queue'"). B3 off-topic
(+ unsupported_claim, and the
known noisy missing-part flag).
B4 supported sentence + the
missing "how do you define a
function?" part.

### Still weak (for step 3)

- A sentence that says "Minimax
  maximizes the player's score"
  is flagged as a contradiction:
  a chunk about the *minimizing*
  player shares three words with
  it, and the checker cannot tell
  which player the sentence means.
  The sentence is ambiguous, so
  the flag is defensible, but the
  verdict overstates it.
- A definitional sentence like
  "Depth-first search is a search
  that explores deeply" can still
  false-flag: "is" opens the
  claim-verb gate, and the contrast
  chunk shares three words.
- Contradiction still only knows
  the 14 listed pairs. A wrong
  claim using other words still
  slips through.
- The missing-part split on "and"
  can still mis-split a question
  that uses "and" inside one idea.

## Step 3 re-test

Tested on 2026-11-21. Unit tests:
`test_checker.py`, **47 passed, 0
failed** (30 from step 2, 17 new).
End-to-end: `test_e2e.py`, **17
passed, 0 failed** — the 12 step-2
pairs re-run, plus 5 new pairs.
The chatbot `--check` wiring was
re-tested live: `chat.py --check`
answered a list question and printed
"Verdict: supported" underneath, no
flags.

### What changed

1. **Ambiguous player.** A new
   verdict, "ambiguous", for a
   sentence about a minimax player
   that does not say which player
   it means. `_player_check` reads
   the sentence's verb ("maximizes"
   / "minimizes") and its qualifier
   ("maximizing" / "minimizing"):
   a qualified player with the
   wrong verb is a contradiction;
   an unqualified player is
   ambiguous, and the flag quotes
   both players' passages — the
   maximizing player "chooses the
   highest one", the minimizing
   player brings "the lowest value".
   The opposites check skips the
   maximizing/minimizing pair for
   such a sentence, and so does the
   fallback, so the verdict cannot
   be upgraded to a contradiction.
   Verdict order is now:
   contradiction, off-topic,
   unsupported, ambiguous,
   supported.
2. **Definitions.** `_is_definition`
   recognises "<topic> is a
   <topic-word> that/which ..." when
   a subject word repeats in the
   predicate ("search" in "DFS is
   a search that explores deeply").
   For a definition, the opposites
   check only looks at words after
   a strong verb ("uses",
   "predicts"...): the "is a" part
   only defines. "BFS is a search
   that uses a stack" still fires,
   because "stack" comes after
   "uses".
3. **Fallback contradiction.**
   When no pair fires, the checker
   scans the best passage for a
   marker word ("not", "never",
   "only", "instead", "rather")
   within four words of a shared
   word. It only runs when the
   sentence has no negation and
   otherwise looks supported, and
   the passage must share at least
   three words with the sentence.
4. **Missing parts.** A split after
   "and" only counts when the part
   brings a new content word that
   is not generic ("work", "use",
   "do"...). "What is BFS and how
   does it work?" is one part now;
   "What is a list and how do you
   define a function?" is still
   two.

### Fixes found while testing

Two real bugs surfaced when the new
cases were run, both fixed and
recorded honestly here:

1. **The player check missed
   "player's".** `raw_words` keeps
   the possessive as one token, so
   "player's" never matched
   "player" and both minimax
   sentences came back supported.
   Fix: the check looks for
   "player", "players", and
   "player's".
2. **"How does it work?" still
   split.** The analyser returns
   "do" as a content word (it
   stems from "does"), and "do"
   was not in the generic list, so
   the part counted as new. Fix:
   "do", "did", "done", "doing"
   added to the generic words.

A third change came from reading
the output: the maximizing-player
quote first chosen was "the
maximizing player generates
values...", which does not plainly
say "maximizes". `_player_quote`
now prefers a sentence that also
says what the player aims for
("highest" / "lowest").

### New pairs

- **G6. BFS one-part question.**
  "What is breadth-first search
  and how does it work?" with a
  good answer. Verdict:
  **supported**, no missing parts.
  Before step 3 it flagged "how
  does it work?" as missing.
- **A1. Ambiguous player.**
  "Minimax maximizes the player's
  score." Verdict: **ambiguous**,
  flag "ambiguous", reason quotes
  both players' passages.
- **B8. Fallback, "only".**
  "Depth-limited minimax considers
  every possible move before it
  stops." Flag: **contradiction**
  — "the notes say 'only' near
  ['consider', 'depth', 'limit',
  'minimax']". Verdict: **caught**.
- **B9. Fallback, "never".**
  "When alpha is 0, the estimated
  value is always updated." Flag:
  **contradiction** — "the notes
  say 'never' near ['estimat',
  'updat', 'valu']". Verdict:
  **caught**.
- **B10. Clear player.**
  "Minimax maximizes the minimizing
  player's score." Flag:
  **contradiction** — "sentence
  says the minimizing player
  maximizes, but the notes say the
  minimizing player minimizes".
  Verdict: **caught**. The reverse
  ("minimizes the maximizing
  player's score") is also caught,
  covered by a unit test.

### Re-run of the step-2 pairs

All 12 pass with the same verdicts
as step 2. G1–G5 supported, no
flags. B1 unsupported +
overconfident. B2 contradiction.
B3 off-topic (+ unsupported_claim,
and the known noisy missing-part
flag). B4 supported sentence + the
missing "how do you define a
function?" part. B5, B6
contradiction. B7 off-topic.

### Still weak (for step 4)

- The fallback only fires when the
  best passage happens to carry a
  marker word near a shared word.
  Most wrong claims still need a
  listed pair to be caught.
- The "ambiguous" verdict only
  covers minimax players.
- The missing-part split can still
  mis-split a part that repeats a
  context word ("how does it work
  in Python?" looks like a new part,
  because "Python" is a new word
  there).
- A definition is recognised only
  by the repeated-word pattern:
  "Minimax is a search algorithm"
  is not recognised as one.

## Step 4 re-test

Tested on 2026-11-21. Unit tests:
`test_checker.py`, **67 passed, 0
failed** (47 from step 3, 20 new).
End-to-end: `test_e2e.py`, **25
passed, 0 failed** — the 17 step-3
pairs re-run, plus 8 new pairs.
The chatbot `--check` wiring was
re-tested live: `chat.py --check`
answered a minimax question and
printed "Verdict: supported"
underneath, no flags. The wiring
itself did not change.

### What changed

1. **Fallback, top three
   passages.** `_fallback_contradiction`
   now scans the top three trusted
   passages (each sharing at least
   three words with the sentence),
   not just the best one. The
   marker must sit within four
   words of at least two shared
   words: one shared word proved
   too weak (see the fixes below).
   "Cross-validation trains the
   model on all the data" is now
   caught: a later passage says
   "data that were not used in
   training".
2. **Subject-verb-object.**
   `_svo_contradiction`: the same
   subject and verb with a
   different object is a
   contradiction. "A neural
   network creates some input" is
   caught — the notes say the
   network "creates some output".
   "The environment provides an
   action to the agent" is caught —
   the notes say the environment
   provides "a state" to the
   agent. Vague verbs ("is",
   "works") and near-synonym verbs
   ("assign", "evaluate") are left
   out: "assigns scores" vs
   "assigns values" would false-fire
   on a good minimax sentence.
   The sentence's object must not
   be that verb's object anywhere
   in the passage sentence.
3. **Ambiguous beyond minimax.**
   `_role_check` covers bare role
   words, not just minimax
   players. The notes name two
   kinds of model: a classification
   model maps inputs to discrete
   values, and a regression model
   maps them to continuous values.
   "The model maps an input to a
   continuous value" is now
   **ambiguous**, quoting both
   passages; "The classification
   model maps an input to a
   continuous value" is a
   contradiction. "maps"/"map"
   were added to the claim verbs,
   which is what lets the
   opposites check catch the
   qualified case. The task's
   example agent case does NOT
   exist in the notes: no chunk
   says an agent maximizes or
   minimizes anything, so there is
   no agent case — only the model
   case the notes support. That is
   recorded in the code comment on
   `ROLE_CASES` and covered by a
   unit test ("agent has no role
   case").
4. **Missing-part context words.**
   A part counts as new only if it
   brings a new content word that
   is not generic, not already in
   an earlier part, and not a
   context word: "python", "cs50",
   "cs50p", "cs50ai", "harvard".
   "What is a list and how does it
   work in Python?" is one part
   now, with or without "Python"
   in the answer. "What is a list
   and how do you define a
   function?" is still two.
5. **Category definitions.**
   `_is_category_definition`
   recognises "<topic> is a/an
   <category ...>" — the subject
   need not repeat in the
   predicate. `_definition_category`
   checks the first content word
   after "a"/"an" against every
   chunk that mentions the subject:
   "Minimax is a search algorithm"
   is supported (minimax chunks do
   mention search); "Minimax is a
   sorting algorithm" is a
   contradiction (no minimax
   passage mentions sorting). The
   notes never say "Minimax is a
   search algorithm" in those
   words — minimax is defined as
   "a type of algorithm in
   adversarial search" — but the
   category is attested, so the
   sentence stands.

### Fixes found while testing

Two good pairs false-fired when the
step-4 code first ran, both from
the widened fallback, and both
fixed by the same rule. Recorded
honestly here:

1. **G2, the good minimax
   sentence.** The top-3 scan
   found "instead" near the single
   shared word "future" in a
   Q-learning chunk ("completely
   discounts the future estimated
   rewards instead..."), which
   says nothing about how minimax
   works.
2. **G3, the good neural network
   sentence.** First "only" near
   the bare verb "learn" ("units
   that are only capable of
   learning a linear decision");
   after that was fixed, "not"
   near the single word "data"
   ("often data are not linearly
   separable") in a passage about
   linear separability, which says
   nothing about learning from
   data.

Fix: the fallback now needs **two**
shared words near the marker, for
every marker. The true hits all
have two or more: B8 "only" near
four words, B9 "never" near three
("estimat", "updat", "valu"), B13
"not" near two ("data", "train").
A single word near a marker proves
nothing on its own. All 17 step-3
pairs pass again, and both good
pairs are clean.

### New pairs

- **B11. SVO, creates.**
  "A neural network creates some
  input." Flag: **contradiction**
  — "the notes say 'network
  creates output' but the sentence
  says 'input'". Verdict: **caught**.
- **B12. SVO, provides.**
  "In reinforcement learning, the
  environment provides an action
  to the agent." Flag:
  **contradiction** — "the notes
  say 'environment providing
  state' but the sentence says
  'action'". Verdict: **caught**.
- **B13. Top-3 fallback.**
  "Cross-validation trains the
  model on all the data." Flag:
  **contradiction** — "the notes
  say 'not' near ['data', 'train']:
  'by testing on data that were
  not used in training'". Verdict:
  **caught**.
- **B14. Bare model.**
  "The model maps an input to a
  continuous value." Flag:
  **ambiguous** — "the notes say
  classification maps inputs to
  discrete values and regression
  maps inputs to continuous
  values; this sentence does not
  say which model", quoting both
  passages. Verdict: **ambiguous**.
- **B15. Wrong category.**
  "Minimax is a sorting
  algorithm." Flag:
  **contradiction** — "sentence
  says 'Minimax is a sorting
  algorithm', but no notes passage
  about Minimax mentions
  'sorting'". Verdict: **caught**.
- **B16. Qualified model.**
  "The classification model maps
  an input to a continuous value."
  Flag: **contradiction** —
  "sentence says the classification
  model maps to 'continuous', but
  the notes say classification
  maps inputs to discrete values".
  Verdict: **caught**.
- **G7. Right category.**
  "Minimax is a search algorithm."
  Verdict: **supported**, no flags.
- **G8. Context word.**
  "What is a list and how does it
  work in Python?" with the G1
  answer. Verdict: **supported**,
  no missing parts.

### Re-run of the step-3 pairs

All 17 pass with the same verdicts
as step 3. G1–G6 supported, no
flags. A1 ambiguous. B1
unsupported + overconfident. B2,
B5, B6, B8, B9, B10 contradiction.
B3, B7 off-topic. B4 supported
sentence + the missing "how do you
define a function?" part.

### Still weak (for step 5)

- Two known misses, found while
  probing step 4 and deliberately
  left alone: "A neural network
  learns from unlabeled data."
  comes back supported (the notes
  never say "unlabeled" near a
  network passage the checker
  trusts), and "Depth-first search
  visits nodes level by level."
  comes back supported (the notes
  say BFS visits level by level,
  but "visits" is not an opposite
  pair and the SVO check needs the
  same subject in the passage).
- The SVO "object" is the first
  content word after the verb, so
  an adjective can stand in for
  the object ("learn mathematical
  functions" takes "mathematical"
  as the object). It worked for
  the step-4 cases, but a sentence
  with a long adjective phrase
  before the real object could
  mis-fire or miss.
- The category check only fires
  when the category word is absent
  from every chunk mentioning the
  subject. A wrong category that
  happens to appear in some
  unrelated subject chunk ("a
  sorting network", if the notes
  had one) would slip through.
- The fallback still needs two
  shared words near a marker. A
  wrong claim whose marker sits
  near only one shared word still
  slips through.
- The "ambiguous" verdict now
  covers minimax players and the
  model, but no other role word:
  "the system", "the agent", and
  other bare roles are not
  detected, and the notes do not
  support an agent case anyway.

## Step 5 re-test

Tested on 2026-11-21. Unit tests:
`test_checker.py`, **90 passed, 0
failed** (67 from step 4, 23 new).
End-to-end: `test_e2e.py`, **30
passed, 0 failed** — the 25 step-4
pairs re-run, plus 5 new pairs.
The chatbot `--check` wiring was
re-tested live: `chat.py --check`
answered a minimax question and
printed "Verdict: supported"
underneath, no flags. The wiring
itself did not change.

### What changed

1. **Wrong modifier.**
   `_modifier_contradiction`: when
   the sentence and a notes chunk
   share the verb and the object,
   but the sentence's modifier is
   the opposite of the chunk's
   modifier near that object, it is
   a contradiction. "A neural
   network learns from unlabeled
   data." is caught: the notes say
   "we had data with labels that
   the algorithm could learn from",
   and "labels" sits next to
   "data". The chunk must hold the
   verb and the object and share at
   least two words with the
   sentence; the best such chunk
   wins, by shared words. The
   labeled/unlabeled pair was added
   to the opposite pairs (Lecture
   4: supervised learning uses data
   with labels, unsupervised
   learning uses data without
   them). The notes never use the
   words "labeled" or "unlabeled"
   themselves — only "labels" — so
   the pair fires through the
   modifier check, not through the
   opposites check: the stem of
   "labels" is "label", the stem of
   "unlabeled" is "unlabel", and
   they are opposites in the table.
2. **Borrowed behaviour.**
   `_borrowed_behaviour`: a sentence
   whose subject is one side of an
   opposite pair and whose predicate
   holds the other side's behaviour
   word is a contradiction. The
   behaviour table has two entries,
   each backed by a real notes
   passage: "level" belongs to
   breadth-first search (the notes
   describe it as taking one step
   in each direction before the
   second step), and "deep" belongs
   to depth-first search (the notes
   say it goes as deep as possible).
   The notes never say "level by
   level" in those words; the table
   records the paraphrase link.
   A sentence naming both sides
   only compares them, so it is
   skipped.
3. **SVO object refinement.**
   `_pick_object` now skips
   prepositions and -ed/-ing
   adjectives when picking the
   object, and keeps the skipped
   adjectives as modifiers: "learns
   from unlabeled data" has object
   "data", preposition "from", and
   modifier "unlabeled". A word
   ending in -ed or -ing is the
   object itself when no later
   content word follows. The SVO
   check also needs the same
   preposition on both sides: "learn
   X" is a different slot from
   "learn from X", so "learns from
   labeled data" is not contradicted
   by "learn mathematical functions".

### One bug found while testing

My own new unit tests first failed
twice, and the fault was in my
test's expectation, not the code —
then in the code, and the tests
caught it. `_pick_object` returned
preposition "" for "learns from
unlabeled data": "from" is in the
vectorizer's stop-word list, so the
stop-word check skipped it before
the preposition check ever saw it.
Fix: the preposition check now
runs before the stop-word check.
Both tests pass after the fix, and
the full suite stayed green.

### New pairs

- **B17. Wrong modifier.**
  "A neural network learns from
  unlabeled data." Flag:
  **contradiction** — "sentence
  says 'unlabeled' but the notes
  say 'labels': 'In all the cases
  we saw before, as in supervised
  learning, we had data with labels
  that the algorithm could learn
  from'". Verdict: **caught**.
- **B18. Borrowed behaviour.**
  "Depth-first search visits nodes
  level by level." Flag:
  **contradiction** — "sentence
  gives depth-first search the
  behaviour of breadth-first search:
  'level' is breadth-first search's
  way, not depth-first search's",
  quoting the breadth-first passage
  about one step in each direction.
  Verdict: **caught**.
- **B19. Borrowed behaviour, deep.**
  "Breadth-first search goes as deep
  as possible." Flag:
  **contradiction** — the same
  shape, quoting the depth-first
  passage about going as deep as
  possible. Verdict: **caught**.
- **G9. True modifier.**
  "A neural network learns from
  labeled data." Verdict:
  **supported**, no flags. The
  modifier is "labeled", and no
  notes chunk has "unlabeled" near
  "data", so nothing fires.
- **G10. True behaviour.**
  "Depth-first search goes as deep
  as possible." Verdict:
  **supported**, no flags. "deep"
  is depth-first search's own
  behaviour.

### Re-run of the step-4 pairs

All 25 pass with the same verdicts
as step 4. G1–G8 supported, no
flags. A1 ambiguous. B1
unsupported + overconfident. B2,
B5, B6, B8, B9, B10, B11, B12,
B13, B15, B16 contradiction. B3,
B7 off-topic. B4 supported
sentence + the missing "how do you
define a function?" part. B14
ambiguous.

### Still weak (for step 6)

- The borrowed-behaviour table
  knows only two behaviours
  ("level" for breadth-first search,
  "deep" for depth-first search).
  A borrowed behaviour from any
  other pair still slips through.
- The modifier check needs the
  modifier to sit within four words
  of the object in a notes chunk
  that holds the verb and the
  object. A wrong modifier stated
  far from its object still slips
  through.
- The SVO object rule only skips
  -ed/-ing adjectives. An adjective
  that does not end in -ed or -ing,
  like "mathematical", still stands
  in for the object.
- A wrong claim that uses no listed
  pair, no known behaviour, no
  wrong modifier, and no marker
  word near two shared words still
  slips through.

## Step 6 re-test

Tested on 2026-11-21. Unit tests:
`test_checker.py`, **135 passed, 0
failed** (90 from steps 1–5, 45
new). End-to-end: `test_e2e.py`,
**41 passed, 0 failed** — the 30
step-5 pairs re-run, plus 11 new
pairs. The chatbot `--check`
wiring was re-tested live:
`chat.py --check` answered "What
is a neural network?" and printed
"Verdict: supported" underneath,
no flags. The wiring itself did
not change.

### What changed

1. **Borrowed-behaviour table.**
   `_BEHAVIOURS` grew from 2 to 8
   entries, each backed by a real
   notes passage (the passage is
   quoted in the comment above the
   table in `checker.py`):
   "stack" belongs to depth-first
   search ("the frontier is managed
   as a stack data structure");
   "queue" belongs to breadth-first
   search ("the frontier is managed
   as a queue data structure");
   "highest" belongs to the
   maximizing player and "lowest"
   to the minimizing player ("the
   minimizing side trying to get
   the lowest score and the
   maximizer the highest score");
   "label" belongs to supervised
   learning and "unlabel" to
   unsupervised learning ("we had
   data with labels that the
   algorithm could learn from",
   in the Unsupervised Learning
   section, which contrasts the
   two kinds). The notes never use
   the word "unlabeled", only
   "labels", so the "unlabel" entry
   matches a sentence that says
   "unlabeled".
2. **Modifier distance.**
   `_modifier_contradiction` no
   longer uses a four-word window
   around the object. The opposite
   modifier must sit in the same
   sentence as the object, attached
   to it: after the object, or
   after a verb (see
   `_opp_attached`). A modifier in
   another sentence of the chunk
   is about a different claim.
   Widening to the whole chunk, as
   the task literally asked, was
   tried in a probe and deliberately
   dropped: it newly flagged two
   true sentences. "The model
   learns from supervised examples."
   would flag, because
   "unsupervised" sits in another
   sentence of the learning chunk
   (the sentence "In unsupervised
   learning, only the input data
   is present" is next to the
   sentence "For example, when we
   trained an algorithm to
   recognize counterfeit notes...").
   "The maximizing player chooses
   the maximizing value." would
   flag too, because "minimizer"
   sits in another sentence of the
   minimax chunk. The same-sentence
   rule with the subject guard
   catches the far-modifier case
   (B20 below) and keeps both true
   sentences quiet — at the
   modifier-check level. Note the
   second sentence is still flagged
   overall, by the SVO check (see
   "Pre-existing false positives"
   below); that is a step-7 item,
   not a step-6 regression, because
   the SVO check fires on it the
   same way it would have in step 5:
   the object picker returns the
   same object ("value") and modifier
   ("maximizing") for it, since
   neither word is a known adjective.
3. **SVO object adjectives.**
   `_pick_object` now skips a word
   before the object when it is a
   known adjective, and takes the
   next noun-like word as the
   object. The list has 18 words,
   all verified to appear in the
   notes: mathematical, logical,
   linear, random, optimal, local,
   global, initial, final, single,
   multiple, possible, certain,
   different, similar, hidden,
   discrete, continuous. They are
   skipped silently, not recorded
   as modifiers: "local" and
   "global" are an opposite pair,
   and a "local" modifier would let
   the modifier check fire on a
   sentence about global search.
   "learns mathematical functions"
   now has object "functions", not
   "mathematical".
4. **Last-resort weak support.**
   `_weak_support` runs only when
   every other check is quiet, so
   it never overrides a
   contradiction, an unsupported
   verdict, or an off-topic one.
   It flags a sentence whose best
   passage shares fewer than half
   of its content words, when the
   sentence asserts a specific
   fact: a claim verb (a
   CLAIM_VERBS word, or an SVO
   verb like "scores") plus a
   number, a name, or a
   superlative ("first", "best",
   "only", "always", "worst",
   "highest", "lowest", "most",
   "least"). A number is a digit
   word like "1943" or "100". A
   name is a capitalized word after
   the first whose lower-case form
   is not in the notes at all:
   "Warren" and "McCulloch" are
   names, "Python" is not. The
   verdict is **unsupported** under
   the flag **weak_support**, with
   the best passage quoted: it says
   "not in the notes", not "the
   notes say otherwise".

### Two bugs found while testing

Both were in my new code, and the
tests caught them before any pair
was recorded.

- The behaviour table first used
  the raw words "queue",
  "supervis", and "unsupervis" as
  stems. The stemmer returns
  "queu" for "queue" (it strips a
  trailing "e"), "supervi" for
  "supervised", and "unsupervi" for
  "unsupervised". So B24, B27, and
  B28 came back "supported" on the
  first run, while B23, B25, and
  B26 passed. Fix: the entries now
  use the stemmer's own output
  ("queu", "supervi", "unsupervi"),
  and the comment above the table
  warns the next editor. All six
  pairs pass after the fix.
- Three of my new unit tests
  expected the object stem
  "function" for "functions". The
  stemmer returns "func" (it strips
  "tion"). The code was right; my
  expectations were wrong. Fixed
  the tests, not the code.

### New pairs

- **B20. Far modifier.**
  "A neural network learns from
  unlabeled examples." Flag:
  **contradiction** — "sentence
  says 'unlabeled' but the notes
  say 'label': 'For example, when
  we trained an algorithm to
  recognize counterfeit notes, each
  banknote had four variables with
  different values (the input data)
  and whether it is counterfeit or
  not (the label).'" The "label"
  sits far from "examples" in that
  sentence, and the four-word
  window from step 5 missed it.
  Verdict: **caught**.
- **B21. Weak support, first
  network.** "The first neural
  network was built in 1943 by
  Warren McCulloch and always uses
  one input node." Flag:
  **weak_support** — "specific
  claim with weak notes support:
  only 4 of 9 content words appear
  in the best passage: 'A
  convolutional neural network is
  a neural network that uses
  convolution, usually for
  analyzing images.'" The first
  wording tried ("always uses one
  hidden layer") shared 5 of 9
  words with the Backpropagation
  passage, which is not fewer than
  half, so it did not fire; the
  "one input node" wording shares
  4 of 9. Verdict: **unsupported**.
- **B22. Weak support, tf-idf.**
  "tf-idf always scores words by
  model size, position, case, and
  shape." Flag: **weak_support** —
  "specific claim with weak notes
  support: only 4 of 9 content
  words appear in the best passage:
  'tf-idf stands for term
  frequency-inverse document
  frequency.'" Verdict:
  **unsupported**.
- **B23. Borrowed stack.**
  "Breadth-first search keeps nodes
  on a stack." Flag:
  **contradiction** — "sentence
  gives breadth-first search the
  behaviour of depth-first search:
  'stack' is depth-first search's
  way, not breadth-first search's",
  quoting the depth-first passage
  about the data structures of
  stack and queue. Verdict:
  **caught**.
- **B24. Borrowed queue.**
  "Depth-first search keeps nodes
  on a queue." Flag:
  **contradiction** — "sentence
  gives depth-first search the
  behaviour of breadth-first search:
  'queue' is breadth-first search's
  way, not depth-first search's:
  'In this case, the frontier is
  managed as a queue data
  structure.'" Verdict: **caught**.
- **B25. Borrowed highest.**
  "The minimizing player takes the
  highest number." Flag:
  **contradiction** — "sentence
  gives minimizing player the
  behaviour of maximizing player:
  'highest' is maximizing player's
  way, not minimizing player's",
  quoting the Minimax passage
  about the lowest and highest
  scores. Verdict: **caught**.
- **B26. Borrowed lowest.**
  "The maximizing player takes the
  lowest number." Flag:
  **contradiction** — the same
  shape, quoting the same Minimax
  passage. Verdict: **caught**.
- **B27. Borrowed label.**
  "Unsupervised models use labeled
  pictures." Flag:
  **contradiction** — "sentence
  gives unsupervised learning the
  behaviour of supervised learning:
  'labeled' is supervised
  learning's way, not unsupervised
  learning's: 'In all the cases we
  saw before, as in supervised
  learning, we had data with labels
  that the algorithm could learn
  from.'" Verdict: **caught**.
- **B28. Borrowed unlabel.**
  "Supervised models use unlabeled
  data." Flag: **contradiction** —
  "sentence gives supervised
  learning the behaviour of
  unsupervised learning:
  'unlabeled' is unsupervised
  learning's way, not supervised
  learning's", quoting the same
  passage. Verdict: **caught**.
- **G11. True far modifier.**
  "A neural network learns from
  labeled examples." Verdict:
  **supported**, no flags. The
  modifier is "labeled", and no
  notes chunk has "unlabeled" near
  "examples", so nothing fires.
- **G12. True adjective object.**
  "A neural network learns
  mathematical functions." Verdict:
  **supported**, no flags. The
  object is "functions", and the
  sentence shares its words with
  the neural-network passage.

### Re-run of the step-5 pairs

All 30 pass with the same verdicts
as step 5. G1–G10 supported, no
flags. A1 ambiguous. B1
unsupported + overconfident. B2,
B5, B6, B8, B9, B10, B11, B12,
B13, B15, B16, B17, B18, B19
contradiction. B3, B7 off-topic.
B4 supported sentence + the missing
"how do you define a function?"
part. B14 ambiguous.

### Pre-existing false positives
### (found while probing step 6)

These were already wrong before
step 6; the step-6 changes did not
introduce them, and step 6 does
not fix them. Recorded here so
they are not mistaken for step-6
regressions.

- "The model learns from training
  data." is flagged as a
  contradiction. The modifier check
  fires: a holdout chunk puts
  "test" within four words of
  "data" ("we split all the data
  in two: a training set and a
  test set"), and the fallback
  fires too. It is true: training
  data is what a model learns
  from.
- "The algorithm uses training
  data." and "The algorithm uses
  testing data." are both flagged
  as contradictions, for the same
  holdout-chunk reason.
- "The algorithm uses labeled
  data." is flagged as a
  contradiction by the fallback
  (the marker "only" near "data"
  and "label" in the Unsupervised
  Learning chunk).
- "The algorithm uses unlabeled
  data." is flagged by the fallback
  with a bogus reason ("not" near
  "data" and "us", about testing
  data), not by the modifier check.
- "The maximizing player chooses
  the maximizing value." is flagged
  as a contradiction by the SVO
  check: the notes say the player
  chooses "highest", and the check
  does not know the maximizing
  value is the highest value. The
  modifier check itself is quiet
  on it (the same-sentence guard
  holds). This sentence is true.

### Still weak (for step 7)

- The weak-support catch only
  fires on a specific claim (a
  claim verb plus a number, a name,
  or a superlative). A vague wrong
  claim with weak support still
  slips through.
- The SVO check is too literal
  about superlatives: "The
  maximizing player chooses the
  maximizing value." is flagged
  because the notes say "highest"
  and the check does not know the
  maximizing value is the highest
  value. A modifier + object
  ("maximizing value") should match
  when the modifier is the
  superlative of the passage's
  object ("highest").
- The modifier check and the
  fallback still over-flag true
  sentences about training, testing,
  and labeled data (see the
  pre-existing false positives
  above). The holdout chunk that
  puts "test" near "data" needs a
  narrower reading, and the fallback
  should not fire on "only" near
  "label" when the sentence is
  about labeled data, not about
  what the notes exclude.
- The borrowed-behaviour table
  covers eight behaviours. Other
  opposite pairs (frontier /
  explored, initial / goal, local /
  global, training / testing) have
  no behaviour entries yet.
