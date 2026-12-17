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
VERSION = "3.5.0"
EDITION = "2026-12-17"
YEARS = ("大一", "大二", "大三", "大四")
SHARED = "哪一年都可能遇到"
# 旧版第 13 章的食堂测评移至自媒体。保留读者已经记下的检索码。
LEGACY_CODES = {ident: f"13.{n:02}" for n, ident in enumerate(
    "111 29 36 86 102 41 163 169".split(), 9
)}
TOPICS = {
    "加分、跨院选课和改变校规": "115 161 116 117 118 119 120 19 51",
    "认识人、约会和被表白": "121 122 123 124 125 126 81",
    "恋爱里的时间、钱和争吵": "127 128 129 130 131 132 133",
    "分手、纠缠和安全求助": "133 131 63 80 67 27",
    "漏通知、催还钱、拖作业和同辈压力": "134 135 136 137 30 32 65 27",
    "AI 自学与期末复习": "144 104 103 145 89 11 01 105 50",
    "选择 AI 模型与开源 Skill": "146 147 108 107 05 50",
    "认识老师、社团与同学": "138 112 151 19 81 153 77 85",
    "宿舍作息和日常开销": "24 152 135 23 143",
    "电子书、课程与信息来源": "154 155 156 160 04 149",
    "试错与时间安排": "157 158 137 136 120",
    "读大学值不值、专业和岗位脱节": "114 102 08 09 86 100 95 113",
    "买卖二手与校园生意": "109 110 05 97 98 15 34",
    "做自媒体、拍视频和接推广": "164 165 111 166 167 168 35",
    "学会用 GitHub 和开源 Skill": "163 108 107 169",
    "早餐、低血糖与运动": "02 91 92 93 03 142 141 06",
    "选专业、比较去向与收入": "86 36 29 78 09 95 96 72",
    "报到、生活费与助学贷款": "38 45 46 23 06 88",
    "买电脑、软件和取消续费": "05 139 140 107 110 109 62 41",
    "转专业、选课或挂科了": "09 08 150 89 47 48 82 59",
    "评奖、复核与申诉": "51 39 52 49 26",
    "社团、宿舍与交朋友": "81 24 19 76 30 32 90",
    "写论文、查引用或找导师": "148 04 42 159 43 84 49 85 11 50 35 77",
    "第一次实习或接单": "94 13 95 14 12 34 07 69 44 28 74",
    "推广课、分期与招聘骗局": "75 21 68 70 20 60",
    "考研、推免、留学": "162 18 99 100 53 54 55 56 77",
    "考公考编与资格证": "57 16 17 82 101",
    "签约、试用、加班与欠薪": "96 72 58 73 71 74",
    "离校、租房与找工作": "59 40 41 88 22 79 87 78",
    "看病、睡眠和心理咨询": "06 65 27 25 67 02 03",
    "人身安全、隐私和紧急求助": "63 80 61 60 64 66 67",
}
# Readers search using everyday terms that need not appear in a policy title.
ALIASES = {
    "163": "学会用GitHub Github GitHub入门 开源软件 下载 项目 教程 仓库 Releases 程序员",
    "164": "自媒体 注意力 信任 博主 受众 涨粉", "165": "自媒体 要不要露脸 露脸 不露脸 镜头 拍摄 口播",
    "166": "自媒体 视频 剪辑 评论 复盘 流量 完播", "167": "自媒体 学霸博主 学习博主 B站 up主 大博主 北斗导航compass 何同学 塑料叉 宁博要战斗 老番茄 毕导",
    "168": "自媒体 恰饭 接广告 推广 合作 试吃", "169": "跨专业尝试 跨学科 数据新闻 试做",
    "138": "建联 混脸熟 教师关系 加平时分 认识老师 答疑",
    "139": "硬件教育优惠 学生折扣 苹果电脑 iPhone iPad Mac",
    "140": "平板闲置 电脑 iPad 做笔记", "141": "防晒 护肤 皮肤 保湿 痘痘",
    "142": "运动 力量训练 健身房 增肌 身材", "143": "投资理财 基金 试错 风险",
    "144": "期末还差多少分 考试及格 成绩试算 期中 期末权重 卷面分 多少分能过",
    "145": "自学 李笑来 学习方法", "146": "大模型 世界模型 主流AI",
    "147": "AI怎么用 提示词", "148": "科研入门 数据库 IEEE 论文检索",
    "149": "自习室 图书馆 占座", "150": "选课 选老师 试听 退补选",
    "151": "班委 班干部 班长 团支书 学生工作", "152": "带饭 代买 垫钱 AA 饭卡 室友",
    "153": "嘴甜 夸人 赞美 人际关系", "154": "电子书 微信读书 Zlibrary 导入",
    "155": "B站 网课 哔哩哔哩 Bilibili", "156": "纪录片 播客 TED 演讲",
    "157": "试错 周雪光 专业选择", "158": "假装勤奋 瞎忙 假努力 时间管理",
    "159": "科研没进展 实验失败", "160": "获取信息 信息来源 核查",
    "161": "无意义 形式主义 重复填表", "162": "要不要读研 研究生",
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
    "01": "上课听不懂 老师念PPT 自学", "02": "三餐 维生素 高蛋白 能量 纤维",
    "03": "运动 一天走多少步 步数 锻炼 身体健康", "06": "医疗保险 缴费价格 异地就医",
    "09": "专业不喜欢 换专业", "13": "第一份实习 找工作", "18": "二战利弊 出国 收益",
    "54": "二战在哪考试 往届生 报考点", "56": "留学准备 申请出国",
    "91": "不吃早饭 早餐", "92": "预防低血糖", "93": "高糖 油炸食品",
    "94": "第一份实习 暑期实习 实习去哪里找 找实习 找工作 实习招聘渠道 BOSS直聘", "95": "跨专业求职 转行",
    "96": "毕业去哪 工作地点 选城市 大城市小城市", "97": "做生意 创业",
    "98": "包车群 返乡 出行", "99": "考研科目 考试科目 考研考什么", "100": "跨保 跨考 换专业",
    "101": "必考证书 驾考", "102": "高校 专业设立 培养方案 市场需求 学校落后 岗位脱节",
    "103": "翘课 逃课 缺勤 旷课", "104": "AI复习 期末复习 期末速通 考试周 抱佛脚 画重点 划重点 自习",
    "105": "看书 读书 阅读 自学",
    "107": "好用的软件 装机必备 推荐工具", "108": "开源Skill 高星 GitHub 专业AI技能 agent skills",
    "109": "咸鱼 省钱 二手交易", "110": "变现 套现 苹果教育优惠",
    "111": "自媒体 社媒 建立受众 食堂测评 选题 发什么内容", "112": "人际关系 辅导员 班主任 认识老师",
    "113": "软技能 解决问题 核心能力 课堂外 能力培养", "114": "学历贬值 上学的意义 要不要读大学",
    "05": "教育优惠 学生折扣 学生优惠 教育折扣 软件学生价 FocuSee 软件教育优惠 学生优惠软件",
    "08": "GPA 绩点低 卷绩点 保研 奖学金 刷分 加权平均分 优绩主义",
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
TOKEN = re.compile(LINK.pattern + r"|\*\*([^*\n]+)\*\*|\x60([^\x60\n]+)\x60|" + REF.pattern)


LABELS = {p.name[:2]: p.read_text(encoding="utf-8").splitlines()[0].split("｜", 1)[0][5:]
          for p in sorted(BOOK_DIR.glob("*.md")) if p != PROLOGUE}
# Preserve old anchors and browser bookmarks across chapter changes.
RETIRED = {83, 106}


def parse_entry_body(body, ident, chapter, errors):
    fields = FIELD.findall(body)
    if fields and fields[0][0] == "依据与出处":
        text, _, source = body.partition("\n\n* **依据与出处** ")
        paragraphs = re.split(r"\n\s*\n", text.strip(), maxsplit=2)
        if len(paragraphs) != 3 or not source.strip() or len(fields) != 1:
            errors.append(f"#{ident} 缺失引子、情景、建议或出处")
        lead, scene, advice = (paragraphs + ["", "", ""])[:3]
        return dict(paths_raw=LABELS[chapter], window="", cost="", plain_words=lead,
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
        for position, (ident, title, block) in enumerate(zip(chunks[1::3], chunks[2::3], chunks[3::3]), 1):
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
                id=ident, number=LEGACY_CODES.get(ident, f"{md.name[:2]}.{position:02}"), position=position,
                display=f"{LABELS[md.name[:2]]} · 第{position}问",
                section=section, file="book/" + md.name, title=title.strip(),
                paths=re.findall(r"\[([^\]]+)\]", path) or [path], grades=grades,
                highest_evidence=levels[0] if levels else "", evidence_levels=levels,
                source_urls=urls, keywords=ALIASES.get(ident, "").split(), **data,
            ))
    if len({e["number"] for e in entries}) != len(entries):
        errors.append("检索码重复")
    refs.update(ALIASES)
    for ids_in_topic in TOPICS.values():
        refs.update(ids_in_topic.split())
    for missing in sorted(refs - ids):
        errors.append(f"引用了不存在的条目 #{missing}")
    if {int(i) for i in ids} != set(range(1, 170)) - RETIRED:
        errors.append("请检查词条永久编号是否缺失或复用")
    if errors:
        raise SystemExit("\n".join(errors))
    return entries, reading


def build_all_in_one(entries):
    numbers = {e["id"]: e["display"] for e in entries}
    parts = [
        "# 高性价比大学指南 · 2026 年末版",
        "> 快速跳转　[规则之外](#entry-115) · [爱情篇](#entry-121) · [认识老师](#entry-138) · [试算期末分数](#entry-144) · [AI 复习](#entry-104) · [吃饭与营养](#entry-02) · [找实习](#entry-94) · [升学选择](#entry-18) · [专业软件](#entry-107) · [开源 Skill](#entry-108) · [GitHub 入门](#entry-163) · [做自媒体](#entry-164) · [校园生意](#entry-97) · [毕业去向](#entry-96)",
        "> 写给中国大陆本科生，聊聊上课、找工作，也聊聊喜欢一个人之后的事。正文按章编号，附录保留以 # 开头的固定编号。参考 [HowToLiveBetter](https://github.com/eternity4719/HowToLiveBetter) 的问答写法。点击编号查做法和出处。校级规则和办理时间查本校本届通知。",
    ]
    parts.append(" · ".join(f"[{num} {title}](#chapter-{num})" for num, title in LABELS.items()))
    for md in sorted(BOOK_DIR.glob("*.md")):
        # Give the compilation stable links without changing the source titles.
        lines = [f'<a id="chapter-{md.name[:2]}"></a>', ""]
        for line in md.read_text(encoding="utf-8").strip().splitlines():
            m = ENTRY.match(line)
            if m:
                lines += [f'<a id="entry-{m[1]}"></a>', "", f"### {numbers[m[1]].split()[-1]}　{m[2]}"]
            else:
                lines.append(REF.sub(lambda m: f"[{numbers[m[1]]}](#entry-{m[1]})", line))
        parts.append("\n".join(lines))
    for doc in ("CITATION_STANDARD.md", "docs/verification-log.md"):
        appendix = (ROOT / doc).read_text(encoding="utf-8").strip()
        parts.append(REF.sub(lambda m: f"[#{m[1]}](#entry-{m[1]})", appendix))
    ALL_IN_ONE.write_text("\n\n---\n\n".join(parts) + "\n", encoding="utf-8")


def inline(text, titles):
    """Render only the inline constructs used in the book. Never insert raw Markdown as HTML."""
    out, pos = [], 0
    for m in TOKEN.finditer(text):
        out.append(escape(text[pos:m.start()]))
        name, url, bold, code, ident = m.groups()
        if url:
            out.append(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(name)}</a>')
        elif code:
            out.append(f"<code>{escape(code)}</code>")
        elif bold:
            out.append(f"<strong>{escape(bold)}</strong>")
        else:
            number = titles[ident]["display"]
            label = number + " " + escape(titles[ident]["title"])
            out.append(f'<a class="ref" href="#entry-{ident}" title="{label}" aria-label="{label}">{number}</a>')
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
        elif lines[0].startswith(("# ", "## ")):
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
    link = {"08": "gpa", "103": "score", "104": "score", "144": "score",
            "12": "pay", "07": "city", "72": "city", "96": "city",
            "05": "skill", "107": "skill", "108": "skill"}.get(ident)
    tool = f'<button class="play" data-tool="{link}">打开{TOOLS[link]} ↗</button>' if link else ""
    badge = {"A": "规则、指南或研究", "B": "机构说明", "C": "实操经验"}[level]
    if not e["window"]:
        article = f'<div class="essay">{rich("plain_words")}{rich("judgment")}{rich("action")}</div>{tool}'
    else:
        article = f"""
        <div class="facts"><div><h4>时间</h4>{rich('window')}</div>
          <div><h4>准备</h4>{rich('cost')}</div></div>
        {rich('judgment')}
        {tool}
        <div class="advice">{rich('action')}</div>
        <p class="takeaway">{inline(e['plain_words'], titles)}</p>"""
    following = (f'<a class="nextStory" href="#entry-{next_id}"><span>下一篇　{titles[next_id]["display"]}</span>'
                 f'<strong>{escape(titles[next_id]["title"])}　→</strong></a>') if next_id else ""
    return f"""
    <article id="card-{ident}" data-id="{ident}" data-number="{e["display"]}" data-code="{e["number"]}" data-year="{' '.join(e['grades'])}" data-level="{level}"
             data-tags="{escape(' '.join(e['keywords']))}" data-scope="{label('paths_raw')}" data-section="{section}">
      <div class="eyeline"><span class="tag">{LABELS[section]}</span><span>第{e["position"]}问</span></div>
      <button class="save" data-save="{ident}" aria-label="收藏 {e["display"]}"><svg><use href="#bookmark"/></svg></button>
      <h3><a href="#entry-{ident}">{label('title')}</a></h3>
      <p class="summary">{inline(e['plain_words'], titles)}</p>
      <template>
        <div class="eyeline"><span class="tag">{LABELS[section]}</span> {label('section').split('｜', 1)[-1]}</div>
        <h2 id="storyTitle">{label('title')}</h2>
        {article}
        <div class="sources"><h4>依据与出处 <small>{level} 级 · {badge}</small></h4>{rich('sources')}</div>
        {following}
      </template>
    </article>"""


TOOLS = dict(score="期末分数试算", gpa="绩点规划", pay="兼职时薪", city="城市收支对比", skill="开源 Skill")


def skills(entries):
    """Build the picker from the versioned upstream files cited in the AI chapter."""
    entry = next(e for e in entries if e["id"] == "108")
    repos = {}
    for repo, stars, license_name in re.findall(
        r"\[([\w.-]+/[\w.-]+)\]\(https://github\.com/[^)]+\) ★ ([\d,]+)（([^）]+)）", entry["sources"]
    ):
        repos[repo] = (int(stars.replace(",", "")), license_name)
    results = []
    lines = [line for line in entry["action"].splitlines() if line.startswith("- ")]
    for line in lines:
        match = re.fullmatch(r"- \*\*(.+?)\*\*　\[(.+?)\]\((https://github\.com/[^)]+/SKILL\.md)\)。(.*)", line)
        if not match:
            raise ValueError(f"开源 Skill 条目格式不完整：{line}")
        major, task, url, example = match.groups()
        repo, path = url.removeprefix("https://github.com/").split("/blob/", 1)
        stars, license_name = repos[repo]
        if not re.match(r"[0-9a-f]{40}/", path) or stars < 10000:
            raise ValueError(f"请核对项目版本和星标：{repo}")
        results.append(dict(name=path.split("/")[-2], major=major, task=task, example=example,
                            repo=repo, stars=stars, license=license_name, url=url))
    if not results or len({row["url"] for row in results}) != len(results):
        raise ValueError("请检查 #108 的项目链接是否缺失或重复")
    return results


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
    titles = {e["id"]: e for e in entries}
    by_grade = re.split(r"^## (大[一二三四])\s*$", PROLOGUE.read_text(encoding="utf-8"), flags=re.M)
    routes = dict(zip(by_grade[1::2], by_grade[2::2]))
    routes[YEARS[-1]], other = routes[YEARS[-1]].split("## " + SHARED, 1)
    panels = [f'<section class="plan prose" data-name="{y}" hidden>{render_blocks(route, titles)}</section>'
              for y, route in routes.items()]
    preface, outlook = by_grade[0].rsplit("\n## ", 1)
    intro = (render_blocks(preface, titles)
             + '<button data-open="manual" class="routeLink">对照上交手册的原章与页码　→</button>'
             + render_blocks("## " + outlook + "\n## " + SHARED + other, titles))
    def options(pairs):
        return "".join(f'<option value="{escape(v)}">{escape(k)}</option>' for k, v in pairs)
    def asset(name):
        return (ROOT / "tools" / name).read_text(encoding="utf-8")
    def svg(key):
        return f'<svg aria-hidden="true"><use href="#{key}"/></svg>'
    def category(key, label):
        return f'<button data-cat="{key}" aria-pressed="false">{svg("cat"+key)}<span>{label}</span></button>'
    openings, next_ids = [], {}
    jump_points = {
        "01": {"01": "听不懂", "138": "找老师", "149": "自习室", "05": "软件优惠", "139": "硬件优惠", "140": "平板"},
        "02": {"08": "绩点", "150": "选老师", "145": "自学", "144": "成绩试算", "104": "AI冲刺", "47": "挂科"},
        "03": {"12": "兼职", "97": "做生意", "94": "第一份实习", "13": "简历", "96": "城市", "73": "劳动合同"},
        "04": {"162": "读研", "53": "推免", "54": "二战", "56": "留学", "58": "三方协议", "40": "离校"},
        "05": {"23": "预算", "143": "学理财", "109": "闲鱼", "22": "租房", "60": "转账被骗", "61": "隐私"},
        "06": {"06": "医保", "91": "早餐", "03": "步数", "142": "健身", "141": "护肤", "27": "心理咨询"},
        "07": {"112": "找谁办事", "81": "交朋友", "153": "夸人", "134": "组队", "78": "家庭分歧"},
        "08": {"115": "综测", "161": "重复填表", "116": "换选题", "117": "跨院选课", "118": "借设备", "119": "提建议"},
        "09": {"121": "认识人", "123": "约会", "125": "被表白", "129": "吵架", "130": "亲密接触", "131": "被纠缠", "132": "异地", "133": "分手"},
        "10": {"146": "模型与趋势", "147": "能做什么", "11": "练习", "105": "读书", "108": "开源 Skill"},
        "11": {"148": "数据库", "42": "读论文", "159": "研究没进展", "43": "选导师", "49": "署名", "50": "查引用"},
        "12": {"151": "班委", "19": "社团", "76": "志愿活动", "90": "垫钱", "10": "竞赛"},
        "13": {"169": "跨专业试做", "163": "学会用 GitHub", "154": "电子书", "155": "B 站", "156": "片单与播客", "160": "信息素养"},
        "14": {"24": "作息", "152": "带饭", "135": "还钱", "64": "消防"},
        "16": {"164": "建立信任", "165": "要露脸吗", "111": "选题", "166": "拍第一条", "167": "博主主页", "168": "接推广"},
        "15": {"157": "试错", "137": "同辈压力", "136": "拖延", "158": "假装勤奋", "114": "学历"},
    }
    for chapter in LABELS:
        items = [e for e in entries if e["file"][5:7] == chapter]
        ids = [item["id"] for item in items]
        if set(jump_points[chapter]) - set(ids):
            raise ValueError(f"第 {chapter} 章快捷链接不在本章")
        next_ids.update(zip(ids, ids[1:]))
        first = items[0]
        lead = (ROOT / first["file"]).read_text(encoding="utf-8").split("### 词条", 1)[0]
        intro_text = lead.partition("\n")[2].strip()
        subtitle = first["section"].split("｜", 1)[-1]
        shortcuts = "".join(f'<a href="#entry-{i}" title="{escape(titles[i]["title"])}">{word}</a>'
                            for i, word in jump_points[chapter].items())
        openings.append(f'<div class="opening" data-chapter-intro="{chapter}" hidden>'
                        f'<h3>{svg("cat"+chapter)}{escape(subtitle)}</h3>'
                        f'{render_blocks(intro_text, titles)}'
                        f'<div class="shortcuts">{shortcuts}</div></div>')
    log = (ROOT / "docs" / "verification-log.md").read_text(encoding="utf-8")
    manual_section = next(part for part in log.split("\n## ") if "《上海交通大学生存手册》对照表" in part.splitlines()[0])
    manual_table = manual_section.split("\n\n", 1)[1]
    values = {
        "MANUAL": render_blocks(manual_table, titles),
        "EDITED": EDITION, "TOTAL": str(len(entries)), "CSS": asset("reader.css"),
        "SKILLZIP": b64encode(SKILL_ZIP.read_bytes()).decode("ascii"),
        "CAMPUS": asset("campus.svg"), "JS": asset("reader.js"),
        "YEAR": "".join(f'<button data-year="{y}" aria-pressed="false">{y}</button>' for y in YEARS),
        "TOPICS": options(TOPICS.items()),
        "CATEGORIES": "".join(category(k, v) for k, v in LABELS.items()),
        "PLANS": "".join(panels), "INTRO": intro,
        "OPENINGS": "".join(openings),
        "CARDS": "".join(card(e, titles, next_ids.get(e["id"])) for e in entries),
        "TOOLS": "".join(f'<button data-tool="{k}"><i>{svg(k)}</i>{v}</button>' for k, v in TOOLS.items()),
        "SKILLS": json.dumps(skills(entries), ensure_ascii=False).replace("<", r"\u003c"),
        "HELP": "".join(f'<a href="#entry-{i}"><span>{label}</span><b>{titles[i]["display"]}　↗</b></a>' for i, label in
                      [("60","刚刚被骗转账"),("63","遭遇骚扰或人身威胁"),("131","被跟踪、堵门或强迫共享定位"),("64","发现宿舍火情"),
                       ("66","饮酒后叫不醒"),("92","疑似低血糖"),("67","避孕失败与暴露后就医"),("80","遭遇网暴和隐私泄露")]),
        "CITATION": render_blocks((ROOT / "CITATION_STANDARD.md").read_text(encoding="utf-8"), titles),
    }
    html = re.sub(r"@@([A-Z]+)@@", lambda m: values[m[1]], TEMPLATE)
    INDEX_HTML.write_text(re.sub(r" +\n", "\n", html), encoding="utf-8")


def main():
    entries, reading = parse_entries()
    counts = {k: sum(e["highest_evidence"] == k for e in entries) for k in "ABC"}
    index = dict(version=VERSION, edition=EDITION, total_entries=len(entries),
                 evidence_summary=counts, reading_paths=reading,
                 topics={label: ids.split() for label, ids in TOPICS.items()},
                 study_skills=skills(entries), entries=entries)
    INDEX_JSON.parent.mkdir(parents=True, exist_ok=True)
    INDEX_JSON.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    build_all_in_one(entries)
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
<symbol id="cat10" viewBox="0 0 24 24"><rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 2v3m6-3v3m0 14v3m-6-3v3M2 9h3m-3 6h3m14 0h3m-3-6h3M9 9h6v6H9z"/></symbol>
<symbol id="cat11" viewBox="0 0 24 24"><path d="M8 3h8m-6 0v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8"/></symbol>
<symbol id="cat12" viewBox="0 0 24 24"><path d="M3 9l16-5v15L3 14zM6 15l2 6h4l-2-5m11-6v3"/></symbol>
<symbol id="cat13" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/></symbol>
<symbol id="cat14" viewBox="0 0 24 24"><path d="M3 20V5m0 11h18v4M3 9h5q3 0 3 4v3m0-6h7q3 0 3 3v3"/></symbol>
<symbol id="cat15" viewBox="0 0 24 24"><path d="M3 17h18M7 17a5 5 0 0 1 10 0M12 4v4M4 7l2 3m14-3-2 3M7 21h10"/></symbol>
<symbol id="cat16" viewBox="0 0 24 24"><rect x="2" y="5" width="14" height="14" rx="3"/><path d="m16 10 6-4v12l-6-4zM6 9h3"/></symbol>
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
    <button id="preface" data-open="intro">读序章</button>
    <button data-nav="guide" class="chosen">查问题</button>
    <button data-nav="plans">四年路线</button>
    <button data-nav="toolset">工具箱</button>
  </nav>
  <button id="saves"><svg><use href="#bookmark"/></svg>收藏 <span>0</span></button>
  <button class="danger" data-open="helpPanel"><svg><use href="#help"/></svg>紧急求助</button>
</div></header>
<section class="hero">
  <svg class="campusMap" aria-hidden="true" viewBox="0 0 1440 234" preserveAspectRatio="none">
    <defs>
      <pattern id="streets" width="254" height="162" patternUnits="userSpaceOnUse" patternTransform="rotate(-24)">
        <path d="M0 6H254M0 103H254M25 0V162M164 0V162M218 6V103M25 63H164" fill="none" stroke="#fff" stroke-width="5"/>
        <rect x="34" y="15" width="121" height="39" rx="7" fill="#bcd6ba"/>
        <rect x="173" y="15" width="36" height="79" rx="15" fill="#c7dcc3"/>
      </pattern>
      <linearGradient id="fadeMap"><stop stop-color="white"/><stop offset=".38" stop-color="black"/><stop offset=".62" stop-color="black"/><stop offset="1" stop-color="white"/></linearGradient>
      <mask id="mapSides"><rect width="1440" height="234" fill="url(#fadeMap)"/></mask>
      <g id="mapPin" fill="#528c72"><path d="M0 0Q-15-17-15-25a15 15 0 1 1 30 0Q15-17 0 0"/><circle cy="-25" r="6" fill="#fff"/></g>
    </defs>
    <g mask="url(#mapSides)">
      <rect width="1440" height="234" fill="url(#streets)" opacity=".52"/>
      <path d="M-12 191Q54 178 120 152T244 79T454 132M972 150Q1029 185 1131 105T1324 121T1460 44" fill="none" stroke="#60937c" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="6 8" opacity=".6"/>
      <use href="#mapPin" x="244" y="79" opacity=".65"/><use href="#mapPin" x="1324" y="121" opacity=".48"/>
    </g>
  </svg>
  <div class="wrap scene">
    <div class="art" aria-hidden="true">@@CAMPUS@@</div>
    <div class="title">
      <div class="edition"><b></b> 2026 年末版 <span></span> @@TOTAL@@ 个大学生活问题</div>
      <h1>高性价比<span>大学指南</span></h1>
      <form id="searchForm" role="search">
        <svg><use href="#search"/></svg>
        <input id="searchBox" type="search" aria-label="搜索全书" placeholder="搜问题，例如「期末还差多少分」" autocomplete="off">
        <kbd>/</kbd><button aria-label="查看搜索结果"><svg><use href="#right"/></svg></button>
      </form>
    </div>
  </div>
</section>
<div class="wrap">
  <section id="toolset" aria-label="工具箱">@@TOOLS@@</section>
  <main id="guide">
    <div id="cats" role="group" aria-label="按主题浏览">@@CATEGORIES@@</div>
    <section class="feed" id="results">
      <div class="primary"><h2 id="heading">全部问题</h2>
        <div id="years" aria-label="按年级选读"><button data-year="" aria-pressed="true">不限</button>@@YEAR@@</div>
      </div>
      <div id="plans">@@PLANS@@</div>
      <div class="filters">
        <select id="readingTopic" aria-label="按场景选读"><option value="">按场景选读</option>@@TOPICS@@</select>
        <select id="evidenceFilters" aria-label="最高来源等级"><option value="">全部出处</option><option value="A">A · 规则、指南与研究</option><option value="B">B · 机构说明</option><option value="C">C · 实操经验</option></select>
        <select id="ordering" aria-label="排序"><option value="pick">目录顺序</option><option value="reverse">倒序阅读</option></select>
        <button id="reset" hidden>清除筛选</button>
        <span id="resultCount" role="status"></span>
      </div>
      <p id="sceneName" hidden></p>
      @@OPENINGS@@
      <div id="empty" hidden><p></p><button data-home>回到全部问题</button></div>
      <div id="cards">@@CARDS@@</div>
      <button class="more" id="more">再看 12 条</button>
    </section>
  </main>
  <footer>更新于 @@EDITED@@　·　正文 CC BY 4.0　·　代码 MIT　·　外部原文需联网访问
    <button data-open="citation">引用说明</button>
    <button data-open="manual">上交手册对照表</button>
    <a class="skill-download" href="data:application/zip;base64,@@SKILLZIP@@" download="college-decision-guide.zip">下载指南 Skill</a>
    <a href="#top">回到顶部 ↑</a>
  </footer>
</div>
<noscript>离线阅读器需要启用 JavaScript，也可以阅读项目里的单文件 Markdown 合集。</noscript>
<template id="intro">@@INTRO@@</template>
<template id="citation"><button class="routeLink" data-open="manual">查《上海交通大学生存手册》原章与页码　→</button>@@CITATION@@</template>
<template id="manual"><h2>《上海交通大学生存手册》引用对照</h2>@@MANUAL@@</template>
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
