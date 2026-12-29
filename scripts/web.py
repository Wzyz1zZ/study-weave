"""Loopback-only study room. No external server or database required."""

import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import threading
import uuid
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer
from urllib.parse import parse_qs, urlsplit

import cards
import store as s

ASSETS = s.BASE / "assets"
API_VERSION = 3
PORT = int(os.getenv("STUDY_WEAVE_PORT", "4189"))
ADDR = f"127.0.0.1:{PORT}"
URL = "http://" + ADDR
LIMIT = 2_000_000
slots = threading.BoundedSemaphore(2)


def home_id():
    return hashlib.sha256(str(s.HOME).encode()).hexdigest()[:24]


def cli():
    mac = Path("/Applications/Codex.app/Contents/Resources/codex")
    return os.environ.get("STUDY_WEAVE_CODEX") or (
        str(mac) if mac.is_file() else shutil.which("codex")
    )


def topic(db, cid, uid):
    u = s.unit(db, cid, uid)
    c = s.course(db, cid)
    past = [a for a in s.history(db, cid) if a["unit"] == uid][-3:]
    return dict(
        title=u["title"],
        slug=cid + ":" + uid,
        scope=c["goal"],
        learner="结合已记录的作答，逐步引导我推理。",
        brief=s.dump(
            dict(
                course=c["title"],
                lesson=u["lesson"],
                steps=u["steps"],
                source=u["source"],
                attempts=past,
            )
        ),
        aiAvailable=bool(cli()),
        starters=[
            "请用分步图解讲清这个知识点。",
            "我容易在哪一步出错？请结合我的作答分析。",
            "给一道变式题，先不要透露答案。",
        ],
    )


def tutor(db, cid, uid):
    t = topic(db, cid, uid)
    values = {
        "TITLE": html.escape(t["title"]),
        "TOPIC_JSON": s.dump(t),
        "SPEC_JSON": s.dump(
            (s.BASE / "references/answer-spec.md").read_text(encoding="utf8")
        ),
    }
    template = (ASSETS / "tutor.html").read_text(encoding="utf8")
    return re.sub(
        r"__(TITLE|TOPIC_JSON|SPEC_JSON)__",
        lambda m: values[m[1]].replace("<", r"\u003c"),
        template,
    )


def answer(prompt, *, planning=False):
    exe = cli()
    if not exe:
        return {"error": "no_cli"}
    if not slots.acquire(False):
        return {"error": "rate_limited"}
    try:
        args = [
            exe,
            "exec",
            "--ignore-user-config",
            "--skip-git-repo-check",
            "--ephemeral",
            "--sandbox",
            "read-only",
            "--disable",
            "shell_tool",
            "--disable",
            "unified_exec",
            "--disable",
            "apps",
            "--disable",
            "plugins",
            "-c",
            'web_search="disabled"',
            "--json",
            "-",
        ]
        p = subprocess.run(
            args,
            input=(
                "按要求生成单个 JSON 对象，不调用工具，不联网。\n"
                if planning
                else "只回答课程问题。不要执行命令、访问文件或联网查资料。严格按格式输出 JSON 行。\n"
            )
            + prompt,
            text=True,
            encoding="utf8",
            errors="replace",
            capture_output=True,
            timeout=240,
            cwd=s.HOME,
        )
        msg = ""
        for line in p.stdout.splitlines():
            try:
                evt = json.loads(line)
            except ValueError:
                continue
            if (
                evt.get("type") == "item.completed"
                and evt["item"].get("type") == "agent_message"
            ):
                msg = evt["item"]["text"]
        if not p.returncode and msg.strip():
            return {"done": True, "text": msg}
        if re.search(r"401|log.?in|unauthorized", p.stderr, re.I):
            return {"error": "session_expired"}
        return {"error": "upstream_error"}
    except subprocess.TimeoutExpired:
        return {"error": "network"}
    except OSError:
        return {"error": "no_cli"}
    finally:
        slots.release()


def create_plan(body):
    title = s.text(body["title"], 80)
    minutes = body.get("minutes", 25)
    s.require(type(minutes) is int and 5 <= minutes <= 180, "每日时间须为 5–180 分钟")
    deadline = body.get("deadline")
    if deadline:
        s.require(
            s.date.fromisoformat(s.text(deadline, 10)) >= s.date.today(),
            "考试日期不能早于今天",
        )
    material = body.get("material", "")
    s.require(isinstance(material, str) and len(material) <= 8000, "材料最多 8000 字")
    prompt = (s.BASE / "references/create-course.md").read_text(encoding="utf8")
    result = answer(
        prompt + "\n" + s.dump(dict(title=title, minutes=minutes, material=material)),
        planning=True,
    )
    s.require(
        "text" in result, "建课没有完成，请检查 Codex CLI 登录与网络，或使用本地导入。"
    )
    raw = (
        result["text"]
        .strip()
        .removeprefix("```json")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
    )
    try:
        plan = json.loads(raw)
        s.require(
            isinstance(plan, dict)
            and isinstance(plan["units"], list)
            and 1 <= len(plan["units"]) <= 3,
            "无有效单元",
        )
        plan = dict(
            id="course-" + uuid.uuid4().hex[:12],
            title=title,
            minutes=minutes,
            goal=plan["goal"],
            units=plan["units"],
        )
        if deadline:
            plan["deadline"] = deadline
        for i, u in enumerate(plan["units"], 1):
            s.require(isinstance(u, dict), "缺少单元")
            allowed = ("title", "minutes", "lesson", "steps", "quiz", "svg", "priority")
            u = plan["units"][i - 1] = {k: u[k] for k in allowed if k in u}
            u["id"] = f"K{i:02d}"
            u["source"] = "AI 新编 · " + (
                "参考输入材料" if material.strip() else "请核对教材"
            )
            u["minutes"] = max(1, min(minutes, int(u["minutes"])))
            s.require(
                isinstance(u["quiz"], list) and len(u["quiz"]) == 2, "需要两道自测题"
            )
            u["quiz"] = [
                {k: q[k] for k in ("q", "choices", "key", "why", "hints")}
                for q in u["quiz"]
            ]
            s.require(len({s.text(q["q"]) for q in u["quiz"]}) == 2, "请勿重复出题")
            for q in u["quiz"]:
                s.require(len(q["hints"]) >= 1, "缺少提示")
        return s.validate(plan)
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        OverflowError,
    ) as exc:
        raise ValueError("生成的课程格式有误，未写入。请缩小范围后重试。") from exc


def lesson_record(db, cid, uid):
    u = s.unit(db, cid, uid)
    blocks = [{"t": "text", "md": u["lesson"]}]
    if u.get("visual") == "slider":
        u["svg"] = (ASSETS / "crank.svg").read_text(encoding="utf8")
    if u.get("svg"):
        blocks.append(
            dict(t="view", kind="draw", svg=u["svg"], title=u["title"], alt=u["lesson"])
        )
    blocks.extend(
        {"t": "text", "md": f"**{n}.** {step}"} for n, step in enumerate(u["steps"], 1)
    )
    latest = s.current(db, cid, uid)
    if latest:
        blocks.append(
            {
                "t": "text",
                "md": "**最近自测**　"
                + latest["question"]
                + "\n\n你的回答："
                + latest["answer"]
                + "\n\n"
                + latest["why"],
            }
        )
    return dict(id="intro", at="0001-01-01T00:00:00Z", q=u["title"], blocks=blocks)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, status=200, mime="application/json; charset=utf-8"):
        if not isinstance(data, bytes):
            data = s.dump(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def static(self, rel):
        path = (ASSETS / rel).resolve()
        if (
            not path.is_relative_to(ASSETS)
            or not path.is_file()
            or path.suffix not in {".css", ".js", ".woff2", ".svg", ".html"}
        ):
            return self.send({}, 404)
        self.send(
            path.read_bytes(),
            mime=mimetypes.guess_type(path)[0] or "application/octet-stream",
        )

    def route(self):
        try:
            if self.headers.get("Host") != ADDR or (
                self.headers.get("Sec-Fetch-Site") == "cross-site"
                and self.headers.get("Sec-Fetch-Mode") != "navigate"
            ):
                return self.send({}, 403)
            url = urlsplit(self.path)
            parts = url.path.strip("/").split("/")
            op = self.command
            body = {}
            if op != "GET":
                if self.headers.get("Origin") != URL or (
                    op != "DELETE"
                    and self.headers.get_content_type() != "application/json"
                ):
                    return self.send({}, 403)
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 <= size <= LIMIT:
                    return self.send({}, 413)
                if size:
                    body = json.loads(self.rfile.read(size))
                s.require(isinstance(body, dict), "请求格式无效")
            if op == "GET":
                if url.path == "/favicon.ico":
                    return self.static("mark.svg")
                if url.path == "/":
                    return self.static("index.html")
                if url.path == "/health":
                    return self.send(
                        {
                            "service": "study-weave",
                            "v": API_VERSION,
                            "workspace": home_id(),
                        }
                    )
                if parts[0] in ("assets", "_vendor"):
                    return self.static(
                        ("vendor/" if parts[0] == "_vendor" else "")
                        + "/".join(parts[1:])
                    )
            if op == "POST" and parts == ["api", "cards"]:
                return self.send({"plan": cards.preview(body)})
            if op == "POST" and parts == ["api", "generate"]:
                # No database locks during generation. Preview before persisting.
                return self.send({"plan": create_plan(body)})
            with closing(s.connect()) as db:
                with db:
                    db.execute(
                        "BEGIN"
                        if op == "GET" or parts[-1] == "ask"
                        else "BEGIN IMMEDIATE"
                    )
                    result = self.api(db, op, parts, parse_qs(url.query), body)
                if result is None:
                    return self.send({}, 404)
                if isinstance(result, str):
                    return self.send(result.encode(), mime="text/html; charset=utf-8")
                if parts[-1] == "ask" and op == "POST":
                    reply = answer(result["prompt"])
                    return self.send(
                        (s.dump(reply) + "\n").encode(), mime="application/x-ndjson"
                    )
                return self.send(result)
        except (KeyError, ValueError, TypeError, IndexError) as err:
            self.send({"error": str(err)[:150]}, 400)
        except (ConnectionError, TimeoutError):
            pass

    def api(self, db, op, p, params, body):
        if op == "GET" and p == ["api", "changes"]:
            return dict(
                stamp=db.execute("SELECT max(updated) FROM courses").fetchone()[0],
                day=s.date.today().isoformat(),
            )
        if op == "GET" and p == ["api", "courses"]:
            return {"courses": s.courses(db), "ai": bool(cli())}
        if op == "POST" and p == ["api", "import"]:
            s.require(body.get("id") != s.DEMO, "示例编号保留，请使用其他编号")
            return {"id": s.save_plan(db, body)}
        if op == "POST" and p == ["api", "demo"]:
            return {"id": s.save_plan(db, s.demo())}
        if len(p) == 3 and p[0] == "api":
            cid = p[1]
            if op == "POST" and p[2] == "budget":
                return s.set_budget(db, cid, body["minutes"])
            if op == "GET" and p[2] == "retry":
                return s.retry_item(db, cid, params["unit"][0], int(params["index"][0]))
            if op == "GET" and p[2] == "state":
                return s.state(db, cid)
            if op == "POST" and p[2] == "answer":
                detail = s.record(
                    db,
                    cid,
                    body["unit"],
                    body["event"],
                    choice=body["choice"],
                    revision=body["revision"],
                    confidence=body.get("confidence", "unspecified"),
                    hints=body.get("hints", 0),
                    consulted=body.get("consulted", False),
                    retry=body.get("retry"),
                    shown=body.get("shown"),
                )
                return {"result": detail, "state": s.state(db, cid)}
        if len(p) < 3 or p[0] != "t":
            return None
        cid, uid = p[1:3]
        s.unit(db, cid, uid)
        if len(p) == 3 and op == "GET":
            return tutor(db, cid, uid)
        if len(p) != 5 or p[3] != "api":
            return None
        action = p[4]
        if op == "GET":
            if action == "topic":
                return {"topic": topic(db, cid, uid)}
            if action == "rev":
                rev = {
                    "qa/" + r[0]: r[1]
                    for r in db.execute(
                        "SELECT id,modified FROM docs WHERE course=? AND unit=? AND NOT deleted",
                        (cid, uid),
                    )
                }
                rev["qa/intro"] = (
                    str(rev.get("qa/intro", ""))
                    + "-"
                    + str(
                        db.execute(
                            "SELECT max(seq) FROM attempts WHERE course=? AND unit=?",
                            (cid, uid),
                        ).fetchone()[0]
                        or 0
                    )
                )
                return {"page": 1, "docs": rev, "topic": rev["qa/intro"]}
            if action == "col":
                data = [doc for _, doc in s.journal(db, cid, uid)]
                intro = lesson_record(db, cid, uid)
                for d in data:
                    if d["id"] == "intro":
                        intro.update({k: d[k] for k in ("marks", "color") if k in d})
                data = [intro] + [d for d in data if d["id"] != "intro"]
                return {"docs": [dict(id=d["id"], data=d) for d in data]}
        if op == "POST" and action == "ask":
            prompt = s.text(body["turns"][-1]["content"], 140000)
            return {"prompt": prompt}
        if action == "doc":
            prefix, _, key = params["path"][0].partition("/")
            s.require(prefix == "qa" and s.valid_id(key), "无效的问答路径")
            if op == "PUT":
                s.require(body["id"] == key, "问答编号不符")
                s.put_doc(db, cid, uid, body)
                return {"ok": True}
            if op == "DELETE" and key != "intro":
                db.execute(
                    "UPDATE docs SET deleted=1 WHERE course=? AND unit=? AND id=?",
                    (cid, uid, key),
                )
                s.touch(db, cid)
                return {"ok": True}

    do_GET = do_POST = do_PUT = do_DELETE = route


class LocalServer(ThreadingHTTPServer):
    # Binding a numeric loopback address needs no reverse DNS lookup.
    def server_bind(self):
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def serve():
    with LocalServer(("127.0.0.1", PORT), Handler) as http:
        print(URL, flush=True)
        http.serve_forever()
