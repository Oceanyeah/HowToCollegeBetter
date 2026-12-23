#!/usr/bin/env python3
"""从定稿 index.html 提取正文，编译 Markdown、检索索引和 GitHub 上的 Skill 安装包。"""
import json
import re
from base64 import b64encode
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from bs4 import BeautifulSoup, Comment, NavigableString

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
SKILL_DIR = ROOT / "skills" / "college-decision-guide"
INDEX_JSON = SKILL_DIR / "references" / "index.json"
SKILL_ZIP = ROOT / "college-decision-guide.zip"
ALL_IN_ONE = ROOT / "high-roi-college-guide-all-in-one.md"
INDEX_HTML = ROOT / "index.html"
PROLOGUE = BOOK_DIR / "00-prologue-paths-and-majors.md"
VERSION = "14.1.1"
EDITION = "2026-12-20"
REF = re.compile(r"#(\d{2,})(?!\d)")
YEARS = ("大一", "大二", "大三", "大四")
SHARED = "哪一年都可能遇到"


def plain(el):
    # BeautifulSoup 默认会忽略 template 里的字符串。
    return "".join(str(s) for s in el.find_all(string=True) if not isinstance(s, Comment)).strip()


def render(el):
    if isinstance(el, Comment):
        return ""
    if isinstance(el, NavigableString):
        return re.sub(r"\s+", " ", str(el))
    kind = el.name
    classes = el.get("class", [])
    if kind in ("input", "svg") or "angelActions" in classes or "angelKicker" in classes:
        return ""
    if kind == "button":
        return "《如果我是天使》" if "inlineOpenRef" in classes else ""
    if kind == "br":
        return "<br>"
    if kind == "a":
        href = el["href"]
        if href.startswith("#entry-"):
            return "#" + href[7:]
        return "[" + plain(el) + "](" + href + ")"
    if kind == "table":
        rows = []
        for tr in el.select("tr"):
            cells = [render(c).strip().replace("|", "\\|").replace("\n", "<br>")
                     for c in tr.find_all(["th", "td"])]
            rows.append("| " + " | ".join(cells) + " |")
            if len(rows) == 1:
                rows.append("| " + " | ".join(["---"] * len(cells)) + " |")
        return "\n".join(rows)
    if kind in ("ul", "ol"):
        return "\n".join((f"{i}. " if kind == "ol" else "- ") + render(li).strip()
                         for i, li in enumerate(el.find_all("li", recursive=False), 1))
    if "angelChecks" in classes:
        return "\n".join("- [ ] " + plain(t) for t in el.select("label"))
    if "angelCheckHead" in classes:
        return "### 毕业自检 · 五个留给自己的问题"
    if "angelMap" in classes:
        return "指南延伸　" + " ".join(render(a) for a in el.select("a"))
    if kind in ("template", "section", "div") and "angelPullquote" not in classes:
        return blocks(el.children)
    text = "".join(render(t) for t in el.children).strip()
    if kind == "strong":
        return " **" + text + "** "
    if kind == "code":
        return "`" + text + "`"
    if kind in ("h2", "h3", "h4"):
        return "#" * int(kind[1]) + " " + text
    if kind == "blockquote" or "angelPullquote" in classes:
        return "> " + text.replace("\n", "\n> ")
    return text


def blocks(nodes):
    return "\n\n".join(value for node in nodes if (value := render(node).strip()))


def refs(node):
    return list(dict.fromkeys(a["href"][7:] for a in node.select('a[href^="#entry-"]')))


def extract_entry(card, path, heading, position):
    d = {k[5:]: v for k, v in card.attrs.items() if k.startswith("data-")}
    ident = d["id"]
    title, lead = plain(card.h3), render(card.select_one(".summary"))
    expected = f'{heading.split("｜")[0]} · 第{position}问'
    if (d["number"] != expected or d["code"] != f'{d["section"]}.{position:02}'
            or title != plain(card.template.h2) or card["id"] != "card-" + ident):
        raise ValueError(f"#{ident} 的序号或标题不一致")
    rows = [(row.select_one(".sourceGrade")["data-grade"], render(row.div))
            for row in card.select(".sourceRow")]
    levels = [g for g, _ in rows]
    if not rows or levels != sorted(set(levels)) or levels[0] != d["level"]:
        raise ValueError(f"#{ident} 的依据分级不一致")
    sources = "\n\n".join(f"【{g} 级】{body}" for g, body in rows)
    urls = [a["href"] for a in card.select('.sourceRow a[href^="http"]')]
    if not urls and d["level"] != "C":
        raise ValueError(f"#{ident} 缺少资料链接")
    parts = [f"### 词条 #{ident}：{title}"]
    essay = card.select_one(".essay")
    window = cost = ""
    if essay:
        paragraphs = [render(t) for t in essay.find_all(recursive=False)]
        if paragraphs[0] == lead:
            paragraphs.pop(0)
        judgment = paragraphs[0]
        action = "\n\n".join(paragraphs[1:])
        parts += [lead, judgment, action]
    else:
        facts = card.select_one(".facts")
        window, cost = [blocks(t.find_all("p")) for t in facts.find_all("div", recursive=False)]
        advice = card.select_one(".advice")
        judgment = blocks(t for t in facts.find_next_siblings()
                          if t.name in ("p", "ol", "ul", "div") and not
                          set(t.get("class", [])) & {"takeaway", "advice", "sources"})
        action = render(advice)
        reminder = render(card.select_one(".takeaway"))
        if reminder != lead:
            parts.append(lead)
        parts += [f"* **适用** {d['scope']}\n* **什么时候办** {window}\n* **要准备什么** {cost}",
                  "**怎么判断**\n\n" + judgment, "**怎么做**\n\n" + action, "**提醒** " + reminder]
        if reminder != lead:
            action += "\n\n" + reminder
    parts += ["* **依据与出处**", sources]
    entry = dict(id=ident, number=d["code"], position=position, display=d["number"],
                 section=path.name[:2] + " " + heading, file="book/" + path.name, title=title,
                 paths=[d["scope"]], paths_raw=d["scope"], grades=d["year"].split(),
                 highest_evidence=d["level"], evidence_levels=levels, source_urls=urls,
                 keywords=d["tags"].split(), window=window, cost=cost,
                 plain_words=lead, judgment=judgment, action=action, sources=sources)
    return entry, "\n\n".join(t.strip() for t in parts if t.strip()).replace("\n\n【", "\n\n  【")


def prologue(soup):
    intro = soup.select_one("#intro")
    angel = render(soup.select_one("#angel"))
    plans = {p["data-name"]: p for p in soup.select(".plan")}
    reading = {year: refs(plans[year]) for year in YEARS}
    shared = intro.find("h2", string=SHARED)
    reading[SHARED] = refs(shared.find_next_sibling())
    letter = []
    for node in intro.find_all(recursive=False):
        if node is shared:
            break
        text = render(node)
        if text:
            letter.append("#" + text if node.name == "h2" else text)
    introduction = "\n\n".join(letter)
    routes = {year: render(plans[year]) for year in YEARS}
    parts = ["# 序章", "## 写给读者", introduction, angel,
             *(f"## {year}\n\n{text}" for year, text in routes.items()),
             render(shared), blocks(shared.next_siblings)]
    return "\n\n".join(parts), reading, introduction, angel, routes


def build_skill():
    skill_files = [SKILL_DIR / path for path in (
        "SKILL.md", "references/index.json", "references/calculations.md", "scripts/lookup.py"
    )]
    book_files = sorted(BOOK_DIR.glob("*.md"))
    shared_files = [ROOT / name for name in (
        "CITATION_STANDARD.md", "LICENSE", "LICENSE-CODE"
    )]
    with ZipFile(SKILL_ZIP, "w") as archive:
        for directory, paths in ((SKILL_DIR, skill_files), (ROOT, book_files + shared_files)):
            for source in paths:
                relative = source.relative_to(directory)
                name = (Path(SKILL_DIR.name) / relative).as_posix()
                archive.writestr(ZipInfo(name), source.read_bytes(), compress_type=ZIP_DEFLATED)


def build_all_in_one(files, entries, aliases, chapters):
    names = {e["id"]: e["display"] for e in entries}
    parts = ["# 高性价比大学指南",
             f"{len(entries)} 个问题　·　[读序章](#chapter-00)　·　[四年路线](#大一)",
             " · ".join(f"[{key} {src.split('｜')[0][5:]}](#chapter-{key})"
                        for path, src in files.items() if (key := path.name[:2]) != "00")]
    for path, text in files.items():
        key = path.name[:2]
        lines = [f'<a id="entry-{old}"></a>' for old, target in chapters.items()
                 if old.isdigit() and target == key]
        lines.extend([f'<a id="chapter-{key}"></a>', ""])
        for line in text.splitlines():
            match = re.match(r"^### 词条 #(\d+)：(.+)", line)
            if match:
                ident, title = match.groups()
                lines.extend(f'<a id="entry-{k}"></a>' for k, v in aliases.items() if v == ident)
                lines.extend([f'<a id="entry-{ident}"></a>', "", f"### {names[ident].split()[-1]}　{title}"])
            else:
                lines.append(REF.sub(lambda m: f"[{names[m[1]]}](#entry-{m[1]})", line))
        parts.append("\n".join(lines))
    for name in ("CITATION_STANDARD.md", "docs/verification-log.md"):
        doc = (ROOT / name).read_text(encoding="utf8").strip()
        parts.append(REF.sub(lambda m: f"[#{m[1]}](#entry-{m[1]})", doc))
    return "\n\n---\n\n".join(parts) + "\n"


def main():
    # 网页正文为定稿源。只替换本地资源，保留原始标签及布局。
    html = INDEX_HTML.read_text(encoding="utf8")
    for tag, name in (("style", "reader.css"), ("script", "reader.js")):
        code = (ROOT / "tools" / name).read_text(encoding="utf8").strip()
        html, count = re.subn(f"<{tag}>.*?</{tag}>", lambda _: f"<{tag}>\n{code}\n</{tag}>", html, flags=re.S)
        if count != 1:
            raise ValueError(name)
    for element, name in (("authorPortrait", "author-avatar.jpg"), ("authorWeChat", "author-wechat.jpg")):
        image = b64encode((ROOT / "tools" / name).read_bytes()).decode()
        pattern = f'((?:id|class)="{element}".*?data:image/jpeg;base64,)[A-Za-z0-9+/=]+'
        html, count = re.subn(pattern, lambda m: m[1] + image, html, flags=re.S)
        if count != 1:
            raise ValueError(name)
    soup = BeautifulSoup(html, "html.parser")
    def data(key):
        return json.loads(soup.find(id=key).string)

    files, entries = {}, []
    install = soup.select_one("footer #agentSkill")
    if (not install or install.get("href") != "https://github.com/Oceanyeah/HowToCollegeBetter#agent-skill"
            or install.has_attr("download") or "data:application/zip" in html):
        raise ValueError("网页应指向 GitHub 的 Agent Skill 安装说明")
    files[PROLOGUE], reading, introduction, angel, routes = prologue(soup)
    paths = set(BOOK_DIR.glob("[0-9][0-9]-*.md"))
    paths.add(BOOK_DIR / "17-core-skills.md")
    for path in sorted(paths):
        if path == PROLOGUE:
            continue
        key = path.name[:2]
        opening = soup.select_one(f'[data-chapter-intro="{key}"]')
        cards = soup.select(f'article[data-section="{key}"]')
        title = plain(cards[0].select_one(".tag")) + "｜" + plain(opening.h3)
        focus = "　".join(plain(a.span) + " #" + a["href"][7:] for a in opening.select(".focusItem"))
        pieces = [f"# {key} {title}\n\n" + blocks(opening.find_all("p", recursive=False))
                  + "\n\n**核心必读**　" + focus]
        for pos, card in enumerate(cards, 1):
            entry, article = extract_entry(card, path, title, pos)
            entries.append(entry)
            pieces.append(article)
        files[path] = "\n\n---\n\n".join(pieces)

    topics = {plain(t): t["value"].split() for t in soup.select("#readingTopic option") if t["value"]}
    aliases, chapters = data("redirects"), data("chapterRedirects")
    ids = {e["id"] for e in entries}
    if len(ids) != len(entries) or len(ids) != len(soup.select("article")):
        raise ValueError("板块文件或词条编号有误")
    if set(aliases) & (ids | {e["number"] for e in entries}):
        raise ValueError("旧编号与新版检索码冲突")
    used = set(refs(soup)) | set(aliases.values())
    for items in topics.values():
        used.update(items)
    for name in ("docs/verification-log.md", "skills/college-decision-guide/SKILL.md",
                 "CITATION_STANDARD.md", "skills/college-decision-guide/references/calculations.md"):
        used.update(REF.findall((ROOT / name).read_text(encoding="utf8")))
    if used - ids:
        raise ValueError(f"引用了不存在的编号 {used - ids}")
    # Keep the curated routes first, then include grade-filtered cards absent from the route tables.
    listed = set().union(*reading.values())
    for entry in entries:
        if entry["id"] not in listed:
            groups = [SHARED] if set(entry["grades"]) == set(YEARS) else entry["grades"]
            for group in groups:
                reading[group].append(entry["id"])
    counts = dict(Counter(e["highest_evidence"] for e in entries))
    index = dict(version=VERSION, edition=EDITION, total_entries=len(entries), evidence_summary=counts,
                 redirects=aliases, chapter_redirects=chapters, reading_paths=reading, topics=topics,
                 routes=routes, citation_standard=(ROOT / "CITATION_STANDARD.md").read_text(encoding="utf8"),
                 introduction=dict(id="intro", title="写给读者", file="book/" + PROLOGUE.name, body=introduction),
                 special=dict(id="angel", title=plain(soup.select_one("#angel h2")),
                              file="book/" + PROLOGUE.name, body=angel), study_skills=data("skills"),
                 entries=entries)
    combined = build_all_in_one(files, entries, aliases, chapters)
    for path, text in files.items():
        path.write_text(text.rstrip() + "\n", encoding="utf8")
    INDEX_JSON.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    ALL_IN_ONE.write_text(combined, encoding="utf8")
    build_skill()
    INDEX_HTML.write_text(re.sub(r"[ \t]+$", "", html, flags=re.M), encoding="utf8")
    print(f"V{VERSION} · {len(files)-1} 章 · {len(entries)} 问 · {counts} · Skill 已同步")


if __name__ == "__main__":
    main()
