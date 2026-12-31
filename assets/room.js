"use strict";
const $ = (id) => document.getElementById(id);
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
function rich(text) {
  // Escape ordinary text. Only math fragments are passed to the local KaTeX renderer.
  return String(text)
    .split(/(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$)/g)
    .map((part, i) => {
      if (i % 2 === 0 || !window.katex) return esc(part);
      const n = part.startsWith("$$") ? 2 : 1;
      try {
        return katex.renderToString(part.slice(n, -n), {
          displayMode: n === 2,
          throwOnError: true,
          trust: false,
          maxSize: 12,
        });
      } catch {
        return esc(part);
      }
    })
    .join("");
}
const tabs = {
  learn: "学习台",
  plan: "复习计划",
  errors: "错题本",
  log: "学习记录",
};
let state,
  unit,
  tab,
  step = 0,
  frame,
  angle = 52,
  seq = 0,
  ai = false,
  busy = false;
let focusMode = false;
let viewCourse;
let filterState = { errors: "", log: "", type: "all", confident: false };
const storage = {
  read(key) {
    try {
      return JSON.parse(sessionStorage.getItem(key));
    } catch {
      return null;
    }
  },
  write(key, value) {
    try {
      if (value == null) sessionStorage.removeItem(key);
      else sessionStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* Browsers can disable storage. Learning still works. */
    }
  },
};
let messageTimer,
  lastStamp,
  retry = null,
  mode = "study",
  pendingOnly = true;
function toast(msg) {
  $("toast").textContent = msg;
  $("toast").hidden = false;
  clearTimeout(messageTimer);
  messageTimer = setTimeout(() => ($("toast").hidden = true), 3500);
}
async function api(path, data) {
  const res = await fetch(
    "/api/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  const out = await res.json();
  if (!res.ok) {
    const err = Error(out.error || "请求失败，请刷新");
    err.status = res.status;
    throw err;
  }
  return out;
}
function chip(s) {
  const style = { 待订正: "miss", 已答对: "ok", 待自测: "faint" }[s] || "";
  return '<span class="chip ' + style + '">' + esc(s) + "</span>";
}
const tutor = (u) => "/t/" + state.id + "/" + u.id + "/";
const route = (uid, t = "learn") => "#" + state.id + "/" + uid + "/" + t;
const pad = (n) => String(n).padStart(2, "0");
function safeGraphic(svg) {
  if (!svg) return "";
  // Render only as a non-interactive, isolated image.
  const clean = DOMPurify.sanitize(svg, {
    USE_PROFILES: { svg: true },
    FORBID_TAGS: [
      "style",
      "image",
      "use",
      "a",
      "foreignObject",
      "animate",
      "set",
    ],
  });
  return (
    '<img width="100%" alt="本课图解" src="data:image/svg+xml;charset=utf-8,' +
    encodeURIComponent(clean) +
    '">'
  );
}
function mechanism() {
  return `<div class="graph"><output id="angle"></output>
  <svg viewBox="0 0 600 292" role="img" aria-label="曲柄连杆带动水平滑块的运动示意图">
    <defs>
      <pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><path stroke="#94a6c5" d="M0 8L8 0"/></pattern>
    </defs>
    <path d="M34 167H575" stroke="#9caccc" stroke-dasharray="8 5"/>
    <circle cx="143" cy="167" r="87" fill="#e9e7ff" fill-opacity=".55" stroke="#a39cec" stroke-dasharray="5 5" stroke-width="1.8"/>
    <path d="M115 197L143 152L171 197Z" fill="#c4cee2" stroke="#6e819f" stroke-width="2"/>
    <path d="M105 198H180V208H105ZM281 204H567V215H281ZM281 120H567V130H281Z" fill="url(#hatch)"/>
    <path d="M105 198H180M281 204H567M281 130H567" stroke="#647694" stroke-width="3"/>
    <g id="slider"><rect x="-41" y="135" width="82" height="64" rx="7" fill="#ffdb9f" stroke="#b66913" stroke-width="2.5"/>
    <path d="M-26 145H26M-26 189H26" stroke="#e49337" stroke-width="2"/></g>
    <g stroke-linecap="round"><path id="rod" stroke="#0a978e" stroke-width="20"/>
    <path id="rodline" stroke="#99e5d0" stroke-width="2" stroke-dasharray="6 5"/>
    <path id="crank" stroke="#6351da" stroke-width="24"/></g>
    <g stroke="#253955" stroke-width="4" fill="#fff"><circle cx="143" cy="167" r="9"/><circle id="a" r="9"/><circle id="b" r="9" cy="167"/></g>
    <g fill="#192f51" font-size="17" font-weight="600">
      <text x="119" y="155">O</text><text id="aLabel">A</text><text id="bLabel" y="160">B</text>
      <text x="144" y="55" text-anchor="middle" fill="#5b48cf">曲柄 OA</text>
      <text x="318" y="55" text-anchor="middle" fill="#087e77">连杆 AB</text>
      <text x="485" y="99" text-anchor="middle" fill="#995508">滑块</text>
      <text x="421" y="261" text-anchor="middle" fill="#536885" font-size="15">固定导轨</text>
    </g>
    <path d="M421 222v20" stroke="#7f90a9"/>
  </svg>
  <div class="controls"><button id="play" aria-label="播放或暂停">▶</button>
  <input id="rotation" aria-label="曲柄角度" min="0" max="360" type="range" value="${Math.round(angle)}">
  <button id="reset">归零</button></div></div>`;
}
function wireMotion() {
  const slider = $("rotation");
  if (!slider) return;
  function draw() {
    const rad = (angle * Math.PI) / 180;
    const x = 143 + 87 * Math.cos(rad),
      y = 167 - 87 * Math.sin(rad);
    const b = x + Math.sqrt(283 ** 2 - (167 - y) ** 2);
    $("angle").textContent = "θ = " + Math.round(angle) + "°";
    $("crank").setAttribute("d", `M143 167L${x} ${y}`);
    for (const id of ["rod", "rodline"])
      $(id).setAttribute("d", `M${x} ${y}L${b} 167`);
    $("slider").setAttribute("transform", "translate(" + b + " 0)");
    $("a").setAttribute("cx", x);
    $("a").setAttribute("cy", y);
    $("aLabel").setAttribute("x", x - 22);
    $("aLabel").setAttribute("y", y < 167 ? y - 12 : y + 26);
    $("b").setAttribute("cx", b);
    $("bLabel").setAttribute("x", b + 14);
    slider.value = Math.round(angle);
  }
  const stop = () => {
    cancelAnimationFrame(frame);
    frame = null;
    $("play").textContent = "▶";
  };
  $("play").onclick = () => {
    if (frame) return stop();
    let t = performance.now();
    function advance(ms) {
      angle = (angle + 0.052 * (ms - t)) % 360;
      t = ms;
      draw();
      frame = requestAnimationFrame(advance);
    }
    frame = requestAnimationFrame(advance);
    $("play").textContent = "Ⅱ";
  };
  slider.oninput = () => {
    stop();
    angle = Number(slider.value);
    draw();
  };
  $("reset").onclick = () => {
    stop();
    angle = 0;
    draw();
  };
  draw();
}
function pathList() {
  return state.units
    .map(
      (
        u,
        i,
      ) => `<a class="path ${u.id === unit.id ? "active" : ""}" href="${route(u.id)}">
  <b class="order">${pad(i + 1)}</b><span>${esc(u.title)}<small>${u.minutes} 分钟　·　${u.status}</small></span></a>`,
    )
    .join("");
}
function quizMode() {
  return mode === "recall";
}
function review() {
  return `<section class="panel quiz" id="quiz"><div class="spread">
    <h2>${retry != null ? "原题复做" : quizMode() ? "先试着回忆" : "随堂自测"}</h2>
    <button id="focusToggle" class="focusToggle" aria-pressed="false"></button></div>
    ${unit.writtenReview && retry === null ? `<div class="clue"><b>还有一道主观题待复做</b><p>${rich(unit.writtenReview.q)}</p><small>${esc(unit.writtenReview.source)} · 将解题过程交给 Codex 核对。下方单选题另计。</small></div>` : ""}
    <h3 id="promptText">${rich(unit.question.q)}</h3>
    <div class="restored" id="restored" hidden>已恢复未提交的选择<button class="link" id="clearChoice">清除选择</button></div>
    ${
      quizMode()
        ? `<p class="recallTip">先在心里说出答案，再看选项。需要时可以分步看提示。</p>
    <button class="border" id="reveal">显示选项 ↓</button>`
        : ""
    }
    <div id="answers" ${quizMode() ? "hidden" : ""}>
    ${unit.question.choices.map((c, i) => `<button class="choice" aria-pressed="false" data-choice="${i}"><b>${String.fromCharCode(65 + i)}</b><span>${rich(c)}</span></button>`).join("")}
    <fieldset class="confidence"><legend>有多大把握？<small>可选</small></legend>
    ${["猜的", "不太确定", "有把握"].map((v, i) => `<button data-level="${["guess", "unsure", "sure"][i]}" aria-pressed="false">${v}</button>`).join("")}</fieldset>
    </div>
    <div id="tips" aria-live="polite"></div>
    ${unit.hints?.length ? `<button id="hint" class="hintBtn">给我一点提示　＋</button>` : ""}
    <button class="solid" id="submit" disabled ${quizMode() ? "hidden" : ""}>提交答案</button>
    <div class="shortcuts">数字键选答案 · 回车提交 · F 专注</div></section>`;
}
function room() {
  const u = unit;
  const recall = quizMode();
  const lesson = `<div class="panel lecture">
    <div class="spread"><h2>${u.visual === "slider" ? "机构实验室" : "分步讲解"}</h2>
    <small>${u.visual === "slider" ? "拖动角度，观察运动" : "按自己的节奏学习"}</small></div>
    <p>${rich(u.lesson)}</p>
    ${u.visual === "slider" ? mechanism() : safeGraphic(u.svg)}
    <div class="step" id="step"></div>
    <div class="spread"><button id="prev" class="border">← 上一步</button><small id="page"></small><button class="border" id="next">下一步 →</button></div>
    <div class="line spread"><small>${u.questions} 条问答与复述</small><a class="link" href="${tutor(u)}">选中追问或用自己的话复述 →</a></div>
  </div>`;
  const path = `<section class="panel syllabus"><div class="spread"><h2>课程目录</h2><small>${state.units.length} 节</small></div>${pathList()}</section>`;
  const focus = `<div class="panel focus"><div class="over">RECALL</div><h2>先独立想，再对照讲解</h2><p>讲解暂时收起。看过提示或把握不大的题，会在明天再检查一次。</p><button id="consult" class="border">展开讲解</button></div>`;
  return `<div class="over">LESSON　${pad(state.units.findIndex((item) => item.id === u.id) + 1)} <span> / </span> ${pad(state.units.length)}　${chip(u.status)}${u.priority ? chip("优先") : ""}</div>
    <div class="spread"><h1>${esc(u.title)}</h1>
    <div class="actions">${!recall ? `<a class="action border" href="${route(u.id, "recall")}">先自测</a>` : ""}
    <a class="action solid" href="${tutor(u)}">图解与追问　↗</a></div></div>
    <div class="sub">${esc(u.source)}　·　预计 ${u.minutes} 分钟</div>
    <div class="cols ${recall ? "recalling" : ""}">${recall ? `<div>${review()}<div id="fold" hidden>${lesson}</div></div><div>${focus}${path}</div>` : `<div>${lesson}</div><div>${review()}${path}</div>`}</div>`;
}
function paintStep() {
  const total = unit.steps.length;
  $("step").innerHTML =
    "<b>" + pad(step + 1) + "</b><p>" + rich(unit.steps[step]) + "</p>";
  $("page").textContent = step + 1 + " / " + total;
  $("prev").disabled = !step;
  $("next").textContent = step + 1 === total ? "去自测 ↗" : "下一步 →";
}
function completed(a) {
  showFocus(false);
  const next = state.queue[0];
  const verify =
    a.correct &&
    (a.hints || a.consulted || ["guess", "unsure"].includes(a.confidence));
  const original = unit.status === "原题待复做";
  const high = !a.correct && a.confidence === "sure";
  const repeat = unit.retryIndices.includes(a.index);
  const otherItem = next === unit.id && unit.index !== a.index;
  const originalLink =
    repeat && (otherItem || next !== unit.id)
      ? `<a id="retryNow" class="action border" href="${route(unit.id, "retry")}/${a.index}">复做这道原题 →</a>`
      : "";
  const pending = state.history.find(
    (row) =>
      state.activeErrors.includes(row.event) &&
      row.mode === "quiz" &&
      row.unit === unit.id &&
      row.index !== a.index,
  );
  const label = !a.correct
    ? "已加入错题本"
    : verify
      ? "答对了，再巩固一次"
      : original
        ? "这道题答对了"
        : "答对了";
  const reason = high
    ? "你对这题有把握，建议先对照条件找到判断分歧。"
    : verify
      ? "看过提示、查过讲解或把握不足，明天再独立试一次。"
      : original
        ? "还有原题待独立复做，本次结果已保留。"
        : "";
  $("quiz").innerHTML =
    `<div class="spread"><h2>${label}</h2>${chip(unit.status)}</div>
    <h3 class="answered">${rich(a.question)}</h3>
    <div class="result ${a.correct ? "ok" : "miss"}"><b>你选了「${rich(a.answer)}」</b>
    ${!a.correct ? "<p>参考答案　" + rich(a.expected) + "</p>" : ""}<p>${rich(a.why)}</p></div>
    ${reason ? "<p>" + reason + "</p>" : ""}
    <p>${a.correct ? "下次检查　" + unit.due : "可回看图解，再独立重试。原题会保留到你独立答对。"} </p>
    <a class="link" href="${tutor(unit)}${a.correct ? "" : "?review=1"}">${a.correct ? "去复述，验证理解" : "带着这道错题看图解"} →</a>
    <button class="border" id="recordThought">用自己的话记下思路</button>
    ${originalLink}
    ${pending && a.correct ? `<a class="action border" id="resumeMiss" href="${route(unit.id, "retry")}/${pending.index}">回到本节待订正的原题 →</a>` : ""}
    <button class="solid" id="again">${!next ? "查看今日小结" : next === unit.id ? (otherItem ? "换一道练习" : "再做这道题") : "继续下一节"} →</button>
    ${next ? '<button class="quiet" id="pauseDay">今天先到这里</button>' : ""}`;
  wireReflection(a);
  $("quiz").setAttribute("aria-live", "polite");
  if ($("pauseDay"))
    $("pauseDay").onclick = () => (location.hash = route(unit.id, "plan"));
  $("again").onclick = () => {
    const target = route(next || unit.id, next ? "learn" : "plan");
    if (location.hash === target) load();
    else location.hash = target;
  };
  if ($("fold")) {
    $("fold").hidden = false;
    $("consult")?.closest(".panel")?.remove();
  }
  $("quiz").scrollIntoView({ block: "nearest" });
}
// A reflection is a note, never an additional attempt or evidence of mastery.
function wireReflection(attempt) {
  const dialog = $("thoughtDialog"),
    input = $("thought"),
    save = $("saveThought");
  const button = $("recordThought");
  const path = tutor(unit) + "api/doc?path=";
  const id = "thought-" + crypto.randomUUID();
  let saved = "";
  button.onclick = () => {
    $("thoughtTitle").textContent = attempt.question;
    $("thoughtStatus").textContent = "";
    input.value = saved;
    input.oninput = () => {
      save.disabled = !input.value.trim() || input.value.trim() === saved;
    };
    input.oninput();
    dialog.showModal();
    input.focus();
  };
  save.onclick = async () => {
    const md = input.value.trim();
    if (!md || busy || md === saved) return;
    busy = true;
    save.disabled = true;
    input.readOnly = true;
    $("thoughtStatus").textContent = "正在保存…";
    try {
      const r = await fetch(path + encodeURIComponent("qa/" + id), {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id,
          at: new Date().toISOString(),
          q: "我的思路 · " + attempt.question,
          blocks: [{ t: "text", md }],
          attempt: attempt.event,
        }),
      });
      if (!r.ok || !(await r.json()).ok) throw Error();
      saved = md;
      button.textContent = "已记下思路 · 查看或修改";
      lastStamp = null;
      dialog.close();
      toast("已保存到学习记录，不重复记分。");
    } catch {
      $("thoughtStatus").textContent = "未能确认保存，请检查本机连接后重试。";
    } finally {
      busy = false;
      input.readOnly = false;
      input.oninput();
    }
  };
}
function showFocus(on) {
  focusMode = !!on;
  document.body.classList.toggle("focused", focusMode && tab === "learn");
  const toggle = $("focusToggle");
  if (toggle) {
    toggle.setAttribute("aria-pressed", String(focusMode));
    toggle.textContent = focusMode ? "退出专注" : "专注答题";
  }
  $("leaveFocus").hidden = !(focusMode && tab === "learn");
}
function toggleFocus() {
  showFocus(!focusMode);
  $("quiz")?.scrollIntoView({ block: "start" });
}
$("leaveFocus").onclick = toggleFocus;
document.addEventListener("keydown", (ev) => {
  if (
    ev.repeat ||
    ev.isComposing ||
    ev.altKey ||
    ev.metaKey ||
    ev.ctrlKey ||
    tab !== "learn" ||
    busy ||
    document.querySelector("dialog[open]") ||
    ev.target.closest("input,textarea,select,[contenteditable]")
  )
    return;
  if (!$("submit")) return;
  const k = ev.key.toLowerCase();
  if (k === "f" || (k === "escape" && focusMode)) {
    ev.preventDefault();
    toggleFocus();
    return;
  }
  const submit = $("submit");
  if (!submit || submit.hidden) return;
  if (/^[1-9]$/.test(k)) {
    const target = document.querySelector(`[data-choice="${Number(k) - 1}"]`);
    if (target) {
      ev.preventDefault();
      target.click();
      target.focus({ preventScroll: true });
      target.scrollIntoView({ block: "nearest" });
    }
  } else if (
    k === "enter" &&
    !submit.disabled &&
    (ev.target === document.body || ev.target.matches(".choice, [data-level]"))
  ) {
    ev.preventDefault();
    submit.click();
  }
});
function practice() {
  $("focusToggle").onclick = toggleFocus;
  showFocus(focusMode);
  wireMotion();
  paintStep();
  $("prev").onclick = () => {
    if (step > 0) step--;
    paintStep();
  };
  $("next").onclick = () => {
    if (step + 1 < unit.steps.length) {
      step++;
      paintStep();
    } else {
      ($("reveal") || document.querySelector(".choice"))?.focus();
      $("quiz").scrollIntoView({ block: "center" });
    }
  };
  let choice,
    hints = 0,
    confidence = "unspecified",
    consulted = false;
  // Keep assistance attached to this attempt through reloads and tab changes.
  const aidKey = [
    "study-weave",
    state.today,
    state.id,
    unit.id,
    unit.revision,
    unit.index,
  ].join("/");
  const previous = storage.read(aidKey);
  let restoring = true;
  let revealed = previous?.revealed === true;
  function remember() {
    if (restoring || !$("submit")) return;
    storage.write(aidKey, {
      consulted,
      hints,
      choice,
      confidence,
      revealed,
      step,
      angle: $("rotation") ? angle : null,
    });
  }
  // Save only indices and controls, never the student's source material.
  $("prev").addEventListener("click", remember);
  $("next").addEventListener("click", remember);
  $("rotation")?.addEventListener("input", remember);
  $("reset")?.addEventListener("click", remember);
  if (
    Number.isInteger(previous?.step) &&
    previous.step >= 0 &&
    previous.step < unit.steps.length
  ) {
    step = previous.step;
    paintStep();
  }
  if ($("rotation") && Number.isFinite(previous?.angle)) {
    $("rotation").value = previous.angle;
    $("rotation").oninput();
  }
  const event = crypto.randomUUID();
  const buttons = [...document.querySelectorAll(".choice")];
  if ($("consult"))
    $("consult").onclick = () => {
      consulted = true;
      remember();
      showFocus(false);
      $("fold").hidden = false;
      $("consult").closest(".panel").remove();
      $("fold").scrollIntoView({ block: "start" });
    };
  if ($("reveal"))
    $("reveal").onclick = () => {
      $("reveal").remove();
      $("answers").hidden = false;
      $("submit").hidden = false;
      revealed = true;
      remember();
      if (!restoring) buttons[0].focus();
    };
  if ($("hint"))
    $("hint").onclick = () => {
      if (busy && !restoring) return;
      $("tips").insertAdjacentHTML(
        "beforeend",
        `<p class="clue"><b>提示 ${hints + 1}</b>　${rich(unit.hints[hints])}</p>`,
      );
      hints++;
      remember();
      if (hints === unit.hints.length) $("hint").hidden = true;
      else $("hint").textContent = "再提示一步　＋";
    };
  try {
    // Hints survive returning to the same question, including a cleared choice.
    consulted = previous?.consulted === true;
    const count = Math.min(previous?.hints || 0, unit.hints.length);
    for (let i = 0; i < count; i++) $("hint").click();
    if (consulted)
      $("tips").insertAdjacentHTML(
        "beforeend",
        "<small>本次已查看讲解，答对后会再安排独立验证。</small>",
      );
  } catch {
    /* A private browser may block session storage. */
  }
  const levels = [...document.querySelectorAll("[data-level]")];
  levels.forEach(
    (b) =>
      (b.onclick = () => {
        if (busy && !restoring) return;
        confidence =
          confidence === b.dataset.level ? "unspecified" : b.dataset.level;
        remember();
        levels.forEach((x) =>
          x.setAttribute(
            "aria-pressed",
            String(x.dataset.level === confidence),
          ),
        );
      }),
  );
  buttons.forEach(
    (b) =>
      (b.onclick = () => {
        if (busy && !restoring) return;
        choice = Number(b.dataset.choice);
        remember();
        buttons.forEach((x) => x.setAttribute("aria-pressed", String(b === x)));
        $("submit").disabled = false;
      }),
  );
  if (revealed || Number.isInteger(previous?.choice)) $("reveal")?.click();
  if (Number.isInteger(previous?.choice) && buttons[previous.choice]) {
    buttons[previous.choice].click();
    $("restored").hidden = false;
  }
  levels.find((b) => b.dataset.level === previous?.confidence)?.click();
  restoring = false;
  $("clearChoice").onclick = () => {
    if (busy) return;
    choice = undefined;
    confidence = "unspecified";
    [...buttons, ...levels].forEach((b) =>
      b.setAttribute("aria-pressed", "false"),
    );
    $("submit").disabled = true;
    $("restored").hidden = true;
    remember();
  };
  $("submit").onclick = async () => {
    if (busy || choice == null) return;
    const req = seq;
    busy = true;
    $("submit").disabled = true;
    $("submit").textContent = "正在保存…";
    try {
      const reply = await api(state.id + "/answer", {
        unit: unit.id,
        event,
        revision: unit.revision,
        choice,
        hints,
        confidence,
        consulted,
        shown: unit.index,
        retry,
      });
      try {
        sessionStorage.removeItem(aidKey);
      } catch {}
      if (req !== seq) return;
      state = reply.state;
      unit = state.units.find((u) => u.id === unit.id);
      retry = null;
      lastStamp = null;
      history.replaceState(null, "", route(unit.id));
      render();
      completed(reply.result);
    } catch (err) {
      if (req !== seq) return;
      if (err.status === 400) {
        toast(err.message);
        await load();
      } else {
        toast("暂时无法确认保存结果。恢复连接后可重试。");
        $("submit").textContent = "重试保存";
        $("submit").disabled = false;
      }
    } finally {
      busy = false;
    }
  };
}
function plan() {
  const ids = state.queue,
    d = state.daily;
  const ordered = [
    ...ids.map((k) => state.units.find((u) => u.id === k)),
    ...state.units.filter((u) => !ids.includes(u.id)),
  ];
  const first = ordered[0];
  const unverified = state.units.filter((u) => u.retryIndices.length);
  const prompt =
    first && ids.length
      ? `<div class="upNext"><div><small>下一步 · ${esc(first.reason)}</small>
        <h2>${esc(first.title)}</h2></div>
        <a class="action solid" href="${route(first.id)}">继续学习 →</a></div>`
      : "";
  const reason = !ids.length
    ? d.deferred
      ? d.remaining
        ? "剩余时间不够放入下一节，今天可以先停在这里。"
        : "今天安排的时间已用完。未完成的题已保留，也可以手动选择单元继续。"
      : "本轮已完成，下次复习按日期安排。"
    : "按订正、到期、优先知识点的顺序安排。";
  return `<div class="over">REVIEW　 /　 ${state.today}</div><div class="spread"><h1>复习计划</h1>
    </div>
    <p>${esc(state.goal)}${state.deadline ? "　·　目标日期 " + esc(state.deadline) : ""}</p>
    <div class="dailyBox"><div class="spread"><h2>今日小结</h2><button class="border" id="adjust">调整今天的时间</button></div>
    <div class="figures"><div><b>${d.used} / ${d.limit}</b>预计已用（分钟）</div><div><b>${d.attempts}</b>作答次数</div><div><b>${d.independent}</b>无提示答对</div><div><b>${state.activeErrors.length}</b>原题待复做</div></div>
    <div class="timeTrack" aria-hidden="true"><i style="width:${Math.min(100, (100 * d.used) / Math.max(1, d.limit))}%"></i></div>
    <small>按作答单元的预计时长计算，同一天重复练习只算一次。新的一天恢复 ${state.minutes} 分钟预算。</small></div>
    ${prompt}
    ${
      unverified.length
        ? `<div class="verifyStrip"><span>还有 ${unverified.reduce((n, u) => n + u.retryIndices.length, 0)} 道选择题待独立完成</span>
    <a class="link" href="${route(unit.id, "errors")}">查看待练清单 →</a></div>`
        : ""
    }
    <div class="panel"><h2>${ids.length ? (d.planned ? `接下来 ${ids.length} 节 · 预计新增 ${d.planned} 分钟` : "可以再订正一次") : "下次从这里继续"}</h2>
    <p>${reason}</p>
    ${ordered
      .map(
        (
          u,
          i,
        ) => `<div class="detail line"><b class="order">${i < ids.length ? pad(i + 1) : "–"}</b><div><h3><a href="${route(u.id)}">${esc(u.title)} ↗</a></h3>
      <small>${u.minutes} 分钟 · ${u.due ? "复习日 " + u.due : esc(u.source)}${u.priority ? " · 优先" : ""}${i >= ids.length && ["待自测", "到期复习", "待订正"].includes(u.status) ? " · 暂缓" : ""}</small></div>${chip(u.status)}</div>`,
      )
      .join("")}</div>`;
}
function openAttempts() {
  // Keep the error visible after a hinted retry. Variants never clear the original.
  const open = new Map();
  for (const a of state.history) {
    const key = JSON.stringify(
      a.mode === "quiz"
        ? [a.unit, a.index]
        : [a.unit, a.question.trim(), a.source.trim()],
    );
    if (!a.correct) open.set(key, a);
    else if (
      !a.hints &&
      !a.consulted &&
      !["guess", "unsure"].includes(a.confidence)
    )
      open.delete(key);
    else if (!open.has(key)) open.set(key, a);
  }
  return new Set([...open.values()].map((a) => a.event));
}

function records(errors) {
  const active = openAttempts();
  const rows = errors
    ? state.history.filter((a) =>
        pendingOnly ? active.has(a.event) : !a.correct,
      )
    : [...state.history, ...state.notes];
  rows.sort((a, b) => b.at.localeCompare(a.at));
  const label = errors ? "错题和待验证题" : "作答和笔记";
  return `<div class="over">${errors ? "CORRECTIONS" : "HISTORY"}　 /　 ${rows.length}</div>
    <div class="spread"><h1>${tabs[tab]}</h1>
    ${errors ? `<div class="segmented"><button data-filter="open" aria-pressed="${pendingOnly}">待独立完成 · ${active.size}</button><button data-filter="all" aria-pressed="${!pendingOnly}">全部错题</button></div>` : ""}</div>
    <p>${errors ? "错题和借助提示、把握不足的题都在这里。独立答对原题后移出待办。" : "查看每次作答、图解追问和复述。阅读讲解不计入答对次数。"}</p>
    <div class="recordTools">
      <input id="recordSearch" type="search" placeholder="搜索题目、知识点、来源" aria-label="搜索${label}" value="${esc(filterState[tab])}">
      ${
        errors
          ? `<label class="attach"><input type="checkbox" id="sureOnly" ${filterState.confident ? "checked" : ""}>有把握却答错</label>`
          : `<select id="recordType" aria-label="记录类型">${[
              ["all", "全部记录"],
              ["attempt", "作答"],
              ["note", "笔记与追问"],
            ]
              .map(
                ([value, name]) =>
                  `<option value="${value}" ${filterState.type === value ? "selected" : ""}>${name}</option>`,
              )
              .join("")}</select>`
      }
      <small id="matches" role="status"></small>
    </div>
    <div class="panel" id="noRecords" hidden>${
      rows.length
        ? '没有符合条件的记录。<button class="link" id="clearSearch">清空筛选</button>'
        : (errors && pendingOnly
            ? "没有待独立完成的题。"
            : "这里还没有记录。") +
          '<a class="link" href="' +
          route(unit.id) +
          '">去学习 →</a>'
    }</div>
    ${rows
      .map((a) => {
        const u = state.units.find((x) => x.id === a.unit);
        const pending = !a.q && active.has(a.event);
        const stamp = a.day || new Date(a.at).toLocaleDateString("zh-CN");
        const tag = a.q
          ? a.id.startsWith("thought-")
            ? "我的思路"
            : a.retell
              ? "复述"
              : "追问"
          : !a.correct
            ? pending
              ? "待复做"
              : "历史错题"
            : pending
              ? "待独立验证"
              : a.hints || a.consulted
                ? "看过提示或讲解后答对"
                : ["guess", "unsure"].includes(a.confidence)
                  ? "把握不足时答对"
                  : "独立答对";
        const response = a.q
          ? "<p>" + esc(a.summary) + "</p>"
          : `<p>你的答案　${rich(a.answer)}${a.confidence === "sure" ? " · 有把握" : a.confidence === "guess" ? " · 猜的" : a.confidence === "unsure" ? " · 不太确定" : ""}${a.hints ? " · 已用提示 " + a.hints + " 条" : ""}${a.consulted ? " · 查过讲解" : ""}</p>`;
        const content = a.q
          ? response
          : `<details ${errors ? "" : "open"}><summary>查看作答与解析</summary>${response}<p>参考答案　${rich(a.expected)}　${rich(a.why)}</p></details><small>${esc(a.source)}</small>`;
        return `<article class="panel" data-type="${a.q ? "note" : "attempt"}" data-sure="${!a.correct && a.confidence === "sure"}">
        <div class="spread"><small>${esc(stamp)}　·　${esc(u.title)}</small>${chip(tag)}</div>
        <h3>${rich(a.question || a.q)}</h3>${content}
        <div class="spread line"><a class="link" href="${tutor(u)}${a.q ? "#q=" + encodeURIComponent(a.id) : ""}">回看图解 ↗</a>
        ${pending && a.mode === "quiz" ? `<a class="action solid" href="${route(u.id, "retry")}/${a.index}">${a.correct ? "独立验证" : "复做原题"} →</a>` : pending ? "<small>把原答和新解法交给 Codex 核对</small>" : `<a class="action border" href="${route(u.id, "recall")}">练习本节</a>`}</div></article>`;
      })
      .join("")}`;
}
function wireRecords() {
  const items = [...document.querySelectorAll("#room article")].map((el) => ({
    el,
    words: [
      el.querySelector("h3").textContent,
      el.dataset.type === "note" ? el.querySelector("p").textContent : "",
      ...[...el.querySelectorAll("small")].map((s) => s.textContent),
    ]
      .join(" ")
      .toLowerCase(),
  }));
  function filter() {
    filterState[tab] = $("recordSearch").value;
    if ($("recordType")) filterState.type = $("recordType").value;
    if ($("sureOnly")) filterState.confident = $("sureOnly").checked;
    const words = filterState[tab].trim().toLowerCase();
    let n = 0;
    for (const item of items) {
      const d = item.el.dataset;
      item.el.hidden =
        !item.words.includes(words) ||
        (tab === "errors"
          ? filterState.confident && d.sure !== "true"
          : filterState.type !== "all" && d.type !== filterState.type);
      if (!item.el.hidden) n++;
    }
    $("matches").textContent = n + " 条";
    $("noRecords").hidden = n > 0;
  }
  $("recordSearch").oninput = filter;
  ($("recordType") || $("sureOnly")).onchange = filter;
  if ($("clearSearch"))
    $("clearSearch").onclick = () => {
      $("recordSearch").value = "";
      if ($("recordType")) $("recordType").value = "all";
      if ($("sureOnly")) $("sureOnly").checked = false;
      filter();
      $("recordSearch").focus();
    };
  filter();
}
function adjust() {
  $("limit").value = state.daily.limit;
  $("timeNote").textContent =
    "今天已经作答的单元共计约 " +
    state.daily.used +
    " 分钟。修改只对今天生效，明天自动恢复 " +
    state.minutes +
    " 分钟。";
  $("timeDialog").showModal();
}
$("budget").onclick = adjust;
document
  .querySelectorAll("[data-limit]")
  .forEach((b) => (b.onclick = () => ($("limit").value = b.dataset.limit)));
$("apply").onclick = async () => {
  if (!$("limit").reportValidity()) return;
  try {
    await api(state.id + "/budget", { minutes: Number($("limit").value) });
    $("timeDialog").close();
    const target = route(unit.id, "plan");
    if (location.hash === target) load();
    else location.hash = target;
  } catch (err) {
    toast(err.message);
  }
};
function render() {
  cancelAnimationFrame(frame);
  frame = null;
  showFocus(focusMode);
  document
    .querySelectorAll("[data-tab]")
    .forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  $("trail").innerHTML =
    esc(state.title) +
    (state.demo ? "　" + chip("示例") : "") +
    "<span> /　" +
    tabs[tab] +
    "</span>";
  const n = state.units.filter((u) => u.status === "已答对").length;
  $("budget").hidden = false;
  $("budget").textContent = "今日还可安排 " + state.daily.remaining + " 分钟";
  $("budget").title = "按单元估算，点击调整今天的总预算";
  $("side").innerHTML =
    `<div class="tiny">已通过自测</div><b>${n}</b> / ${state.units.length} 节<div class="bar"><div style="width:${(100 * n) / state.units.length}%"></div></div><small>${state.queue.length ? "本轮待学 " + state.queue.length + " 节" : "本轮已结束"}</small>`;
  $("count").textContent = openAttempts().size || "";
  $("room").innerHTML =
    tab === "learn"
      ? room()
      : tab === "plan"
        ? plan()
        : records(tab === "errors");
  if (tab === "learn") practice();
  if ($("recordSearch")) wireRecords();
  const jump = document.querySelector(".verifyStrip a");
  if (jump)
    jump.onclick = () => {
      pendingOnly = true;
      filterState.errors = "";
      filterState.confident = false;
    };
  if ($("adjust")) $("adjust").onclick = adjust;
  document.querySelectorAll("[data-filter]").forEach(
    (b) =>
      (b.onclick = () => {
        pendingOnly = b.dataset.filter === "open";
        render();
      }),
  );
}
async function load() {
  $("syncNotice").hidden = true;
  const req = ++seq;
  try {
    const stamp = JSON.stringify(await api("changes"));
    const data = await api("courses");
    if (req !== seq) return;
    let [cid, uid, t, target] = location.hash.slice(1).split("/");
    const list = data.courses;
    ai = data.ai;
    if (window.setCourseAvailability) window.setCourseAvailability(ai);
    lastStamp = stamp;
    $("course").innerHTML = list
      .map(
        (c) =>
          `<option value="${c.id}">${esc(c.title)}${c.demo ? " · 示例" : ""}</option>`,
      )
      .join("");
    document.body.classList.toggle("welcome", !list.length);
    if (!list.length) {
      cancelAnimationFrame(frame);
      frame = null;
      state = unit = tab = null;
      showFocus(false);
      $("room").innerHTML =
        `<div class="introLogo"><img src="/assets/mark.svg" width="38" alt=""> StudyWeave <span>织学</span></div>
        <section class="intro">
        <div class="introCopy"><div class="over">动手试一题　/　机械原理</div>
        <h1>转一圈，<br>滑块往返几次？</h1>
        <p>拖动滑杆，观察滑块怎么走。再进示例课答题，看看明天需要复习什么。</p>
        <button id="start" class="solid">进入示例课 →</button></div>
        <div>${mechanism()}</div></section>
        <h2 class="newCourseTitle">用自己的资料开始</h2>
        <div class="startGrid">
        <button id="create"><b>粘贴问答 ↗</b><span>从表格复制三行，离线生成练习</span></button>
        <button id="aiStart"><b>Codex 编课 ↗</b><span>${ai ? "根据讲义和每天的时间生成短课" : "查看使用条件与编课示例"}</span></button>
        <button id="fileStart"><b>导入课程 ↗</b><span>打开本地课程 JSON，保存前先预览</span></button></div>
        <p class="privacyNote">作答保存在本机，示例与正式课程分开记录。</p>`;
      wireMotion();
      $("start").onclick = demo;
      $("create").onclick = () => openBuilder(true);
      $("aiStart").onclick = () => openBuilder(false);
      $("fileStart").onclick = () => {
        openBuilder(true);
        $("pickFile").click();
      };
      return;
    }
    if (!list.some((c) => c.id === cid)) cid = list[0].id;
    if (viewCourse !== cid) {
      viewCourse = cid;
      focusMode = false;
      filterState = { errors: "", log: "", type: "all", confident: false };
      pendingOnly = true;
    }
    $("course").value = cid;
    const next = await api(cid + "/state");
    if (req !== seq) return;
    state = next;
    unit =
      state.units.find((u) => u.id === uid) ||
      state.units.find((u) => u.id === state.queue[0]) ||
      state.units[0];
    tab =
      Object.hasOwn(tabs, t) && t !== "learn"
        ? t
        : !uid && !state.queue.length
          ? "plan"
          : "learn";

    if (tab !== "learn") focusMode = false;
    retry = null;
    if (t === "retry" && target !== undefined) {
      try {
        const item = await api(
          cid + "/retry?unit=" + unit.id + "&index=" + Number(target),
        );
        if (req !== seq) return;
        retry = item.index;
        unit = { ...unit, ...item };
      } catch (err) {
        toast(err.message);
        t = "recall";
      }
    }
    mode =
      tab === "learn" &&
      (retry !== null ||
        t === "recall" ||
        state.recallFirst ||
        ["到期复习", "待订正", "待独立验证", "原题待复做"].includes(
          unit.status,
        ))
        ? "recall"
        : "study";
    step = 0;
    history.replaceState(
      null,
      "",
      retry !== null
        ? route(unit.id, "retry") + "/" + retry
        : route(unit.id, quizMode() ? "recall" : tab),
    );
    render();
    if (!ai && tab === "learn")
      $("room").insertAdjacentHTML(
        "beforeend",
        '<p class="sub">本机暂未检测到 Codex CLI，仍可阅读、练习、查看已有图解。</p>',
      );
    window.scrollTo(0, 0);
  } catch (err) {
    if (req !== seq) return;
    if (!state) {
      $("room").innerHTML =
        '<div class="panel"><h2>暂时连不上学习台</h2><p>请确认本机服务已启动，再试一次。</p><button id="reload" class="solid">重新连接</button></div>';
      $("reload").onclick = load;
    } else toast(err.message);
  }
}
async function demo() {
  try {
    const { id } = await api("demo", {});
    $("help").close();
    location.hash = "#" + id;
  } catch (err) {
    toast(err.message);
  }
}
function openBuilder(local) {
  $("help").showModal();
  if (!$("setup").hidden && local !== undefined)
    $(local ? "localMode" : "aiMode").click();
  if (!$("setup").hidden) $("topic").focus();
}
$("add").onclick = () => openBuilder();
$("demo").onclick = demo;
$("copy").onclick = async () => {
  await navigator.clipboard.writeText($("prompt").textContent);
  $("copy").textContent = "已复制";
};
$("course").onchange = (e) => (location.hash = e.target.value);
document
  .querySelectorAll("[data-tab]")
  .forEach(
    (b) =>
      (b.onclick = () =>
        state
          ? (location.hash = route(unit.id, b.dataset.tab))
          : $("help").showModal()),
  );
$("download").onclick = () => {
  if (!state) return $("help").showModal();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(state, null, 2)], { type: "application/json" }),
  );
  a.download = state.id + "-" + state.today + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("syncNotice").onclick = load;
window.addEventListener("hashchange", load);
window.addEventListener("pageshow", (e) => {
  if (e.persisted) load();
});
async function sync() {
  if (document.hidden || busy) return;
  try {
    const stamp = JSON.stringify(await api("changes"));
    if (!busy && lastStamp && stamp !== lastStamp) {
      if (document.querySelector("dialog[open]")) return;
      if (
        document.querySelector(
          ".choice[aria-pressed=true], [data-level][aria-pressed=true], #tips .clue, #again",
        ) ||
        $("recordSearch") === document.activeElement
      ) {
        $("syncNotice").hidden = false;
        lastStamp = stamp;
        return;
      }
      await load();
    } else if (!busy) lastStamp = stamp;
  } catch {
    /* Reconnect when the local service is back. */
  }
}
document.addEventListener("visibilitychange", sync);
setInterval(sync, 3500);
load();
