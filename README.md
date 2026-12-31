<div align="center">
  <img src="assets/mark.svg" width="48" alt="">
  <h1>StudyWeave · 织学</h1>
  <p><strong>ChatGPT 和 Codex 里的私人大学导师</strong></p>
  <p>一次讲透一个知识点。你先试，导师再找出你卡住的那一步。</p>
  <p><b><a href="https://wzyz1zz.github.io/study-weave/mentor.html?platform=chatgpt">用 ChatGPT 开课</a></b>　·　<b><a href="docs/guide.md#codex">安装到 Codex</a></b>　·　<a href="https://wzyz1zz.github.io/study-weave/?lang=zh">互动试学</a>　·　<a href="README.en.md">English</a></p>
</div>

[![私人大学导师开课页。选择 ChatGPT 或 Codex，填写主题和时间，预览并复制开课消息。点击试试齿轮公式推导。](docs/mentor.png)](https://wzyz1zz.github.io/study-weave/mentor.html?example=gear)

## 私人大学导师模式

看懂一道例题，合上书却不知道第一步写什么？织学会先用一个熟悉的场景解释原理，再收起解法，让你自己做一步。卡住时可以只要一个提示。做对后，再换个条件试试，最后由你讲给导师听。

**一段示例对话**　机械原理 · 标准直齿圆柱齿轮

> **你**　我记不住分度圆直径的公式，能带我推一遍吗？<br>
> **导师**　想象把一根线绕在分度圆上，相邻两个齿的同一位置之间占一段弧长。这个长度叫齿距，用 p 表示，单位是毫米。齿轮有 z 个齿，整根线有多长？<br>
> **你**　p × z，所以直径就是 p × z。<br>
> **导师**　你数对了弧段，算出的 p × z 是一整圈的长度。要把周长换成直径，还要除以什么？

[自己推一次 ↗](https://wzyz1zz.github.io/study-weave/mentor.html?example=gear)　·　[换成 Python 列表切片 ↗](https://wzyz1zz.github.io/study-weave/?lesson=python&lang=zh)

## 选一种方式开始

| | ChatGPT | Codex + 本机学习台 |
| --- | --- | --- |
| 适合 | 临时补课、推公式、手机上做题 | 长期备考、讲义建课、错题复做 |
| 开始 | [生成开课消息](https://wzyz1zz.github.io/study-weave/mentor.html?platform=chatgpt)，复制到对话，无需安装织学 | [安装一次](docs/guide.md#codex)，在对话中输入 `$study-weave` |
| 下次继续 | 保留原对话，或复制一张接力卡 | 读取本机课程、作答和笔记 |
| 要记住的区别 | 接力卡由你决定是否分享 | Codex 与学习台共用本机记录，接力卡本身不计分 |

### ChatGPT

1. 打开[私人大学导师](https://wzyz1zz.github.io/study-weave/mentor.html?platform=chatgpt)，写下一个知识点和可用时间。想先看效果就点「试个例子」。
2. 选一种教法，点「复制开课消息」，粘贴到 [ChatGPT](https://chatgpt.com/) 并发送。也可以直接把[导师说明](references/university-mentor.md)和问题一起发进对话。
3. 做完第一题后，试着说「先别告诉我答案，只指出我哪一步开始错了」。下课时说「生成接力卡」，留给下一次对话。

### Codex

把下面这句发给 Codex 完成首次安装。也可以[手动安装或从旧版升级](docs/guide.md#codex)。

```text
请从 https://github.com/Wzyz1zZ/study-weave 安装 study-weave 技能，SKILL.md 在仓库根目录。若已有旧版，请先检查安装位置并保留学习记录。
```

安装后在新对话里试试这一课。

```text
$study-weave 打开机械原理示例，用私人大学导师模式带我学 15 分钟。
先让我观察曲柄转一圈时滑块怎么动。只问一题，等我答完再讲。
```

[已安装，换自己的主题 ↗](https://wzyz1zz.github.io/study-weave/mentor.html?platform=codex)　·　[下载 v2.2.0 源码 ZIP](https://github.com/Wzyz1zZ/study-weave/archive/refs/tags/v2.2.0.zip)

## 每一步都能换教法

| 你选 | 导师怎么做 |
| --- | --- |
| **从头讲** | 从用途和生活例子开始，只补当前缺的前置知识 |
| **推公式** | 解释适用条件、符号和单位，写清推导、代入与检验 |
| **只给提示** | 留一个线索，等你动笔，不透露答案和上次选项 |
| **独立练习** | 先闭卷回忆，再由基础题过渡到变式和典型考法 |
| **我来讲** | 听你复述，指出一个关键遗漏，追问理由或边界条件 |

老师划过重点，可以把范围一起交给导师。织学会区分要理解的原理、要记忆的内容和有材料依据的考试要求。

## 今天猜对的题，明天还能独立做对吗？

[![互动体验。拖动曲柄，尝试答题，再模拟次日复习。](docs/preview.png)](https://wzyz1zz.github.io/study-weave/?lang=zh)

[试学 60 秒](https://wzyz1zz.github.io/study-weave/?lang=zh)　第一题勾「我在猜」，答完变式后点「模拟明天复习」。试玩只保留本轮进度，刷新即清空。

本机学习台会记住真实作答。看过提示、猜对或答错的题会留在待办里，独立答对原题后才移出。你还可以按「有把握却答错」筛选，写下自己的订正思路，下一次从具体错步继续。

**跨平台续学**　在 ChatGPT 说「生成接力卡」，复制给 Codex 并加上 `$study-weave 按接力卡继续`。反向切换时在学习台点「导师接力」。两端通过你复制的文字交接，不会自动同步账号或上传整个题库。[查看接力卡示例和隐私说明](docs/guide.md#handoff)

## 教程与下载

- [完整上手教程](docs/guide.md) · [讲义建课与错题复习](docs/guide.md#practice) · [常见问题](docs/guide.md#faq)
- [v2.2.0 发布说明](https://github.com/Wzyz1zZ/study-weave/releases/tag/v2.2.0) · [离线开课页](https://github.com/Wzyz1zZ/study-weave/raw/v2.2.0/docs/mentor.html) · [课程接口](references/bridge.md)
- [设计依据与试用记录](docs/field-test.md) · [贡献指南](CONTRIBUTING.md) · [反馈问题](https://github.com/Wzyz1zZ/study-weave/issues/new/choose)

如果这套方法帮你独立做出了一道原先不会的题，欢迎点 **Star** 收藏。也欢迎分享你在哪一步卡住、希望导师怎样提示。请用自编示例，避免公开个人资料和试卷原文。

## 来源与许可

StudyWeave 的共享记录、学习台、复习排序、互动曲柄模型和跨端接口由本项目实现。感谢两个上游项目允许在 MIT 许可下改编。

- [Tasihi89/vibe-learning](https://github.com/Tasihi89/vibe-learning/tree/a3c73c5c16fa22eee403c3c94f89847f91c055e7) 提供了图解规范、选区追问、复述和学习页的基础。[原许可](licenses/Vibe-Learning.txt)
- [yoli-mi/good-learning-skill](https://github.com/yoli-mi/good-learning-skill/tree/1255c4d7f0b602901100d29d85235ad2537eec31) 提供了备考方法、课程设计、讲义与总结图生成工具。[原许可](licenses/Good-Learning.txt)

本项目采用 [MIT](LICENSE) 许可。Marked、DOMPurify 和 KaTeX 等随附组件保留[各自的许可证](assets/vendor/README.md)。
