# 一起改进织学 · Contributing

最容易开始的贡献是一道好题。欢迎提交简短的学习案例、可复现的体验问题和改进代码。请用自编或获得授权的材料，不要提交个人信息、整本教材、考试原卷、学习记录或密钥。

- **贡献课程**　参考 [示例](examples/mechanics.json) 和 [课程接口](references/bridge.md)，使用新的课程编号。说明出处与适用条件，给题目配一个有区分度的变式，核对只有一个正确选项。用临时学习库测试新课。
- **反馈体验**　[提交问题](https://github.com/Wzyz1zZ/study-weave/issues/new/choose)时写出操作顺序、预期和实际结果。使用自编例子复现并检查截图中是否含隐私。
- **修改程序**　附上能复现旧行为的测试。涉及调度时检查跨日、重复提交和旧记录。涉及页面时检查宽屏、窄屏与键盘操作。

## Quick checks

Use original material and a new course ID. Keep the question unambiguous, include a variation, and test without personal records. Describe what changed and how you verified it. To test on macOS or Linux, run the following in a fresh terminal at the repository root.

```sh
python3 -m unittest discover -s tests -v
export STUDY_WEAVE_HOME="$(mktemp -d)"
export STUDY_WEAVE_PORT=4289
python3 scripts/study.py serve
```

打开 http://127.0.0.1:4289 ，用「添加课程」在临时库练习。按 Ctrl+C 停止服务。在线体验是独立文件，可离线打开 `docs/index.html`。切换中英文，先答错再做对变式，验证模拟次日仍能看到原题。

Open the local URL above, add a course and practice in the temporary library. Press Ctrl+C to stop. Open `docs/index.html` directly to test the static demo in both languages. Miss the first question and solve the variation. The original should come back on the simulated next day.


### Optional browser test

With Playwright and Chromium installed, run `node tests/mentor.cjs`. Set `CHROME_BIN` to use a local Chromium executable and `TEST_PORT` to select a free loopback port. This test creates an isolated demo library, intercepts the model endpoint, and checks mobile layouts, portable lesson cards, drafting, original-question retries and saved explanations.

Run `python3 scripts/build_starter.py` after changing `assets/mentor.js` or `assets/mark.svg`. It refreshes the embedded copies in `docs/mentor.html` so the lesson starter works offline and on GitHub Pages.
