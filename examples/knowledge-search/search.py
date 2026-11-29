#!/usr/bin/env python3
"""Read-only excerpt of the Markdown search, using the included sample notes."""

import argparse
from pathlib import Path
import re

NOTES = Path(__file__).resolve().parent / "notes"
LAYER_NAMES = ("领域导图（先看结构）", "原子记录（经验与洞察）")


def term_matches(term, text):
    """Match Latin words at identifier boundaries and Chinese text within phrases."""
    term = term.lower()
    left = r"(?<![a-z0-9_])" if re.match(r"[a-z0-9_]", term[0]) else ""
    right = r"(?![a-z0-9_])" if re.match(r"[a-z0-9_]", term[-1]) else ""
    return re.search(left + re.escape(term) + right, text.lower()) is not None


def score(title, summary, text, terms):
    points = 0
    matched = 0
    for term in terms:
        in_title = term_matches(term, title)
        in_summary = term_matches(term, summary)
        search_body = len(term) >= 3 or any("一" <= char <= "鿿" for char in term)
        in_body = search_body and term_matches(term, text)
        points += 10 * in_title + 4 * in_summary + in_body
        matched += in_title or in_summary or in_body
    if len(terms) > 1 and all(
        term_matches(term, title) or term_matches(term, summary) for term in terms
    ):
        points += 8
    return points, matched


def search(terms):
    complete = []
    partial = []
    for path in NOTES.glob("*.md"):
        text = path.read_text(encoding="utf-8-sig")
        header = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", text, re.DOTALL)
        # The sample uses two plain-text frontmatter fields.
        fields = dict(re.findall(r"^(type|description):[ \t]*(.*)$", header[1], re.M)) if header else {}
        title = path.stem
        summary = fields.get("description", "")
        points, matched = score(title, summary, text, terms)
        if points == 0:
            continue
        layer = 0 if fields.get("type") in ("moc", "learning-moc") else 1
        row = layer, -points, title, summary
        (complete if matched == len(terms) else partial).append(row)

    if len(complete) < 3:
        complete.extend(row for row in sorted(partial) if -row[1] >= 4)
    return sorted(complete)[:20]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", nargs="+", help="one or more search terms")
    terms = [term.strip() for term in parser.parse_args().terms if term.strip()]
    if not terms:
        parser.error("at least one non-empty search term is required")

    results = search(terms)
    if not results:
        print("（无命中）")
        return

    current_layer = None
    for layer, _, title, summary in results:
        if layer != current_layer:
            print()
            print(f"## {LAYER_NAMES[layer]}")
            current_layer = layer
        print(f"- {title} — {summary or '(无摘要)'}")


if __name__ == "__main__":
    main()
