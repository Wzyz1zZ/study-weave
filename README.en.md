# StudyWeave

**Let your last mistake choose your next lesson.** A local-first Codex Skill for visual lessons, practice and spaced review. [中文说明](README.md)

[**Try a 60-second lesson**](https://wzyz1zz.github.io/study-weave/?lang=en) · [Python challenge](https://wzyz1zz.github.io/study-weave/?lesson=python&lang=en) · [Download ZIP](https://github.com/Wzyz1zZ/study-weave/archive/refs/heads/main.zip)

[![Use a slider-crank to see how guided practice works](docs/preview-en.png)](https://wzyz1zz.github.io/study-weave/?lang=en)

Select “I'm guessing” on the first question. Answer a variation, then jump to tomorrow. Does the first question come back? The bilingual preview runs in memory and resets on reload. No account required. You can also open [docs/index.html](docs/index.html) offline.

Drag the crank through a full turn. How many round trips does the slider make? Pick an answer, inspect the feedback and try a variation. The tutor can use your actual response without asking you to retype it.

## Try it locally

Python 3.10+ and a modern browser are enough for the interactive demo. The interface and bundled teaching prompts are in Chinese.

```sh
git clone https://github.com/Wzyz1zZ/study-weave.git "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
cd "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
python3 scripts/study.py demo
```

On Windows, extract the ZIP and run `py -3 scripts/study.py demo` in the directory containing SKILL.md. Only the optional AI features require Codex.

**Make a deck from your own notes, offline.** Open 添加课程 → 粘贴问答. Paste 3–60 lines with a question, an answer and an optional hint separated by tabs or pipes. The app uses other answers as distractors. Review the choices for ambiguity before saving. Try this example in a UTF-8 file named `notes.tsv`.

```text
*Capital of Japan | Tokyo | On Honshu
Capital of Peru | Lima
Capital of Kenya | Nairobi
```

```sh
python3 scripts/study.py cards notes.tsv "World capitals" --minutes 10
python3 scripts/study.py open
```

Reload Codex skills and try this prompt.

> $study-weave Create a three-lesson course from my notes. I have 20 minutes a day. Give me a diagram and a short quiz, then use my mistakes to plan the next session.

The Skill builds lessons and grades submitted free responses. The website grades multiple-choice questions locally. Both read the same SQLite database. Questions and teach-back notes never count as passing a quiz. Incorrect attempts go first, followed by due reviews and new material. Review intervals are 1, 3, 7, 14 and 30 days. The demo has a separate course ID.

## What happens after a wrong answer?

Try a variation, then retry the original question from the error log. Only an independent answer to that same question clears it. You can hide explanations and choices until you have tried recalling the answer. Using hints or reporting low confidence schedules another check the next day. A correct response with no reported uncertainty or recorded help counts as independent.

Adjust today's total minutes without changing tomorrow's defaults. Each unit is charged once on submission using its estimated duration. A future exam can shorten the review interval. [Design notes, evidence and test scenarios in Chinese](docs/field-test.md).

## Tools and privacy

- Run `python3 scripts/study.py doctor` to inspect optional tools. In-browser AI requires a signed-in Codex CLI. Override its path with `STUDY_WEAVE_CODEX`. Creating a course in the browser sends your topic, daily minutes and pasted material to Codex. Review the draft before saving it. Importing course JSON works offline. Asking the tutor sends relevant lesson content, recent responses and the question to Codex and consumes quota.
- The server binds to loopback only, port 4189. Learning records are stored unencrypted in `~/.study-weave`. Override with `STUDY_WEAVE_HOME` and `STUDY_WEAVE_PORT`. There is no automatic cloud sync. The project has been tested on macOS.
- Run `python3 scripts/study.py today slider-lab` for the next task or `python3 scripts/study.py budget slider-lab 15` to set today’s total.
- Run `python3 scripts/study.py export slider-lab ../my-notes` for a new Markdown and JSON snapshot. Add `--pdf` for plain-text worksheets with XeLaTeX and Chinese fonts. SVG maps need only Python. PNG maps also require Pillow.
- Run `python3 -m unittest discover -s tests -v` to test with isolated data. See the [course example](examples/mechanics.json) and [CLI guide in Chinese](references/bridge.md).

If the project helps you, star it to find it again or share the challenge link. It contains only the lesson and language. [Contributions and bug reports](CONTRIBUTING.md) are welcome.

## Credits

[MIT](LICENSE). Adapted from [Vibe Learning](https://github.com/Tasihi89/vibe-learning) ([license](licenses/Vibe-Learning.txt)) and [Good Learning](https://github.com/yoli-mi/good-learning-skill) ([license](licenses/Good-Learning.txt)). Bundled [third-party components](assets/vendor/README.md) retain their respective licenses.
