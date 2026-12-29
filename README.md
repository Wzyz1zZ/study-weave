<div align="center">
  <img src="assets/mark.svg" width="64" alt="">
  <h1>StudyWeave · 织学</h1>
  <p><strong>把今天答错的题，变成下一课的起点。</strong></p>
  <p>一个把交互图解、随堂练习和间隔复习放进同一份学习记录的 Codex Skill。</p>
  <p><a href="#一分钟试用">快速开始</a> · <a href="#用自己的资料开课">用自己的资料</a> · <a href="references/bridge.md">数据接口</a> · <a href="README.en.md">English</a></p>
</div>

![StudyWeave 学习台，左边拖动曲柄观察滑块，右边随堂自测](docs/lab.png)

**曲柄转一圈，滑块完成几次完整往复？** 拖动角度，试着回答。选了“两次”？点「带着这道错题看图解」，导师就能看到你选了什么。回到自测，下一题换成「曲柄转过 180° 时，滑块在哪里？」。

- **网页和对话接得上。** 浏览器里做的题、选中的追问和复述，都按知识点记录。在 Codex 里继续学习时，Skill 会先读取它们。
- **进度有依据。** 真实作答才改变状态。看完一张图、问了一个问题，都不会自动变成“掌握”。
- **错题改变顺序。** 先订正，再复习到期内容，最后学新课。答对后逐步拉长复习间隔。每次原答都保留。
- **可以带走。** 导出 Markdown 和 JSON，或打印计划、错题本与两种留白的练习。记录默认留在本机。

## 一分钟试用

需要 Python 3.10+ 和现代浏览器。示例、判题、学习记录和复习队列只用 Python 标准库，无需 API Key、Node.js 或数据库服务。

在 macOS 或 Linux 的终端执行。私有阶段需要有仓库读取权限。

```sh
git clone https://github.com/Wzyz1zZ/study-weave.git "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
cd "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
python3 scripts/study.py demo
```

也可以下载源码 ZIP，将包含 `SKILL.md` 的文件夹命名为 `study-weave`，放进 Codex 的 `skills` 目录。重新加载技能后，在新对话输入：

```text
$study-weave 打开机械原理示例。先让我自己试，不要公布答案。
```

在左侧切换「复习计划」「错题本」「学习记录」。示例课有独立编号，练习不会计入其他科目。交互机械模型是这门示例课的专用组件，普通课程支持分步文字、数学公式和 SVG 图解。

<details>
<summary>看看答错之后的界面</summary>

![错题反馈与图解入口](docs/correction.png)

</details>

## 用自己的资料开课

把教材、真题或课程大纲交给 Codex，再说一句话。下面是三次不同的对话。

> $study-weave 用我给的讲义建立高数复习课。每天 30 分钟，优先老师标注的题。今天先学极限，配一张图和两道由浅入深的题。

> $study-weave 我把昨天的第三题重做了，这是手写过程。请先找出第一处错误，再出一道换条件的题。

> $study-weave 继续上次的高数课。我今天只有 15 分钟，先复习最薄弱的知识点。结束后导出错题本。

**分工。** Codex 负责读用户提供的材料、编课、核对主观题和记录反馈。网页负责浏览、单选自测、追问、复述与回顾。同一门课的两端共用本机 SQLite。纸上或对话里的回答，需要交给 Skill 批改后才会写入。浏览器中的普通问答和复述不会自动记分。

**排课。** 每轮按单元的预计用时选课，预算不足时仍保留第一个优先项。默认在答对后隔 1、3、7、14、30 天复习，提前重做不延长间隔。答错立即进入订正队列。这个简单规则供你调整，时间预算不是自动计时器。

## 可选功能

| 想做什么 | 需要什么 |
| --- | --- |
| 让 Codex 在网页里画图、解释、回应复述 | 本机已登录的 Codex CLI。可用环境变量 `STUDY_WEAVE_CODEX` 指定可执行文件 |
| 快速打印学习快照 | XeLaTeX、ctex、TikZ、amsmath 等常用宏包和中文字体 |
| 带公式与导图的完整讲义 | 让 Skill 根据 [排版指南](references/latex-export.md) 整理正文、图和题目后编译 |
| 总结思维导图 | SVG 使用标准库，PNG 另需 Pillow 和中文字体，见 [示例输入](examples/summary-map.json) |

在仓库根目录执行下面的命令。macOS 上 `sh scripts/sw` 会优先复用 Good Learning 的独立 Python 和 TinyTeX 环境，也可把它替换为 `python3 scripts/study.py`。

```sh
sh scripts/sw doctor
sh scripts/sw list
sh scripts/sw status slider-lab
sh scripts/sw open slider-lab K01 --tutor
sh scripts/sw export slider-lab ../study-snapshot
sh scripts/sw export slider-lab ../study-print --pdf
```

导出目标必须是新目录。快速打印保留纯文本，数学公式按源码呈现。只在有相应内容时生成错题本和本轮练习。完整讲义支持单独排版。仅编译自己审核过的 Markdown 和 TeX 源码。

## 数据、成本与边界

- 默认地址为 `http://127.0.0.1:4189`。用 `STUDY_WEAVE_PORT` 改端口，`STUDY_WEAVE_HOME` 改数据目录。两个环境共存时同时区分目录和端口。需要前台运行可用 `sh scripts/sw serve`，按 Ctrl+C 停止。后台服务在关闭网页后仍会运行。
- 本地文件默认在 `~/.study-weave/`，数据库未加密。程序不推送学习记录到 GitHub，不提供多设备云同步。向 Codex 提交的内容会由所使用的模型服务处理。网页发起追问时会携带该单元内容、近期作答和相关问答，消耗 Codex 额度。网页调用禁用 shell、插件和网页搜索。生成结果可能出错，请对照原资料核实。
- 可按 [迁移说明](references/bridge.md) 增量导入原 Vibe 项目问答。旧 Good Learning 文档由 Skill 按来源整理。两个原安装保留各自数据，不在后台改写。
- 在 macOS 上实测过。其他平台请先运行 doctor，检查 Codex CLI 路径、字体和 TeX。桌面和窄屏布局使用同一套网页，服务仅对本机开放。

## 参与开发

```sh
python3 -m unittest discover -s tests -v
```

欢迎提交一门能独立运行的短课、一个可验证的互动图解，或复现步骤清晰的问题。课程结构见 [examples/mechanics.json](examples/mechanics.json)。请使用自编或获得授权的内容，别提交真实成绩和私人文件。

## 来源与许可

StudyWeave 的共享记录、学习台、复习排序、互动曲柄模型和跨端接口由本项目实现。感谢两个上游项目允许在 MIT 许可下改编。

- [Tasihi89/vibe-learning](https://github.com/Tasihi89/vibe-learning/tree/a3c73c5c16fa22eee403c3c94f89847f91c055e7) 提供了图解规范、选区追问、复述和学习页的基础。[原许可](licenses/Vibe-Learning.txt)
- [yoli-mi/good-learning-skill](https://github.com/yoli-mi/good-learning-skill/tree/1255c4d7f0b602901100d29d85235ad2537eec31) 提供了备考方法、课程设计、讲义与总结图生成工具。[原许可](licenses/Good-Learning.txt)

本项目采用 [MIT](LICENSE) 许可。Marked、DOMPurify 和 KaTeX 等随附组件保留[各自的许可证](assets/vendor/README.md)。
