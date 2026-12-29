"""StudyWeave: one transactional local ledger shared by CLI and web."""

import json
import os
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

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
    if plan.get("deadline"):
        date.fromisoformat(text(plan["deadline"], 10))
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
        if prev == plan:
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
    return json.loads(r[0])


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


def state(db, cid, today=None):
    today = today or date.today()
    plan = course(db, cid)
    past = history(db, cid)
    log = notes(db, cid)
    latest = {a["unit"]: a for a in past}
    pending = []
    for i, u in enumerate(plan["units"]):
        key = u["id"]
        last = latest.get(key)
        count = sum(a["unit"] == key and a["mode"] == "quiz" for a in past)
        bank = u.pop("quiz")
        question = dict(bank[count % len(bank)])
        question.pop("key")
        question.pop("why")
        due = last["due"] if last else None
        if not last:
            status, rank = "待自测", 2
        elif not last["correct"]:
            status, rank = "待订正", 0
        elif due <= today.isoformat():
            status, rank = "到期复习", 1
        else:
            status, rank = "已答对", 3
        if rank < 3:
            pending.append((rank, due or "", i, key, u["minutes"]))
        u.update(
            status=status,
            due=due,
            question=question,
            revision=count,
            questions=sum(q["unit"] == key for q in log),
            last=last,
        )
    queue = []
    remaining = plan["minutes"]
    for _, _, _, key, minutes in sorted(pending):
        if queue and minutes > remaining:
            continue
        queue.append(key)
        remaining -= minutes
    return dict(
        plan,
        history=past,
        notes=log,
        queue=queue,
        today=today.isoformat(),
        demo=cid == DEMO,
    )


def record(db, cid, uid, event, *, choice=None, revision=None, manual=None, today=None):
    """Call within BEGIN IMMEDIATE. A retry of the same event never awards extra credit."""
    require(valid_id(event), "请提供稳定的作答编号")
    u = unit(db, cid, uid)
    old = db.execute(
        "SELECT detail,unit FROM attempts WHERE course=? AND event=?", (cid, event)
    ).fetchone()
    if old:
        prior = json.loads(old[0])
        require(
            old[1] == uid
            and (
                (
                    manual is None
                    and prior["mode"] == "quiz"
                    and prior.get("choice") == choice
                    and prior.get("revision") == revision
                )
                or (manual is not None and prior == manual_detail(manual))
            ),
            "作答编号已被另一条记录使用",
        )
        return prior
    if manual is not None:
        detail = manual_detail(manual)
    else:
        count = sum(a["unit"] == uid and a["mode"] == "quiz" for a in history(db, cid))
        require(type(revision) is int and revision == count, "题目已更新，请刷新后作答")
        q = u["quiz"][count % len(u["quiz"])]
        require(type(choice) is int and 0 <= choice < len(q["choices"]), "选项无效")
        detail = dict(
            mode="quiz",
            question=q["q"],
            choice=choice,
            revision=count,
            answer=q["choices"][choice],
            correct=choice == q["key"],
            expected=q["choices"][q["key"]],
            why=q["why"],
            source=u["source"],
        )
    d = today or date.today()
    prev = current(db, cid, uid)
    if detail["correct"]:
        streak = 1
        if prev and prev["correct"]:
            streak = prev["streak"] + int(prev["due"] <= d.isoformat())
        due = d + timedelta(days=(1, 3, 7, 14, 30)[min(streak - 1, 4)])
        if prev and prev["correct"] and prev["due"] > d.isoformat():
            due = date.fromisoformat(prev["due"])
    else:
        streak, due = 0, d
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
    return dict(
        mode="review",
        correct=e["correct"],
        **{
            k: text(e[k], 12000)
            for k in ("question", "answer", "expected", "why", "source")
        },
    )
