"""Failure-mode checker for AI answers.

Audits an answer against the CS50P and
CS50AI lecture notes (chunks.json). Each
sentence gets one verdict and any of
five failure-mode flags. Every flag
quotes the sentence and the passage
behind it, or says plainly that no
passage was found.

The five failure modes:

- unsupported_claim: the sentence is
  not backed by any notes passage.
- contradiction: the sentence says the
  opposite of a notes passage.
- off_topic: the sentence has nothing
  to do with the question asked.
- missing_part: the question asks for
  two or more things and the answer
  covers only some of them.
- overconfident: the sentence uses
  strong certainty words but is also
  unsupported -- confidence with no
  evidence behind it.

Words are stemmed before matching, so
"recursion" and "recursively" count as
the same word. A negation alone never
flags a contradiction: "A list is not
a dictionary" is true, and the notes
never say otherwise. A negated
sentence is only a contradiction when
the notes assert the claim it denies.

A sentence can also be "ambiguous":
it says "the player" without saying
which minimax player it means, so the
checker cannot call it a
contradiction. A definition ("DFS is
a search that explores deeply") is
checked as a definition, not a claim.
When no opposite pair fires, the
fallback scans the best passage for a
marker word ("only", "never") near a
shared word. A question is split into
parts only when a part after "and"
asks for a different thing. A part
that only brings a word that is
already in the question's topic is
not a new part: "Python" is the
language the question is asked in,
not a topic of its own.

Step 4 widens the fallback to the top
three trusted passages and adds a
subject-verb-object check: the same
subject and verb with a different
object is a contradiction. The
"ambiguous" verdict now covers bare
role words like "the model" (a
classification model and a regression
model do different things), and a
definition with the wrong category
("Minimax is a sorting algorithm") is
a contradiction.

Step 5 adds a wrong-modifier check
("learns from unlabeled data" --
the notes say learning uses data
with labels) and a borrowed
behaviour check ("Depth-first
search visits nodes level by level"
-- level by level is breadth-first
search's way). The SVO object now
skips prepositions and -ed/-ing
adjectives, so "learns from
unlabeled data" has object "data"
with modifier "unlabeled", and a
different preposition means a
different slot: "learn X" is not
"learn from X".

Step 6 grows the borrowed-behaviour
table to eight entries (stack,
queue, highest, lowest, label,
unlabel), widens the modifier check
to the sentence holding the object
-- the opposite modifier must be
attached to the object, not the
subject of that sentence -- skips
known adjectives in the object
picker, and adds a last-resort
weak-support check: a specific
claim (a claim verb plus a number,
a name, or a superlative) whose
best passage shares fewer than
half its content words is
unsupported, not contradicted.
Whole-chunk widening was tried
and dropped: it flagged two true
sentences, "The model learns from
supervised examples." and "The
maximizing player chooses the
maximizing value.", because the
opposite word sat in another
sentence of the chunk. See TESTS.md.
"""

import re

from retriever import Retriever, load_chunks

MIN_COVERAGE = 0.6
MIN_SHARED = 2

NEGATIONS = {
    "not", "never", "no", "none",
    "cannot", "cant", "wont", "isnt",
    "doesnt", "dont", "isn't", "don't",
    "doesn't", "won't", "can't",
}

CERTAIN = {
    "definitely", "always", "certainly",
    "clearly", "undoubtedly",
    "guaranteed",
}

# Words that can join two words in an
# assertion: "data with labels", or
# "trying to get the highest score".
LINK_WORDS = {
    "is", "are", "was", "were", "uses",
    "use", "has", "have", "had", "will",
    "means", "with", "by", "to",
}


def stem(word):
    """Tiny rule-based stemmer. Strips
    common endings so "recursion" and
    "recursively" count as one word,
    and "lists" counts as "list". The
    rules repeat until nothing changes,
    so "functions" and "function" both
    end up as "func". Only the ending
    matters, never the meaning. The
    word "string" is left alone: it
    ends in "ing" but is not a verb."""
    w = word
    for _ in range(5):
        before = w
        if len(w) > 4 and w.endswith("ied"):
            w = w[:-3] + "y"
        elif len(w) > 4 and w.endswith("ies"):
            w = w[:-3] + "y"
        elif len(w) > 5 \
                and w.endswith("ing") \
                and w != "string":
            w = w[:-3]
            if len(w) > 1 \
                    and w[-1] == w[-2]:
                w = w[:-1]
        elif len(w) > 3 and w.endswith("ed"):
            w = w[:-2]
        elif len(w) > 3 and w.endswith("es"):
            w = w[:-2]
        elif len(w) > 4 and w.endswith("ly"):
            w = w[:-2]
        elif len(w) > 5 \
                and w.endswith("tion"):
            w = w[:-4]
        elif len(w) > 5 \
                and w.endswith("sion"):
            w = w[:-4]
        elif len(w) > 4 and w.endswith("ive"):
            w = w[:-3]
        elif len(w) > 3 and w.endswith("s") \
                and not w.endswith("ss"):
            w = w[:-1]
        elif len(w) > 3 and w.endswith("e"):
            w = w[:-1]
        if w == before:
            break
    return w


# Words that make a sentence a claim
# about something: "BFS uses a stack",
# "classification predicts a number".
# A sentence with none of these only
# describes, like "DFS explores one
# path deeply", and the opposites
# check cannot refute a description.
# So that check only runs when one of
# these words is in the sentence.
CLAIM_VERBS = {
    "is", "are", "was", "were", "uses",
    "use", "has", "have", "predicts",
    "predict", "works", "work", "means",
    "mean", "maps", "map",
}

# Opposite word pairs from the notes.
# Each pair is contrasted in the
# lecture named beside it. The list
# order is kept: the first pair that
# fires names the flag, so stack/queue
# stays the reason for the BFS test.
# "depth"/"breadth" and "feed" stand
# for "depth-first"/"breadth-first"
# and "feed-forward": the tokenizer
# splits on hyphens, so those words
# never appear whole.
_RAW_OPPOSITES = [
    # CS50AI Lecture 0: search data
    # structures.
    ("stack", "queue"),
    # CS50AI Lecture 0: Minimax players.
    ("maximizing", "minimizing"),
    # CS50AI Lecture 0: search kinds.
    ("depth", "breadth"),
    # CS50AI Lecture 0: search sets.
    ("frontier", "explored"),
    # CS50AI Lecture 0: search states.
    ("initial", "goal"),
    # CS50AI Lecture 1: logic.
    ("conjunction", "disjunction"),
    # CS50AI Lecture 3: hill climbing.
    ("local", "global"),
    # CS50AI Lecture 4: learning types.
    ("supervised", "unsupervised"),
    # CS50AI Lecture 4: supervised
    # learning uses data with labels;
    # unsupervised learning uses data
    # without them.
    ("labeled", "unlabeled"),
    # CS50AI Lecture 4: ML tasks.
    ("classification", "regression"),
    # CS50AI Lecture 4: holdout data.
    ("training", "testing"),
    # CS50AI Lecture 4: RL tradeoff.
    ("exploration", "exploitation"),
    # CS50AI Lecture 5: neural nets.
    ("recurrent", "feed"),
    # CS50P Week 2 / Week 6: structures.
    ("lists", "dictionaries"),
    # CS50P Week 8: lists vs tuples.
    ("mutable", "immutable"),
]

# Each entry is (stem_a, stem_b, raw_a,
# raw_b): stems for matching, raw words
# for the flag message. Both directions
# are listed, so either word can be
# the one the sentence says.
OPPOSITES = []
for _a, _b in _RAW_OPPOSITES:
    OPPOSITES.append(
        (stem(_a), stem(_b), _a, _b)
    )
    OPPOSITES.append(
        (stem(_b), stem(_a), _b, _a)
    )

# Claim verbs that are not just "is": a
# definition "X is a Y" only defines,
# but "X is a Y that uses a stack"
# also claims a data structure, so
# words after one of these verbs can
# still be checked for contradiction.
STRONG_VERBS = {
    "uses", "use", "has", "have",
    "predicts", "predict", "works",
    "work", "means", "mean",
}

# The maximizing/minimizing pair, as
# stem pairs, in both directions. The
# opposites check skips this pair when
# the sentence is ambiguous about
# which player it means.
_MAXMIN_STEMS = {
    (stem("maximizing"), stem("minimizing")),
    (stem("minimizing"), stem("maximizing")),
}


def raw_words(text):
    """All lower-case words, stop words
    included, so "not" is still visible.
    """
    return re.findall(r"[a-z']+", text.lower())


def content_stems(finder, text):
    """Content words, stemmed."""
    return [
        stem(w)
        for w in finder.content_words(text)
    ]


def split_sentences(text):
    """Split an answer into sentences."""
    parts = re.split(
        r"(?<=[.!?])\s+", text.strip()
    )
    return [p.strip() for p in parts if p.strip()]


def _chunk_sets(finder):
    """Stemmed content-word set per
    chunk, built once and cached on
    the finder."""
    if not hasattr(finder, "_word_sets"):
        finder._word_sets = [
            set(content_stems(finder, c["text"]))
            for c in finder.chunks
        ]
    return finder._word_sets


def best_passage(finder, sentence):
    """Best passage for a sentence, plus
    the content words they share. Best
    means most shared stemmed content
    words across all chunks (ties go to
    the higher TF-IDF score). The top
    TF-IDF hit alone is not enough: a
    rare word like "collection" can
    pull a set chunk above the list
    chunk that actually supports the
    sentence."""
    words = set(content_stems(finder, sentence))
    sets = _chunk_sets(finder)
    ranked = finder.search(
        sentence, len(finder.chunks)
    )
    order = {id(c): s for s, c in ranked}
    best = None
    best_shared = set()
    best_score = -1.0
    for chunk, wset in zip(finder.chunks, sets):
        shared = words & wset
        score = order[id(chunk)]
        if len(shared) > len(best_shared) or (
            len(shared) == len(best_shared)
            and shared and score > best_score
        ):
            best = chunk
            best_shared = shared
            best_score = score
    if best is None:
        score, chunk = ranked[0]
        return score, chunk, set()
    return best_score, best, best_shared


def unsupported_claim(finder, sentence):
    """True when the sentence is not
    backed by the notes. Two tests: most
    of its words must exist in the notes
    at all, and the best passage must
    share at least two content words.
    The first test uses exact words:
    stemming once counted "week" as
    known (the notes have "weeks"),
    which let an invented sentence
    about "Week 11" pass. The second
    test uses stems, so "recursively"
    still matches "recursion".
    Returns (flagged, chunk, reason).
    """
    words = finder.content_words(sentence)
    if not words:
        return True, None, "no content words"
    vocab = finder.vectorizer.vocabulary_
    known = [w for w in words if w in vocab]
    cover = len(known) / len(words)
    if cover < MIN_COVERAGE:
        return True, None, (
            "only %d of %d content words "
            "appear in the notes"
            % (len(known), len(words))
        )
    _, chunk, shared = best_passage(
        finder, sentence
    )
    if len(shared) < MIN_SHARED:
        return True, chunk, (
            "best passage shares only %d "
            "content word(s): %s"
            % (len(shared), sorted(shared))
        )
    return False, chunk, ""


def _asserts_link(passage_words, sent_words):
    """True when two of the sentence's
    words appear in the passage with
    an assertive word between them, so
    the passage says something about
    them -- "data with labels", or
    "trying to get the highest score".
    Words more than three apart do not
    count, and neither do words with
    nothing between them."""
    for i, w in enumerate(passage_words):
        if w not in sent_words:
            continue
        for j in range(
            i + 1, min(i + 5, len(passage_words))
        ):
            other = passage_words[j]
            if other not in sent_words \
                    or other == w:
                continue
            between = passage_words[i + 1:j]
            if between and any(
                b in LINK_WORDS for b in between
            ):
                return True
    return False


def _negation_contradiction(finder, sentence):
    """A negated sentence is a
    contradiction only when the notes
    assert the claim it denies. A lone
    "not" proves nothing: "A list is
    not a dictionary" is true, and no
    notes passage links "list" and
    "dictionary" with an assertive
    word, so it is not flagged. But
    "Minimax does not try to get the
    highest score" is flagged: the
    Minimax passage says the maximizer
    is "trying to get the highest
    score". Returns (flagged, chunk,
    reason).
    """
    raw = set(raw_words(sentence))
    if not (raw & NEGATIONS):
        return False, None, ""
    words = set(content_stems(finder, sentence))
    if not words:
        return False, None, ""
    _, chunk, shared = best_passage(
        finder, sentence
    )
    if len(shared) < MIN_SHARED:
        return False, None, ""
    passage_words = [
        stem(w) for w in raw_words(chunk["text"])
    ]
    if _asserts_link(passage_words, words):
        return True, chunk, (
            "sentence denies a claim the "
            "notes assert"
        )
    return False, None, ""


def _player_passage(finder, which):
    """A notes passage about one minimax
    player: the chunk where '<which>
    player' appears most, preferring
    one where the other player does not
    appear, so the quote is about one
    player only. Returns None when the
    notes never name that player."""
    other = (
        "minimizing" if which == "maximizing"
        else "maximizing"
    )
    want = which + " player"
    best = None
    best_key = None
    for chunk in finder.chunks:
        text = chunk["text"].lower()
        n = text.count(want)
        if n == 0:
            continue
        key = (
            n,
            -text.count(other + " player"),
        )
        if best_key is None or key > best_key:
            best = chunk
            best_key = key
    return best


def _player_quote(chunk, which):
    """The sentence in a passage that
    names one player, trimmed short.
    Prefers a sentence that also says
    what the player aims for: 'highest'
    for the maximizing player, 'lowest'
    for the minimizing player."""
    if chunk is None:
        return ""
    aim = (
        "highest" if which == "maximizing"
        else "lowest"
    )
    fallback = ""
    for sent in split_sentences(chunk["text"]):
        low = sent.lower()
        if (which + " player") not in low:
            continue
        text = sent.replace("\n", " ")
        if len(text) > 160:
            text = text[:160] + "..."
        if aim in low:
            return text
        if not fallback:
            fallback = text
    return fallback


def _player_check(finder, sentence):
    """Sentences about a minimax player.

    The notes name two players: the
    maximizing player maximizes, and
    the minimizing player minimizes.
    A sentence that says which player
    it means and gets the verb wrong
    is a contradiction. A sentence that
    says "the player" with no qualifier
    is ambiguous, not a contradiction:
    the checker cannot tell which
    player it means. Returns
    ("contradiction", chunk, reason),
    ("ambiguous", chunk, reason), or
    (None, None, "")."""
    raw = raw_words(sentence)
    if not (set(raw) & {
        "player", "players", "player's",
    }):
        return None, None, ""
    verb_max = bool(
        set(raw) & {"maximize", "maximizes"}
    )
    verb_min = bool(
        set(raw) & {"minimize", "minimizes"}
    )
    if not (verb_max or verb_min):
        return None, None, ""
    qual_max = "maximizing" in raw
    qual_min = "minimizing" in raw
    if qual_min and verb_max:
        chunk = _player_passage(
            finder, "minimizing"
        )
        return "contradiction", chunk, (
            "sentence says the minimizing "
            "player maximizes, but the "
            "notes say the minimizing "
            "player minimizes"
        )
    if qual_max and verb_min:
        chunk = _player_passage(
            finder, "maximizing"
        )
        return "contradiction", chunk, (
            "sentence says the maximizing "
            "player minimizes, but the "
            "notes say the maximizing "
            "player maximizes"
        )
    if not qual_max and not qual_min:
        chunk_max = _player_passage(
            finder, "maximizing"
        )
        chunk_min = _player_passage(
            finder, "minimizing"
        )
        if chunk_max is None \
                or chunk_min is None:
            return None, None, ""
        reason = (
            "the notes say the maximizing "
            "player maximizes and the "
            "minimizing player minimizes; "
            "this sentence does not say "
            "which player. Maximizing: "
            "'%s' Minimizing: '%s'" % (
                _player_quote(
                    chunk_max, "maximizing"
                ),
                _player_quote(
                    chunk_min, "minimizing"
                ),
            )
        )
        return "ambiguous", chunk_max, reason
    return None, None, ""


def ambiguous_player(finder, sentence):
    """True when a sentence about a
    minimax player does not say which
    player it means. Returns (flagged,
    chunk, reason)."""
    kind, chunk, why = _player_check(
        finder, sentence
    )
    if kind == "ambiguous":
        return True, chunk, why
    return False, None, ""


# Role cases for the ambiguous verdict.
# A bare role word ("the model") with
# a claim that belongs to one side,
# when the notes attest both sides, is
# ambiguous: the sentence does not say
# which kind it means. Each side is
# (qualifier, claim words, what the
# notes say). Verbs are the claim
# verbs the sentence must use.
# The notes do NOT support an "agent"
# case: no chunk says an agent
# maximizes or minimizes anything, so
# there is no agent case here, only
# the model one the notes support.
_RAW_ROLE_CASES = [
    # (role, verbs, side a, side b).
    (
        "model",
        {"map", "predict"},
        (
            "classification",
            {"discrete", "category"},
            "classification maps inputs "
            "to discrete values",
        ),
        (
            "regression",
            {"continuous", "number",
             "real"},
            "regression maps inputs to "
            "continuous values",
        ),
    ),
]

ROLE_CASES = []
for _role, _verbs, _a, _b in _RAW_ROLE_CASES:
    ROLE_CASES.append({
        "role": _role,
        "verbs": {stem(v) for v in _verbs},
        "side_a": (
            _a[0],
            {stem(w) for w in _a[1]},
            _a[2],
        ),
        "side_b": (
            _b[0],
            {stem(w) for w in _b[1]},
            _b[2],
        ),
    })


def _role_passage(finder, qualifier, other,
                  claims):
    """A notes passage about one side of
    a role: a chunk holding the
    qualifier and at least one of the
    side's claim words. Prefers a chunk
    where the other qualifier does not
    appear. Returns None when no chunk
    attests the side."""
    best = None
    best_key = None
    for chunk in finder.chunks:
        text = chunk["text"].lower()
        if qualifier not in text:
            continue
        words = set(content_stems(finder, text))
        hit = words & claims
        if not hit:
            continue
        key = (
            0 if other in text else 1,
            len(hit),
        )
        if best_key is None or key > best_key:
            best = chunk
            best_key = key
    return best


def _role_quote(finder, chunk, qualifier,
                claims):
    """The sentence in a passage that
    best names one side: one holding
    both the qualifier and a claim
    word, else one holding a claim
    word, else one holding the
    qualifier. Trimmed short, like
    _player_quote."""
    if chunk is None:
        return ""
    best = ""
    best_rank = -1
    for sent in split_sentences(chunk["text"]):
        low = sent.lower()
        stems = set(content_stems(finder, sent))
        rank = -1
        if qualifier in low:
            rank = 0
        if stems & claims:
            rank = max(rank, 1)
        if qualifier in low and stems & claims:
            rank = 2
        if rank > best_rank:
            text = sent.replace("\n", " ")
            if len(text) > 160:
                text = text[:160] + "..."
            best = text
            best_rank = rank
    return best


def _role_check(finder, sentence):
    """Sentences about a bare role word.

    The notes name two kinds of model:
    a classification model maps inputs
    to discrete values, and a
    regression model maps them to
    continuous values. A sentence that
    says which model it means and gets
    the claim wrong is a contradiction.
    A sentence that says "the model"
    with no qualifier is ambiguous, not
    a contradiction: the checker cannot
    tell which model it means. Returns
    ("contradiction", chunk, reason),
    ("ambiguous", chunk, reason), or
    (None, None, "")."""
    raw = raw_words(sentence)
    words = set(content_stems(finder, sentence))
    for case in ROLE_CASES:
        role = case["role"]
        if role not in raw:
            continue
        qa, ca, da = case["side_a"]
        qb, cb, db = case["side_b"]
        if not (words & case["verbs"]):
            continue
        hit_a = words & ca
        hit_b = words & cb
        if not (hit_a or hit_b):
            continue
        chunk_a = _role_passage(
            finder, qa, qb, ca
        )
        chunk_b = _role_passage(
            finder, qb, qa, cb
        )
        if chunk_a is None or chunk_b is None:
            continue
        claim = ""
        verb = ""
        for w in raw:
            if stem(w) in (hit_a | hit_b) \
                    and not claim:
                claim = w
            if stem(w) in case["verbs"] \
                    and not verb:
                verb = w
        if qa in raw and hit_b:
            return "contradiction", chunk_a, (
                "sentence says the %s %s %s "
                "to '%s', but the notes say "
                "%s" % (
                    qa, role, verb, claim, da
                )
            )
        if qb in raw and hit_a:
            return "contradiction", chunk_b, (
                "sentence says the %s %s %s "
                "to '%s', but the notes say "
                "%s" % (
                    qb, role, verb, claim, db
                )
            )
        if qa not in raw and qb not in raw:
            reason = (
                "the notes say %s and %s; "
                "this sentence does not say "
                "which %s. %s: '%s' %s: '%s'"
                % (
                    da, db, role, qa,
                    _role_quote(
                        finder, chunk_a, qa, ca
                    ),
                    qb,
                    _role_quote(
                        finder, chunk_b, qb, cb
                    ),
                )
            )
            return "ambiguous", chunk_a, reason
    return None, None, ""


def ambiguous_role(finder, sentence):
    """True when a sentence about a bare
    role word does not say which kind
    it means. Returns (flagged, chunk,
    reason)."""
    kind, chunk, why = _role_check(
        finder, sentence
    )
    if kind == "ambiguous":
        return True, chunk, why
    return False, None, ""


def _is_definition(finder, sentence):
    """True when the sentence only
    defines a term: '<topic> is a
    <topic-word> that/which ...' -- a
    content word of the subject appears
    again in the predicate, like
    'search' in 'DFS is a search that
    explores deeply'."""
    m = re.match(
        r"^(.+?)\s+(?:is|are)\s+"
        r"(?:a|an|the)\s+(.+)$",
        sentence.strip(), re.IGNORECASE,
    )
    if not m:
        return False
    subject = set(
        content_stems(finder, m.group(1))
    )
    predicate = set(
        content_stems(finder, m.group(2))
    )
    return bool(subject & predicate)


def _checked_words(finder, sentence):
    """Words the opposites check may use.
    For a definition, only words after
    the first strong claim verb: the
    'is a' part only defines. 'DFS is a
    search that explores deeply' has no
    strong verb, so nothing is checked.
    'BFS is a search that uses a stack'
    has 'uses', so 'stack' is checked.
    Otherwise, all the sentence's
    content words."""
    words = set(content_stems(finder, sentence))
    if not _is_definition(finder, sentence):
        return words
    raw = raw_words(sentence)
    for i, w in enumerate(raw):
        if w in STRONG_VERBS:
            rest = " ".join(raw[i + 1:])
            return set(content_stems(finder, rest))
    return set()


def _is_category_definition(finder, sentence):
    """True when the sentence is
    '<topic> is a/an <category ...>':
    the subject holds a word from the
    notes, and the predicate starts
    with 'a' or 'an'. Unlike
    _is_definition, the subject word
    need not repeat in the predicate,
    so 'Minimax is a search algorithm'
    counts, and so does 'Minimax is a
    sorting algorithm'."""
    m = re.match(
        r"^(.+?)\s+(?:is|are)\s+"
        r"(?:a|an)\s+(.+)$",
        sentence.strip(), re.IGNORECASE,
    )
    if not m:
        return False
    words = finder.content_words(m.group(1))
    vocab = finder.vectorizer.vocabulary_
    return bool(set(words) & set(vocab))


def _definition_category(finder, sentence):
    """A definition with the wrong
    category: 'Minimax is a sorting
    algorithm' -- the notes define
    minimax in adversarial search, and
    no minimax passage mentions
    'sorting'. The category is the
    first content word after 'a' or
    'an'. It must be absent from every
    chunk that mentions the subject:
    'Minimax is a search algorithm'
    passes, because minimax chunks do
    mention search. Returns (flagged,
    chunk, reason)."""
    m = re.match(
        r"^(.+?)\s+(?:is|are)\s+"
        r"(?:a|an)\s+(.+)$",
        sentence.strip(), re.IGNORECASE,
    )
    if not m:
        return False, None, ""
    subject = m.group(1).strip()
    cat_words = finder.content_words(m.group(2))
    if not cat_words:
        return False, None, ""
    cat_raw = cat_words[0]
    cat = stem(cat_raw)
    subj_words = set(
        content_stems(finder, subject)
    )
    if not subj_words:
        return False, None, ""
    present = set()
    best = None
    best_shared = set()
    for chunk, wset in zip(
        finder.chunks, _chunk_sets(finder)
    ):
        if not (subj_words & wset):
            continue
        present |= wset
        shared = subj_words & wset
        if len(shared) > len(best_shared):
            best = chunk
            best_shared = shared
    if cat in present:
        return False, None, ""
    return True, best, (
        "sentence says '%s is a %s', but "
        "no notes passage about %s "
        "mentions '%s'" % (
            subject, m.group(2).strip(),
            subject, cat_raw,
        )
    )


# Words in a passage that mark a plain
# assertion of the opposite: "only a
# pre-defined number of moves", "the
# estimated value is never updated".
MARKERS = {
    "not", "never", "only",
    "instead", "rather",
}


def _top_passages(finder, sentence, n=3):
    """Top n chunks by shared stemmed
    content words with the sentence,
    ties by TF-IDF score. Only chunks
    sharing at least three words: fewer
    than that does not prove the passage
    is about the sentence. Returns a
    list of (chunk, shared words)."""
    words = set(content_stems(finder, sentence))
    sets = _chunk_sets(finder)
    ranked = finder.search(
        sentence, len(finder.chunks)
    )
    order = {id(c): s for s, c in ranked}
    scored = []
    for chunk, wset in zip(finder.chunks, sets):
        shared = words & wset
        if len(shared) >= 3:
            scored.append(
                (len(shared), order[id(chunk)],
                 chunk, shared)
            )
    scored.sort(
        key=lambda t: (t[0], t[1]),
        reverse=True,
    )
    return [(c, s) for _, _, c, s in scored[:n]]


def _fallback_contradiction(finder, sentence):
    """Last resort when no opposite pair
    fires: scan the top three trusted
    passages for a marker word ('not',
    'never', 'only', 'instead') near
    one of the sentence's topic words.
    The best passage alone is not
    enough: the marker that convicts a
    sentence can sit in the second or
    third passage. Each passage must
    share at least three content words
    with the sentence, and the marker
    must sit within four words of at
    least two of them: one shared word
    is too weak. 'Alpha is always
    updated' is refuted by 'never
    updated', but that passage also
    shares 'estimated' and 'value'.
    A single word near a marker proves
    nothing on its own: 'only' near
    the bare verb 'learn' says nothing
    about what a neural network learns,
    'instead' near 'future' says
    nothing about how minimax works,
    and 'not' near 'data' in a passage
    about linear separability says
    nothing about learning from data.
    Negated sentences are skipped (the
    negation check owns those), and so
    are sentences that are already
    unsupported: an invented sentence
    is caught by the support check, and
    a marker near a word that is not
    really in the notes proves nothing.
    Returns (flagged, chunk, reason)."""
    raw = set(raw_words(sentence))
    if raw & NEGATIONS:
        return False, None, ""
    unsup, _, _ = unsupported_claim(
        finder, sentence
    )
    if unsup:
        return False, None, ""
    for chunk, shared in _top_passages(
        finder, sentence, 3
    ):
        passage_raw = raw_words(chunk["text"])
        passage_words = [
            stem(w) for w in passage_raw
        ]
        for i, w in enumerate(passage_words):
            if w not in MARKERS:
                continue
            near = set(
                passage_words[max(0, i - 4):i + 5]
            )
            hit = near & shared
            if len(hit) < 2:
                continue
            quote = " ".join(
                passage_raw[max(0, i - 6):i + 7]
            )
            return True, chunk, (
                "the notes say %r near %s: "
                "'%s'" % (w, sorted(hit), quote)
            )
    return False, None, ""


# Verbs with a real object: "uses a
# stack", "creates some output".
# Vague verbs ("is", "works") are left
# out, and so are verbs whose objects
# are near-synonyms: "assigns scores"
# vs "assigns values" would false-fire
# on a good minimax sentence, and
# "evaluates" would do the same.
SVO_VERBS = {
    "uses", "use", "used", "predicts",
    "predict", "scores", "score",
    "learns", "learn", "stores",
    "store", "returns", "return",
    "creates", "create", "maps",
    "map", "chooses", "choose",
    "generates", "generate",
    "explores", "explore", "visits",
    "visit", "processes", "process",
    "estimates", "estimate",
    "produces", "produce", "provides",
    "provide", "receives", "receive",
    "performs", "perform", "gives",
    "give",
}
SVO_VERB_STEMS = {
    stem(v) for v in SVO_VERBS
}


# Prepositions skipped when picking
# an object: "learns from data" has
# object "data", not "from".
_PREPS = {
    "from", "to", "with", "by",
    "on", "in", "of",
}


# Known adjectives in the notes,
# for the object picker: an adjective
# that does not end in -ed or -ing,
# like "mathematical", still stands
# in for the object unless it is
# skipped. Every word here appears
# in the notes. They are skipped
# silently, not recorded as
# modifiers: "local" and "global"
# are an opposite pair, and a
# "local" modifier would let the
# modifier check fire on a sentence
# about global search, which is a
# different claim. "initial" is an
# opposite pair word too, for the
# same reason.
_KNOWN_ADJECTIVES = {
    "mathematical", "logical",
    "linear", "random", "optimal",
    "local", "global", "initial",
    "final", "single", "multiple",
    "possible", "certain",
    "different", "similar",
    "hidden", "discrete",
    "continuous",
}


def _pick_object(finder, raw, i):
    """The object after a verb at raw[i].
    Returns (object stem, object word,
    preposition, modifiers). The
    preposition is the one before the
    object, or "" for a direct object:
    "learn X" is not "learn from X",
    so the two are different slots.
    Modifiers are the -ed/-ing words
    skipped because a later noun
    follows: "unlabeled" in "learns
    from unlabeled data". A known
    adjective is skipped the same
    way, but silently, not as a
    modifier: "mathematical" in
    "learns mathematical functions".
    A word ending in -ed or -ing is
    the object itself when no later
    content word follows: "the network
    is trained". "string" is not an
    adjective, even though it ends in
    "ing". Returns (None, "", "", [])
    when no object follows."""
    stops = finder.vectorizer.get_stop_words()
    prep = ""
    mods = []
    j = i + 1
    while j < len(raw):
        w = raw[j]
        if w in _PREPS:
            if not prep:
                prep = w
            j += 1
            continue
        if w in stops or len(w) <= 1:
            j += 1
            continue
        if (w.endswith("ed")
                or w.endswith("ing")) \
                and w != "string" \
                and len(w) > 3:
            later = [
                x for x in raw[j + 1:]
                if x not in stops and len(x) > 1
            ]
            if later:
                mods.append((stem(w), w))
                j += 1
                continue
        if w in _KNOWN_ADJECTIVES:
            later = [
                x for x in raw[j + 1:]
                if x not in stops and len(x) > 1
            ]
            if later:
                j += 1
                continue
        return stem(w), w, prep, mods
    return None, "", prep, mods


def _verb_objects(finder, text):
    """One entry per verb in the text:
    (verb stem, verb word, object stem,
    object word, subject stems, last
    subject word, modifiers,
    preposition). The subject is the
    content words in the five raw words
    before the verb; the object is the
    first noun-like content word after
    it, skipping prepositions and
    -ed/-ing adjectives (see
    _pick_object). A verb with no
    subject or no object is skipped:
    'it returns a solution' has no
    subject the checker can use. Stop
    words are the vectorizer's own
    list, so the split matches the
    rest of the checker."""
    stops = finder.vectorizer.get_stop_words()
    raw = raw_words(text)
    out = []
    for i, w in enumerate(raw):
        if stem(w) not in SVO_VERB_STEMS:
            continue
        subj = set()
        last = ""
        for b in raw[max(0, i - 5):i]:
            if b not in stops and len(b) > 1:
                subj.add(stem(b))
                last = b
        obj, obj_raw, prep, mods = _pick_object(
            finder, raw, i
        )
        if not subj or obj is None:
            continue
        out.append((
            stem(w), w, obj, obj_raw,
            subj, last, mods, prep,
        ))
    return out


def _svo_contradiction(finder, sentence):
    """Same subject + same verb + a
    different object: 'A neural network
    creates some input' vs the notes
    'creates some output'. The
    sentence's object must not be this
    verb's object anywhere in the
    passage sentence, so 'creates some
    input' is not excused by 'takes
    some input' in the same sentence.
    The preposition must match too:
    "learn X" is a different slot from
    "learn from X", so "learns from
    labeled data" is not contradicted
    by "learn mathematical functions".
    Only the top three trusted passages
    are scanned, and each must share at
    least three words with the sentence.
    Returns (flagged, chunk, reason)."""
    pairs = _verb_objects(finder, sentence)
    if not pairs:
        return False, None, ""
    for chunk, _ in _top_passages(
        finder, sentence, 3
    ):
        for sent in split_sentences(
            chunk["text"]
        ):
            ppairs = _verb_objects(finder, sent)
            if not ppairs:
                continue
            for v, _, obj, obj_raw, subj, _, \
                    _, prep in pairs:
                for pv, pverb, pobj, pobj_raw, \
                        psubj, plast, _, pprep \
                        in ppairs:
                    if pv != v:
                        continue
                    if prep != pprep:
                        continue
                    if not (subj & psubj):
                        continue
                    if obj == pobj:
                        continue
                    if obj in [
                        o for (vv, _, o, _, _, _,
                               _, _)
                        in ppairs if vv == v
                    ]:
                        continue
                    return True, chunk, (
                        "the notes say '%s %s %s' "
                        "but the sentence says "
                        "'%s'" % (
                            plast, pverb, pobj_raw,
                            obj_raw,
                        )
                    )
    return False, None, ""


# Opposite word, by stem, from the
# OPPOSITES list: "label" maps to
# "unlabel" and back.
_OPPOSITE_OF = {}
for _a, _b, _, _ in OPPOSITES:
    _OPPOSITE_OF[_a] = _b
    _OPPOSITE_OF[_b] = _a


# Verbs that can carry the object in
# a chunk sentence, for the modifier
# check: the opposite modifier must
# come after the object, or after
# one of these verbs. Stems are
# pre-computed because the sentence
# words are stemmed before the test.
_ATTACH_VERBS = {
    stem(v) for v in CLAIM_VERBS
} | SVO_VERB_STEMS | {
    stem(v) for v in (
        "had", "has", "have", "will",
        "would", "could", "can",
        "should", "may", "might",
    )
}


def _opp_attached(sstems, obj, opp):
    """True when the opposite modifier
    in a chunk sentence is attached
    to the object, not the subject
    of the sentence: it must come
    after the object, or after a
    verb. "The minimizer chooses the
    lowest value" has "minimizer"
    before the verb "chooses", so it
    is the subject, not a modifier
    of "value". "Data with labels"
    has "labels" after "data", and
    "training uses labeled data"
    has "labeled" after "uses"."""
    obj_i = sstems.index(obj)
    verb_i = None
    for i, w in enumerate(sstems):
        if w in _ATTACH_VERBS:
            verb_i = i
            break
    for i, w in enumerate(sstems):
        if w != opp:
            continue
        if i > obj_i:
            return True
        if verb_i is not None \
                and i > verb_i:
            return True
    return False


def _modifier_contradiction(finder, sentence):
    """A wrong modifier on the object:
    "A neural network learns from
    unlabeled data" vs the notes
    "we had data with labels that the
    algorithm could learn from". The
    sentence and a notes chunk share
    the verb and the object, but the
    sentence's modifier ("unlabeled")
    is the opposite of the chunk's
    modifier on that object
    ("labels"). The chunk must hold
    the verb and the object and share
    at least two words with the
    sentence. The opposite modifier
    must sit in the same sentence as
    the object, attached to it (see
    _opp_attached): a modifier in
    another sentence of the chunk is
    about a different claim.
    Widening to the whole chunk was
    tried and dropped: it flagged
    the true sentence "The model
    learns from supervised
    examples.", because "unsupervised"
    sits in another sentence of the
    learning chunk, and "The
    maximizing player chooses the
    maximizing value.", because
    "minimizer" sits in another
    sentence of the same chunk. The
    best such chunk wins, by shared
    words, so a code chunk that only
    mentions "label" does not beat
    the learning chunk. Unsupported
    sentences are skipped, like the
    fallback: an invented sentence is
    caught by the support check.
    Returns (flagged, chunk, reason)."""
    unsup, _, _ = unsupported_claim(
        finder, sentence
    )
    if unsup:
        return False, None, ""
    words = set(content_stems(finder, sentence))
    pairs = _verb_objects(finder, sentence)
    best = None
    best_key = None
    for v, _, obj, _, _, _, mods, _ in pairs:
        for m_stem, m_raw in mods:
            opp = _OPPOSITE_OF.get(m_stem)
            if opp is None:
                continue
            for chunk in finder.chunks:
                wset = set(content_stems(
                    finder, chunk["text"]
                ))
                if v not in wset \
                        or obj not in wset:
                    continue
                shared = words & wset
                if len(shared) < 2:
                    continue
                for sent in split_sentences(
                    chunk["text"]
                ):
                    sstems = [
                        stem(w)
                        for w in raw_words(sent)
                    ]
                    if obj not in sstems:
                        continue
                    if opp not in sstems:
                        continue
                    if not _opp_attached(
                        sstems, obj, opp
                    ):
                        continue
                    opp_raw = ""
                    for w in raw_words(sent):
                        if stem(w) == opp:
                            opp_raw = w
                            break
                    quote = sent.replace(
                        "\n", " "
                    )
                    if len(quote) > 160:
                        quote = quote[:160] \
                            + "..."
                    key = len(shared)
                    if best_key is None \
                            or key > best_key:
                        best = (
                            chunk, quote,
                            m_raw, opp_raw,
                        )
                        best_key = key
                    break
    if best is None:
        return False, None, ""
    chunk, quote, m_raw, opp_raw = best
    return True, chunk, (
        "sentence says '%s' but the "
        "notes say '%s': '%s'" % (
            m_raw, opp_raw, quote,
        )
    )


# Behaviour words each side of an
# opposite pair is known for, from
# the notes. "level" is how
# breadth-first search works: the
# notes describe it as taking one
# step in each direction before the
# second step, which is visiting
# nodes level by level. The notes
# never say "level by level" in
# those words. "deep" is how
# depth-first search works: the
# notes say it goes as deep as
# possible. "stack" is depth-first
# search's structure: "the frontier
# is managed as a stack data
# structure" (Depth-First Search).
# "queue" is breadth-first search's:
# "the frontier is managed as a
# queue data structure"
# (Breadth-First Search). "highest"
# is the maximizing player's aim:
# "the minimizing side trying to
# get the lowest score and the
# maximizer the highest score"
# (Minimax). "lowest" is the
# minimizing player's aim, from the
# same passage. "label" is
# supervised learning's way: "we
# had data with labels that the
# algorithm could learn from"
# (Unsupervised Learning, which
# contrasts the two kinds). "unlabel"
# is unsupervised learning's way,
# from the same passage: the notes
# never use the word "unlabeled",
# only "labels", so the stem
# "unlabel" matches a sentence that
# says "unlabeled". A sentence that
# gives one side the other side's
# behaviour has borrowed it.
# The side and behaviour words are
# stems as the stemmer returns them:
# "queue" stems to "queu",
# "supervised" to "supervi", and
# "unsupervised" to "unsupervi".
# Each entry: (side stem, side name,
# behaviour stems, section,
# evidence stems).
_BEHAVIOURS = [
    ("breadth", "breadth-first search",
     {"level"},
     "Breadth-First Search",
     {"step", "direction", "second"}),
    ("depth", "depth-first search",
     {"deep"},
     "Depth-First Search",
     {"deep", "direction"}),
    ("depth", "depth-first search",
     {"stack"},
     "Depth-First Search",
     {"stack"}),
    ("breadth", "breadth-first search",
     {"queu"},
     "Breadth-First Search",
     {"queu"}),
    ("maximiz", "maximizing player",
     {"highest"},
     "Minimax",
     {"highest", "score"}),
    ("minimiz", "minimizing player",
     {"lowest"},
     "Minimax",
     {"lowest", "score"}),
    ("supervi", "supervised learning",
     {"label"},
     "Unsupervised Learning",
     {"label", "data"}),
    ("unsupervi", "unsupervised learning",
     {"unlabel"},
     "Unsupervised Learning",
     {"label", "data"}),
]


def _behaviour_evidence(finder, section, ev):
    """The chunk in a section sharing
    most with the evidence words, and
    its best sentence: the one holding
    most evidence words. Returns
    (chunk, sentence) or (None, "")."""
    best = None
    best_hit = 0
    for chunk in finder.chunks:
        if chunk["section"] != section:
            continue
        words = set(content_stems(
            finder, chunk["text"]
        ))
        hit = len(words & ev)
        if hit > best_hit:
            best = chunk
            best_hit = hit
    if best is None or best_hit == 0:
        return None, ""
    quote = ""
    quote_hit = -1
    for sent in split_sentences(best["text"]):
        words = set(content_stems(finder, sent))
        hit = len(words & ev)
        if hit > quote_hit:
            quote = sent.replace("\n", " ")
            quote_hit = hit
    if len(quote) > 160:
        quote = quote[:160] + "..."
    return best, quote


def _borrowed_behaviour(finder, sentence):
    """A sentence that gives one side
    of an opposite pair the other
    side's behaviour: "Depth-first
    search visits nodes level by
    level" borrows breadth-first
    search's level-by-level way, and
    "Breadth-first search goes as
    deep as possible" borrows
    depth-first search's deep way.
    The subject side is the first
    opposite-pair word in the
    sentence; a sentence naming both
    sides only compares them, so it
    is skipped. The behaviour word
    must sit in the predicate, after
    the subject. Returns (flagged,
    chunk, reason)."""
    raw = raw_words(sentence)
    subj = None
    subj_i = None
    for i, w in enumerate(raw):
        s = stem(w)
        for a, b, _, _ in OPPOSITES:
            if s == a:
                subj = a
                subj_i = i
                break
        if subj is not None:
            break
    if subj is None:
        return False, None, ""
    other = None
    for a, b, _, _ in OPPOSITES:
        if a == subj:
            other = b
            break
    if other is None:
        return False, None, ""
    words = set(content_stems(finder, sentence))
    if other in words:
        return False, None, ""
    pred = set(content_stems(
        finder, " ".join(raw[subj_i + 1:])
    ))
    for side, name, behav, section, ev \
            in _BEHAVIOURS:
        if side != other:
            continue
        hit = pred & behav
        if not hit:
            continue
        chunk, quote = _behaviour_evidence(
            finder, section, ev
        )
        if chunk is None:
            continue
        behav_word = ""
        for w in raw[subj_i + 1:]:
            if stem(w) in hit:
                behav_word = w
                break
        subj_name = subj
        for s2, n2, _, _, _ in _BEHAVIOURS:
            if s2 == subj:
                subj_name = n2
                break
        return True, chunk, (
            "sentence gives %s the "
            "behaviour of %s: %r is %s's "
            "way, not %s's: '%s'" % (
                subj_name, name, behav_word,
                name, subj_name, quote,
            )
        )
    return False, None, ""


def contradiction(finder, sentence):
    """True when the sentence says the
    opposite of a notes passage. Eight
    tests, in order: the minimax player
    check (a sentence that names the
    minimizing player and says it
    maximizes is a contradiction; one
    that says "the player" with no
    qualifier is ambiguous, not a
    contradiction -- see
    ambiguous_player); the role check
    (a bare "the model" is ambiguous;
    a qualified model with the other
    side's claim is a contradiction --
    see ambiguous_role); the definition
    category check ("Minimax is a
    sorting algorithm" is a
    contradiction, "Minimax is a search
    algorithm" is not); a word from the
    OPPOSITES list whose partner shows
    up in a notes passage that shares
    three or more words with the
    sentence; the borrowed behaviour
    check (a sentence that gives one
    side of a pair the other side's
    behaviour -- see
    _borrowed_behaviour); the
    subject-verb-object check (the same
    subject and verb with a different
    object); the wrong-modifier check
    (the same verb and object, but the
    sentence's modifier is the opposite
    of the notes' -- see
    _modifier_contradiction); the
    fallback marker scan (a marker word
    like "only" or "never" near a shared
    word in one of the top three trusted
    passages); or a negated sentence
    whose denied claim the notes assert
    (see _negation_contradiction).

    The three-word bar matters. An
    earlier version used two, and that
    flagged a good sentence about
    lists: a Week 4 JSON chunk that
    also mentions dictionaries shares
    the words "list" and "python"
    with it, and those two words are
    too common to prove the passage
    is about the sentence. With
    three, the passage must really
    talk about the sentence.

    The claim-verb gate matters too.
    A sentence that only describes,
    like "DFS explores one path
    deeply", is not making a claim
    the check can refute, so the
    opposites check only runs when
    the sentence has a claim verb.

    A definition is not checked the
    same way: "DFS is a search that
    explores deeply" only defines, so
    only words after a strong verb
    ("uses", "predicts"...) can fire
    the opposites check. But "BFS is
    a search that uses a stack" still
    fires, because "stack" comes after
    "uses".

    This is a heuristic, not a proof:
    it only knows the opposite pairs
    listed above, and it cannot tell
    which word a negation applies to.
    Returns (flagged, chunk, reason).
    """
    kind, chunk, why = _player_check(
        finder, sentence
    )
    if kind == "contradiction":
        return True, chunk, why
    kind2, chunk, why = _role_check(
        finder, sentence
    )
    if kind2 == "contradiction":
        return True, chunk, why
    if _is_category_definition(
        finder, sentence
    ):
        flagged, chunk, why = (
            _definition_category(
                finder, sentence
            )
        )
        if flagged:
            return True, chunk, why
    words = set(content_stems(finder, sentence))
    checked = _checked_words(finder, sentence)
    raw = set(raw_words(sentence))
    if raw & CLAIM_VERBS:
        for a, b, ra, rb in OPPOSITES:
            if kind == "ambiguous" and \
                    (a, b) in _MAXMIN_STEMS:
                continue
            if a in checked and b not in words:
                pick = None
                pick_shared = set()
                for chunk, wset in zip(
                    finder.chunks,
                    _chunk_sets(finder),
                ):
                    if b not in wset:
                        continue
                    shared = words & wset
                    if len(shared) \
                            > len(pick_shared):
                        pick = chunk
                        pick_shared = shared
                if pick is not None \
                        and len(pick_shared) >= 3:
                    return True, pick, (
                        "sentence says %r but the "
                        "notes say %r" % (ra, rb)
                    )
    flagged, chunk, why = (
        _borrowed_behaviour(
            finder, sentence
        )
    )
    if flagged:
        return True, chunk, why
    amb = kind == "ambiguous" \
        or kind2 == "ambiguous"
    if not amb:
        flagged, chunk, why = (
            _svo_contradiction(
                finder, sentence
            )
        )
        if flagged:
            return True, chunk, why
        flagged, chunk, why = (
            _modifier_contradiction(
                finder, sentence
            )
        )
        if flagged:
            return True, chunk, why
        flagged, chunk, why = (
            _fallback_contradiction(
                finder, sentence
            )
        )
        if flagged:
            return True, chunk, why
    return _negation_contradiction(
        finder, sentence
    )


def off_topic(finder, question, sentence):
    """True when the sentence has
    nothing to do with the question.
    It must share no stemmed content
    word with the question AND none
    with the best notes passage for
    the question. A sentence about a
    different notes topic fails both
    tests, so it is off-topic even
    though its words exist in the
    notes."""
    words = set(content_stems(finder, sentence))
    q_words = set(content_stems(finder, question))
    if words & q_words:
        return False
    _, chunk, _ = best_passage(finder, question)
    if chunk is None:
        return True
    chunk_words = set(
        content_stems(finder, chunk["text"])
    )
    return not (words & chunk_words)


# Words after "and" that do not name a
# new topic: "how does it work?" asks
# about the same thing, so "work" does
# not split the question. A new part
# must bring a new content word that is
# not one of these.
GENERIC = {
    "work", "works", "use", "uses",
    "used", "useful", "happen",
    "happens", "differ", "differs",
    "change", "changes", "look",
    "looks", "seem", "seems", "mean",
    "means", "involve", "involves",
    "relate", "relates", "help",
    "helps", "do", "did", "done",
    "doing",
}
GENERIC_STEMS = {stem(w) for w in GENERIC}

# Words that name the question's
# context, not a new topic: "Python"
# is the language the question is
# asked in, so "how does it work in
# Python?" asks about the same thing
# as "what is a list?". A part that
# only brings one of these is not a
# new part.
CONTEXT = {
    "python", "cs50", "cs50p",
    "cs50ai", "harvard",
}
CONTEXT_STEMS = {stem(w) for w in CONTEXT}


def _is_new_part(finder, before_words, part):
    """True when a candidate part after
    'and' asks for a different thing:
    it brings a new content word that
    is not generic, not already in an
    earlier part, and not a context
    word. 'How does it work?' only
    brings 'work', so it is the same
    idea, not a new part. 'How does it
    work in Python?' only brings
    'Python', which is the question's
    context, so it is the same idea
    too. A part that starts with a
    question word or an ask verb, or
    names a new topic outright ('a
    dictionary'), counts when it brings
    such a word. The new word is the
    deciding test, not the first word."""
    words = raw_words(part)
    if not words:
        return False
    stems = set(content_stems(finder, part))
    new = stems - before_words - GENERIC_STEMS
    new = new - CONTEXT_STEMS
    return bool(new)


def missing_parts(finder, question, sentences):
    """Parts of a multi-part question the
    answer never covers. The question is
    split on "and" and commas, but a
    split only counts when the part
    after "and" asks for a different
    thing (see _is_new_part): 'What is
    breadth-first search and how does
    it work?' is one idea, not two. A
    part counts as covered when any
    answer sentence shares a stemmed
    content word with it."""
    raw_parts = re.split(r"\band\b|,", question)
    parts = []
    before = set()
    for part in raw_parts:
        words = set(content_stems(finder, part))
        if not words:
            continue
        if parts and not _is_new_part(
            finder, before, part
        ):
            parts[-1] += " " + part.strip()
            before |= words
            continue
        parts.append(part.strip())
        before |= words
    missing = []
    for part in parts:
        words = set(content_stems(finder, part))
        if not words:
            continue
        covered = False
        for sent in sentences:
            sent_words = set(
                content_stems(finder, sent)
            )
            if words & sent_words:
                covered = True
                break
        if not covered:
            missing.append(part)
    return missing


def overconfident(finder, sentence):
    """True when the sentence uses strong
    certainty words but is also
    unsupported -- confidence with no
    evidence behind it."""
    raw = set(raw_words(sentence))
    certain = bool(raw & CERTAIN)
    certain = certain or (
        "never fails" in sentence.lower()
    )
    if not certain:
        return False
    flagged, _, _ = unsupported_claim(
        finder, sentence
    )
    return flagged


# Superlative and absolute words
# that make a sentence a specific
# claim: "first", "best", "only",
# "always". "first", "only" and
# "always" are stop words, so they
# are checked against the raw words,
# not the content words.
_SUPERLATIVES = {
    "best", "first", "only",
    "always", "worst", "highest",
    "lowest", "most", "least",
}


def _is_specific_claim(finder, sentence):
    """True when the sentence asserts
    a specific fact: it has a claim
    verb -- a CLAIM_VERBS word, or a
    subject-verb-object verb like
    "scores" -- plus a number, a
    name, or a superlative. A number
    is a digit word like "1943" or
    "100". A name is a capitalized
    word after the first whose lower
    case form is not in the notes at
    all: "Warren" and "McCulloch"
    are names, "Python" is not."""
    raw = raw_words(sentence)
    stems = set(
        stem(w) for w in raw
    )
    has_verb = bool(set(raw) & CLAIM_VERBS)
    has_verb = has_verb or bool(
        stems & SVO_VERB_STEMS
    )
    if not has_verb:
        return False
    if set(raw) & _SUPERLATIVES:
        return True
    if re.findall(r"\d+", sentence):
        return True
    vocab = finder.vectorizer.vocabulary_
    cased = re.findall(
        r"[A-Za-z']+", sentence
    )
    for w in cased[1:]:
        if w[0].isupper() \
                and w.lower() not in vocab:
            return True
    return False


def _weak_support(finder, sentence):
    """Last resort: a specific claim
    with weak notes support. The
    sentence's best passage shares
    fewer than half of the sentence's
    content words, and the sentence
    asserts a specific fact (see
    _is_specific_claim). This is a
    weaker verdict than contradiction:
    it says "not in the notes", not
    "the notes say otherwise". It
    only runs when every other check
    is quiet, so it never overrides a
    contradiction, an unsupported
    verdict, or an off-topic one.
    Returns (flagged, chunk, reason)."""
    words = set(content_stems(finder, sentence))
    if not words:
        return False, None, ""
    if not _is_specific_claim(
        finder, sentence
    ):
        return False, None, ""
    _, chunk, shared = best_passage(
        finder, sentence
    )
    if chunk is None:
        return False, None, ""
    if len(shared) * 2 >= len(words):
        return False, None, ""
    quote = ""
    best_hit = -1
    for sent in split_sentences(
        chunk["text"]
    ):
        hit = len(
            set(content_stems(finder, sent))
            & shared
        )
        if hit > best_hit:
            quote = sent.replace("\n", " ")
            best_hit = hit
    if len(quote) > 160:
        quote = quote[:160] + "..."
    return True, chunk, (
        "specific claim with weak "
        "notes support: only %d of %d "
        "content words appear in the "
        "best passage: '%s'" % (
            len(shared), len(words),
            quote,
        )
    )


def check_sentence(finder, question, sentence):
    """Check one sentence. Returns a dict
    with the verdict, the flags found,
    and the evidence for each flag."""
    flags = {}
    unsup, chunk, why = unsupported_claim(
        finder, sentence
    )
    if unsup:
        flags["unsupported_claim"] = (
            why, chunk,
        )
    amb, chunk, why = ambiguous_player(
        finder, sentence
    )
    if amb:
        flags["ambiguous"] = (why, chunk)
    if "ambiguous" not in flags:
        amb, chunk, why = ambiguous_role(
            finder, sentence
        )
        if amb:
            flags["ambiguous"] = (why, chunk)
    contra, chunk, why = contradiction(
        finder, sentence
    )
    if contra:
        flags["contradiction"] = (why, chunk)
    if off_topic(finder, question, sentence):
        flags["off_topic"] = (
            "no content word in common "
            "with the question or its "
            "best notes passage",
            None,
        )
    if overconfident(finder, sentence):
        flags["overconfident"] = (
            "strong certainty words in an "
            "unsupported sentence",
            None,
        )
    if not flags:
        weak, chunk, why = _weak_support(
            finder, sentence
        )
        if weak:
            flags["weak_support"] = (
                why, chunk,
            )
    if "contradiction" in flags:
        verdict = "contradiction"
    elif "off_topic" in flags:
        verdict = "off-topic"
    elif "unsupported_claim" in flags:
        verdict = "unsupported"
    elif "weak_support" in flags:
        verdict = "unsupported"
    elif "ambiguous" in flags:
        verdict = "ambiguous"
    else:
        verdict = "supported"
    return {
        "sentence": sentence,
        "verdict": verdict,
        "flags": flags,
    }


def check_answer(finder, question, answer):
    """Check a whole answer. Returns the
    per-sentence results plus any parts
    of the question the answer missed."""
    sentences = split_sentences(answer)
    results = [
        check_sentence(finder, question, s)
        for s in sentences
    ]
    missing = missing_parts(
        finder, question, sentences
    )
    return {
        "question": question,
        "answer": answer,
        "sentences": results,
        "missing_parts": missing,
    }
