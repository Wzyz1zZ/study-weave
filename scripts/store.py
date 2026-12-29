"""StudyWeave: one transactional local ledger shared by CLI and web."""

import json
import os
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import review

BASE = Path(__file__).resolve().parents[1]
HOME = (
    Path(os.environ.get("STUDY_WEAVE_HOME") or Path.home() / ".study-weave")
    .expanduser()
    .resolve()
)
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}")
DEMO = "slider-lab"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def dump(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def valid_id(s):
    return isinstance(s, str) and ID.fullmatch(s)


def text(value, limit=4000):
    require(
        isinstance(value, str) and 0 < len(value.strip()) <= limit,
        f"请提供 1–{limit} 字的文本",
    )
    return value.strip()


def validate(plan):
    require(isinstance(plan, dict) and valid_id(plan.get("id")), "课程编号格式有误")
    text(plan["title"], 100)
    text(plan["goal"])
    require(type(plan.get("recallFirst", False)) is bool, "先自测标记需要布尔值")
    if plan.get("deadline") not in (None, ""):
        when = text(plan["deadline"], 10)
        require(
            date.fromisoformat(when).isoformat() == plan["deadline"],
            "日期格式请用 YYYY-MM-DD",
        )
    units = plan["units"]
    require(isinstance(units, list) and 1 <= len(units) <= 200, "需要 1–200 个单元")
    ids = set()
    for entry in [plan, *units]:
        require(
            isinstance(entry, dict)
            and type(entry["minutes"]) is int
            and 1 <= entry["minutes"] <= 1440,
            "时长须为整数分钟",
        )
    for u in units:
        require(valid_id(u.get("id")) and u["id"] not in ids, "知识点编号无效或重复")
        ids.add(u["id"])
        require(type(u.get("priority", False)) is bool, "优先标记须为布尔值")
        text(u["title"], 120)
        text(u["source"], 500)
        text(u["lesson"], 20000)
        require(
            isinstance(u["steps"], list) and 1 <= len(u["steps"]) <= 12, "需要分步讲解"
        )
        for step in u["steps"]:
            text(step)
        if "svg" in u:
            text(u["svg"], 50000)
        require(isinstance(u["quiz"], list) and 1 <= len(u["quiz"]) <= 30, "需要自测题")
        for q in u["quiz"]:
            require(isinstance(q, dict), "题目格式无效")
            text(q["q"])
            text(q["why"])
            hints = q.get("hints", [])
            require(isinstance(hints, list) and len(hints) <= 3, "最多提供三条提示")
            for h in hints:
                text(h, 350)
            choices = q["choices"]
            require(
                isinstance(choices, list) and 2 <= len(choices) <= 8,
                "请提供 2–8 个选项",
            )
            require(
                len(set(text(x, 1000) for x in choices)) == len(choices), "选项重复"
            )
            require(
                type(q["key"]) is int and 0 <= q["key"] < len(choices), "答案下标无效"
            )
    return plan


def connect():
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(HOME / "learning.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def setup(db):
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS courses(
      id TEXT PRIMARY KEY, plan TEXT NOT NULL, updated TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS attempts(
      seq INTEGER PRIMARY KEY, course TEXT REFERENCES courses(id), unit TEXT,
      event TEXT NOT NULL, at TEXT, day TEXT, due TEXT, streak INTEGER, detail TEXT,
      UNIQUE(course,event));
    CREATE INDEX IF NOT EXISTS history ON attempts(course,unit,seq);
    CREATE TABLE IF NOT EXISTS budgets(
      course TEXT REFERENCES courses(id), day TEXT, minutes INTEGER NOT NULL,
      PRIMARY KEY(course,day));
    CREATE TABLE IF NOT EXISTS docs(
      course TEXT REFERENCES courses(id), unit TEXT, id TEXT, modified TEXT, body TEXT,
      deleted INTEGER DEFAULT 0, PRIMARY KEY(course,unit,id));
    """)
    db.commit()


def save_plan(db, plan, *, extend=False):
    validate(plan)
    cid = plan["id"]
    old = db.execute("SELECT plan FROM courses WHERE id=?", (cid,)).fetchone()
    if old:
        prev = json.loads(old[0])
        if prev == plan or (cid == DEMO and plan == demo()):
            return cid
        require(extend, "课程已存在，请换编号或用 extend 追加新单元")
        require(cid != DEMO, "示例课程只用于体验")
        prior = {u["id"]: u for u in prev["units"]}
        for u in plan["units"]:
            require(
                u["id"] not in prior or u == prior[u["id"]],
                "不能覆盖已有单元，请用新编号",
            )
            prior[u["id"]] = u
        plan = validate({**prev, **plan, "units": list(prior.values())})
    elif cid == DEMO:
        require(plan == demo(), "示例编号保留")
    db.execute(
        "INSERT INTO courses VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET plan=excluded.plan,updated=excluded.updated",
        (cid, dump(plan), now()),
    )
    return cid


def demo():
    return json.loads((BASE / "examples/mechanics.json").read_text(encoding="utf8"))


def courses(db):
    return [
        {
            "id": r["id"],
            "title": json.loads(r["plan"])["title"],
            "demo": r["id"] == DEMO,
        }
        for r in db.execute("SELECT * FROM courses ORDER BY updated DESC")
    ]


def course(db, cid):
    r = db.execute("SELECT plan FROM courses WHERE id=?", (cid,)).fetchone()
    require(r, "找不到这门课")
    plan = json.loads(r[0])
    # Preserve installed demo attempts while adding hints to matching questions.
    if cid == DEMO:
        hints = {q["q"]: q.get("hints", []) for u in demo()["units"] for q in u["quiz"]}
        for u in plan["units"]:
            for q in u["quiz"]:
                q.setdefault("hints", hints.get(q["q"], []))
    return plan


def unit(db, cid, uid):
    for u in course(db, cid)["units"]:
        if u["id"] == uid:
            return u
    raise ValueError("知识点不存在")


def history(db, cid):
    return [
        dict(
            json.loads(r["detail"]),
            at=r["at"],
            day=r["day"],
            due=r["due"],
            unit=r["unit"],
            streak=r["streak"],
            event=r["event"],
        )
        for r in db.execute(
            "SELECT * FROM attempts WHERE course=? ORDER BY seq", (cid,)
        )
    ]


def journal(db, cid, uid=None):
    result = []
    for r in db.execute(
        "SELECT * FROM docs WHERE course=? AND deleted=0 ORDER BY modified", (cid,)
    ):
        if uid is None or r["unit"] == uid:
            result.append((r["unit"], json.loads(r["body"])))
    return result


def notes(db, cid):
    return [
        dict(
            unit=k,
            id=q["id"],
            q=q["q"],
            at=q.get("at", ""),
            retell=bool(q.get("retell")),
            summary=" ".join(
                str(b.get("md") or b.get("alt") or "")
                for b in q.get("blocks", [])
                if isinstance(b, dict)
            )[:900],
        )
        for k, q in journal(db, cid)
        if q["id"] != "intro"
    ]


def put_doc(db, cid, uid, doc, *, imported=False):
    unit(db, cid, uid)
    require(
        isinstance(doc, dict)
        and valid_id(doc.get("id"))
        and isinstance(doc.get("blocks"), list),
        "问答记录格式无效",
    )
    text(doc["q"], 50000)
    if not doc.get("at"):
        doc["at"] = now()
    text(doc["at"], 60)
    require(all(isinstance(b, dict) for b in doc["blocks"]), "段落格式无效")
    sql = "INSERT INTO docs VALUES(?,?,?,?,?,0) ON CONFLICT(course,unit,id) DO "
    sql += (
        "NOTHING"
        if imported
        else "UPDATE SET modified=excluded.modified,body=excluded.body,deleted=0"
    )
    n = db.execute(sql, (cid, uid, doc["id"], now(), dump(doc))).rowcount
    if n:
        touch(db, cid)
    return n


def touch(db, cid):
    db.execute("UPDATE courses SET updated=? WHERE id=?", (now(), cid))


def current(db, cid, uid):
    row = db.execute(
        "SELECT * FROM attempts WHERE course=? AND unit=? ORDER BY seq DESC LIMIT 1",
        (cid, uid),
    ).fetchone()
    if not row:
        return None
    return dict(
        json.loads(row["detail"]), streak=row["streak"], day=row["day"], due=row["due"]
    )


def retry_item(db, cid, uid, index):
    u = unit(db, cid, uid)
    rows = [a for a in history(db, cid) if a["unit"] == uid]
    require(
        type(index) is int and ("quiz", index) in review.backlog(u, rows),
        "原题已完成或不存在",
    )
    q = u["quiz"][index]
    return dict(
        question=dict(q=q["q"], choices=q["choices"]),
        index=index,
        hints=q.get("hints", []),
        revision=sum(a["mode"] == "quiz" for a in rows),
    )


def set_budget(db, cid, minutes, today=None):
    course(db, cid)
    require(
        type(minutes) is int and 0 <= minutes <= 1440, "今天的时长请填 0 至 1440 分钟"
    )
    db.execute(
        "INSERT INTO budgets VALUES(?,?,?) ON CONFLICT(course,day) DO UPDATE SET minutes=excluded.minutes",
        (cid, (today or date.today()).isoformat(), minutes),
    )
    touch(db, cid)
    return state(db, cid, today)


def state(db, cid, today=None):
    today = today or date.today()
    plan = course(db, cid)
    limit = db.execute(
        "SELECT minutes FROM budgets WHERE course=? AND day=?", (cid, today.isoformat())
    ).fetchone()
    return dict(
        review.build(
            plan,
            history(db, cid),
            notes(db, cid),
            today,
            limit[0] if limit else plan["minutes"],
        ),
        demo=cid == DEMO,
    )


def record(
    db,
    cid,
    uid,
    event,
    *,
    choice=None,
    revision=None,
    manual=None,
    today=None,
    confidence="unspecified",
    hints=0,
    consulted=False,
    retry=None,
    shown=None,
):
    """Call within BEGIN IMMEDIATE. Replays must match both the item and evidence."""
    require(valid_id(event), "请提供稳定的作答编号")
    u = unit(db, cid, uid)
    d = today or date.today()
    require(
        confidence in review.CONFIDENCE
        and type(hints) is int
        and hints >= 0
        and type(consulted) is bool,
        "请检查作答方式",
    )
    old = db.execute(
        "SELECT detail,unit FROM attempts WHERE course=? AND event=?", (cid, event)
    ).fetchone()
    if old:
        prior = json.loads(old[0])
        same = old[1] == uid
        if manual is not None:
            same = same and prior == manual_detail(manual)
        else:
            same = (
                same
                and prior["mode"] == "quiz"
                and prior["choice"] == choice
                and prior["revision"] == revision
                and prior.get("confidence", "unspecified") == confidence
                and prior.get("hints", 0) == hints
                and prior.get("consulted", False) == consulted
                and prior.get("retry") == retry
                and (shown is None or prior.get("index") == shown)
            )
        require(same, "作答编号已被另一条记录使用")
        return prior
    rows = [a for a in history(db, cid) if a["unit"] == uid]
    if manual is not None:
        detail = manual_detail(manual)
    else:
        index, count = review.next_question(u, rows, d)
        require(type(revision) is int and revision == count, "题目已更新，请刷新后作答")
        if retry is not None:
            require(
                type(retry) is int and ("quiz", retry) in review.backlog(u, rows),
                "这道题已更新，请重新打开错题本",
            )
            index = retry
        require(
            shown is None or (type(shown) is int and shown == index),
            "题目已更新，请刷新后作答",
        )
        q = u["quiz"][index]
        require(hints <= len(q.get("hints", [])), "提示条数无效")
        require(type(choice) is int and 0 <= choice < len(q["choices"]), "选项无效")
        detail = dict(
            mode="quiz",
            question=q["q"],
            choice=choice,
            revision=count,
            index=index,
            retry=retry,
            confidence=confidence,
            hints=hints,
            consulted=consulted,
            answer=q["choices"][choice],
            correct=choice == q["key"],
            expected=q["choices"][q["key"]],
            why=q["why"],
            source=u["source"],
        )
    prev = rows[-1] if rows else None
    streak, due = review.schedule(d, prev, detail, course(db, cid).get("deadline"))
    pending = review.backlog(u, rows + [dict(detail, day=d.isoformat())])
    if pending and detail["correct"]:
        due = min(due, d + timedelta(days=1))
        streak = min(streak, 1)
    db.execute(
        "INSERT INTO attempts(course,unit,event,at,day,due,streak,detail) VALUES(?,?,?,?,?,?,?,?)",
        (cid, uid, event, now(), d.isoformat(), due.isoformat(), streak, dump(detail)),
    )
    touch(db, cid)
    return detail


def manual_detail(e):
    require(
        isinstance(e, dict)
        and e.get("real") is True
        and type(e.get("correct")) is bool,
        "仅接受已核对的真实作答，模拟题不能写入进度",
    )
    evidence = {k: e[k] for k in ("confidence", "consulted") if k in e}
    require(
        evidence.get("confidence", "unspecified") in review.CONFIDENCE
        and type(evidence.get("consulted", False)) is bool,
        "请检查作答方式",
    )
    return dict(
        mode="review",
        **evidence,
        correct=e["correct"],
        **{
            k: text(e[k], 12000)
            for k in ("question", "answer", "expected", "why", "source")
        },
    )
