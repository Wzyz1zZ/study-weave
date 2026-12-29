# 课程与记录接口

命令在技能根目录执行，下面省略 `sh scripts/sw`。外部路径用绝对路径或从当前目录解析。用 `STUDY_WEAVE_HOME` 指定独立数据目录，多个进程使用同一个值。默认 `~/.study-weave`。如需隔离测试，请同时改 `STUDY_WEAVE_PORT`。使用 `serve` 前台启动，Ctrl+C 停止。切换课程无需重启。

## 从表格快速练习

`cards 笔记.tsv "Python 列表" --minutes 10` 创建新课程并返回新 ID。每次调用都会新建，重复前先查 list。文件是 UTF-8，3–60 行，列之间用制表符、半角或全角竖线。每行按题目、答案、可选提示排列，行首星号表示优先题。至少三个不同答案。每个单元一题，预计最多两分钟。先回忆再显示选项。其余两项从别的答案中抽取，不调用模型。选择同类且互斥的答案，核对后再使用。也可在网页「粘贴问答」中预览。

```text
*列表 [1,2,3] 的首项 | 1 | 下标从 0 开始
列表 [1,2,3] 的末项 | 3
列表 [1,2,3] 的第二项 | 2
```

## 录入

完整样例见 [机械原理](../examples/mechanics.json)。新课用独立的英文数字编号，不要复用保留的 slider-lab。最小格式如下，正式课尽量每节准备两道以上变式。

```json
{"id":"physics","title":"基础力学","minutes":20,"goal":"计算匀速运动的路程","units":[
 {"id":"K01","title":"匀速直线运动","minutes":10,"priority":true,"source":"新编题","lesson":"速度恒定时，路程等于速率与时间的乘积。",
 "steps":["统一单位。","将速率乘以经过的时间。"],
 "quiz":[{"q":"以 2 m/s 匀速运动 3 s，路程是多少？","choices":["5 m","6 m"],"hints":["想想路程与速率的关系。","先把速率乘以时间。"],"key":1,"why":"2 × 3 = 6，秒约去后单位为米。"}]}]}
```

- 课程可加 deadline（YYYY-MM-DD）。课程 minutes 是每天预算，单元 minutes 是预计用时。priority 为布尔值，同一类别内优先。quiz 每题可加 hints（0–3 条，从方向到关键步骤，不泄露选项）。教师指定题单独保存题号和来源。不要把模型生成的题写成教师原题。
- `today physics` 返回 daily（limit、used、remaining、planned、deferred、attempts、independent、wrong）、queue、next、pendingErrors 和近期笔记的编号、单元及时间。笔记正文通过 status 读取。队列按订正、到期、新课选择可放下的单元。首次作答后按单元预计时间扣一次，当日重做不另扣。剩余为零时暂停自动排题，仍可手动复做。只阅读不扣。用 `budget physics 15` 改今天总额，0–1440 分钟，次日自动恢复课程默认。next.mode 为 review 时先出这道主观原题，按原题干、来源用 grade 记录，不提交选择题。next 为 null 时不要自行加新课。正式备考另做排期和知识清单。
- 知识点可加 svg（带 viewBox 的独立 SVG 字符串，无脚本、外链或事件），运动机构示例专用 visual=slider。用 `load 文件` 初建。用 `extend 文件` 提交同课程 ID 的完整顶层信息和新单元，也可更新课程预算。相同编号的单元必须原样保留或省略，纠正版本使用新编号。
- `status physics` 返回本轮 question、revision、历史、学习记录摘要，不暴露未作答题目的答案。答题前不要输出答案。聊天中对当前选择题用 `answer physics K01 0 1 ev01 --shown 0`，依次为课程、单元、当前 revision、从 0 起算的选项下标、事件 ID。须确认用户回答的正是这道题。事件 ID 用稳定的字母数字短串，可含连字符和下划线，重试使用同一 ID。课程、知识点、问答和事件编号均须以英文字母或数字开头，最多 63 字符。
- 取出题时记录 revision 和 index。提交时 --shown 传展示的题目 index，防止跨日串题。可选 --confidence guess（猜）、unsure（不确定）或 sure（有把握），默认 unspecified；--hints 传该题已展开的提示条数；查阅解法或额外支架用 --consulted。未标明且无已知帮助的正确作答默认按独立处理。若题目已更新先重读状态，不把旧答套到新题。
- `status` 中 activeErrors 是未独立订正的错误事件 ID。按 history 找出对应 unit 和 index。选择题原题用 `retry physics K01 0` 取回；若返回 revision=2、index=0，提交示例为 `answer physics K01 2 1 ev03 --retry 0 --shown 0`。同一道题独立答对才消除该待办，所有历史均保留。跨天优先出未独立完成的原题。当日可以先练变式。
- 对核实过的主观题或额外题用 `grade physics K01 ev02 记录.json`。格式 `{"real":true,"question":"题干","answer":"原答","expected":"正确结论","correct":false,"why":"可验证的错步或解析","source":"材料和题号"}`。主观题可选 confidence 和 consulted，重做时题干和来源保持一致。不要推测心理原因。错题当天待订正。猜对、借助提示或查过解法，次日再独立验证。首次独立答对排在次日，此后按到期答对次数间隔 3、7、14、30 天，提前重复做对不升级。有考试日期时尽量排在考前，最早次日。记录采用本地日期，at 为 UTC。
- `note physics K01 问答.json` 供聊天讲解同步到网页。格式 `{"id":"n01","at":"2026-01-01T12:00:00Z","q":"问题原文","blocks":[{"t":"text","md":"讲解"}]}`。换成实际时间及新 ID，可追加图解规范中的 view 块。不要使用 intro，更新同 ID 会替换该条笔记。避免直接写库。
- `export physics 新文件夹` 导出源文件，包括当前计划、知识清单、错题、当前一轮练习、问答和完整 JSON 快照。新文件夹必须不存在。需要即刻打印时加 --pdf（依赖 XeLaTeX），按原样排印文本，公式保留源代码，图片和空栏目省略。它是一个时间点的副本。完整双版 PDF 需另按排版规则制作。网页“导出记录”提供轻量进度 JSON。备份全库时先停服务再复制整个数据目录，或用 SQLite backup。

## 迁移

- 旧 Vibe 项目用 `import-vibe physics K01 项目目录`。选择对应单元后再导入。读取 topic.json 和 data/qa，保留追问与复述引用，只新增，不覆写，原项目保持不变。旧项目后续新增问答可再次导入。课程媒体与文件附件不复制。
- 旧 Good Learning 的知识清单、计划、课程和用户提供的真实作答是非结构化资料。经用户指定后按原编号、出处与日期整理为课程，使用 load/extend。历史只作为学习背景写入 lesson 或 note，别把旧作答当今天的新成绩。不要修改原文件。
- 新 Skill 内部由同一数据库联动。旧的两个独立安装不受修改，仍使用各自原有的存储。
