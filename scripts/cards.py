"""Build a local recall deck from paired notes without invoking a model."""

import random
import uuid
from datetime import date

import store as s


def preview(body):
    title = s.text(body["title"], 80)
    minutes = body.get("minutes", 10)
    s.require(type(minutes) is int and 1 <= minutes <= 180, "每天可安排 1–180 分钟")
    s.text(body.get("material"), 24000)
    material = body["material"]
    rows = []
    questions, answers = set(), set()
    for number, line in enumerate(material.splitlines(), 1):
        if not line.strip():
            continue
        prefix = f"第 {number} 行"
        separator = "\t" if "\t" in line else "｜" if "｜" in line else "|"
        parts = [x.strip() for x in line.split(separator)]
        s.require(len(parts) in (2, 3), prefix + "请填写 题目 | 答案 | 可选提示")
        q, answer = parts[:2]
        priority = q.startswith("*")
        if priority:
            q = q[1:].strip()
        hint = parts[2] if len(parts) == 3 else ""
        s.require(q and answer, prefix + "的题目和答案不能为空")
        s.require(
            len(q) <= 1000 and len(answer) <= 500 and len(hint) <= 350,
            prefix + "过长，请精简题目、答案或提示",
        )
        s.require(q.casefold() not in questions, prefix + "的题目已出现，请检查")
        questions.add(q.casefold())
        answers.add(answer.casefold())
        rows.append((q, answer, hint, priority, number))
    s.require(
        3 <= len(rows) <= 60, "请输入 3–60 行问答。每行一题，可以从表格复制两列。"
    )
    s.require(len(answers) >= 3, "至少需要三个不同的答案，才能组成单选题。")
    unique = {a.casefold(): a for _, a, *_ in rows}
    units = []
    for i, (q, answer, hint, priority, number) in enumerate(rows, 1):
        options = random.sample(
            [a for k, a in unique.items() if k != answer.casefold()], 2
        )
        options.insert(random.randrange(3), answer)
        units.append(
            dict(
                id=f"C{i:02d}",
                title=q if len(q) <= 46 else q[:45] + "…",
                minutes=min(2, minutes),
                priority=priority,
                source=f"本地笔记 · 第 {number} 行",
                lesson=q,
                steps=[
                    hint or "先用自己的话作答，再查看选项。",
                    "笔记中的答案为「" + answer + "」。",
                ],
                quiz=[
                    dict(
                        q=q,
                        choices=options,
                        key=options.index(answer),
                        why="你在笔记中给出的答案是「" + answer + "」。",
                        hints=[hint] if hint else [],
                    )
                ],
            )
        )
    plan = dict(
        id="cards-" + uuid.uuid4().hex[:12],
        title=title,
        goal=f"先回想，再用选项核对这 {len(rows)} 条笔记。",
        minutes=minutes,
        units=units,
        recallFirst=True,
    )
    if body.get("deadline"):
        when = date.fromisoformat(s.text(body["deadline"], 10))
        s.require(when >= date.today(), "目标日期不能早于今天")
        plan["deadline"] = when.isoformat()
    return s.validate(plan)
