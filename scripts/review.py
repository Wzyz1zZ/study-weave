"""Pure review rules. No model call, I/O, or wall clock in scheduling."""

from datetime import date, timedelta

INTERVALS = (1, 3, 7, 14, 30)
CONFIDENCE = ("unspecified", "guess", "unsure", "sure")


def independent(a):
    return bool(
        a["correct"]
        and a.get("confidence") not in ("guess", "unsure")
        and not a.get("hints", 0)
        and not a.get("consulted", False)
    )


def schedule(day, prev, detail, deadline=None):
    if not detail["correct"]:
        return 0, day
    if not independent(detail):
        return 0, day + timedelta(days=1)
    streak = 1
    if prev and independent(prev):
        prior = date.fromisoformat(prev["due"])
        if prior > day:
            return prev["streak"], prior
        streak = prev["streak"] + 1
    due = day + timedelta(days=INTERVALS[min(streak, len(INTERVALS)) - 1])
    if deadline:
        exam = date.fromisoformat(deadline)
        if day < exam:
            due = min(due, max(day + timedelta(days=1), exam - timedelta(days=1)))
    return streak, due


def quiz_index(a, size):
    return a.get("index", a["revision"] % size)


def item_key(a, size):
    if a["mode"] == "quiz":
        return ("quiz", quiz_index(a, size))
    return ("review", a["question"].strip(), a["source"].strip())


def assessment(a):
    result = (
        "独立答对" if independent(a) else "答对，待独立验证" if a["correct"] else "错误"
    )
    context = []
    if a.get("hints"):
        context.append(f"提示 {a['hints']} 次")
    if a.get("consulted"):
        context.append("查过讲解")
    if a.get("confidence") in ("guess", "unsure", "sure"):
        context.append(
            {"guess": "猜的", "unsure": "不确定", "sure": "有把握"}[a["confidence"]]
        )
    return " · ".join([result, *context])


def backlog(unit, rows):
    """An independent success clears only the exact question, never a sibling."""
    size = len(unit["quiz"])
    opened = {}
    for a in rows:
        key = item_key(a, size)
        if independent(a):
            opened.pop(key, None)
        elif not a["correct"] or key not in opened:
            opened[key] = a
    return opened


def next_question(unit, rows, day):
    bank = unit["quiz"]
    attempts = [a for a in rows if a["mode"] == "quiz"]
    count = len(attempts)
    pending = backlog(unit, rows)
    # After a night's break test an unresolved original before picking a variation.
    for key, entry in pending.items():
        if key[0] == "quiz" and entry["day"] < day.isoformat():
            return key[1], count
    return (
        (quiz_index(attempts[-1], len(bank)) + 1) % len(bank) if attempts else 0
    ), count


def build(plan, past, log, today, budget):
    day = today.isoformat()
    pending = []
    today_rows = [a for a in past if a["day"] == day]
    by_unit = {u["id"]: [] for u in plan["units"]}
    for a in past:
        by_unit[a["unit"]].append(a)
    charged = {a["unit"] for a in today_rows}
    used = sum(u["minutes"] for u in plan["units"] if u["id"] in charged)
    remaining = max(0, budget - used)
    outstanding = []
    for i, u in enumerate(plan["units"]):
        uid = u["id"]
        rows = by_unit[uid]
        for a in rows:
            if a["mode"] == "quiz":
                a.setdefault("index", quiz_index(a, len(u["quiz"])))
        last = rows[-1] if rows else None
        due = last["due"] if last else None
        opened = backlog(u, rows)
        for key, a in opened.items():
            if not a["correct"]:
                outstanding.append(a["event"])
        index, count = next_question(u, rows, today)
        bank = u.pop("quiz")
        q = bank[index]
        # Keep the correct choice and solution out of the ungraded item.
        question = {k: q[k] for k in ("q", "choices")}
        hints = q.get("hints", [])
        missed = [k[1] for k in opened if k[0] == "quiz"]
        if not last:
            status, rank = "待自测", 2
        elif not last["correct"]:
            status, rank = "待订正", 0
        elif due <= day:
            status, rank = (
                "到期复习",
                0 if any(not a["correct"] for a in opened.values()) else 1,
            )
        elif not independent(last):
            status, rank = "待独立验证", 3
        elif opened:
            status, rank = "原题待复做", 3
        else:
            status, rank = "已答对", 3
        # A same-day revisit stays possible without charging for the same unit twice.
        cost = 0 if uid in charged else u["minutes"]
        if rank < 3:
            pending.append(
                (rank, not u.get("priority", False), due or "", i, uid, cost)
            )
        written = next(
            (
                dict(q=a["question"], source=a["source"])
                for a in opened.values()
                if a["mode"] == "review" and (not a["correct"] or a["day"] < day)
            ),
            None,
        )
        u.update(
            writtenReview=written,
            status=status,
            due=due,
            revision=count,
            index=index,
            question=question,
            hints=hints,
            retryIndices=missed,
            questions=sum(q["unit"] == uid for q in log),
            last=last,
            reason=(
                "本节有错题"
                if rank == 0
                else "今天需要巩固"
                if rank == 1
                else "优先学习"
                if u.get("priority") and rank == 2
                else "新知识"
                if rank == 2
                else "本轮已练"
            ),
        )
    queue = []
    available = remaining
    for *_, uid, cost in sorted(pending):
        if remaining and cost <= available:
            available -= cost
            queue.append(uid)
    return dict(
        plan,
        history=past,
        notes=log,
        queue=queue,
        today=day,
        activeErrors=outstanding,
        daily=dict(
            limit=budget,
            used=used,
            remaining=remaining,
            planned=remaining - available,
            deferred=len(pending) - len(queue),
            attempts=len(today_rows),
            independent=sum(independent(a) for a in today_rows),
            wrong=sum(not a["correct"] for a in today_rows),
        ),
    )
