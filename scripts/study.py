#!/usr/bin/env python3
"""StudyWeave CLI. Paths are relative to the caller; data lives outside the repository."""

import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from contextlib import closing
from datetime import datetime
from pathlib import Path

import store as s
import web


def read(file):
    return json.loads(Path(file).read_text(encoding="utf8"))


def open_page(path, no_browser):
    def up():
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with client.open(web.URL + "/health", timeout=0.8) as response:
                data = json.load(response)
                if (
                    data.get("service") == "study-weave"
                    and data.get("workspace") != web.home_id()
                ):
                    raise RuntimeError("端口上是另一份学习库，请切换 STUDY_WEAVE_PORT")
                return data.get("service") == "study-weave"
        except (OSError, ValueError, KeyError):
            return False

    if not up():
        with (s.HOME / "server.log").open("ab") as log:
            p = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "serve"],
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                start_new_session=True,
            )
        for _ in range(70):
            time.sleep(0.1)
            if up():
                break
            if p.poll() is not None:
                raise ValueError(
                    f"无法启动，检查 {s.HOME}/server.log 或设置 STUDY_WEAVE_PORT"
                )
        else:
            raise ValueError("服务启动超时")
    url = web.URL + path
    if not no_browser:
        webbrowser.open(url)
    return url


def import_vibe(db, cid, uid, folder):
    """Copy questions and thread references. Do not import project paths or scores."""
    import hashlib

    folder = Path(folder)
    meta = read(folder / "topic.json")
    prefix = "v" + hashlib.sha256(str(meta["slug"]).encode()).hexdigest()[:10]

    def ident(value):
        return prefix + "-" + hashlib.sha256(str(value).encode()).hexdigest()[:20]

    n = 0
    for path in sorted((folder / "data/qa").glob("*.json")):
        obj = read(path)
        obj = {
            k: obj[k]
            for k in (
                "id",
                "at",
                "q",
                "thread",
                "anchor",
                "retell",
                "blocks",
                "marks",
                "color",
            )
            if k in obj
        }
        for key in ("id", "thread"):
            if obj.get(key):
                obj[key] = ident(obj[key])
        for key in ("anchor", "retell"):
            if obj.get(key):
                obj[key]["qa"] = ident(obj[key]["qa"])
        n += s.put_doc(db, cid, uid, obj, imported=True)
    return {"imported": n}


def export(db, cid, folder):
    root = Path(folder).resolve()
    plan = s.course(db, cid)
    state = s.state(db, cid)
    docs = [dict(unit=u, doc=d) for u, d in s.journal(db, cid)]
    root.mkdir(parents=True, exist_ok=False)
    src = root / "源文件"
    src.mkdir()
    (src / "学习快照.json").write_text(
        json.dumps(
            dict(course=plan, attempts=state["history"], docs=docs),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf8",
    )
    label = "【示例练习】" if state["demo"] else ""
    tasks = [
        label + state["title"],
        state["goal"],
        f"每日预算 {state['minutes']} 分钟",
        "本轮优先顺序 " + " → ".join(state["queue"]),
    ]
    knowledge = []
    lesson = []
    quiz = []
    keys = []
    entries = {u["id"]: (u, raw) for u, raw in zip(state["units"], plan["units"])}
    for u in state["units"]:
        title = u["id"] + " " + u["title"]
        tasks.append(
            f"- {title} · {u['minutes']} 分钟 · {u['status']} · {u['due'] or '尚未作答'}"
        )
        knowledge.extend(
            [
                "## " + title,
                u["lesson"],
                "依据　" + u["source"],
                "检查　" + u["question"]["q"],
            ]
        )
    for i, key in enumerate(state["queue"], 1):
        u, raw = entries[key]
        title = u["id"] + " " + u["title"]
        lesson.extend([f"## 单元 {i}　{title}", u["lesson"], *u["steps"]])
        q = raw["quiz"][u["revision"] % len(raw["quiz"])]
        quiz.extend(
            [
                f"**A{i}.** " + q["q"],
                *[f"{chr(65 + j)}. {v}" for j, v in enumerate(q["choices"])],
                "<!-- space -->",
            ]
        )
        keys.append(f"A{i}　" + q["choices"][q["key"]] + "。" + q["why"])
    errors = []
    logs = {}
    count = 0
    for a in state["history"]:
        logs.setdefault(a["day"], []).append(
            f"- {a['day']} · {a['unit']} · {a['question']}　作答：{a['answer']}　{'正确' if a['correct'] else '错误'}　{a['why']}"
        )
        if not a["correct"]:
            count += 1
            errors.extend(
                [
                    f"## 错题 {count}　{a['unit']}",
                    a["question"],
                    "来源：" + a["source"],
                    "原答：" + a["answer"],
                    "订正：" + a["expected"],
                    "解析：" + a["why"],
                ]
            )
    for item in state["notes"]:
        try:
            day = (
                datetime.fromisoformat(item["at"].replace("Z", "+00:00"))
                .astimezone()
                .date()
                .isoformat()
            )
        except (ValueError, AttributeError):
            day = "日期未知"
        logs.setdefault(day, []).extend(
            ["### " + item["unit"] + " " + item["q"], item["summary"]]
        )
    daily = root / "每日学习" / state["today"] / "源文件"

    for dest, name, lines in [
        (src, "备考计划", tasks),
        (src, "知识清单", knowledge),
        (src, "错题本", errors),
        *(
            (root / "每日学习" / day / "源文件", "学习记录", log)
            for day, log in logs.items()
        ),
        (
            daily,
            "本轮练习",
            lesson + ["## 独立练习", *quiz, "## 答案与解析", *keys] if quiz else [],
        ),
    ]:
        if lines:
            dest.mkdir(parents=True, exist_ok=True)
            (dest / (name + ".md")).write_text(
                "\n\n".join([f"# {label}{name}", *lines]) + "\n", encoding="utf8"
            )
    return {"folder": str(root), "errors": count, "questions": len(docs)}


def main():
    parser = argparse.ArgumentParser(description="StudyWeave · 织学")
    subs = parser.add_subparsers(dest="command", required=True)
    for name, args in {
        "serve": "",
        "list": "",
        "doctor": "",
        "demo": "",
        "load": "file",
        "extend": "file",
        "status": "course",
        "answer": "course unit revision choice event",
        "grade": "course unit event file",
        "note": "course unit file",
        "import-vibe": "course unit folder",
        "export": "course folder",
        "open": "",
    }.items():
        sub = subs.add_parser(name)
        for arg in args.split():
            sub.add_argument(arg)
        if name in ("demo", "open"):
            sub.add_argument("--no-browser", action="store_true")
        if name == "export":
            sub.add_argument("--pdf", action="store_true")
        if name == "open":
            sub.add_argument("course", nargs="?")
            sub.add_argument("unit", nargs="?")
            sub.add_argument("--tutor", action="store_true")
    a = parser.parse_args()
    cmd = a.command
    with closing(s.connect()) as db:
        s.setup(db)
        if cmd == "serve":
            return web.serve()
        if cmd == "doctor":
            from importlib.util import find_spec

            return {
                "python": sys.version.split()[0],
                "home": str(s.HOME),
                "codex": web.cli(),
                "xelatex": shutil.which("xelatex"),
                "Pillow": bool(find_spec("PIL")),
            }
        if cmd == "open":
            path = "/"
            if a.course:
                state = s.state(db, a.course)
                uid = a.unit or (state["queue"] or [state["units"][0]["id"]])[0]
                s.unit(db, a.course, uid)
                path = f"/t/{a.course}/{uid}/" if a.tutor else f"/#{a.course}/{uid}"
            return open_page(path, a.no_browser)
        with db:
            db.execute(
                "BEGIN" if cmd in ("list", "status", "export") else "BEGIN IMMEDIATE"
            )
            if cmd == "list":
                return s.courses(db)
            if cmd == "status":
                return s.state(db, a.course)
            if cmd == "export":
                data = export(db, a.course, a.folder)
                db.commit()
                if a.pdf:
                    from print_snapshot import print_snapshot

                    data["pdfs"] = print_snapshot(data["folder"])
                return data
            if cmd in ("load", "extend"):
                return s.save_plan(db, read(a.file), extend=cmd == "extend")
            if cmd == "answer":
                return s.record(
                    db,
                    a.course,
                    a.unit,
                    a.event,
                    revision=int(a.revision),
                    choice=int(a.choice),
                )
            if cmd == "grade":
                return s.record(db, a.course, a.unit, a.event, manual=read(a.file))
            if cmd == "note":
                return s.put_doc(db, a.course, a.unit, read(a.file))
            if cmd == "import-vibe":
                return import_vibe(db, a.course, a.unit, a.folder)
            if cmd == "demo":
                s.save_plan(db, s.demo())
        if cmd == "demo":
            return open_page("/#" + s.DEMO, a.no_browser)


if __name__ == "__main__":
    try:
        obj = main()
        if obj is not None:
            print(
                obj
                if isinstance(obj, str)
                else json.dumps(obj, ensure_ascii=False, indent=2)
            )
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        sys.exit(f"StudyWeave · {exc}")
