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
let messageTimer, lastStamp;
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
  if (!res.ok) throw Error(out.error || "请求失败，请刷新");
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
function review() {
  return `<section class="panel quiz" id="quiz"><div class="spread"><h2>随堂自测</h2><small>单选 · ${unit.id}</small></div>
  <h3>${rich(unit.question.q)}</h3>
  ${unit.question.choices.map((c, i) => `<button class="choice" aria-pressed="false" data-choice="${i}"><b>${String.fromCharCode(65 + i)}</b><span>${rich(c)}</span></button>`).join("")}
  <button class="solid" id="submit" disabled>提交答案</button></section>`;
}
function room() {
  const u = unit;
  return `<div class="over">LESSON　${pad(state.units.indexOf(u) + 1)} <span> / </span> ${pad(state.units.length)}　${chip(u.status)}</div>
  <div class="spread"><h1>${esc(u.title)}</h1><a class="action solid" href="${tutor(u)}">图解与追问　↗</a></div>
  <div class="sub">${esc(u.source)}　·　预计 ${u.minutes} 分钟</div>
  <div class="cols"><div><section class="panel"><div class="spread"><h2>${u.visual === "slider" ? "机构实验室" : "分步讲解"}</h2><small>${u.visual === "slider" ? "拖动角度，观察运动" : "按自己的节奏学习"}</small></div>
  <p>${rich(u.lesson)}</p>
  ${u.visual === "slider" ? mechanism() : safeGraphic(u.svg)}
  <div class="step" id="step"></div>
  <div class="spread"><button id="prev" class="border">← 上一步</button><small id="page"></small><button class="border" id="next">下一步 →</button></div>
  <div class="line spread"><small>${u.questions} 条问答与复述</small><a class="link" href="${tutor(u)}">选中追问或用自己的话复述 →</a></div>
  </section></div><div>${review()}
  <section class="panel"><div class="spread"><h2>课程目录</h2><small>${state.units.length} 节</small></div>${pathList()}</section></div></div>`;
}
function paintStep() {
  const total = unit.steps.length;
  $("step").innerHTML =
    "<b>" + pad(step + 1) + "</b><p>" + rich(unit.steps[step]) + "</p>";
  $("page").textContent = step + 1 + " / " + total;
  $("prev").disabled = !step;
  $("next").textContent = step + 1 === total ? "去自测 ↗" : "下一步 →";
}
function practice() {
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
      document.querySelector(".choice")?.focus();
      $("quiz").scrollIntoView({ block: "center" });
    }
  };
  let choice;
  const event = crypto.randomUUID();
  const buttons = [...document.querySelectorAll(".choice")];
  buttons.forEach(
    (b) =>
      (b.onclick = () => {
        if (busy) return;
        choice = Number(b.dataset.choice);
        buttons.forEach((x) => x.setAttribute("aria-pressed", String(b === x)));
        $("submit").disabled = false;
      }),
  );
  $("submit").onclick = async () => {
    if (busy || choice == null) return;
    const req = seq;
    busy = true;
    $("submit").disabled = true;
    try {
      const reply = await api(state.id + "/answer", {
        unit: unit.id,
        event,
        revision: unit.revision,
        choice,
      });
      if (req !== seq) return;
      const a = reply.result;
      state = reply.state;
      unit = state.units.find((u) => u.id === unit.id);
      const next = state.queue[0];
      lastStamp = null;
      render();
      $("quiz").innerHTML =
        `<div class="spread"><h2>${a.correct ? "答对了" : "已加入错题本"}</h2>${chip(unit.status)}</div>
        <div class="result ${a.correct ? "ok" : "miss"}"><b>你选了「${esc(a.answer)}」</b><p>${rich(a.why)}</p></div>
        <p>${a.correct ? "下次复习　" + unit.due : "订正已排在新课前。可先回看图解，再独立重试。"}</p>
        <a class="link" href="${tutor(unit)}${a.correct ? "" : "?review=1"}">${a.correct ? "去复述，验证理解" : "带着这道错题看图解"} →</a>
        <button class="solid" id="again">${!next ? "查看复习计划" : next === unit.id ? "再练一次" : "继续下一节"} →</button>`;
      $("again").onclick = () => {
        if (next === unit.id) load();
        else location.hash = route(next || unit.id, next ? "learn" : "plan");
      };
    } catch (err) {
      toast(err.message);
      if (req === seq) load();
    } finally {
      busy = false;
    }
  };
}
function plan() {
  const ids = state.queue;
  const ordered = [
    ...ids.map((k) => state.units.find((u) => u.id === k)),
    ...state.units.filter((u) => !ids.includes(u.id)),
  ];
  return `<div class="over">REVIEW　 /　 ${state.today}</div><h1>复习计划</h1>
  <p>${esc(state.goal)}</p><div class="panel"><h2>本轮 ${ids.length} 节 · 预计 ${ordered.slice(0, ids.length).reduce((n, u) => n + u.minutes, 0)} 分钟</h2>
  <p>每天计划 ${state.minutes} 分钟${state.deadline ? "，目标日期 " + esc(state.deadline) : ""}。先订正，再复习到期内容，最后安排新课。</p>
  ${ordered
    .map(
      (
        u,
        i,
      ) => `<div class="detail line"><b class="order">${i < ids.length ? pad(i + 1) : "–"}</b><div><h3><a href="${route(u.id)}">${esc(u.title)} ↗</a></h3>
  <small>${u.minutes} 分钟 · ${u.due ? "复习日 " + u.due : esc(u.source)}</small></div>${chip(u.status)}</div>`,
    )
    .join("")}</div>`;
}
function records(errors) {
  const rows = state.history.filter((a) => !errors || !a.correct);
  if (!errors) rows.push(...state.notes);
  return `<div class="over">${errors ? "CORRECTIONS" : "HISTORY"}　 /　 ${rows.length}</div><h1>${tabs[tab]}</h1>
  <p>${errors ? "保留每次原答与订正，复做后仍可回看。" : "图解、复述和真实作答汇集在这里。看过讲解不计入答对次数。"}</p>
  ${rows.length ? "" : '<div class="panel">这里还没有记录。<a class="link" href="' + route(unit.id) + '">去随堂自测 →</a></div>'}
  ${rows
    .sort((a, b) => b.at.localeCompare(a.at))
    .map((a) => {
      const u = state.units.find((x) => x.id === a.unit);
      return `<article class="panel"><div class="spread"><small>${esc(a.at.slice(0, 10))}　·　${esc(u.title)}</small>${chip(a.q ? (a.retell ? "复述" : "追问") : a.correct ? "已答对" : "曾答错")}</div>
    <h3>${rich(a.question || a.q)}</h3>
    ${a.q ? "<p>" + esc(a.summary) + "</p>" : "<p>你的答案：" + esc(a.answer) + "　参考答案：" + rich(a.expected) + "</p><p>" + rich(a.why) + "</p><small>" + esc(a.source) + "</small>"}
    <div class="spread line"><a class="link" href="${tutor(u)}">回看图解 ↗</a><a class="action border" href="${route(u.id)}">再练一次</a></div></article>`;
    })
    .join("")}`;
}
function render() {
  cancelAnimationFrame(frame);
  frame = null;
  document
    .querySelectorAll("[data-tab]")
    .forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  $("trail").innerHTML =
    esc(state.title) +
    (state.demo ? "　" + chip("示例") : "") +
    "<span> /　" +
    tabs[tab] +
    "</span>";
  const n = state.units.filter((u) => u.last?.correct).length;
  $("side").innerHTML =
    `<div class="tiny">最近一次答对</div><b>${n}</b> / ${state.units.length} 节<div class="bar"><div style="width:${(100 * n) / state.units.length}%"></div></div><small>${state.queue.length ? "本轮待学 " + state.queue.length + " 节" : "本轮已结束"}</small>`;
  $("count").textContent = state.history.filter((a) => !a.correct).length || "";
  $("room").innerHTML =
    tab === "learn"
      ? room()
      : tab === "plan"
        ? plan()
        : records(tab === "errors");
  if (tab === "learn") practice();
}
async function load() {
  const req = ++seq;
  try {
    const stamp = JSON.stringify(await api("changes"));
    const data = await api("courses");
    if (req !== seq) return;
    let [cid, uid, t] = location.hash.slice(1).split("/");
    const list = data.courses;
    ai = data.ai;
    lastStamp = stamp;
    $("course").innerHTML = list
      .map(
        (c) =>
          `<option value="${c.id}">${esc(c.title)}${c.demo ? " · 示例" : ""}</option>`,
      )
      .join("");
    if (!list.length) {
      $("trail").textContent = "织学　/　欢迎";
      $("room").innerHTML =
        '<div class="panel"><div class="over">STUDYWEAVE</div><h1>从第一道题开始。</h1><p>体验曲柄滑块实验，再答一道题，看看复习计划怎样变化。</p><button class="solid" id="start">打开示例课程 →</button> <button id="create">添加课程</button></div>';
      $("start").onclick = demo;
      $("create").onclick = () => $("help").showModal();
      return;
    }
    if (!list.some((c) => c.id === cid)) cid = list[0].id;
    $("course").value = cid;
    const next = await api(cid + "/state");
    if (req !== seq) return;
    state = next;
    unit =
      state.units.find((u) => u.id === uid) ||
      state.units.find((u) => u.id === state.queue[0]) ||
      state.units[0];
    tab = Object.hasOwn(tabs, t) ? t : "learn";
    step = 0;
    history.replaceState(null, "", route(unit.id, tab));
    render();
    if (!ai && tab === "learn")
      $("room").insertAdjacentHTML(
        "beforeend",
        '<p class="sub">本机暂未检测到 Codex CLI，仍可阅读、练习、查看已有图解。</p>',
      );
    window.scrollTo(0, 0);
  } catch (err) {
    toast(err.message);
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
$("add").onclick = () => $("help").showModal();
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
window.addEventListener("hashchange", load);
window.addEventListener("pageshow", (e) => {
  if (e.persisted) load();
});
async function sync() {
  if (document.hidden || busy) return;
  try {
    const stamp = JSON.stringify(await api("changes"));
    if (!busy && lastStamp && stamp !== lastStamp) {
      if (document.querySelector(".choice[aria-pressed=true]")) {
        toast("记录已更新，提交前请确认题目");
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
