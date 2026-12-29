"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const msg = (t) => {
    $("notice").textContent = t;
    if (t && $("help").open) $("notice").scrollIntoView({ block: "nearest" });
  };
  let draft,
    local = true,
    hasCLI = true,
    generating = false;
  function mode(offline) {
    local = offline;
    $("localMode").setAttribute("aria-pressed", String(local));
    $("aiMode").setAttribute("aria-pressed", String(!local));
    $("pairs").hidden = !local;
    $("assist").hidden = local;
    $("length").min = local ? 1 : 5;
    $("generate").textContent = local ? "预览练习　→" : "生成课程预览　→";
    $("generate").disabled = !local && !hasCLI;
    $("missingCli").hidden = hasCLI;
    msg("");
  }
  window.setCourseAvailability = (enabled) => {
    hasCLI = enabled;
    if (!generating && !draft) {
      $("missingCli").hidden = hasCLI;
      $("generate").disabled = !local && !hasCLI;
    }
  };
  $("localMode").onclick = () => mode(true);
  $("aiMode").onclick = () => mode(false);
  $("samplePairs").onclick = () => {
    if ($("pairsText").value.trim())
      return msg("请先清空输入框，避免覆盖你的笔记。");
    $("topic").value ||= "Python 列表切片";
    $("pairsText").value =
      "*[10,20,30,40][1:3] 的结果？ | [20, 30] | 留意右边界。\n[10,20,30,40][-2:] 的结果？ | [30, 40] | 从末尾倒数两个位置。\n[10,20,30,40][:2] 的结果？ | [10, 20] | 起点省略时从头开始。";
    msg("");
  };
  mode(true);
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
    const controls = add("div", "");
    controls.className = "previewControls";
    if (plan.recallFirst)
      add("p", "展开下方题目可核对干扰项。保存后默认先自测。");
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
      if (u.lesson !== u.title) add("p", u.lesson);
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
        $("topic").value =
          $("pairsText").value =
          $("material").value =
          $("exam").value =
            "";
        clearPreview();
        location.hash = out.id;
      } catch (e) {
        msg(e.message);
        $("notice").scrollIntoView({ block: "nearest" });
        save.disabled = false;
      }
    };
    const back = add("button", "返回修改");
    back.onclick = clearPreview;
    controls.append(save, back);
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
    if (!$("length").reportValidity() || !$("exam").reportValidity()) return;
    if (local && !$("pairsText").value.trim())
      return msg("粘贴至少三行问答，或点击填入示例试一试。");
    const body = {
      title,
      minutes: Number($("length").value),
      deadline: $("exam").value,
      material: local ? $("pairsText").value : $("material").value.trim(),
    };
    const controls = [...$("setup").querySelectorAll("button,input,textarea")];
    generating = true;
    controls.forEach((el) => (el.disabled = true));
    msg(
      local
        ? "正在整理本地练习。"
        : "正在编写分步讲解与练习。可以先关闭窗口，稍后再回来查看预览。",
    );
    try {
      show((await send(local ? "cards" : "generate", body)).plan);
    } catch (e) {
      msg(e.message);
    } finally {
      generating = false;
      controls.forEach((el) => (el.disabled = false));
    }
  };
})();
