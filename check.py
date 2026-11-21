"""Command-line failure-mode checker.

Give it a question and an answer, and
it prints a report: a verdict for each
sentence, and every failure mode found
with the sentence as evidence.

Usage:
  python check.py "question" "answer"
  python check.py "question" --file answer.txt

The answer file is plain text. The
checker reads only the CS50P and CS50AI
lecture notes in chunks.json; it never
invents evidence.
"""

import argparse
import sys

from checker import check_answer
from retriever import Retriever, load_chunks


def show_chunk(chunk):
    """One short line naming a passage."""
    if chunk is None:
        return "  (no passage found)"
    text = chunk["text"].replace("\n", " ")
    if len(text) > 120:
        text = text[:120] + "..."
    return "  Passage [%s - %s]: %s" % (
        chunk["source"], chunk["section"], text,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Audit an AI answer "
        "against the lecture notes."
    )
    parser.add_argument("question")
    parser.add_argument("answer", nargs="?")
    parser.add_argument(
        "--file", help="read the answer "
        "from this file instead"
    )
    args = parser.parse_args()
    if args.file:
        with open(args.file) as f:
            answer = f.read().strip()
    elif args.answer:
        answer = args.answer
    else:
        parser.error(
            "give an answer, or --file"
        )
        sys.exit(2)

    finder = Retriever(load_chunks())
    result = check_answer(
        finder, args.question, answer
    )

    print("Question: %s" % result["question"])
    print("Answer checked: %d sentence(s)"
          % len(result["sentences"]))
    print()
    for i, item in enumerate(
        result["sentences"], 1
    ):
        print('Sentence %d: "%s"' % (
            i, item["sentence"]
        ))
        print("  Verdict: %s"
              % item["verdict"])
        for name, (why, chunk) in \
                item["flags"].items():
            print("  Flag: %s -- %s"
                  % (name, why))
            print(show_chunk(chunk))
        print()
    if result["missing_parts"]:
        print("Missing parts of the question:")
        for part in result["missing_parts"]:
            print('  - "%s" (no sentence '
                  "covers it)" % part)
        print()
    good = sum(
        1 for s in result["sentences"]
        if s["verdict"] == "supported"
    )
    total = len(result["sentences"])
    print("Summary: %d of %d sentence(s) "
          "supported." % (good, total))
    if result["missing_parts"]:
        print("The answer also misses %d "
              "part(s) of the question."
              % len(result["missing_parts"]))


if __name__ == "__main__":
    main()
