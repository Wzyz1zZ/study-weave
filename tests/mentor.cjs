// Optional browser regression. Requires Playwright and Chromium. No model is contacted.
const { chromium } = require("playwright");
const { spawn, execFileSync } = require("node:child_process");
const { mkdtempSync, readFileSync } = require("node:fs");
const { tmpdir } = require("node:os");
const path = require("node:path");
const assert = require("node:assert/strict");
const root = path.resolve(__dirname, "..");
const home = mkdtempSync(path.join(tmpdir(), "weave-test-"));
const port = process.env.TEST_PORT || "4278";
const env = {
  ...process.env,
  STUDY_WEAVE_HOME: home,
  STUDY_WEAVE_PORT: port,
  STUDY_WEAVE_CODEX: path.join(home, "no-model"),
};
const cli = (...args) =>
  execFileSync("python3", ["scripts/study.py", ...args], {
    cwd: root,
    env,
    encoding: "utf8",
  });
const status = () => JSON.parse(cli("status", "slider-lab"));
const server = spawn("python3", ["scripts/study.py", "serve"], {
  cwd: root,
  env,
  stdio: ["ignore", "pipe", "inherit"],
});
const url = "http://127.0.0.1:" + port;
(async () => {
  let browser, page;
  try {
    browser = await chromium.launch({
      executablePath: process.env.CHROME_BIN,
      headless: true,
      args: ["--no-proxy-server"],
    });
    page = await browser.newPage({ viewport: { width: 1280, height: 870 } });
    page.setDefaultTimeout(4700);
    const issues = [],
      posts = [];
    page.on("pageerror", (e) => issues.push(e.message));
    page.on("request", (r) => {
      if (r.method() === "POST") posts.push(r.url());
    });
    await page.addInitScript(() =>
      Object.defineProperty(navigator, "clipboard", {
        value: {
          writeText: async (x) => {
            window.testClipboard = x;
          },
        },
      }),
    );
    let prompt;
    await page.route("**/api/ask", async (r) => {
      prompt = r.request().postDataJSON().turns.at(-1).content;
      await r.fulfill({
        status: 200,
        contentType: "application/x-ndjson",
        body: JSON.stringify({ text: '{"t":"text","md":"模拟回复"}' }) + "\n",
      });
    });
    const click = (s) => page.click(s),
      wait = (s) => page.waitForSelector(s);
    const read = (s) => page.locator(s).innerText(),
      count = (s) => page.locator(s).count();
    const setWidth = async (w) =>
      page.setViewportSize({ width: w, height: 870 });
    const shot = async (name) => {
      if (process.env.SHOTS)
        await page.screenshot({
          path: path.join(process.env.SHOTS, name + ".png"),
        });
    };
    const fits = async (s = "html") =>
      assert.ok(
        await page
          .locator(s)
          .evaluate((e) => e.scrollWidth <= e.clientWidth + 1),
        s + " too wide at " + page.viewportSize().width,
      );
    for (let tries = 0; tries < 50; tries++) {
      if (server.exitCode !== null) throw Error("temporary server failed");
      try {
        if ((await page.request.get(url + "/health")).ok()) break;
      } catch {}
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
    await page.goto(
      require("node:url").pathToFileURL(
        process.env.LAUNCHER || path.join(root, "docs", "mentor.html"),
      ).href,
    );
    const launcher = page.url();
    await page.goto(launcher + "?platform=codex&example=gear");
    assert.match(await page.inputValue("#output"), /^\$study-weave /);
    assert.match(await page.inputValue("#output"), /分度圆/);
    assert.equal(
      await page.locator("#continue").getAttribute("href"),
      "https://github.com/Wzyz1zZ/study-weave/blob/main/docs/guide.md#codex",
    );
    await page.goto(launcher + "?platform=chatgpt&example=gear");
    assert.match(await page.inputValue("#output"), /逐步推导/);
    assert.equal(
      await page.locator("#continue").getAttribute("href"),
      "https://chatgpt.com/",
    );
    await page.goto(launcher);
    await click("#example");
    await click("[data-move=derive]");
    assert.match(await page.inputValue("#output"), /私人大学导师/);
    await page.fill("#card", "只讲一个原理");
    await click('[data-to="Codex"]');
    assert.match(await page.inputValue("#output"), /^\$study-weave /);
    assert.match(await page.inputValue("#output"), /只讲一个原理/);
    await click("#clear");
    assert.ok(!(await page.inputValue("#output")).includes("只讲一个原理"));
    await click('[data-to="ChatGPT"]');
    await click("#copy");
    assert.equal(
      await page.evaluate(() => window.testClipboard),
      await page.inputValue("#output"),
    );
    for (const w of [1280, 390, 320, 768]) {
      await setWidth(w);
      await fits();
      await shot("launch" + w);
    }
    await page.goto(url);
    await wait("#start");
    for (const w of [1280, 320, 390, 768]) {
      await setWidth(w);
      await fits();
      if (w !== 768) await shot("welcome" + w);
    }
    await setWidth(1280);
    await click("#start");
    await wait("#promptText");
    const q = await read("#promptText");
    assert.match(q, /一整圈/);
    const card = cli("handoff", "slider-lab");
    assert.ok(!card.includes(q));
    assert.ok(cli("handoff", "slider-lab", "--question").includes(q));
    assert.equal(status().history.length, 0);
    await click("#mentorOpen");
    await wait("#mentorDialog");
    const text = () => page.inputValue("#mentorPreview");
    assert.match(await text(), /私人大学导师/);
    assert.ok(!(await text()).includes(q));
    assert.doesNotMatch(await text(), /slider-lab|K01|答案是|演示答案/);
    await click("#attachQuestion");
    assert.ok((await text()).includes(q));
    await page.selectOption("#mentorMode", "derive");
    assert.match(await text(), /逐步推导/);
    await click("#mentorCopy");
    assert.equal(await page.evaluate(() => window.testClipboard), await text());
    for (const w of [1280, 390, 320, 768]) {
      await setWidth(w);
      await fits();
      await fits("#mentorDialog");
      await shot("card" + w);
    }
    await click("[data-platform=codex]");
    assert.match(await text(), /^\$study-weave .*slider-lab.*K01/);
    const download = page.waitForEvent("download");
    await click("#mentorSave");
    assert.equal(
      readFileSync(await (await download).path(), "utf8"),
      await text(),
    );
    await page.keyboard.press("Escape");
    await setWidth(1280);
    assert.equal(posts.length, 1);
    await click("#hint");
    await click("[data-choice='1']");
    await click("[data-level=sure]");
    await click("[data-tab=plan]");
    await wait(".upNext");
    await click("[data-tab=learn]");
    await wait("#restored");
    assert.equal(await count(".choice[aria-pressed=true]"), 1);
    assert.equal(await count("[data-level=sure][aria-pressed=true]"), 1);
    await click("#clearChoice");
    assert.equal(await count(".choice[aria-pressed=true]"), 0);
    assert.match(await read("#tips"), /提示 1/);
    await page.keyboard.press("f");
    await wait("#leaveFocus");
    await shot("focused");
    await page.keyboard.press("2");
    await page.keyboard.press("Enter");
    await wait("#again");
    assert.equal(status().history[0].hints, 1);
    assert.ok(status().history[0].correct);
    assert.equal(await count("#leaveFocus:visible"), 0);
    await click("#recordThought");
    await page.fill("#thought", "沿导轨观察起点。");
    await click("#saveThought");
    await page.waitForSelector("#thoughtDialog", { state: "hidden" });
    await click("#recordThought");
    await page.fill("#thought", "沿导轨观察起点和终点。");
    await click("#saveThought");
    await page.waitForSelector("#thoughtDialog", { state: "hidden" });
    assert.equal(status().notes.length, 1);
    assert.match(status().notes[0].summary, /终点/);
    assert.equal(status().history.length, 1);
    await click("#mentorOpen");
    await click("#attachQuestion");
    assert.ok(!(await text()).includes("沿导轨观察起点"));
    assert.ok((await text()).includes(q));
    await page.keyboard.press("Escape");
    await click("[data-tab=errors]");
    await wait("article .solid");
    assert.match(await read("article"), /待独立验证/);
    await click("#sureOnly");
    await wait("#noRecords");
    await click("#clearSearch");
    await page.fill("#recordSearch", "一整圈");
    assert.equal(await count("article:visible"), 1);
    await click("article .solid");
    await wait("#reveal");
    assert.equal(await read("#promptText"), q);
    await click("#reveal");
    await click("[data-choice='2']");
    await click("[data-level=sure]");
    await click("#submit");
    await wait("#again");
    await click("[data-tab=errors]");
    await wait("#sureOnly");
    await click("#sureOnly");
    assert.equal(await count("article:visible"), 1);
    assert.equal(await count("details[open]"), 0);
    await click("article .solid");
    await wait("#reveal");
    await click("#reveal");
    await click("[data-choice='1']");
    await click("#submit");
    await wait("#again");
    assert.equal(status().activeErrors.length, 0);
    await click("[data-tab=errors]");
    await wait("#noRecords");
    await click("[data-filter=all]");
    await wait("article");
    await click("[data-tab=log]");
    await wait("#recordType");
    await page.selectOption("#recordType", "note");
    assert.equal(await count("article:visible"), 1);
    await page.fill("#recordSearch", "找不到这句话");
    await wait("#noRecords");
    await page.fill("#recordSearch", "起点和终点");
    assert.equal(await count("article:visible"), 1);
    await page.fill("#recordSearch", "");
    await page.selectOption("#recordType", "attempt");
    assert.equal(await count("article:visible"), 3);
    await click("article .link");
    await wait("#mentorMoves");
    await wait(".previous-attempt");
    assert.equal(await count(".previous-attempt[open]"), 0);
    assert.doesNotMatch(await read("#main"), /你的回答：/);
    await page.fill("#ask-input", "我不懂滑块");
    await click("[data-move=derive]");
    await click("[data-move=hint]");
    assert.match(await page.inputValue("#ask-input"), /^我不懂滑块\n这一步/);
    assert.equal(prompt, undefined);
    for (const w of [1280, 390, 320]) {
      await setWidth(w);
      await fits();
      await shot("tutor" + w);
    }
    await click("#btn-send");
    await page.waitForFunction(() =>
      document.body.innerText.includes("模拟回复"),
    );
    for (const pattern of [
      /私人大学导师/,
      /符号的含义和单位/,
      /第一[个步]/,
      /独立解题/,
      /不泄露答案/,
      /我不懂滑块/,
    ])
      assert.match(prompt, pattern);
    assert.doesNotMatch(prompt, /第一句就是答案/);
    assert.match(prompt, /图注|替代文字/);
    assert.match(prompt, /学习者自己的笔记（尚未评判）/);
    assert.deepEqual(issues, []);
    console.log(
      "Mentor handoff, review, drafting, focus, tutor and responsive checks passed.",
    );
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
