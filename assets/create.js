"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const msg = (t) => ($("notice").textContent = t);
  let draft;
  async function send(path, body) {
    const res = await fetch("/api/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) throw Error(data.error || "请检查课程格式");
    return data;
  }
  function show(plan) {
    if (
      !plan?.title ||
      !Array.isArray(plan?.units) ||
      !plan.units.length ||
      !plan.units.every(
        (u) =>
          u?.title &&
          Array.isArray(u.quiz) &&
          u.quiz.length &&
          u.quiz.every((q) => q?.q && Array.isArray(q.choices)),
      )
    )
      throw Error("请导入包含 units 的课程 JSON，而非进度快照。");
    draft = plan;
    const pane = $("preview");
    pane.replaceChildren();
    function add(tag, t) {
      const el = document.createElement(tag);
      el.textContent = t;
      pane.append(el);
      return el;
    }
    add("h2", plan.title);
    add("p", plan.goal);
    add(
      "small",
      plan.units.length +
        " 节　·　每天 " +
        plan.minutes +
        " 分钟" +
        (plan.deadline ? "　·　" + plan.deadline : ""),
    );
    plan.units.forEach((u, i) => {
      add(
        "h3",
        i + 1 + "　" + u.title + " · " + u.minutes + " 分钟",
      ).className = "line";
      add("p", u.lesson);
      add(
        "small",
        u.quiz.length +
          " 道练习　·　" +
          u.source +
          (u.priority ? " · 优先" : ""),
      );
      const checks = add("details", "");
      const label = document.createElement("summary");
      label.textContent = "核对题目和参考答案（含解析）";
      checks.append(label);
      for (const [j, q] of u.quiz.entries()) {
        const row = document.createElement("p");
        row.textContent =
          j +
          1 +
          "　" +
          q.q +
          "　" +
          q.choices.join(" / ") +
          "　参考答案　" +
          (q.choices[q.key] ?? "未提供") +
          "。" +
          (q.why ?? "");
        checks.append(row);
      }
    });
    add("p", "请核对课程范围与出处。保存后可以通过学习台逐节练习。").className =
      "notice";
    const save = add("button", "保存并开始");
    save.id = "savePlan";
    save.className = "solid";
    save.onclick = async () => {
      save.disabled = true;
      try {
        const out = await send("import", draft);
        $("help").close();
        $("topic").value = $("material").value = $("exam").value = "";
        clearPreview();
        location.hash = out.id;
      } catch (e) {
        msg(e.message);
        save.disabled = false;
      }
    };
    add("button", "返回修改").onclick = clearPreview;
    pane.hidden = false;
    $("setup").hidden = true;
    msg("");
    $("help").scrollTop = 0;
  }
  function clearPreview() {
    draft = null;
    $("preview").hidden = true;
    $("preview").replaceChildren();
    $("setup").hidden = false;
    msg("");
  }
  $("pickFile").onclick = () => $("file").click();
  $("file").onchange = async () => {
    try {
      const f = $("file").files[0];
      if (!f) return;
      if (f.size > 1900000) throw Error("请导入小于 1.9 MB 的 JSON 课程。");
      show(JSON.parse(await f.text()));
    } catch (e) {
      msg(e instanceof SyntaxError ? "无法解析 JSON，请核对文件。" : e.message);
    } finally {
      $("file").value = "";
    }
  };
  $("generate").onclick = async () => {
    const title = $("topic").value.trim();
    if (!title) {
      $("topic").focus();
      return msg("先填写课程主题。");
    }
    if (!$("length").reportValidity()) return;
    const body = {
      title,
      minutes: Number($("length").value),
      deadline: $("exam").value,
      material: $("material").value.trim(),
    };
    const controls = [...$("setup").querySelectorAll("button,input,textarea")];
    controls.forEach((el) => (el.disabled = true));
    msg("正在编写分步讲解与练习。可以先关闭窗口，稍后再回来查看预览。");
    try {
      show((await send("generate", body)).plan);
    } catch (e) {
      msg(e.message);
    } finally {
      controls.forEach((el) => (el.disabled = false));
    }
  };
})();
