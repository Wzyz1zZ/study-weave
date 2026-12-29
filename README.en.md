# StudyWeave

**Let your last mistake choose your next lesson.** A local-first Codex Skill for visual lessons, practice and spaced review. [中文说明](README.md)

![The interactive slider-crank lesson](docs/lab.png)

Drag the crank through a full turn. How many round trips does the slider make? Pick an answer, inspect the feedback and try a variation. The tutor can use your actual response without asking you to retype it.

## Try it locally

Python 3.10+ and a modern browser are enough for the interactive demo. The interface and bundled teaching prompts are in Chinese. Private repository access is required until publication.

```sh
git clone https://github.com/Wzyz1zZ/study-weave.git "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
cd "${CODEX_HOME:-$HOME/.codex}/skills/study-weave"
python3 scripts/study.py demo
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

## Credits

[MIT](LICENSE). Adapted from [Vibe Learning](https://github.com/Tasihi89/vibe-learning) ([license](licenses/Vibe-Learning.txt)) and [Good Learning](https://github.com/yoli-mi/good-learning-skill) ([license](licenses/Good-Learning.txt)). Bundled [third-party components](assets/vendor/README.md) retain their respective licenses.
