#!/usr/bin/env python3
"""从 book/ 校验、编译离线网页、Markdown 合集和检索索引。仅用标准库。"""

import json
from base64 import b64encode
import re
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
SKILL_DIR = ROOT / "skills" / "college-decision-guide"
INDEX_JSON = SKILL_DIR / "references" / "index.json"
SKILL_ZIP = ROOT / "college-decision-guide.zip"
ALL_IN_ONE = ROOT / "high-roi-college-guide-all-in-one.md"
INDEX_HTML = ROOT / "index.html"
PROLOGUE = BOOK_DIR / "00-prologue-paths-and-majors.md"
VERSION = "3.3.0"
EDITION = "2026-12-17"
YEARS = ("大一", "大二", "大三", "大四")
SHARED = "哪一年都可能遇到"
TOPICS = {
    "加分、跨院选课和改变校规": "115 116 117 118 119 120 19 51",
    "认识人、约会和被表白": "121 122 123 124 125 126 81",
    "恋爱里的时间、钱和争吵": "127 128 129 130 131 132 133",
    "分手、纠缠和安全求助": "133 131 63 80 67 27",
    "漏通知、催还钱、拖作业和同辈压力": "134 135 136 137 30 32 65 27",
    "AI 自学与期末复习": "103 104 89 11 01 105 50",
    "用 AI 做工具与专业 Skill": "106 107 108 05 50",
    "认识老师、社团与同学": "01 112 19 81 77 85",
    "读大学值不值、专业和岗位脱节": "114 102 08 09 86 100 95 113",
    "买卖二手与校园生意": "109 110 05 97 98 15 34",
    "第一次在社交平台分享": "111 113 35 28 75",
    "早餐、低血糖与运动": "02 91 92 93 03 06",
    "选专业、比较去向与收入": "86 36 29 78 09 95 96 72",
    "报到、生活费与助学贷款": "38 45 46 23 06 83 88",
    "买电脑、软件和取消续费": "05 107 110 109 62 41",
    "转专业、选课或挂科了": "09 08 89 47 48 82 59",
    "评奖、复核与申诉": "51 39 52 49 26",
    "社团、宿舍与交朋友": "81 24 19 76 30 32 90",
    "写论文、查引用或找导师": "04 42 43 84 49 85 11 50 35 77",
    "第一次实习或接单": "94 13 95 14 12 34 07 69 44 28 74",
    "推广课、分期与招聘骗局": "75 21 68 70 20 60",
    "考研、推免、留学": "18 99 100 53 54 55 56 77",
    "考公考编与资格证": "57 16 17 82 101",
    "签约、试用、加班与欠薪": "96 72 58 73 71 74",
    "离校、租房与找工作": "59 40 41 88 22 79 87 78",
    "看病、睡眠和心理咨询": "06 65 27 25 67 02 03",
    "人身安全、隐私和紧急求助": "63 80 61 60 64 66 67",
}
# Readers search using everyday terms that need not appear in a policy title.
ALIASES = {
    "115": "制度 校规 规则 综测加分 综合测评 卷 不参加 退出",
    "116": "必修课 水课 调查问卷 自选题 改选题 做自己的事",
    "117": "旁听 选课 跨院 跨专业 二专 辅修证书 学分互认",
    "118": "校园资源 学校设备 录音棚 场地 个人项目 播客",
    "119": "意见反馈 改规则 改校规 提案 学代会 图书馆 投诉 校长信箱",
    "120": "课余时间 空闲时间 兴趣爱好 选择自由 迷茫 人生意义",
    "121": "恋爱 交友 脱单 母单 怎么认识人 怎么扩大交友圈 怎么找对象 扩大社交圈 认识异性 交朋友 找对象 社恐 单身",
    "122": "加微信 聊天搭讪 开场白 找话题 网恋 面基 网友 交友软件",
    "123": "怎么追 怎么追女生 怎么追男生 怎么表白 谈恋爱 追人 追女生 追男生 暗恋 表白 告白 喜欢一个人 约会",
    "124": "被拒绝 表白失败 追求 拒绝后 单相思 已读不回",
    "125": "被追求了怎么办 被人喜欢 怎么拒绝 被追求 被告白 被表白 拒绝别人 不喜欢 表白墙",
    "126": "暧昧 关系确认 确定关系 官宣 男朋友 女朋友 情侣 公开 出柜",
    "127": "恋爱相处 谈恋爱 怎么谈恋爱 情侣相处 男女朋友怎么相处 独处 朋友 陪伴 吃醋 忽略室友",
    "128": "约会费用 恋爱开销 请客 AA制 平摊 礼物 恋爱花销",
    "129": "安慰对象 吵架 争吵 冷战 矛盾 道歉 沟通 和好 生气 哄人",
    "130": "安全套 性同意 亲密关系 性生活 性行为 避孕 亲密接触 拒绝",
    "131": "跟踪 威胁 堵门 分手纠缠 暴力 恋爱控制 PUA 查手机 查岗 偷拍 隐私",
    "132": "异地恋 异地怎么相处 毕业分手 两地 选城市",
    "133": "失恋 分手 复合 前任 走出来 分手后 同班",
    "134": "人际关系 被孤立 漏通知 小团体 落单 组队 抱团",
    "135": "借钱不还 欠钱不还 催债 借款 催还钱",
    "136": "手机成瘾 刷短视频 拖延症 作业迟交 补交作业 截止时间 ddl",
    "137": "同辈压力 同辈焦虑 比较焦虑 内卷 自卑 朋友圈 焦虑",
    "01": "建联 混脸熟 教师关系 加平时分 认识老师", "02": "三餐 维生素 高蛋白 能量 纤维",
    "03": "运动 一天走多少步 步数 锻炼 身体健康", "06": "医疗保险 缴费价格 异地就医",
    "09": "专业不喜欢 换专业", "13": "第一份实习 找工作", "18": "二战利弊 出国 收益",
    "54": "二战在哪考试 往届生 报考点", "56": "留学准备 申请出国",
    "91": "不吃早饭 早餐", "92": "预防低血糖", "93": "高糖 油炸食品",
    "94": "第一份实习 暑期实习 实习去哪里找", "95": "跨专业求职 转行",
    "96": "毕业去哪 工作地点 选城市 大城市小城市", "97": "做生意 创业",
    "98": "包车群 返乡 出行", "99": "考研科目 考试科目 考研考什么", "100": "跨保 跨考 换专业",
    "101": "必考证书 驾考", "102": "高校 专业设立 培养方案 市场需求 学校落后 岗位脱节",
    "103": "翘课 逃课 缺勤 旷课", "104": "AI复习 考试周 抱佛脚 画重点 自习",
    "105": "看书 读书 阅读 自学", "106": "手搓软件 写程序 零基础编程",
    "107": "好用的软件 装机必备 推荐工具", "108": "AI技能 提示词 agent skills",
    "109": "咸鱼 省钱 二手交易", "110": "变现 套现 苹果教育优惠",
    "111": "自媒体 社媒 建立受众 食堂测评", "112": "人际关系 辅导员 班主任 认识老师",
    "113": "软技能 解决问题 核心能力 课堂外 能力培养", "114": "学历贬值 上学的意义 要不要读大学",
    "05": "教育优惠 学生折扣 苹果电脑 学生优惠 教育折扣 软件学生价 旧机出售 二手",
    "08": "绩点低 选修课 学分不够 刷分 加权平均分",
    "12": "打工 家教 校园兼职",
    "19": "退社 退会 社团干部",
    "20": "跑分 出借银行卡 刷单", "21": "校园贷 退费",
    "22": "租房 退租", "24": "室友矛盾 换宿舍 调宿",
    "27": "心理压力 情绪低落", "30": "小组作业 搭便车 划水",
    "39": "处分申诉 退学", "41": "校园邮箱 毕业备份",
    "47": "挂科了 成绩复查", "48": "病假 请假条",
    "49": "论文署名 一作 二作", "50": "AI幻觉 文献造假",
    "51": "国奖 奖学金评选", "53": "保研夏令营 免试研究生",
    "58": "三方协议 毁约 被就业", "59": "毕设 延毕 延期毕业 毕业学分",
    "60": "转账被骗 诈骗 刷单", "62": "自动扣费 自动续订",
    "63": "职场骚扰 性侵", "65": "睡不着 熬夜",
    "68": "培训贷 招转培", "72": "offer 年终奖 薪资 谈薪",
    "74": "拖欠工资 不发工资 欠薪", "79": "找不到工作 没有offer 待业 考研失败",
    "81": "没朋友 孤独 不合群", "82": "四级考试 六级考试 CET4 CET6",
    "87": "求职创业补贴", "89": "自学 复习 备考 考试周",
}
FIELDS = {
    "paths_raw": ("适用", "适用路径"),
    "window": ("什么时候办", "过期窗口"),
    "cost": ("要准备什么", "投入成本"),
    "judgment": ("怎么判断",),
    "action": ("怎么做", "明天就能做的动作"),
    "plain_words": ("提醒", "一句话说人话"),
    "sources": ("依据与出处", "证据等级与原始出处"),
}
ENTRY = re.compile(r"^### 词条 #(\d{2,})：(.+)$", re.M)
FIELD = re.compile(r"^\* \*\*([^*]+)\*\*[：: ]+(.+?)(?=\n\* \*\*|\Z)", re.M | re.S)
REF = re.compile(r"#(\d{2,})(?!\d)")
LINK = re.compile(r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)")
TOKEN = re.compile(LINK.pattern + r"|\*\*([^*\n]+)\*\*|" + REF.pattern)


# Personal essays use a lead, a scene and practical paragraphs instead of a form.
ESSAYS = {"08": "规则之外", "09": "爱情篇"}


def parse_entry_body(body, ident, chapter, errors):
    fields = FIELD.findall(body)
    if chapter in ESSAYS:
        text, _, source = body.partition("\n\n* **依据与出处** ")
        paragraphs = re.split(r"\n\s*\n", text.strip(), maxsplit=2)
        if len(paragraphs) != 3 or not source.strip() or len(fields) != 1:
            errors.append(f"#{ident} 缺失引子、情景、建议或出处")
        lead, scene, advice = (paragraphs + ["", "", ""])[:3]
        return dict(paths_raw=ESSAYS[chapter], window="", cost="", plain_words=lead,
                    judgment=scene, action=advice, sources=source.strip())
    data = {}
    if len(fields) != len(FIELDS):
        errors.append(f"#{ident} 字段数量有误")
    for key, names in FIELDS.items():
        matches = [v.strip() for k, v in fields if k in names]
        if len(matches) != 1 or not matches[0]:
            errors.append(f"#{ident} 缺失或重复字段 {names[0]}")
        data[key] = matches[0] if matches else ""
    return data


def parse_entries():
    entries, errors, ids = [], [], set()
    intro = PROLOGUE.read_text(encoding="utf-8")
    parts = re.split(r"^## (.+)$", intro, flags=re.M)
    routes = dict(zip(parts[1::2], parts[2::2]))
    reading = {key: list(dict.fromkeys(REF.findall(routes.get(key, ""))))
               for key in (*YEARS, SHARED)}
    if not all(reading.values()):
        errors.append("序章缺失年级或通用问题指引")
    refs = set(REF.findall(intro))
    for md in sorted(BOOK_DIR.glob("*.md")):
        if md == PROLOGUE:
            continue
        text = md.read_text(encoding="utf-8")
        refs.update(REF.findall(text))
        section = text.splitlines()[0].removeprefix("# ").strip()
        chunks = ENTRY.split(text)
        if len(chunks) == 1 or text.count("### 词条") != len(chunks) // 3:
            errors.append(f"{md.name} 词条标题格式不正确")
        for ident, title, block in zip(chunks[1::3], chunks[2::3], chunks[3::3]):
            if ident in ids:
                errors.append(f"重复编号 #{ident}")
            ids.add(ident)
            body = block.strip().removesuffix("---").strip()
            data = parse_entry_body(body, ident, md.name[:2], errors)
            sources = data["sources"]
            levels = sorted(set(re.findall(r"【([ABC])\s*级", sources)))
            urls = [url for _, url in LINK.findall(sources)]
            if not levels or not urls or sources.count("](http") != len(urls):
                errors.append(f"#{ident} 检查来源级别与原文链接")
            grades = list(YEARS) if ident in reading[SHARED] else [
                y for y in YEARS if ident in reading[y]]
            if not grades:
                errors.append(f"#{ident} 尚未放入序章年级指引")
            path = data["paths_raw"]
            entries.append(dict(
                id=ident, section=section, file="book/" + md.name, title=title.strip(),
                paths=re.findall(r"\[([^\]]+)\]", path) or [path], grades=grades,
                highest_evidence=levels[0] if levels else "", evidence_levels=levels,
                source_urls=urls, keywords=ALIASES.get(ident, "").split(), **data,
            ))
    refs.update(ALIASES)
    for ids_in_topic in TOPICS.values():
        refs.update(ids_in_topic.split())
    for missing in sorted(refs - ids):
        errors.append(f"引用了不存在的条目 #{missing}")
    entries.sort(key=lambda x: int(x["id"]))
    if not entries or [int(e["id"]) for e in entries] != list(range(1, len(entries) + 1)):
        errors.append("编号必须从 01 开始且不缺号")
    if errors:
        raise SystemExit("\n".join(errors))
    return entries, reading


def build_all_in_one():
    parts = [
        "# 高性价比大学指南 · 2026 年末版",
        "> 快速跳转　[规则之外](#entry-115) · [爱情篇](#entry-121) · [认识老师](#entry-01) · [AI 复习](#entry-104) · [吃饭与营养](#entry-02) · [找实习](#entry-94) · [升学选择](#entry-18) · [专业软件](#entry-107) · [专业 Skill](#entry-108) · [校园生意](#entry-97) · [毕业去向](#entry-96)",
        "> 写给中国大陆本科生，聊聊上课、找工作，也聊聊喜欢一个人之后的事。参考 [HowToLiveBetter](https://github.com/eternity4719/HowToLiveBetter) 的问答写法。点击编号查做法和出处。校级规则和办理时间查本校本届通知。",
    ]
    for md in sorted(BOOK_DIR.glob("*.md")):
        # Give the compilation stable links without changing the source titles.
        lines = []
        for line in md.read_text(encoding="utf-8").strip().splitlines():
            m = ENTRY.match(line)
            if m:
                lines += [f'<a id="entry-{m[1]}"></a>', "", line]
            else:
                lines.append(REF.sub(r"[#\1](#entry-\1)", line))
        parts.append("\n".join(lines))
    for doc in ("CITATION_STANDARD.md", "docs/verification-log.md"):
        parts.append((ROOT / doc).read_text(encoding="utf-8").strip())
    ALL_IN_ONE.write_text("\n\n---\n\n".join(parts) + "\n", encoding="utf-8")


def inline(text, titles):
    """Render only the inline constructs used in the book. Never insert raw Markdown as HTML."""
    out, pos = [], 0
    for m in TOKEN.finditer(text):
        out.append(escape(text[pos:m.start()]))
        name, url, bold, ident = m.groups()
        if url:
            out.append(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(name)}</a>')
        elif bold:
            out.append(f"<strong>{escape(bold)}</strong>")
        else:
            label = f"#{ident} " + escape(titles[ident])
            out.append(f'<a class="ref" href="#entry-{ident}" title="{label}" aria-label="{label}">#{ident}</a>')
        pos = m.end()
    out.append(escape(text[pos:]))
    return "".join(out)


def render_blocks(markdown, titles):
    result = []
    for block in re.split(r"\n\s*\n", markdown.strip()):
        lines = [line.strip() for line in block.splitlines()]
        if block.strip().startswith("|"):
            rows = [[inline(c.strip(), titles) for c in line.strip("|").split("|")] for line in lines]
            result.append('<div class="table"><table><thead><tr><th>' + "</th><th>".join(rows[0])
                          + "</th></tr></thead><tbody>")
            for row in rows[2:]:
                if len(row) != len(rows[0]):
                    raise ValueError("序章表格列数不一致")
                result.append("<tr><td>" + "</td><td>".join(row) + "</td></tr>")
            result.append("</tbody></table></div>")
        elif lines[0].startswith("> "):
            result.append("<blockquote>" + inline(" ".join(l[2:] for l in lines), titles) + "</blockquote>")
        elif lines[0].startswith("- "):
            result.append("<ul>" + "".join("<li>" + inline(l[2:], titles) + "</li>" for l in lines) + "</ul>")
        elif lines[0].startswith("#"):
            title = lines[0].lstrip("# ")
            result.append(f"<h2>{escape(title)}</h2>")
        else:
            result.append("<p>" + inline(" ".join(lines), titles) + "</p>")
    return "".join(result)


def card(e, titles, next_id=None):
    ident, level, section = e["id"], e["highest_evidence"], e["file"][5:7]
    def rich(key):
        return render_blocks(e[key], titles)
    def label(key):
        return escape(e[key], quote=True)
    link = {"08": "gpa", "103": "score", "104": "score", "106": "score",
            "12": "pay", "07": "city", "72": "city", "96": "city",
            "05": "skill", "107": "skill", "108": "skill"}.get(ident)
    tool = f'<button class="play" data-tool="{link}">打开{TOOLS[link]} ↗</button>' if link else ""
    badge = {"A": "规则、指南或研究", "B": "机构说明", "C": "实操经验"}[level]
    if section in ESSAYS:
        article = f'<div class="essay">{rich("plain_words")}{rich("judgment")}{rich("action")}</div>'
    else:
        article = f"""
        <p class="scope">{escape(' / '.join(e['paths']))}</p>
        <div class="facts"><div><h4>时间</h4>{rich('window')}</div>
          <div><h4>准备</h4>{rich('cost')}</div></div>
        {rich('judgment')}
        {tool}
        <div class="advice">{rich('action')}</div>
        <p class="takeaway">{inline(e['plain_words'], titles)}</p>"""
    following = (f'<a class="nextStory" href="#entry-{next_id}"><span>下一篇　#{next_id}</span>'
                 f'<strong>{escape(titles[next_id])}　→</strong></a>') if next_id else ""
    return f"""
    <article id="card-{ident}" data-id="{ident}" data-year="{' '.join(e['grades'])}" data-level="{level}"
             data-tags="{escape(' '.join(e['keywords']))}" data-section="{section}">
      <div class="eyeline"><span class="tag">{LABELS[section]}</span><span>#{ident}</span></div>
      <button class="save" data-save="{ident}" aria-label="收藏第 {ident} 条"><svg><use href="#bookmark"/></svg></button>
      <h3><a href="#entry-{ident}">{label('title')}</a></h3>
      <p class="summary">{inline(e['plain_words'], titles)}</p>
      <template>
        <div class="eyeline"><span class="tag">{label('section')}</span> #{ident}</div>
        <h2 id="storyTitle">{label('title')}</h2>
        {article}
        <div class="sources"><h4>依据与出处 <small>{level} 级 · {badge}</small></h4>{rich('sources')}</div>
        {following}
      </template>
    </article>"""


LABELS = dict(zip((f"{i:02}" for i in range(1, 8)),
              ["校园资源", "学习与选课", "兼职与实习", "升学与毕业", "生活费与权益", "宿舍与健康", "人际与选择"])) | ESSAYS
TOOLS = dict(score="期末分数试算", gpa="绩点规划", pay="兼职时薪", city="城市收支对比", skill="专业 AI Skill")
SKILL_NAMES = ("test-boundaries", "check-units", "review-drawings", "read-figures", "reconcile-tables",
               "compare-laws", "verify-quotes", "review-study", "practice-teaching", "review-delivery")


def skills(entries):
    """The two lists in the handbook are the sole source for the interactive templates."""
    def groups(ident):
        md = next(e["action"] for e in entries if e["id"] == ident)
        return re.findall(r"^  - \*\*(.+?)\*\*　(.+)$", md, re.M)
    apps, prompts = groups("107"), groups("108")
    if len(apps) != len(SKILL_NAMES) or [a[0] for a in apps] != [p[0] for p in prompts]:
        raise ValueError("请核对 #107、#108 专业分组与技能目录")
    return [dict(name=name, major=app[0], software=app[1], task=prompt[1].split("。", 1)[0],
                 instruction=prompt[1].split("。", 1)[1])
            for name, app, prompt in zip(SKILL_NAMES, apps, prompts)]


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


def build_html(entries):
    titles = {e["id"]: e["title"] for e in entries}
    by_grade = re.split(r"^## (大[一二三四])\s*$", PROLOGUE.read_text(encoding="utf-8"), flags=re.M)
    routes = dict(zip(by_grade[1::2], by_grade[2::2]))
    routes[YEARS[-1]], other = routes[YEARS[-1]].split("## " + SHARED, 1)
    panels = [f'<section class="plan prose" data-name="{y}" hidden>{render_blocks(route, titles)}</section>'
              for y, route in routes.items()]
    intro = by_grade[0] + "\n## " + SHARED + other
    def options(pairs):
        return "".join(f'<option value="{escape(v)}">{escape(k)}</option>' for k, v in pairs)
    def asset(name):
        return (ROOT / "tools" / name).read_text(encoding="utf-8")
    def svg(key):
        return f'<svg aria-hidden="true"><use href="#{key}"/></svg>'
    def category(key, label):
        n = sum(not key or e["file"][5:7] == key for e in entries)
        return f'<button data-cat="{key}">{svg("cat"+key)}{label}<small>{n}</small></button>'
    openings, next_ids = [], {}
    jump_points = {"08": {"115": "加分", "117": "跨院选课", "118": "借设备", "119": "提建议", "120": "留点空闲"},
                   "09": {"121": "认识人", "123": "约会", "125": "被表白", "129": "安慰对象 吵架", "130": "亲密接触",
                          "131": "被纠缠", "132": "异地", "133": "分手"}}
    for chapter in ESSAYS:
        items = [e for e in entries if e["file"][5:7] == chapter]
        ids = [item["id"] for item in items]
        next_ids.update(zip(ids, ids[1:]))
        first = items[0]
        lead = (ROOT / first["file"]).read_text(encoding="utf-8").split("### 词条", 1)[0]
        intro_text = lead.partition("\n")[2].strip()
        subtitle = first["section"].split("｜", 1)[-1]
        shortcuts = "".join(f'<a href="#entry-{i}" title="{escape(titles[i])}">{word}</a>'
                            for i, word in jump_points[chapter].items())
        openings.append(f'<div class="opening" data-chapter-intro="{chapter}" hidden>'
                        f'<h3>{svg("cat"+chapter)}{escape(subtitle)}</h3>'
                        f'{render_blocks(intro_text, titles)}'
                        f'<div class="shortcuts">{shortcuts}</div></div>')
    values = {
        "EDITED": EDITION, "TOTAL": str(len(entries)), "CSS": asset("reader.css"),
        "SKILLZIP": b64encode(SKILL_ZIP.read_bytes()).decode("ascii"),
        "CAMPUS": asset("campus.svg"), "JS": asset("reader.js"),
        "YEAR": "".join(f'<button data-year="{y}" aria-pressed="false">{y}</button>' for y in YEARS),
        "TOPICS": options(TOPICS.items()), "SECTIONS": options((v, k) for k,v in LABELS.items()),
        "CATEGORIES": category("", "全部问题") + "".join(category(k, v) for k, v in LABELS.items()),
        "PLANS": "".join(panels), "INTRO": render_blocks(intro, titles),
        "OPENINGS": "".join(openings),
        "CARDS": "".join(card(e, titles, next_ids.get(e["id"])) for e in entries),
        "TOOLS": "".join(f'<button data-tool="{k}"><i>{svg(k)}</i>{v}</button>' for k, v in TOOLS.items()),
        "SKILLS": json.dumps(skills(entries), ensure_ascii=False).replace("<", r"\u003c"),
        "HELP": "".join(f'<a href="#entry-{i}"><span>{label}</span><b>#{i}　↗</b></a>' for i, label in
                      [("60","刚刚被骗转账"),("63","遭遇骚扰或人身威胁"),("131","被跟踪、堵门或强迫共享定位"),("64","发现宿舍火情"),
                       ("66","饮酒后叫不醒"),("92","疑似低血糖"),("67","避孕失败与暴露后就医"),("80","遭遇网暴和隐私泄露")]),
        "CITATION": render_blocks((ROOT / "CITATION_STANDARD.md").read_text(encoding="utf-8"), titles),
    }
    html = re.sub(r"@@([A-Z]+)@@", lambda m: values[m[1]], TEMPLATE)
    INDEX_HTML.write_text(html, encoding="utf-8")


def main():
    entries, reading = parse_entries()
    counts = {k: sum(e["highest_evidence"] == k for e in entries) for k in "ABC"}
    index = dict(version=VERSION, edition=EDITION, total_entries=len(entries),
                 evidence_summary=counts, reading_paths=reading,
                 topics={label: ids.split() for label, ids in TOPICS.items()},
                 study_skills=skills(entries), entries=entries)
    INDEX_JSON.parent.mkdir(parents=True, exist_ok=True)
    INDEX_JSON.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    build_all_in_one()
    build_skill()
    build_html(entries)
    print(f"Validated {len(entries)} entries, {counts}. Updated HTML, Markdown, JSON and Skill ZIP.")


TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f8f8f3"><title>高性价比大学指南 · 2026 年末版</title>
<style>@@CSS@@</style></head>
<body id="top">
<svg class="sprite" aria-hidden="true"><defs><symbol id="cat" viewBox="0 0 24 24"><path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"/></symbol>
<symbol id="cat01" viewBox="0 0 24 24"><path d="M2 8l10-5 10 5-10 5zM6 11v6q6 4 12 0v-6M22 8v8"/></symbol>
<symbol id="cat02" viewBox="0 0 24 24"><path d="M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5Q16 3 12 6v14"/></symbol>
<symbol id="cat03" viewBox="0 0 24 24"><path d="M3 7h18v13H3zM8 7V4h8v3M3 11q9 4 18 0m-9 1v3"/></symbol>
<symbol id="cat04" viewBox="0 0 24 24"><path d="M4 20v-3a8 8 0 0 1 8-8h8m-5-5 5 5-5 5M4 12V5m-2 3 2-3 3 3"/></symbol>
<symbol id="cat05" viewBox="0 0 24 24"><path d="M21 7H3V5l15-2v4M3 7v13h18V7m0 5h-6v4h6"/></symbol>
<symbol id="cat06" viewBox="0 0 24 24"><path d="M12 21 3.4 12A5.6 5.6 0 0 1 12 5a5.6 5.6 0 0 1 8.6 7L12 21ZM6 11h3l2-3 2 6 2-3h3"/></symbol>
<symbol id="cat07" viewBox="0 0 24 24"><path d="M3 20v-2a5 5 0 0 1 5-5h2a5 5 0 0 1 5 5v2M5 7a4 4 0 1 0 8 0 4 4 0 0 0-8 0m12-3a4 4 0 0 1 0 7m0 3q5 1 5 6"/></symbol>
<symbol id="cat08" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.4"/><path d="m16.4 7.6-2.8 6-6 2.8 2.8-6z"/></symbol>
<symbol id="cat09" viewBox="0 0 24 24"><path d="M12 20.5 3.6 12a5.6 5.6 0 0 1 8.4-7.3 5.6 5.6 0 0 1 8.4 7.3Z"/><path d="M5.7 8.1A2.3 2.3 0 0 1 8 6"/></symbol>
<symbol id="bookmark" viewBox="0 0 24 24"><path d="M5 21V4a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v17l-7-4-7 4Z"/></symbol>
<symbol id="help" viewBox="0 0 24 24"><path d="M2 12a10 10 0 1 0 20 0 10 10 0 0 0-20 0m6 0a4 4 0 1 0 8 0 4 4 0 0 0-8 0M5 5l4 4m6 6 4 4M5 19l4-4m6-6 4-4"/></symbol>
<symbol id="search" viewBox="0 0 24 24"><path d="M3 10a7.5 7.5 0 1 0 15 0 7.5 7.5 0 0 0-15 0m13 6 6 6"/></symbol>
<symbol id="score" viewBox="0 0 24 24"><path d="M5 2h14v20H5zM8 6h8v3H8zm0 7h1m3 0h1m3 0h.1M8 17h1m3 0h1m3 0h.1"/></symbol>
<symbol id="gpa" viewBox="0 0 24 24"><path d="M3 4v16h18M6 15l5-6 4 3 6-8m-6 0h6v6"/></symbol>
<symbol id="pay" viewBox="0 0 24 24"><path d="M2 12a10 10 0 1 0 20 0 10 10 0 0 0-20 0m7-5 3 4 3-4m-3 4v6m-3-6h6m-6 3h6"/></symbol>
<symbol id="city" viewBox="0 0 24 24"><path d="M2 21h20M4 21V5l10-3v19m0-12h6v12M8 8h2m-2 4h2m-2 4h2m6-3h1m-1 4h1"/></symbol>
<symbol id="skill" viewBox="0 0 24 24"><path d="M10 3q1 9 9 10-8 1-9 9-1-8-9-9 8-1 9-10Zm9-2v7m-3-3.5h6m-2 13V22m-2-2h4"/></symbol>
<symbol id="right" viewBox="0 0 24 24"><path d="M4 12h16m-6-6 6 6-6 6"/></symbol>
<symbol id="iconClose" viewBox="0 0 24 24"><path d="M5 5l14 14M19 5 5 19"/></symbol>
<symbol id="copy" viewBox="0 0 24 24"><path d="M8 8h13v13H8zM4 15H3V3h12v1"/></symbol></defs></svg>
<header><div class="wrap bar">
  <a class="brand" href="#top" data-home><i><svg><use href="#cat02"/></svg></i>大学指南</a>
  <nav aria-label="主导航">
    <button data-home class="chosen">查问题</button>
    <button data-nav="plans">四年路线</button>
    <button data-nav="toolset">工具箱</button>
    <button data-open="intro">读序章</button>
  </nav>
  <button id="saves"><svg><use href="#bookmark"/></svg>收藏 <span>0</span></button>
  <button class="danger" data-open="helpPanel"><svg><use href="#help"/></svg>紧急求助</button>
</div></header>
<section class="hero">
  <div class="wrap scene">
    <div class="art">@@CAMPUS@@</div>
    <div class="title">
      <div class="edition"><b></b> 2026 年末版 <span></span> @@TOTAL@@ 个大学生活问题</div>
      <h1>高性价比<span>大学指南</span></h1>
      <p>有些事写在学生手册里，还有些事，得找人聊聊。</p>
      <form id="searchForm" role="search">
        <svg><use href="#search"/></svg>
        <input id="searchBox" type="search" aria-label="搜索全书" placeholder="搜问题、关键词或编号，例如「保研」" autocomplete="off">
        <kbd>/</kbd><button aria-label="查看搜索结果"><svg><use href="#right"/></svg></button>
      </form>
      <div class="quick">翻到<button data-chapter="08">规则之外</button><button data-chapter="09">爱情篇</button><button>AI 复习</button><button>教育优惠</button><button>第一份实习</button></div>
    </div>
  </div>
</section>
<div class="wrap">
  <section id="toolset" aria-label="工具箱">@@TOOLS@@</section>
  <main id="guide">
    <aside><div class="cap">按主题找</div>
      <div id="cats">@@CATEGORIES@@</div>
      <button data-open="citation" class="how">怎么读 A、B、C 级出处 ↗</button>
      <div class="updated">更新于 @@EDITED@@<br>单文件 · 可离线阅读</div>
    </aside>
    <section class="feed">
      <div class="primary"><h2 id="heading">问题手册</h2>
        <div id="years" aria-label="按年级选读"><button data-year="" aria-pressed="true">不限</button>@@YEAR@@</div>
      </div>
      <div id="plans">@@PLANS@@</div>
      <div class="filters">
        <select id="sectionFilters" aria-label="按章节"><option value="">全部主题</option>@@SECTIONS@@</select>
        <select id="readingTopic" aria-label="按场景选读"><option value="">按场景选读</option>@@TOPICS@@</select>
        <select id="evidenceFilters" aria-label="最高来源等级"><option value="">全部出处</option><option value="A">A · 规则、指南与研究</option><option value="B">B · 机构说明</option><option value="C">C · 实操经验</option></select>
        <select id="ordering" aria-label="排序"><option value="pick">推荐顺序</option><option value="id">按编号</option></select>
        <button id="reset" hidden>清除筛选</button>
        <span id="resultCount" role="status"></span>
      </div>
      @@OPENINGS@@
      <div id="empty" hidden><p></p><button data-home>回到全部问题</button></div>
      <div id="cards">@@CARDS@@</div>
      <button class="more" id="more">再看 12 条</button>
    </section>
  </main>
  <footer>HowToCollegeBetter　·　正文 CC BY 4.0　·　代码 MIT　·　外部原文需联网访问
    <button data-open="citation">引用说明</button>
    <a class="skill-download" href="data:application/zip;base64,@@SKILLZIP@@" download="college-decision-guide.zip">下载指南 Skill</a>
    <a href="#top">回到顶部 ↑</a>
  </footer>
</div>
<noscript>离线阅读器需要启用 JavaScript，也可以阅读项目里的单文件 Markdown 合集。</noscript>
<template id="intro">@@INTRO@@</template>
<template id="citation">@@CITATION@@</template>
<template id="helpPanel"><h2>紧急求助</h2><p>中国大陆遇到人身危险拨 110，火警拨 119，医疗急救拨 120。紧急时先联系救援，说明所在校区、楼栋和具体位置。</p><div class="helpLinks">@@HELP@@</div></template>
<dialog aria-label="指南阅读器" id="reader">
  <div class="modalbar"><button id="goBack">← 返回</button><span id="crumb"></span>
    <button id="saveStory" hidden><svg><use href="#bookmark"/></svg><span>收藏</span></button>
    <button id="close" aria-label="关闭"><svg><use href="#iconClose"/></svg></button>
  </div>
  <div class="prose" id="story" tabindex="-1"></div>
  <div id="toast" role="status"></div>
</dialog>
<script type="application/json" id="skills">@@SKILLS@@</script>
<script>@@JS@@</script>
</body></html>
"""


if __name__ == "__main__":
    main()
