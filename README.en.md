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

## Tools and privacy

- Run `python3 scripts/study.py doctor` to inspect optional tools. In-browser AI requires a signed-in Codex CLI. Override its path with `STUDY_WEAVE_CODEX`. Asking the tutor sends relevant lesson content, recent responses and the question to Codex and consumes quota.
- The server binds to loopback only, port 4189. Learning records are stored unencrypted in `~/.study-weave`. Override with `STUDY_WEAVE_HOME` and `STUDY_WEAVE_PORT`. There is no automatic cloud sync. The project has been tested on macOS.
- Run `python3 scripts/study.py export slider-lab ../my-notes` for a new Markdown and JSON snapshot. Add `--pdf` for plain-text worksheets with XeLaTeX and Chinese fonts. SVG maps need only Python. PNG maps also require Pillow.
- Run `python3 -m unittest discover -s tests -v` to test with isolated data. See the [course example](examples/mechanics.json) and [CLI guide in Chinese](references/bridge.md).

## Credits

[MIT](LICENSE). Adapted from [Vibe Learning](https://github.com/Tasihi89/vibe-learning) ([license](licenses/Vibe-Learning.txt)) and [Good Learning](https://github.com/yoli-mi/good-learning-skill) ([license](licenses/Good-Learning.txt)). Bundled [third-party components](assets/vendor/README.md) retain their respective licenses.
