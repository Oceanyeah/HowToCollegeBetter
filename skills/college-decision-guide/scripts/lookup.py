#!/usr/bin/env python3
"""Look up entries in the packaged college guide. Python standard library only."""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "references" / "index.json"
CALCULATIONS = INDEX.with_name("calculations.md")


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


def direct_lookup(index, term):
    """Resolve named guide sections and tools without changing keyword searches."""
    if term in {"天使", "如果我是天使", "卷首特别篇", "毕业自检", "angel"}:
        return [index["special"]]
    if term in {"写给读者", "序章", "读序章"} and "introduction" in index:
        intro = index["introduction"]
        return [intro if isinstance(intro, dict) else
                {"id": "intro", "title": "写给读者", "body": intro}]
    if term == "引用规范" and "citation_standard" in index:
        return [{"id": "citation", "title": term, "body": index["citation_standard"]}]
    routes = index.get("routes", {})
    if routes and (term == "四年路线" or term in routes):
        return [{"id": year, "title": year + "路线", "body": body}
                for year, body in routes.items() if term in {"四年路线", year}]

    tools = {
        "期末分数试算": ("score", "期末算分", "期末卷面"),
        "机会成本": ("worth", "机会成本试算"),
        "生活费日均预算": ("budget", "日均预算", "生活费预算"),
        "兼职时薪": ("pay", "兼职真实时薪"),
        "城市收支对比": ("city", "薪资对比", "两城收支", "两城offer"),
    }
    for title, (tool_id, *aliases) in tools.items():
        if term not in [title, *aliases]:
            continue
        for line in CALCULATIONS.read_text(encoding="utf-8").splitlines():
            if line.startswith("| " + title + " |"):
                _, formula, notes = (s.strip() for s in line.strip("|").split("|", 2))
                return [{"id": tool_id, "title": title, "file": "references/calculations.md",
                         "body": formula + "\n" + notes,
                         "related": re.findall(r"#(\d+)", notes)}]
    return []


def main():
    parser = argparse.ArgumentParser(description="Find relevant college guide entries.")
    parser.add_argument("terms", nargs="+", help='Keywords, entry numbers like "#104", or one named section such as "大一", "写给读者", "兼职时薪".')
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
        for old, target in index.get("redirects", {}).items():
            entries[old if "." in old else "#" + old] = entries["#" + target]
        chapters = {old if "." in old else "#" + old: chapter
                    for old, chapter in index.get("chapter_redirects", {}).items()}
        expanded = []
        for key in keys:
            if key in chapters:
                expanded.extend("#" + e["id"] for e in index["entries"]
                                if e["number"].startswith(chapters[key] + "."))
            else:
                expanded.append(key)
        keys = expanded
        missing = [key for key in keys if key not in entries]
        if missing:
            parser.error("unknown entry: " + ", ".join(missing))
        results = list({entries[key]["id"]: entries[key] for key in keys}.values())
    elif any(keys):
        parser.error("use either entry numbers or keywords")
    else:
        results = direct_lookup(index, terms[0]) if len(terms) == 1 else []
        if not results:
            results = search(index["entries"], terms, args.limit)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"edition": index["edition"], "matches": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
