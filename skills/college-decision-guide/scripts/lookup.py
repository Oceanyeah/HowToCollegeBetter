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
    return "".join(unicodedata.normalize("NFKC", text).casefold().replace("·", "").split())


def search(entries, terms, limit):
    matches = []
    for entry in entries:
        title = normalize(entry["title"])
        aliases = [normalize(term) for term in entry["keywords"]]
        context = normalize(" ".join(entry[key] for key in (
            "display", "section", "paths_raw", "plain_words", "judgment", "action"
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
    matches.sort(key=lambda match: (-match[0], match[1]["number"]))
    return [{key: entry[key] for key in ("id", "display", "number", "title", "file", "plain_words")}
            for _, entry in matches[:limit]]


def main():
    parser = argparse.ArgumentParser(description="Find relevant college guide entries.")
    parser.add_argument("terms", nargs="+", help='Short keywords or entry numbers like "自媒体 · 第1问" and "#104".')
    parser.add_argument("--limit", type=int, default=6, help="Maximum keyword matches (default: 6).")
    args = parser.parse_args()
    terms = [normalize(term) for term in args.terms]
    if not all(terms) or args.limit < 1:
        parser.error("keywords must not be empty and --limit must be positive")
    index = json.loads(INDEX.read_text(encoding="utf-8"))

    displays = {normalize(e["display"]) for e in index["entries"]}

    def parse_key(term):
        if term in displays:
            return term
        if re.fullmatch(r"#\d+", term):
            return "#" + term[1:].zfill(2)
        if re.fullmatch(r"#?\d{2}\.\d{2}", term):
            return term.lstrip("#")
        return None

    keys = [parse_key(term) for term in terms]
    if all(keys):
        entries = {key: entry for entry in index["entries"]
                   for key in (entry["number"], "#" + entry["id"], normalize(entry["display"]))}
        missing = [key for key in keys if key not in entries]
        if missing:
            parser.error("unknown entry: " + ", ".join(missing))
        results = list({entries[key]["id"]: entries[key] for key in keys}.values())
    elif any(keys):
        parser.error("use either entry numbers or keywords")
    else:
        results = search(index["entries"], terms, args.limit)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"edition": index["edition"], "matches": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
