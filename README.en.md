<div align="center">
  <img src="assets/mark.svg" width="48" alt="">
  <h1>StudyWeave · 织学</h1>
  <p><strong>A personal university tutor for ChatGPT and Codex</strong></p>
  <p>Work through one idea at a time. Try a step, get a hint, then teach it back.</p>
  <p><b><a href="https://wzyz1zz.github.io/study-weave/mentor.html?platform=chatgpt">Open the lesson starter</a></b> · <a href="#codex">Install in Codex</a> · <a href="https://wzyz1zz.github.io/study-weave/?lang=en">Try a 60-second lesson</a> · <a href="README.md">中文</a></p>
</div>

[![An interactive slider-crank challenge. Try a question, change one condition, then simulate tomorrow’s review.](docs/preview-en.png)](https://wzyz1zz.github.io/study-weave/?lang=en)

## What does a lesson feel like?

> **Student**　I can never remember the formula for a gear’s pitch diameter.<br>
> **Tutor**　Imagine wrapping a thread around the pitch circle. Each tooth takes up one pitch, p, measured in millimetres along the thread. With z teeth, how long is the thread?<br>
> **Student**　p times z. That must be the diameter.<br>
> **Tutor**　You counted the intervals correctly. The thread goes all the way around the circle, so you found the circumference. What would you divide by to get the diameter?

This sample exchange shows how the tutor isolates one error and waits for the student to fix it. Ask for a first-principles explanation, a derivation, a single hint, an independent exercise or a chance to teach the idea back.

## ChatGPT

No local installation is needed. Paste the following into a new conversation and replace the topic.

```text
Be my personal university tutor. I have 15 minutes to learn Python list slicing.
Explain what it solves with an everyday example before naming the technical terms.
Teach one idea and ask one question. Stop and wait for my answer.
If I get stuck, offer one hint without revealing the answer. Point out the first
mistake in my reasoning and let me try again. Change the example after I succeed.
Then ask me to teach it back. When I say “wrap up”, give me a short handoff
with the topic, my reasoning, any help used and the next unanswered question.
```

For the full tutor instructions, use the [lesson starter](https://wzyz1zz.github.io/study-weave/mentor.html?platform=chatgpt) or [Markdown instructions](references/university-mentor.md). Both use Chinese. Select **ChatGPT**, enter a topic and minutes, choose a mode and press **复制开课消息**. Paste into [ChatGPT](https://chatgpt.com/) and add “Please teach me in English.” The starter does not send your text anywhere.

## Codex

Use Codex for courses built from your notes, local history and spaced review. Ask Codex to install the skill from `https://github.com/Wzyz1zZ/study-weave` at tag `v2.2.0`. The repository root contains `SKILL.md`.

For a manual install, download the [v2.2.0 ZIP](https://github.com/Wzyz1zZ/study-weave/archive/refs/tags/v2.2.0.zip) and place the extracted folder at `~/.agents/skills/study-weave`. Keep your existing installation path when upgrading. Back up your study data first. See the [Codex skill locations](https://learn.chatgpt.com/docs/build-skills).

Try this in a new Codex conversation.

```text
$study-weave Teach me in English using my lecture notes. I have 20 minutes.
Start with one concrete example, ask one question and wait. Save my reasoning
when we correct an error. Next time, check the original question first.
```

### Local practice

Run these commands from the folder containing `SKILL.md`. The local study room needs Python 3.10+ and a modern browser. On Windows use `py -3` in place of `python3`.

```sh
python3 scripts/study.py doctor
python3 scripts/study.py demo
```

The room’s labels are in Chinese. **添加课程 → 粘贴问答** creates a practice deck offline. Paste 3–60 lines of questions and answers separated by tabs or pipes. An optional third column gives a hint. Review the choices before saving. The [interactive preview](https://wzyz1zz.github.io/study-weave/?lesson=python&lang=en) is available in English and resets on reload.

### Switch platforms

Ask ChatGPT for a handoff and paste it into Codex with `$study-weave Resume from this handoff. Check my local progress first.` To go back, choose **导师接力 → ChatGPT** in the room and review the text before copying. Question text is opt-in. ChatGPT does not automatically read the local database. A pasted summary is context and cannot award credit.

Codex and the local room share a study history. Try a variation after a mistake, then retry the original from **错题本**. An independent answer to that exact question clears it. A hint, a guess or low confidence leaves it open for another check. Use **用自己的话记下思路** to save a reflection without changing your score.

[Detailed Chinese guide](docs/guide.md) · [Release notes](https://github.com/Wzyz1zZ/study-weave/releases/tag/v2.2.0) · [Design notes and test scenarios](docs/field-test.md)

## Tools and privacy

- Run `python3 scripts/study.py doctor` to inspect optional tools. In-browser AI requires a signed-in Codex CLI. Override its path with `STUDY_WEAVE_CODEX`. Creating a course in the browser sends your topic, daily minutes and pasted material to Codex. Review the draft before saving it. Importing course JSON works offline. Asking the tutor sends relevant lesson content, recent responses and the question to Codex and consumes quota.
- The server binds to loopback only, port 4189. Learning records are stored unencrypted in `~/.study-weave`. Override with `STUDY_WEAVE_HOME` and `STUDY_WEAVE_PORT`. There is no automatic cloud sync. The project has been tested on macOS.
- Run `python3 scripts/study.py today slider-lab` for the next task or `python3 scripts/study.py budget slider-lab 15` to set today’s total.
- Run `python3 scripts/study.py export slider-lab ../my-notes` for a new Markdown and JSON snapshot. Add `--pdf` for plain-text worksheets with XeLaTeX and Chinese fonts. SVG maps need only Python. PNG maps also require Pillow.
- Run `python3 -m unittest discover -s tests -v` to test with isolated data. See the [course example](examples/mechanics.json) and [CLI guide in Chinese](references/bridge.md).

If the project helps you, star it to find it again or share the challenge link. It contains only the lesson and language. [Contributions and bug reports](CONTRIBUTING.md) are welcome.

## Credits

[MIT](LICENSE). Adapted from [Vibe Learning](https://github.com/Tasihi89/vibe-learning) ([license](licenses/Vibe-Learning.txt)) and [Good Learning](https://github.com/yoli-mi/good-learning-skill) ([license](licenses/Good-Learning.txt)). Bundled [third-party components](assets/vendor/README.md) retain their respective licenses.
