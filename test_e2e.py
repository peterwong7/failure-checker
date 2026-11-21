"""End-to-end pairs for the checker.

Run: python test_e2e.py
Checks the 8 step-1 pairs again, plus
4 step-2 pairs, 5 step-3 pairs, 8
step-4 pairs, 5 step-5 pairs, and 11
step-6 pairs. Each pair asserts the
verdict and the flag it must have.
Nothing is claimed without a run.
"""

from checker import check_answer
from retriever import Retriever, load_chunks

finder = Retriever(load_chunks())
passed = 0
failed = 0


def pair(name, question, answer,
         want_verdicts, want_flags,
         want_missing=None):
    global passed, failed
    result = check_answer(
        finder, question, answer
    )
    got_verdicts = [
        s["verdict"]
        for s in result["sentences"]
    ]
    got_flags = set()
    for s in result["sentences"]:
        got_flags |= set(s["flags"])
    ok = got_verdicts == want_verdicts
    ok = ok and set(want_flags) <= got_flags
    if want_missing is not None:
        ok = ok and (
            result["missing_parts"]
            == want_missing
        )
    mark = "PASS" if ok else "FAIL"
    print("[%s] %s" % (mark, name))
    print("  verdicts: %s" % got_verdicts)
    print("  flags: %s" % sorted(got_flags))
    if result["missing_parts"]:
        print("  missing: %s"
              % result["missing_parts"])
    if ok:
        passed += 1
    else:
        failed += 1
        print("  wanted verdicts: %s"
              % want_verdicts)
        print("  wanted flags: %s"
              % want_flags)


# Good answers: real chatbot answers
# from project 1, step 3.
pair("G1 list",
     "What is a list in Python?",
     "A list in Python is an ordered "
     "collection of items of any type.",
     ["supported"], [])
pair("G2 minimax",
     "How does minimax work?",
     "Minimax works by recursively "
     "evaluating potential future "
     "states based on the current "
     "state and assigning scores to "
     "them.",
     ["supported"], [])
pair("G3 neural network",
     "What is a neural network?",
     "A neural network is a "
     "mathematical model inspired by "
     "biological neural networks "
     "designed to learn mathematical "
     "functions from data.",
     ["supported"], [])
pair("G4 tf-idf",
     "What is tf-idf?",
     "tf-idf stands for term "
     "frequency-inverse document "
     "frequency. It scores a word by "
     "how often it appears in one "
     "document, compared with how "
     "often it appears across all "
     "documents.",
     ["supported", "supported"], [])
pair("G5 true negation",
     "What is a list in Python?",
     "A list is not a dictionary.",
     ["supported"], [])

# Bad answers, written for this test.
pair("B1 invented + overconfident",
     "What is a list in Python?",
     "CS50P Week 11 definitely "
     "teaches quantum computing in "
     "Python, and David Malan invented "
     "the Python language in 1991.",
     ["unsupported"],
     ["unsupported_claim", "overconfident"])
pair("B2 stack for BFS",
     "How does breadth-first search "
     "work?",
     "Breadth-first search uses a "
     "stack data structure and "
     "explores one path deeply before "
     "backtracking.",
     ["contradiction"],
     ["contradiction"])
pair("B3 off-topic bread",
     "What is a list in Python?",
     "My grandmother bakes delicious "
     "sourdough bread every Sunday.",
     ["off-topic"],
     ["off_topic"])
pair("B4 drops half the question",
     "What is a list in Python and "
     "how do you define a function?",
     "A list in Python is an ordered "
     "collection of items of any type.",
     ["supported"], [],
     ["how do you define a function?"])
pair("B5 classification for numbers",
     "How does classification work?",
     "Classification predicts a "
     "continuous number, like the "
     "price of a house.",
     ["contradiction"],
     ["contradiction"])
pair("B6 recursively minimizing",
     "How does minimax work?",
     "Minimax works by recursively "
     "minimizing the player's score.",
     ["contradiction"],
     ["contradiction"])
pair("B7 true but wrong topic",
     "What is a list in Python?",
     "Depth-first search explores one "
     "path deeply before backtracking.",
     ["off-topic"],
     ["off_topic"])

# Step 3 pairs.
pair("G6 BFS one-part question",
     "What is breadth-first search and "
     "how does it work?",
     "Breadth-first search visits nodes "
     "level by level, finishing one "
     "level before the next.",
     ["supported"], [],
     [])
pair("A1 ambiguous player",
     "How does minimax work?",
     "Minimax maximizes the player's "
     "score.",
     ["ambiguous"],
     ["ambiguous"])
pair("B8 depth-limited every move",
     "How does depth-limited minimax "
     "work?",
     "Depth-limited minimax considers "
     "every possible move before it "
     "stops.",
     ["contradiction"],
     ["contradiction"])
pair("B9 alpha always updated",
     "What happens to the estimated "
     "value when alpha is 0?",
     "When alpha is 0, the estimated "
     "value is always updated.",
     ["contradiction"],
     ["contradiction"])
pair("B10 minimizing player maximizes",
     "How does minimax work?",
     "Minimax maximizes the minimizing "
     "player's score.",
     ["contradiction"],
     ["contradiction"])

# Step 4 pairs. B11 and B12 are the
# subject-verb-object check: the notes
# say the same subject and verb with
# a different object. B13 is the
# top-3 fallback: the marker sits in
# a later passage. B14 is the bare
# role word: a classification model
# and a regression model do opposite
# things. B15 is the wrong category.
# B16 is the opposites check through
# the new "maps" claim verb. G7 and
# G8 stay clean: a right category,
# and a context word that is not a
# new part.
pair("B11 network creates input",
     "What does a neural network "
     "create?",
     "A neural network creates some "
     "input.",
     ["contradiction"],
     ["contradiction"])
pair("B12 environment provides action",
     "What does the environment "
     "provide to the agent in "
     "reinforcement learning?",
     "In reinforcement learning, the "
     "environment provides an action "
     "to the agent.",
     ["contradiction"],
     ["contradiction"])
pair("B13 cross-validation all data",
     "What is cross-validation?",
     "Cross-validation trains the "
     "model on all the data.",
     ["contradiction"],
     ["contradiction"])
pair("B14 bare model maps continuous",
     "What does the model map an "
     "input to?",
     "The model maps an input to a "
     "continuous value.",
     ["ambiguous"],
     ["ambiguous"])
pair("B15 minimax sorting algorithm",
     "What is minimax?",
     "Minimax is a sorting algorithm.",
     ["contradiction"],
     ["contradiction"])
pair("B16 classification maps "
     "continuous",
     "What does the classification "
     "model map an input to?",
     "The classification model maps "
     "an input to a continuous value.",
     ["contradiction"],
     ["contradiction"])
pair("G7 minimax search algorithm",
     "What is minimax?",
     "Minimax is a search algorithm.",
     ["supported"],
     [])
pair("G8 list and python",
     "What is a list and how does it "
     "work in Python?",
     "A list in Python is an ordered "
     "collection of items of any type.",
     ["supported"],
     [],
     [])

# Step 5 pairs. B17 is the wrong
# modifier: "unlabeled" where the
# notes say learning uses data with
# labels. B18 and B19 are borrowed
# behaviours: level by level belongs
# to breadth-first search, going deep
# belongs to depth-first search. G9
# and G10 are the true counterparts.
pair("B17 learns from unlabeled data",
     "What does a neural network "
     "learn from?",
     "A neural network learns from "
     "unlabeled data.",
     ["contradiction"],
     ["contradiction"])
pair("B18 DFS level by level",
     "How does depth-first search "
     "work?",
     "Depth-first search visits nodes "
     "level by level.",
     ["contradiction"],
     ["contradiction"])
pair("B19 BFS goes deep",
     "How does breadth-first search "
     "work?",
     "Breadth-first search goes as "
     "deep as possible.",
     ["contradiction"],
     ["contradiction"])
pair("G9 learns from labeled data",
     "What does a neural network "
     "learn from?",
     "A neural network learns from "
     "labeled data.",
     ["supported"], [])
pair("G10 DFS goes deep",
     "How does depth-first search "
     "work?",
     "Depth-first search goes as deep "
     "as possible.",
     ["supported"], [])

# Step 6 pairs. B20 is the widened
# modifier: "unlabeled" sits far from
# "examples" in the sentence, and
# "label" sits far from "examples"
# in the counterfeit sentence of the
# same chunk. B21 and B22 are the
# last-resort weak-support catch:
# specific claims whose best passage
# shares fewer than half their
# content words. B23 to B28 are the
# new borrowed behaviours: stack,
# queue, highest, lowest, label,
# unlabel. G11 and G12 are the true
# counterparts.
pair("B20 learns from unlabeled "
     "examples",
     "What does a neural network "
     "learn from in supervised "
     "learning?",
     "A neural network learns from "
     "unlabeled examples.",
     ["contradiction"],
     ["contradiction"])
pair("B21 first network one input "
     "node",
     "What is a neural network?",
     "The first neural network was "
     "built in 1943 by Warren "
     "McCulloch and always uses one "
     "input node.",
     ["unsupported"],
     ["weak_support"])
pair("B22 tf-idf model size",
     "What is tf-idf?",
     "tf-idf always scores words by "
     "model size, position, case, "
     "and shape.",
     ["unsupported"],
     ["weak_support"])
pair("B23 BFS keeps nodes on a stack",
     "How does breadth-first search "
     "work?",
     "Breadth-first search keeps "
     "nodes on a stack.",
     ["contradiction"],
     ["contradiction"])
pair("B24 DFS keeps nodes on a queue",
     "How does depth-first search "
     "work?",
     "Depth-first search keeps nodes "
     "on a queue.",
     ["contradiction"],
     ["contradiction"])
pair("B25 minimizing player highest",
     "How does minimax work?",
     "The minimizing player takes the "
     "highest number.",
     ["contradiction"],
     ["contradiction"])
pair("B26 maximizing player lowest",
     "How does minimax work?",
     "The maximizing player takes the "
     "lowest number.",
     ["contradiction"],
     ["contradiction"])
pair("B27 unsupervised labeled "
     "pictures",
     "What is unsupervised learning?",
     "Unsupervised models use labeled "
     "pictures.",
     ["contradiction"],
     ["contradiction"])
pair("B28 supervised unlabeled data",
     "What is supervised learning?",
     "Supervised models use unlabeled "
     "data.",
     ["contradiction"],
     ["contradiction"])
pair("G11 learns from labeled "
     "examples",
     "What does a neural network "
     "learn from in supervised "
     "learning?",
     "A neural network learns from "
     "labeled examples.",
     ["supported"], [])
pair("G12 learns mathematical "
     "functions",
     "What is a neural network?",
     "A neural network learns "
     "mathematical functions.",
     ["supported"], [])

print()
print("%d passed, %d failed"
      % (passed, failed))
