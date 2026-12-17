#!/usr/bin/env python3
"""Look up entries in the packaged college guide. Python standard library only."""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "references" / "index.json"


def normalize(text):
    return "".join(unicodedata.normalize("NFKC", text).casefold().split())


def search(entries, terms, limit):
    matches = []
    for entry in entries:
        title = normalize(entry["title"])
        aliases = [normalize(term) for term in entry["keywords"]]
        context = normalize(" ".join(entry[key] for key in (
            "section", "paths_raw", "plain_words", "judgment", "action"
        )))
        score = 0
        for term in terms:
            if term in title:
                score += 4
            elif any(term in alias for alias in aliases):
                score += 3
            elif term in context:
                score += 1
            else:
                break
        else:
            matches.append((score, entry))
    matches.sort(key=lambda match: (-match[0], int(match[1]["id"])))
    return [{key: entry[key] for key in ("id", "title", "file", "plain_words")}
            for _, entry in matches[:limit]]


def main():
    parser = argparse.ArgumentParser(description="Find relevant college guide entries.")
    parser.add_argument("terms", nargs="+", help='Short keywords or entry numbers like "#115".')
    parser.add_argument("--limit", type=int, default=6, help="Maximum keyword matches (default: 6).")
    args = parser.parse_args()
    terms = [normalize(term) for term in args.terms]
    if not all(terms) or args.limit < 1:
        parser.error("keywords must not be empty and --limit must be positive")
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    if all(re.fullmatch(r"#\d+", term) for term in terms):
        entries = {int(entry["id"]): entry for entry in index["entries"]}
        ids = list(dict.fromkeys(int(term[1:]) for term in terms))
        missing = [f"#{ident}" for ident in ids if ident not in entries]
        if missing:
            parser.error("unknown entry: " + ", ".join(missing))
        results = [entries[ident] for ident in ids]
    elif any(re.fullmatch(r"#\d+", term) for term in terms):
        parser.error("use either entry numbers or keywords")
    else:
        results = search(index["entries"], terms, args.limit)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"edition": index["edition"], "matches": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
