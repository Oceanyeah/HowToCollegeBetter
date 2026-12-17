# 10 AI 篇｜让模型帮你学，也得知道它会错在哪儿

想挑模型，先拿同一件小事试一遍。已经在用，看看怎样让它追问、找错、核对依据，最后关掉窗口自己再做一次。

### 词条 #146：模型这么多，大学生该先试哪一个？

把老师发的一页讲义和一道你已经知道答案的题交给两个能用的模型。让它各自指到原文、解释一步、再出一道变式。哪个少看错一个负号、能让你少翻十页书，你就有了选择的理由。

**常见名字。** 国内可以从千问、DeepSeek、Kimi、豆包里选，国际上常见的有 OpenAI 的 GPT 系列、Google 的 Gemini 和 Anthropic 的 Claude。ChatGPT 这类应用还会把模型和文件读取、联网检索、代码执行等工具放在一起。比较时看你实际能用的版本、附件限制和价格。

**模型在往哪儿走？** 一是能同时看文字、图片、音频或视频，例如对照电路图和实验记录。二是能调用工具分步办事，例如先查文献，再读原文，最后做成对照表。这也多了几处要检查的地方。表里那一行是原文说的，还是模型自己补的？

**还有一类叫世界模型。** 给一张街景，生成一段沿街走的视频是一种任务。你临时按键左转、停下再回头，系统还能跟着动作更新画面，是另一种任务。Google DeepMind 的 Genie 系列展示了交互式环境生成。可以想象它在虚拟训练里的用途，但一段看起来逼真的运动轨迹，拿来交物理实验报告还缺测量和验证。

* **依据与出处** 【B 级】[阿里云模型选择](https://help.aliyun.com/zh/qwenwork/qw-model-selection-desktop)、[火山方舟模型公告](https://console.volcengine.com/ark/region%3Acn-beijing/docs/model-release-announcement)、[ChatGPT 版本说明](https://help.openai.com/zh-hans-cn/articles/6825453-chatgpt-release-notes)、[Gemini Deep Research](https://blog.google/innovation-and-ai/models-and-research/gemini-models/next-generation-gemini-deep-research/)、[Claude Research](https://resources.anthropic.com/webinar/claude-for-work-research-google-integration)、[DeepMind 关于 Genie 3 的介绍](https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/)。【C 级】用同一道题比较是本指南建议。

---

### 词条 #147：除了润色作业，AI 能替我省下哪半小时？

从这周卡得最久的一件小事开始。把任务缩到你自己能检查的程度，做完一件再试下一件。

**看不懂一份通知。** 把公开原文交给模型，让它按“谁可以申请、什么时候截止、交哪些材料、谁接收、对应哪句话”整理。校级截止和学院截止分两行写。最后自己点回通知看附件和时间。#26

**读英文教材。** 贴一段允许使用的原文和自己的译文，让它只挑影响理解的两处差异。比如把“可能”翻成了“一定”，或者把“有关联”写成“导致”。改完再读下一段。

**准备汇报。** 把三分钟讲稿读一遍，把转写稿里的姓名和私密信息删掉，再试下面这段。准备求职面试见 #13，期末复习见 #104。

> 你是第一次听这个项目的同学。找出第一个让你听不懂的词，追问一个你最想知道的细节，再指出哪一句结论缺证据。每次只说一件事，等我自己改。

如果课程只允许查词，就停在查词。碰到未公开的课题数据、同学病历或公司材料，用自拟样例练习。写论文要逐篇点开引文，见 #50。

* **依据与出处** 【B 级】[OpenAI 学习模式](https://help.openai.com/zh-hans-cn/articles/11780217-using-study-mode-in-chatgpt)介绍依据学习材料提问和练习的方式。【C 级】通知、翻译和汇报练习由本指南设计，具体功能和使用范围看所选工具与课程要求。

---

### 词条 #11：AI 讲完我全懂，换道题怎么又不会了？

* **适用** 课程学习与论文
* **什么时候办** 开始作业前确认本课允许的用法。
* **要准备什么** 一次闭卷作答和一次核对。
* **怎么判断** 一项针对文章学习的实验发现，练习回忆能改善延迟测验表现。这支持先试着回忆，再核对原文。生成式 AI 可用来出练习题。答案、引文和数据仍要回到教材、论文或原始数据核查。
* **怎么做** 交给 AI 一页你有权使用的笔记，要求“每次出一道题，我先答。答错只提醒我漏看哪个条件，第二次再错才演示。最后换情境再出一道”。关掉工具自己作答，再对教材。若换个数字就卡住，去看 #89。学位论文或实践成果被认定存在代写、剽窃、伪造等学术不端行为，涉及学位授予或撤销程序。正式作业按教师要求披露使用情况。含有同学个人信息、未公开实验数据的材料先确认授权。
* **提醒** 关掉聊天窗口，换个数字自己算一遍。写到哪儿停了，就从哪儿接着问。
* **依据与出处** 【A 级】Roediger 与 Karpicke（2006），Psychological Science 17(3), 249–255，研究对象为检索练习。AI 用法是编辑示例。另见 [Bastani 等（2025），PNAS](https://pubmed.ncbi.nlm.nih.gov/40560616/)，受测高中数学课堂中，撤去工具后，普通对话版 AI 练习组的独立测验表现低于没用过工具的对照组，提示式辅导的结果不同。该实验不能预测大学各科成绩。[实验摘要](https://pubmed.ncbi.nlm.nih.gov/16507066/) · [《学位法》第三十七条（2024）](https://www.moe.gov.cn/jyb_sjzl/sjzl_zcfg/zcfg_jyfl/202404/t20240426_1127804.html)

---

### 词条 #105：AI 几分钟就能总结一本书，还要自己读哪几页？

* **适用** 读教材、长文、专业书或准备课堂讨论的人
* **什么时候办** 动手写报告、用一个结论做决定或参加讨论之前。
* **要准备什么** 目录、原文和你真正想弄明白的一个问题。
* **怎么判断** 如果只想知道一本书值不值得读，让 AI 对照目录给出阅读路线就够用了。若你要引用一个结论、重做一道推导、反驳一位作者，最该读的往往是摘要省掉的地方。比如“提高效率”可能只统计了第一次交稿，返工时间没算进去。
* **怎么做** 让 AI 看一小段你有权使用的内容。“标出作者在回答什么，哪一句最关键，哪一句是限制条件。原文没说的别补。”自己读这一段的前后两页，把书合上，举一个作者的结论可能不适用的例子。学数学就把省掉的步骤补出来。纯粹为了喜欢一本小说，当然也可以从第一页读到最后。
* **提醒** 想选书，先看目录和摘要。想拿作者的话说服别人，就得读到他的证据和限定条件。
* **依据与出处** 【B 级】[OpenAI 关于模型可能给出错误信息的说明](https://help.openai.com/en/articles/8313428-does-chatgpt-tell-the-truth)。【A 级】[生成效应研究综述（2007）](https://pubmed.ncbi.nlm.nih.gov/17645161/)涉及自行生成和记忆。【C 级】前后两页是建议，没有固定页数。

---

### 词条 #108：GitHub 上哪些开源 Skill 能帮我做专业作业？

第一次试 Skill，挑一份你已经做过、知道哪里容易出错的作业。比如上次花了一小时才查出的那笔重复退款，正好能拿来试试对账工具。用一份自己编的数据就行。

下面的链接直接打开作者写的 SKILL.md。先看开头的用途，再回仓库读安装说明。有的要用 Python，有的依赖绘图服务或同目录的脚本，单独复制一段文字会漏掉这些文件。用什么软件打开项目，可以先看 #107。刚开始用 GitHub 见 #163。

- **计算机与软件**　[给课程项目补测试](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/test-driven-development/SKILL.md)。复现一道有问题的输入，先写出会失败的测试，修完再跑一遍。
- **数学、物理与自动化**　[核对一页推导](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/sympy/SKILL.md)。用符号运算求导、解方程。写清变量取值范围，比较它和手算结果差在哪里。
- **测绘、地理与城乡规划**　[给两张地图找错](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/geopandas/SKILL.md)。拿公开的公交站点和行政区边界试做空间匹配。点全落在区外时先核对坐标系。
- **理工科与实验课程**　[改一张实验图](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/scientific-visualization/SKILL.md)。给误差线写清含义，标出缺失值，试试打印成黑白后还能否区分两组数据。
- **经管、会计与金融**　[查出一笔账为什么对不上](https://github.com/anthropics/knowledge-work-plugins/blob/f25a35d97b8f776bae5361a19172c4d23b7694d6/finance/skills/reconciliation/SKILL.md)。用虚构的社团流水和总账练习。故意录入一笔重复退款，看差额能否追到原行。
- **法学**　[对照条款做批注](https://github.com/anthropics/knowledge-work-plugins/blob/f25a35d97b8f776bae5361a19172c4d23b7694d6/legal/skills/review-contract/SKILL.md)。给一份公开合同范本和课堂约定的审阅标准，找交付、验收和违约条款的差异，再回原文核实。
- **中文、历史与新闻**　[整理访谈和读书笔记](https://github.com/obsidianmd/obsidian-skills/blob/43d0e1faa2c671b07264cfd5e2406d6f5745eba5/plugins/obsidian/skills/obsidian-markdown/SKILL.md)。在 Obsidian 里把同一人物的几条材料互相链接，分别标出原话、页码和自己的推断。
- **医学、心理学与公共卫生**　[做一轮文献初筛](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/literature-review/SKILL.md)。把一个问题拆成检索式和纳入条件。抽查几条题录和原文，记录误收或漏收的原因。
- **师范与教育**　[画一张概念关系图](https://github.com/obsidianmd/obsidian-skills/blob/43d0e1faa2c671b07264cfd5e2406d6f5745eba5/plugins/obsidian/skills/json-canvas/SKILL.md)。把一节试讲的概念、例题、常见误解连成 Obsidian 白板。请同学沿着箭头复述一次。
- **设计与交互**　[检查手机界面](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/b8120d26abb98dd435d8fdc47f780e44475b357b/.claude/skills/ui-ux-pro-max/SKILL.md)。给校园活动做一张报名页，核对文字对比度、按钮大小和窄屏换行，再拿真机试。
- **科普与视觉传达**　[把一篇说明压成一张图](https://github.com/JimLiu/baoyu-skills/blob/bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c/skills/baoyu-infographic/SKILL.md)。用同一组公开数据分别做对比图、流程图，看看哪种能让同学一眼找到答案。
- **新媒体与出版**　[把稿子排成微信图文](https://github.com/JimLiu/baoyu-skills/blob/bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c/skills/baoyu-markdown-to-html/SKILL.md)。把带脚注、图片和表格的 Markdown 转成 HTML，用手机预览，逐个检查图注和原文链接。

看完示例，先在作业副本里试。拿它改过的那一行和原稿对照，你能解释为什么改、改错了怎么恢复，再考虑下次接着用。

* **依据与出处** 【B 级】上面各项链接到核对时的文件版本，格式见 [Agent Skills 规范](https://agentskills.io/specification)。以下为 2026 年 12 月 17 日 GitHub 仓库的 Star 数及仓库许可证，子目录和依赖另看各自条款。[obra/superpowers](https://github.com/obra/superpowers) ★ 339,380（MIT）、[K-Dense-AI/scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) ★ 60,803（MIT）、[anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) ★ 38,335（Apache-2.0）、[obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) ★ 59,102（MIT）、[nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) ★ 164,737（MIT）、[JimLiu/baoyu-skills](https://github.com/JimLiu/baoyu-skills) ★ 28,481（MIT）。【C 级】选用的仓库均超过一万星，星标反映整个项目的关注度。课堂用法为本指南举例，未逐项安装实测。
