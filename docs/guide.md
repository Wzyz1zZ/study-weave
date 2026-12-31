# 织学上手教程 · 私人大学导师模式

[返回项目首页](../README.md)　·　[打开开课页](https://wzyz1zz.github.io/study-weave/mentor.html)　·　[试一道题](https://wzyz1zz.github.io/study-weave/?lang=zh)

**只想把一道题弄明白**，从 [ChatGPT](#chatgpt) 开始。**要用自己的讲义长期备考**，从 [Codex](#codex) 开始。已经有学习记录，可以直接看[怎样换平台续学](#handoff)。

## ChatGPT

### 第一次开课

1. 打开[齿轮推导示例](https://wzyz1zz.github.io/study-weave/mentor.html?platform=chatgpt&example=gear)。页面已选「ChatGPT」「推公式」和 15 分钟。你可以把主题换成自己的问题。
2. 如果老师限定了范围，填入「带上上次的接力卡或题目」。例如写「只考标准直齿圆柱齿轮，先别讲变位齿轮」。只粘贴愿意发给模型的内容。
3. 看一眼「带到 ChatGPT」里的文字，点「复制开课消息」，再点「打开 ChatGPT」。粘贴到对话框，检查后发送。页面不会替你发送，也不会读取聊天记录。
4. 导师问第一题时，写下你的判断和理由。算不出来可以直接写卡在哪一步。答对后请它换条件，检查你能不能自己再做出来。

手机上复制失败时，手动选择预览框文字，或用「存为文本」。也可以直接把[导师说明](../references/university-mentor.md)全文贴进对话，再加上自己的问题。

### 用同一道题练五种能力

以下是五个独立的说法。一次选一个，等导师回应后再继续。

| 现在遇到的困难 | 直接发给导师 |
| --- | --- |
| 忘了前置知识 | 从头讲。先用一根绕圆的线解释什么是齿距，再说专业术语。 |
| 记不住公式 | 用齿距和齿数推导分度圆直径。每个符号都说清楚，写出单位和适用条件。 |
| 卡在中间 | 我已经算出一整圈的长度。只给我一个提示，先别说答案。 |
| 想验证是否真会 | 换一组数据。先别给选项，也不要展示解法，等我独立算。 |
| 想检查理解 | 我来讲。请听我解释齿距和模数的关系，再挑一个我没讲清的点追问。 |

如果只需要完整解析，可以直接要求「请给出完整解法，最后检查单位」。要结束时说「下课，生成接力卡」。

## Codex

### 首次安装

本机学习台需要 Python 3.10 或更新版本和现代浏览器。对话使用已安装织学的 Codex。网页中的 AI 编课和图解追问还需要本机登录 Codex CLI，提交会消耗相应额度。只用 ChatGPT 的用户可以跳过这一节。

**直接让 Codex 安装**　把这段话发给 Codex。

```text
从 https://github.com/Wzyz1zZ/study-weave 安装 study-weave 技能。
使用 v2.2.0，SKILL.md 在仓库根目录。先检查是否已经安装，避免重复。
保留原有学习库。安装后检查 Python 环境，并告诉我如何打开示例课。
```

**手动安装**　下载 [v2.2.0 ZIP](https://github.com/Wzyz1zZ/study-weave/archive/refs/tags/v2.2.0.zip)，解压后将含 `SKILL.md` 的那一层文件夹改名为 `study-weave`。把整个目录放到用户技能目录。macOS 或 Linux 下最终路径为 `~/.agents/skills/study-weave/SKILL.md`，Windows 下为 `%USERPROFILE%\.agents\skills\study-weave\SKILL.md`。若原先装在 `~/.codex/skills` 或自定义目录，直接在原处升级，避免重复安装。[Codex 技能位置说明](https://learn.chatgpt.com/docs/build-skills)

<details>
<summary>使用终端安装并验证</summary>

macOS / Linux 首次安装，需 Git。

```sh
mkdir -p "$HOME/.agents/skills"
git clone --branch v2.2.0 https://github.com/Wzyz1zZ/study-weave.git "$HOME/.agents/skills/study-weave"
cd "$HOME/.agents/skills/study-weave"
python3 scripts/study.py doctor
python3 scripts/study.py demo
```

Windows 用户解压后，在含 `SKILL.md` 的目录打开 PowerShell。

```powershell
py -3 scripts/study.py doctor
py -3 scripts/study.py demo
```

示例课应显示「机械原理」和可拖动的曲柄。这里只验证学习台。接下来再确认 Codex 能调用织学。

</details>

### 开第一课

安装后新开一个 Codex 对话，输入下面的消息。若找不到 `$study-weave`，检查文件夹是否多套了一层，再重启 Codex。

```text
$study-weave 打开机械原理示例，用私人大学导师模式带我学。
先让我观察滑块在哪儿换向，只问一题，等我回答。
```

试着转动曲柄。先自己答，再看解析。示例课和正式课程分开记录。想换成自己的主题，可以[打开 Codex 开课页](https://wzyz1zz.github.io/study-weave/mentor.html?platform=codex)生成新消息。

<a id="practice"></a>

## 用自己的资料建课

**给 Codex 一份讲义**　先提供你有权使用的材料，标明老师指定的页码或题号，再发出要求。

```text
$study-weave 用这份讲义创建机械原理复习课，每天 25 分钟。
老师指定的例题优先，标清原题、改编题和模拟题。今天只讲一个知识点。
讲完让我做一道基础题，等我回答后再决定是否加难度。
```

**已有问答表**　在学习台点「添加课程 → 粘贴问答」，或在空白首页点「粘贴问答」。用 3–60 行问答和至少三个不同答案。行首的星号表示优先题。

```text
*水的化学式 | H₂O | 两个氢原子
二氧化碳的化学式 | CO₂
氧气的化学式 | O₂
```

点「预览练习」，检查自动生成的选项是否只有一个正确答案，再点「保存并开始」。这条路径在本机处理。若使用「Codex 编课」，生成预览时会把主题、可用时间和粘贴的材料交给模型服务。

### 验证一次真正的订正

1. 用示例课答错一题，点「用自己的话记下思路」。原话会存入笔记，保存或修改笔记不会多算一次作答。
2. 试试变式。即使变式答对了，原题仍会保留在「错题本」中。也可以搜索知识点或勾「有把握却答错」。
3. 复做原题时，先按「给我一点提示」再答对。打开「复习计划」，看看还有多少题待独立完成。
4. 下次不看提示独立答对同一道原题，再看待办。原题会移出待办，历史记录仍然保留。

注意区分「复做这道原题」与「换一道练习」。学习台会在同一个浏览器标签页中为当天同一版本的题保留未提交的选择、把握程度和提示。按数字键选答案，回车提交，F 进入专注，Esc 退出。清除选择不会清掉已经使用的提示。

**今天时间不够**　说「今天总共 15 分钟」或「我还剩 15 分钟」。前者设置全天总额，后者在已用额度上加 15 分钟。用时按已提交单元的预计时长计算，同一天重做同一个单元不重复扣时。说「错题晚上再做，先学新课」会保留待办，之后需要你回来继续。

<a id="handoff"></a>

## 换平台续学

**ChatGPT → Codex**　在原对话说「下课，生成织学接力卡」，检查卡片后复制。下面是一张虚构示例卡，保留了推理过程和下一问。

```text
$study-weave 请按下面的接力卡继续，先核对本机已有进度。

织学接力卡
课程与主题　机械原理 · 分度圆直径
已做步骤　能把一个齿距和总齿数联系起来
我的推理　我把所有弧段的长度加在了一起
帮助情况　导师提醒我区分周长和直径，尚未独立验证
下次第一问　给出分度圆周长，怎样求直径？
```

Codex 会先检查本机记录，再从待验证的步骤提问。接力卡只提供上下文，不会把一次自述当成成绩。没有同名课程时，也可以先在对话里继续。

**Codex → ChatGPT**　在学习台点「导师接力 → ChatGPT」，选教法，预览后复制。默认只带课程名、单元标题、剩余时间和教学方式。勾选「附上题干」才会带上题干，不附带答案或笔记。也可以在 Codex 说 `$study-weave 把当前课带到 ChatGPT，不附题干`。

**ChatGPT → 新对话**　把卡片贴进[开课页](https://wzyz1zz.github.io/study-weave/mentor.html)的接力卡输入框，选好学习方式再复制。无需在两个平台之间绑定账号。

<a id="faq"></a>

## 常见问题

**在线试学为什么没有保存记录？**　[60 秒体验](https://wzyz1zz.github.io/study-weave/?lang=zh)是独立演示，刷新后清空。开课页是消息生成器。持久记录来自本机学习台和 Codex。

**如何升级旧版？**　先备份原安装目录和学习库，停止正在运行的旧版学习服务。下载新版 ZIP，在原位置替换程序目录，保留自定义文件和原有数据目录。若使用 Git 安装，先检查本地修改，确认后切到对应的版本标签。重新打开学习台。不要把学习数据库放进 Git 仓库。

**记录在哪里？**　默认存于 `~/.study-weave/`，未加密。`STUDY_WEAVE_HOME` 可指定其他目录。默认地址是 `http://127.0.0.1:4189`，端口可通过 `STUDY_WEAVE_PORT` 修改。Codex 和学习台须使用同一个数据目录。

**什么会被发出去？**　开课页不自动发送输入。复制到聊天并主动发送后，相应内容由所选服务处理。网页上的 AI 追问会携带当前单元、近期作答和相关问答。分享前检查标题、题干和笔记中的个人信息。重要内容请对照老师讲义核实。

**如何导出或离线使用？**　[下载独立开课页](https://github.com/Wzyz1zZ/study-weave/raw/v2.2.0/docs/mentor.html)，双击即可离线生成消息。模型回复仍需相应服务。长期记录可在学习台点「导出记录」，需要讲义或练习单时看下方命令。

## 进阶用法

| 想做什么 | 需要什么 |
| --- | --- |
| 让 Codex 在网页里建课、画图、解释、回应复述 | 本机已登录的 Codex CLI。可用环境变量 `STUDY_WEAVE_CODEX` 指定可执行文件 |
| 快速打印学习快照 | XeLaTeX、ctex、TikZ、amsmath 等常用宏包和中文字体 |
| 带公式与导图的完整讲义 | 让 Skill 根据 [排版指南](../references/latex-export.md) 整理正文、图和题目后编译 |
| 总结思维导图 | SVG 使用标准库，PNG 另需 Pillow 和中文字体，见 [示例输入](../examples/summary-map.json) |

在仓库根目录执行下面的命令。macOS 上 `sh scripts/sw` 会优先复用 Good Learning 的独立 Python 和 TinyTeX 环境，也可把它替换为 `python3 scripts/study.py`。

```sh
sh scripts/sw doctor
sh scripts/sw list
sh scripts/sw today slider-lab
sh scripts/sw handoff slider-lab --unit K01
sh scripts/sw status slider-lab
sh scripts/sw open slider-lab K01 --tutor
sh scripts/sw export slider-lab ../study-snapshot
sh scripts/sw export slider-lab ../study-print --pdf
```

导出目标必须是新目录。快速打印保留纯文本，数学公式按源码呈现。只在有相应内容时生成错题本和本轮练习。完整讲义支持单独排版。仅编译自己审核过的 Markdown 和 TeX 源码。
