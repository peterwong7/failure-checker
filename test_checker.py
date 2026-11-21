"""Tiny unit tests, one per check.

Run: python test_checker.py
Each test prints PASS or FAIL. No test
is claimed to pass before it runs.
"""

from checker import (
    _borrowed_behaviour,
    _definition_category,
    _fallback_contradiction,
    _is_definition,
    _modifier_contradiction,
    _opp_attached,
    _pick_object,
    _svo_contradiction,
    _weak_support,
    ambiguous_player,
    ambiguous_role,
    check_answer,
    check_sentence,
    contradiction,
    content_stems,
    missing_parts,
    off_topic,
    overconfident,
    raw_words,
    split_sentences,
    stem,
    unsupported_claim,
)
from retriever import Retriever, load_chunks

finder = Retriever(load_chunks())
passed = 0
failed = 0


def check(name, got, want):
    global passed, failed
    if got == want:
        passed += 1
        print("PASS: %s" % name)
    else:
        failed += 1
        print("FAIL: %s (got %r, want %r)"
              % (name, got, want))


GOOD = (
    "A list in Python is an ordered "
    "collection of items of any type."
)
INVENTED = (
    "CS50P Week 11 teaches quantum "
    "computing in Python."
)
STACK = (
    "Breadth-first search uses a stack "
    "data structure."
)
BREAD = (
    "My grandmother bakes delicious "
    "sourdough bread every Sunday."
)
SURE_BAD = (
    "CS50P Week 11 definitely teaches "
    "quantum computing in Python."
)
SURE_GOOD = (
    "A list in Python is certainly an "
    "ordered collection of items."
)

# 1. unsupported_claim
flagged, _, _ = unsupported_claim(finder, GOOD)
check("supported sentence not flagged",
      flagged, False)
flagged, _, _ = unsupported_claim(finder, INVENTED)
check("invented sentence flagged",
      flagged, True)

# 2. contradiction
flagged, _, _ = contradiction(finder, STACK)
check("stack-for-BFS contradicts notes",
      flagged, True)
flagged, _, _ = contradiction(finder, GOOD)
check("good sentence not a contradiction",
      flagged, False)

# 3. off_topic
check("bread sentence is off-topic",
      off_topic(finder, "What is a list?",
                BREAD), True)
check("good sentence is on-topic",
      off_topic(finder, "What is a list?",
                GOOD), False)

# 4. missing_part
q = ("What is a list in Python and how "
     "do you define a function?")
missing = missing_parts(
    finder, q, split_sentences(GOOD)
)
check("function part is missing",
      len(missing), 1)
missing = missing_parts(
    finder, q,
    split_sentences(
        GOOD + " You define a function "
        "with the def keyword."
    ),
)
check("both parts covered",
      missing, [])

# 5. overconfident
check("certain + invented is overconfident",
      overconfident(finder, SURE_BAD), True)
check("certain + supported is not",
      overconfident(finder, SURE_GOOD), False)

# Whole-answer verdicts
result = check_answer(
    finder, "What is a list in Python?", GOOD
)
check("good answer verdict",
      result["sentences"][0]["verdict"],
      "supported")
result = check_answer(
    finder, "How does breadth-first "
    "search work?", STACK
)
check("stack answer verdict",
      result["sentences"][0]["verdict"],
      "contradiction")

print()
print("%d passed, %d failed"
      % (passed, failed))

# ---- Step 2 tests ----

# 6. stemmer: same word, different form
check("stem recursion/recursively",
      stem("recursively"), stem("recursion"))
check("stem lists/list",
      stem("lists"), stem("list"))
check("stem networks/network",
      stem("networks"), stem("network"))
check("stem searching/search",
      stem("searching"), stem("search"))
check("stem dictionaries/dictionary",
      stem("dictionaries"), stem("dictionary"))
check("stem functions/function",
      stem("functions"), stem("function"))
check("stem string stays string",
      stem("string"), "string")
check("stem tried/try",
      stem("tried"), stem("try"))

# 7. stemming helps the support check:
# "recursively" now matches "recursion"
# in the notes, so this is supported.
flagged, _, _ = unsupported_claim(
    finder,
    "Minimax works by recursively "
    "evaluating potential states."
)
check("recursively matches recursion",
      flagged, False)

# 8. new opposite pairs
DFS_QUEUE = (
    "Depth-first search uses a queue "
    "data structure."
)
flagged, _, _ = contradiction(finder, DFS_QUEUE)
check("depth-first with queue contradicts",
      flagged, True)
CLASS_NUM = (
    "Classification predicts a "
    "continuous number, like the price "
    "of a house."
)
flagged, _, _ = contradiction(finder, CLASS_NUM)
check("classification for numbers "
      "contradicts", flagged, True)

# 9. true negation: "A list is not a
# dictionary" is true, and the notes
# never say otherwise, so it must not
# be flagged as a contradiction.
TRUE_NEG = "A list is not a dictionary."
flagged, _, _ = contradiction(finder, TRUE_NEG)
check("true negation is not a "
      "contradiction", flagged, False)
result = check_answer(
    finder, "What is a list in Python?", TRUE_NEG
)
check("true negation verdict",
      result["sentences"][0]["verdict"],
      "supported")

# 10. false negation: the notes do
# assert the claim this denies, so
# it IS a contradiction.
FALSE_NEG = (
    "Minimax does not try to get the "
    "highest score."
)
flagged, _, _ = contradiction(finder, FALSE_NEG)
check("false negation is a contradiction",
      flagged, True)

# 11. off-topic against the question:
# a true sentence about a different
# notes topic is off-topic here.
MINIMAX_SENT = (
    "Minimax maximizes the player's "
    "score and uses recursion."
)
check("minimax sentence off-topic "
      "for lists",
      off_topic(finder, "What is a list "
                "in Python?", MINIMAX_SENT),
      True)
check("list sentence on-topic for lists",
      off_topic(finder, "What is a list "
                "in Python?", GOOD), False)

# 12. a sentence that only describes
# is not a contradiction: "DFS explores
# one path deeply" makes no claim the
# opposites check can refute, even
# though the notes contrast depth-first
# with breadth-first search.
DFS_SENT = (
    "Depth-first search explores one "
    "path deeply before backtracking."
)
flagged, _, _ = contradiction(finder, DFS_SENT)
check("describing sentence is not a "
      "contradiction", flagged, False)

# 13. stemming in missing parts: "define
# a function" is covered by a sentence
# that says "defines functions".
missing = missing_parts(
    finder,
    "What is a list and how do you "
    "define a function?",
    split_sentences(
        GOOD + " A function defines a "
        "reusable block of code."
    ),
)
check("stemmed function part covered",
      missing, [])

print()
print("Step 2: %d passed, %d failed"
      % (passed, failed))

# ---- Step 3 tests ----

# 14. ambiguous player: "Minimax
# maximizes the player's score" does
# not say which player, so it is
# ambiguous, not a contradiction.
AMBIG = "Minimax maximizes the player's score."
flagged, _, why = ambiguous_player(finder, AMBIG)
check("ambiguous player flagged",
      flagged, True)
check("ambiguous reason names both players",
      ("maximizing" in why
       and "minimizing" in why
       and "which player" in why),
      True)
check("ambiguous sentence is not a "
      "contradiction",
      contradiction(finder, AMBIG)[0], False)
result = check_answer(
    finder, "How does minimax work?", AMBIG
)
check("ambiguous sentence verdict",
      result["sentences"][0]["verdict"],
      "ambiguous")

# 15. clear player contradiction: the
# minimizing player maximizing is
# wrong, and so is the reverse.
CLEAR_MIN = (
    "Minimax maximizes the minimizing "
    "player's score."
)
flagged, _, _ = contradiction(finder, CLEAR_MIN)
check("minimizing player maximizing "
      "contradicts", flagged, True)
result = check_answer(
    finder, "How does minimax work?", CLEAR_MIN
)
check("clear player verdict",
      result["sentences"][0]["verdict"],
      "contradiction")
CLEAR_MAX = (
    "Minimax minimizes the maximizing "
    "player's score."
)
flagged, _, _ = contradiction(finder, CLEAR_MAX)
check("maximizing player minimizing "
      "contradicts", flagged, True)

# 16. definitions: "DFS is a search
# that explores deeply" only defines,
# so it is supported; "BFS is a search
# that uses a stack" also claims a data
# structure, so it is a contradiction.
DFS_DEF = (
    "Depth-first search is a search "
    "that explores deeply."
)
check("DFS definition recognised",
      _is_definition(finder, DFS_DEF), True)
check("list sentence is not a definition",
      _is_definition(finder, GOOD), False)
result = check_answer(
    finder, "How does depth-first search "
    "work?", DFS_DEF
)
check("DFS definition verdict",
      result["sentences"][0]["verdict"],
      "supported")
BFS_DEF = (
    "Breadth-first search is a search "
    "that uses a stack."
)
flagged, _, _ = contradiction(finder, BFS_DEF)
check("wrong definition contradicts",
      flagged, True)
result = check_answer(
    finder, "How does breadth-first "
    "search work?", BFS_DEF
)
check("wrong definition verdict",
      result["sentences"][0]["verdict"],
      "contradiction")

# 17. fallback: claims no listed pair
# covers, caught by a marker word in
# the best passage.
DLM = (
    "Depth-limited minimax considers "
    "every possible move before it "
    "stops."
)
flagged, _, _ = _fallback_contradiction(
    finder, DLM
)
check("depth-limited fallback fires",
      flagged, True)
ALPHA = (
    "When alpha is 0, the estimated "
    "value is always updated."
)
flagged, _, _ = _fallback_contradiction(
    finder, ALPHA
)
check("alpha fallback fires",
      flagged, True)
flagged, _, _ = _fallback_contradiction(
    finder, GOOD
)
check("fallback quiet on a good sentence",
      flagged, False)

# 18. missing parts: "What is BFS and
# how does it work?" is one idea, not
# two; "What is a list and what is a
# dictionary?" is two.
BFS_ANS = (
    "Breadth-first search visits nodes "
    "level by level, finishing one "
    "level before the next."
)
missing = missing_parts(
    finder,
    "What is breadth-first search and "
    "how does it work?",
    split_sentences(BFS_ANS),
)
check("BFS question is one part",
      missing, [])
missing = missing_parts(
    finder,
    "What is a list and what is a "
    "dictionary?",
    split_sentences(GOOD),
)
check("list and dictionary is two parts",
      len(missing), 1)

# Step 4.
#
# 19. subject-verb-object: the same
# subject and verb with a different
# object is a contradiction, and it
# stays quiet on good sentences.
NN_GOOD = (
    "A neural network is a function "
    "that takes some input and creates "
    "some output."
)
flagged, _, _ = _svo_contradiction(
    finder,
    "A neural network creates some "
    "input.",
)
check("svo creates input contradicts",
      flagged, True)
flagged, _, _ = _svo_contradiction(
    finder,
    "In reinforcement learning, the "
    "environment provides an action "
    "to the agent.",
)
check("svo provides action contradicts",
      flagged, True)
flagged, _, _ = _svo_contradiction(
    finder, NN_GOOD
)
check("svo quiet on good network",
      flagged, False)
G2 = (
    "Minimax works by recursively "
    "evaluating potential future "
    "states based on the current "
    "state and assigning scores to "
    "them."
)
flagged, _, _ = _svo_contradiction(
    finder, G2
)
check("svo quiet on good minimax",
      flagged, False)

# 20. fallback, top three passages:
# cross-validation is caught by a
# marker in a later passage, and the
# two-word rule keeps it quiet on
# good sentences.
flagged, _, _ = _fallback_contradiction(
    finder,
    "Cross-validation trains the "
    "model on all the data.",
)
check("top-3 fallback fires on "
      "cross-validation",
      flagged, True)
flagged, _, _ = _fallback_contradiction(
    finder, G2
)
check("fallback quiet on good minimax",
      flagged, False)
G3 = (
    "A neural network is a "
    "mathematical model inspired by "
    "biological neural networks "
    "designed to learn mathematical "
    "functions from data."
)
flagged, _, _ = _fallback_contradiction(
    finder, G3
)
check("fallback quiet on good network",
      flagged, False)

# 21. ambiguous beyond minimax: a
# bare "the model" is ambiguous
# because the notes have a
# classification model and a
# regression model doing opposite
# things. A qualified model is not
# ambiguous. The notes never say an
# agent maximizes or minimizes
# anything, so there is no agent
# case: that sentence is simply not
# ambiguous.
MODEL = (
    "The model maps an input to a "
    "continuous value."
)
flagged, _, why = ambiguous_role(
    finder, MODEL
)
check("bare model is ambiguous",
      flagged, True)
check("ambiguous reason names both "
      "models",
      "classification" in why
      and "regression" in why, True)
result = check_sentence(
    finder,
    "What does the model map an "
    "input to?",
    MODEL,
)
check("bare model verdict",
      result["verdict"], "ambiguous")
MODEL_C = (
    "The classification model maps "
    "an input to a continuous value."
)
flagged, _, _ = ambiguous_role(
    finder, MODEL_C
)
check("qualified model is not "
      "ambiguous",
      flagged, False)
result = check_sentence(
    finder,
    "What does the classification "
    "model map an input to?",
    MODEL_C,
)
check("qualified model verdict",
      result["verdict"], "contradiction")
flagged, _, _ = ambiguous_role(
    finder,
    "The agent maximizes the score.",
)
check("agent has no role case",
      flagged, False)

# 22. missing parts: "Python" is a
# context word, not a new part; a
# real new topic still splits.
missing = missing_parts(
    finder,
    "What is a list and how does it "
    "work in Python?",
    split_sentences(GOOD),
)
check("python part is not new",
      missing, [])
PYLESS = (
    "A list is an ordered collection "
    "of items."
)
missing = missing_parts(
    finder,
    "What is a list and how does it "
    "work in Python?",
    split_sentences(PYLESS),
)
check("python part is not new, "
      "python-less answer",
      missing, [])
missing = missing_parts(
    finder,
    "What is a list and how do you "
    "define a function?",
    split_sentences(GOOD),
)
check("function part is still new",
      missing,
      ["how do you define a function?"])

# 23. category definitions: "Minimax
# is a search algorithm" is supported,
# "Minimax is a sorting algorithm"
# is a contradiction.
flagged, _, _ = _definition_category(
    finder,
    "Minimax is a sorting algorithm.",
)
check("category check fires on "
      "sorting",
      flagged, True)
flagged, _, _ = _definition_category(
    finder,
    "Minimax is a search algorithm.",
)
check("category check quiet on "
      "search",
      flagged, False)
result = check_sentence(
    finder, "What is minimax?",
    "Minimax is a search algorithm.",
)
check("search category is supported",
      result["verdict"], "supported")
result = check_sentence(
    finder, "What is minimax?",
    "Minimax is a sorting algorithm.",
)
check("sorting category contradicts",
      result["verdict"], "contradiction")

print()
print("Step 4: %d passed, %d failed"
      % (passed, failed))

# ---- Step 5 tests ----

# 24. the object picker skips a
# preposition and an -ed adjective,
# and keeps the adjective as a
# modifier. "learns from unlabeled
# data" has object "data", preposition
# "from", modifier "unlabeled".
MISS1 = (
    "A neural network learns from "
    "unlabeled data."
)
raw = raw_words(MISS1)
i = raw.index("learns")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("pick object is data",
      (obj, obj_raw, prep),
      ("data", "data", "from"))
check("pick object keeps modifier",
      [m for m, _ in mods], ["unlabel"])
raw = raw_words(
    "A neural network learns from "
    "labeled data."
)
i = raw.index("learns")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("pick object is data, labeled",
      (obj, obj_raw, prep),
      ("data", "data", "from"))
raw = raw_words(
    "A neural network creates some "
    "input."
)
i = raw.index("creates")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("pick object is input, direct",
      (obj, obj_raw, prep),
      ("input", "input", ""))
check("pick object has no modifier",
      mods, [])
raw = raw_words("The network is trained.")
i = raw.index("is")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("last -ed word is the object",
      (obj, obj_raw), ("train", "trained"))

# 25. stems for the new opposite pair.
check("stem labeled",
      stem("labeled"), "label")
check("stem unlabeled",
      stem("unlabeled"), "unlabel")

# 26. the wrong modifier: "unlabeled"
# where the notes say learning uses
# data with labels. The true
# counterpart, "labeled", is fine,
# and so is a good network sentence.
TRUE1 = (
    "A neural network learns from "
    "labeled data."
)
flagged, _, why = _modifier_contradiction(
    finder, MISS1
)
check("unlabeled modifier contradicts",
      flagged, True)
check("modifier reason names labels",
      "labels" in why, True)
flagged, _, _ = _modifier_contradiction(
    finder, TRUE1
)
check("labeled modifier is fine",
      flagged, False)
flagged, _, _ = _modifier_contradiction(
    finder, G3
)
check("modifier quiet on good network",
      flagged, False)

# 27. the preposition slot: "learn
# from data" is not "learn data", so
# the SVO check stays quiet on the
# true sentence.
flagged, _, _ = _svo_contradiction(
    finder, TRUE1
)
check("svo quiet when prepositions "
      "differ", flagged, False)

# 28. borrowed behaviour: level by
# level belongs to breadth-first
# search, going deep belongs to
# depth-first search. Each side's own
# behaviour is fine.
MISS2 = (
    "Depth-first search visits nodes "
    "level by level."
)
TRUE2 = (
    "Breadth-first search visits nodes "
    "level by level."
)
DEEP_WRONG = (
    "Breadth-first search goes as deep "
    "as possible."
)
DEEP_RIGHT = (
    "Depth-first search goes as deep "
    "as possible."
)
flagged, _, why = _borrowed_behaviour(
    finder, MISS2
)
check("level borrowed from BFS",
      flagged, True)
check("borrowed reason names BFS",
      "breadth-first search" in why, True)
flagged, _, _ = _borrowed_behaviour(
    finder, TRUE2
)
check("level is BFS's own behaviour",
      flagged, False)
flagged, _, _ = _borrowed_behaviour(
    finder, DEEP_WRONG
)
check("deep borrowed from DFS",
      flagged, True)
flagged, _, _ = _borrowed_behaviour(
    finder, DEEP_RIGHT
)
check("deep is DFS's own behaviour",
      flagged, False)

# 29. whole-sentence verdicts for the
# five step-5 cases.
result = check_sentence(
    finder,
    "What does a neural network "
    "learn from?",
    MISS1,
)
check("unlabeled verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "What does a neural network "
    "learn from?",
    TRUE1,
)
check("labeled verdict",
      result["verdict"], "supported")
result = check_sentence(
    finder,
    "How does depth-first search "
    "work?",
    MISS2,
)
check("DFS level verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "How does breadth-first search "
    "work?",
    DEEP_WRONG,
)
check("BFS deep verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "How does depth-first search "
    "work?",
    DEEP_RIGHT,
)
check("DFS deep verdict",
      result["verdict"], "supported")

# ---- Step 6 tests ----

# 30. the object picker skips a
# known adjective and takes the next
# noun as the object, silently: no
# modifier is recorded. "learns
# mathematical functions" has object
# "functions", not "mathematical".
MATH = (
    "A neural network learns "
    "mathematical functions."
)
raw = raw_words(MATH)
i = raw.index("learns")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("pick object skips mathematical",
      (obj, obj_raw), ("func", "functions"))
check("pick object records no modifier",
      mods, [])
raw = raw_words(
    "A neural network learns logical "
    "functions."
)
i = raw.index("learns")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("pick object skips logical",
      (obj, obj_raw), ("func", "functions"))
raw = raw_words(
    "A neural network learns local "
    "functions."
)
i = raw.index("learns")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("pick object skips local",
      (obj, obj_raw), ("func", "functions"))
check("local records no modifier",
      mods, [])
raw = raw_words(MISS1)
i = raw.index("learns")
obj, obj_raw, prep, mods = _pick_object(
    finder, raw, i
)
check("unlabeled still a modifier",
      [m for m, _ in mods], ["unlabel"])

# 31. borrowed behaviour, new
# entries: stack, queue, highest,
# lowest, label, unlabel. Each
# side's own behaviour is fine.
STACK_WRONG = (
    "Breadth-first search keeps nodes "
    "on a stack."
)
STACK_RIGHT = (
    "Depth-first search keeps nodes "
    "on a stack."
)
QUEUE_WRONG = (
    "Depth-first search keeps nodes "
    "on a queue."
)
QUEUE_RIGHT = (
    "Breadth-first search keeps nodes "
    "on a queue."
)
HIGH_WRONG = (
    "The minimizing player takes the "
    "highest number."
)
HIGH_RIGHT = (
    "The maximizing player takes the "
    "highest number."
)
LOW_WRONG = (
    "The maximizing player takes the "
    "lowest number."
)
LOW_RIGHT = (
    "The minimizing player takes the "
    "lowest number."
)
LABEL_WRONG = (
    "Unsupervised models use labeled "
    "pictures."
)
LABEL_RIGHT = (
    "Supervised models use labeled "
    "pictures."
)
UNLABEL_WRONG = (
    "Supervised models use unlabeled "
    "data."
)
UNLABEL_RIGHT = (
    "Unsupervised models use "
    "unlabeled data."
)
for name, sent, want in [
    ("stack borrowed from DFS",
     STACK_WRONG, True),
    ("stack is DFS's own behaviour",
     STACK_RIGHT, False),
    ("queue borrowed from BFS",
     QUEUE_WRONG, True),
    ("queue is BFS's own behaviour",
     QUEUE_RIGHT, False),
    ("highest borrowed from maximizer",
     HIGH_WRONG, True),
    ("highest is maximizer's own",
     HIGH_RIGHT, False),
    ("lowest borrowed from minimizer",
     LOW_WRONG, True),
    ("lowest is minimizer's own",
     LOW_RIGHT, False),
    ("label borrowed from supervised",
     LABEL_WRONG, True),
    ("label is supervised's own",
     LABEL_RIGHT, False),
    ("unlabel borrowed from unsupervised",
     UNLABEL_WRONG, True),
    ("unlabel is unsupervised's own",
     UNLABEL_RIGHT, False),
]:
    flagged, _, why = _borrowed_behaviour(
        finder, sent
    )
    check(name, flagged, want)

# 32. the modifier check, widened
# to the sentence holding the
# object. "unlabeled examples" is
# caught through the counterfeit
# sentence, where "label" sits far
# from "examples". The true
# counterparts stay quiet, and so
# do the two sentences whole-chunk
# widening would have flagged.
FAR = (
    "A neural network learns from "
    "unlabeled examples."
)
FAR_TRUE = (
    "A neural network learns from "
    "labeled examples."
)
SUP_TRUE = (
    "The model learns from supervised "
    "examples."
)
MAX_TRUE = (
    "The maximizing player chooses "
    "the maximizing value."
)
flagged, _, why = _modifier_contradiction(
    finder, FAR
)
check("far unlabeled modifier "
      "contradicts", flagged, True)
check("far modifier reason names label",
      "label" in why, True)
flagged, _, _ = _modifier_contradiction(
    finder, FAR_TRUE
)
check("far labeled modifier is fine",
      flagged, False)
flagged, _, _ = _modifier_contradiction(
    finder, SUP_TRUE
)
check("modifier quiet on supervised "
      "examples", flagged, False)
flagged, _, _ = _modifier_contradiction(
    finder, MAX_TRUE
)
check("modifier quiet on maximizing "
      "value", flagged, False)

# 33. the opposite modifier must be
# attached to the object: after the
# object, or after a verb. "The
# minimizer chooses the lowest
# value" has "minimizer" before the
# verb, so it is the subject, not a
# modifier of "value". "Data with
# labels" has "labels" after "data".
check("subject before verb not "
      "attached",
      _opp_attached(
          ["minimiz", "player",
           "choose", "lowest",
           "value"],
          "value", "minimiz"),
      False)
check("modifier after object is "
      "attached",
      _opp_attached(
          ["data", "label"],
          "data", "label"),
      True)
check("modifier after verb is "
      "attached",
      _opp_attached(
          ["train", "use", "label",
           "data"],
          "data", "label"),
      True)

# 34. the last-resort weak-support
# check: a specific claim whose best
# passage shares fewer than half its
# content words. A true sentence
# shares most of its words, and a
# vague sentence has no specific
# marker, so neither fires.
FIRST_NET = (
    "The first neural network was "
    "built in 1943 by Warren "
    "McCulloch and always uses one "
    "input node."
)
TFIDF_WRONG = (
    "tf-idf always scores words by "
    "model size, position, case, "
    "and shape."
)
VAGUE = (
    "A neural network learns from "
    "data."
)
for name, sent, want in [
    ("first network weak support",
     FIRST_NET, True),
    ("tf-idf weak support",
     TFIDF_WRONG, True),
    ("good network no weak support",
     G3, False),
    ("labeled examples no weak "
     "support", FAR_TRUE, False),
    ("vague sentence no weak support",
     VAGUE, False),
]:
    flagged, _, why = _weak_support(
        finder, sent
    )
    check(name, flagged, want)
flagged, _, why = _weak_support(
    finder, FIRST_NET
)
check("weak support reason names count",
      "4 of 9" in why, True)

# 35. whole-sentence verdicts for
# the step-6 cases.
result = check_sentence(
    finder,
    "What does a neural network "
    "learn from in supervised "
    "learning?",
    FAR,
)
check("far unlabeled verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "What does a neural network "
    "learn from in supervised "
    "learning?",
    FAR_TRUE,
)
check("far labeled verdict",
      result["verdict"], "supported")
result = check_sentence(
    finder,
    "What is a neural network?",
    FIRST_NET,
)
check("first network verdict",
      result["verdict"], "unsupported")
check("first network flag",
      "weak_support" in result["flags"],
      True)
result = check_sentence(
    finder,
    "What is tf-idf?",
    TFIDF_WRONG,
)
check("tf-idf verdict",
      result["verdict"], "unsupported")
check("tf-idf flag",
      "weak_support" in result["flags"],
      True)
result = check_sentence(
    finder,
    "How does breadth-first search "
    "work?",
    STACK_WRONG,
)
check("BFS stack verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "How does depth-first search "
    "work?",
    QUEUE_WRONG,
)
check("DFS queue verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "How does minimax work?",
    HIGH_WRONG,
)
check("minimizing highest verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "How does minimax work?",
    LOW_WRONG,
)
check("maximizing lowest verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "What is unsupervised learning?",
    LABEL_WRONG,
)
check("unsupervised label verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "What is supervised learning?",
    UNLABEL_WRONG,
)
check("supervised unlabel verdict",
      result["verdict"], "contradiction")
result = check_sentence(
    finder,
    "What is a neural network?",
    MATH,
)
check("mathematical functions verdict",
      result["verdict"], "supported")

print()
print("Step 6: %d passed, %d failed"
      % (passed, failed))
