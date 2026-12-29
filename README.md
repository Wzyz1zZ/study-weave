<div align="center">
  <img src="assets/mark.svg" width="52" alt="">
  <h1>StudyWeave · 织学</h1>
  <p><strong>今天猜对的题，明天还能独立做对吗？</strong></p>
  <p>一个能记住错题的 Codex 学习助手，把图解、随堂练习和间隔复习接在一起。</p>
  <p><b><a href="https://wzyz1zz.github.io/study-weave/?lang=zh">▶ 在线试学 60 秒</a></b>　·　<a href="#本机安装">本机安装</a>　·　<a href="docs/field-test.md">设计依据</a>　·　<a href="README.en.md">English</a></p>
</div>

[![拖动曲柄，回答问题，模拟明天的复习。点击进入互动演示。](docs/preview.png)](https://wzyz1zz.github.io/study-weave/?lang=zh)

**先试一道题。** [拖动曲柄](https://wzyz1zz.github.io/study-weave/?lesson=mechanics&lang=zh)，或 [挑战 Python 列表切片](https://wzyz1zz.github.io/study-weave/?lesson=python&lang=zh)。第一题勾选「我在猜」，做完变式后点「模拟明天复习」，看看原题是否回来。试玩无需安装和登录，刷新后清空本轮作答。也可以下载 [单文件演示](https://github.com/Wzyz1zZ/study-weave/raw/refs/heads/main/docs/index.html) 离线打开。

| 你今天做了什么 | 织学下次怎么教 |
| --- | --- |
| 原题答错，变式答对 | 继续保留原题，独立复做后再移出待办 |
| 看提示或没把握，但选对了 | 记录这次帮助，次日先独立验证 |
| 今天只有 15 分钟 | 优先订正和到期内容，预计时间用完即暂停，明天恢复默认安排 |
| 在网页做题，再回到 Codex | 读取同一份本地记录，按题目和原答继续讲解 |

## 本机安装

使用 Python 3.10+ 和现代浏览器。本地练习、导入、离线建课和复习只依赖 Python 标准库。启用 AI 功能需另行登录 Codex。

**macOS / Linux**　在终端执行。

```sh
git clone https://github.com/Wzyz1zZ/study-weave.git "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
cd "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
python3 scripts/study.py demo
```

**下载使用**　[获取 ZIP](https://github.com/Wzyz1zZ/study-weave/archive/refs/heads/main.zip)，解压后进入含 `SKILL.md` 的目录。在 Windows 可用 `py -3 scripts/study.py demo`。仅用本地学习台无需安装 Skill。要在 Codex 中调用，请把该目录改名为 `study-weave` 并放进 Codex 的 `skills` 目录，重新加载技能后在新对话输入下面这句话。

```text
$study-weave 打开机械原理示例。先让我自己试，不要公布答案。
```

<details>
<summary>查看完整版学习台与错题反馈</summary>

![学习台和交互图解](docs/lab.png)

![错题反馈与图解入口](docs/correction.png)

</details>

## 用自己的资料开课

**离线开练。** 点「添加课程 → 粘贴问答」，从表格粘贴两列或三列，也可以点「填入示例」。每行依次写题目、答案和可选提示。行首星号标记优先题。需要 3–60 行、至少三个不同答案。程序从其他答案中抽取干扰项，请在预览中核对每题只有一个正确答案。

```text
*水的化学式 | H₂O | 两个氢原子
二氧化碳的化学式 | CO₂
氧气的化学式 | O₂
```

**用 AI 编课。** 在「添加课程」里切到「Codex 编课」，填写主题、时间和参考内容。生成预览后，核对范围与答案，再点「保存并开始」。首次生成 1–3 个单元，每节有两道题。也可直接导入[课程 JSON](references/bridge.md)。进度快照不能直接当成课程导入。

**在对话里开课。** 把教材、真题或课程大纲交给 Codex，再说一句话。下面是三次不同的对话。

> $study-weave 用我给的讲义建立高数复习课。每天 30 分钟，优先老师标注的题。今天先学极限，配一张图和两道由浅入深的题。

> $study-weave 我把昨天的第三题重做了，这是手写过程。请先找出第一处错误，再出一道换条件的题。

> $study-weave 继续上次的高数课。我今天只有 15 分钟，先复习最薄弱的知识点。结束后导出错题本。

**分工。** Codex 负责读用户提供的材料、编课、核对主观题和记录反馈。网页负责浏览、单选自测、追问、复述与回顾。同一门课的两端共用本机 SQLite。纸上或对话里的回答，需要交给 Skill 批改后才会写入。浏览器中的普通问答和复述不会自动记分。

**排课。** 默认先订正、再复习、再学新课，同类优先老师指定的单元。当天只在首次提交该单元时扣除预计分钟，重复练习不再扣，次日恢复默认预算。按天估算，不采集屏幕停留时间。首次独立答对后默认隔 1、3、7、14、30 天复习，提前重复答对不延长间隔。有考试日期时尽量在考前检查。信心选择可跳过，未记录帮助且没有标记猜测或不确定时，系统按独立答对处理。

<details>
<summary>看看 15 分钟后的学习小结与窄屏界面</summary>

![今日小结](docs/day.png)

<img src="docs/mobile.png" width="320" alt="窄屏学习台">
</details>

[查看新旧体验对比、研究来源和复现步骤](docs/field-test.md)

## 可选功能

| 想做什么 | 需要什么 |
| --- | --- |
| 让 Codex 在网页里建课、画图、解释、回应复述 | 本机已登录的 Codex CLI。可用环境变量 `STUDY_WEAVE_CODEX` 指定可执行文件 |
| 快速打印学习快照 | XeLaTeX、ctex、TikZ、amsmath 等常用宏包和中文字体 |
| 带公式与导图的完整讲义 | 让 Skill 根据 [排版指南](references/latex-export.md) 整理正文、图和题目后编译 |
| 总结思维导图 | SVG 使用标准库，PNG 另需 Pillow 和中文字体，见 [示例输入](examples/summary-map.json) |

在仓库根目录执行下面的命令。macOS 上 `sh scripts/sw` 会优先复用 Good Learning 的独立 Python 和 TinyTeX 环境，也可把它替换为 `python3 scripts/study.py`。

```sh
sh scripts/sw doctor
sh scripts/sw list
sh scripts/sw today slider-lab
sh scripts/sw status slider-lab
sh scripts/sw open slider-lab K01 --tutor
sh scripts/sw export slider-lab ../study-snapshot
sh scripts/sw export slider-lab ../study-print --pdf
```

导出目标必须是新目录。快速打印保留纯文本，数学公式按源码呈现。只在有相应内容时生成错题本和本轮练习。完整讲义支持单独排版。仅编译自己审核过的 Markdown 和 TeX 源码。

## 数据、成本与边界

- 默认地址为 `http://127.0.0.1:4189`。用 `STUDY_WEAVE_PORT` 改端口，`STUDY_WEAVE_HOME` 改数据目录。两个环境共存时同时区分目录和端口。需要前台运行可用 `sh scripts/sw serve`，按 Ctrl+C 停止。后台服务在关闭网页后仍会运行。
- 本地文件默认在 `~/.study-weave/`，数据库未加密。程序不推送学习记录到 GitHub，不提供多设备云同步。向 Codex 提交的内容会由所使用的模型服务处理。选择「Codex 编课」生成时会发送主题、每日时长和粘贴的参考内容。发起追问时会携带该单元内容、近期作答和相关问答，消耗 Codex 额度。网页调用禁用 shell、插件和网页搜索。生成结果可能出错，请对照原资料核实。
- 从旧版更新时先备份数据库，停止旧的本机服务，更新技能目录后重新运行 open 并刷新页面。初次启动会添加按日预算表，保留原有课程、问答和作答。
- 可按 [迁移说明](references/bridge.md) 增量导入原 Vibe 项目问答。旧 Good Learning 文档由 Skill 按来源整理。两个原安装保留各自数据，不在后台改写。
- 在 macOS 上实测过。其他平台请先运行 doctor，检查 Codex CLI 路径、字体和 TeX。桌面和窄屏布局使用同一套网页，服务仅对本机开放。

## 参与开发

觉得有用，可以点 **Star** 收藏，或者用试玩页的「复制挑战链接」邀请同学试一道题。链接只包含题型和语言。

欢迎[反馈体验问题](https://github.com/Wzyz1zZ/study-weave/issues/new/choose)，也欢迎贡献一门短课。请先看[贡献指南](CONTRIBUTING.md)。

```sh
python3 -m unittest discover -s tests -v
```



## 来源与许可

StudyWeave 的共享记录、学习台、复习排序、互动曲柄模型和跨端接口由本项目实现。感谢两个上游项目允许在 MIT 许可下改编。

- [Tasihi89/vibe-learning](https://github.com/Tasihi89/vibe-learning/tree/a3c73c5c16fa22eee403c3c94f89847f91c055e7) 提供了图解规范、选区追问、复述和学习页的基础。[原许可](licenses/Vibe-Learning.txt)
- [yoli-mi/good-learning-skill](https://github.com/yoli-mi/good-learning-skill/tree/1255c4d7f0b602901100d29d85235ad2537eec31) 提供了备考方法、课程设计、讲义与总结图生成工具。[原许可](licenses/Good-Learning.txt)

本项目采用 [MIT](LICENSE) 许可。Marked、DOMPurify 和 KaTeX 等随附组件保留[各自的许可证](assets/vendor/README.md)。
