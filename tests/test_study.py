"""Run with python3 -m unittest discover -s tests. Never use a real learning database."""

import json
import sys
import tempfile
import threading
import unittest
from datetime import date, timedelta
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import store as s
import print_snapshot
import study
import web


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = patch.object(s, "HOME", self.root / "db")
        self.home.start()
        self.addCleanup(self.home.stop)
        self.db = s.connect()
        self.addCleanup(self.db.close)
        s.setup(self.db)
        self.plan = dict(s.demo(), id="course")
        self.cid = s.save_plan(self.db, self.plan)
        self.db.commit()

    def answer(self, uid, choice, rev=0, day=None, event=None):
        with self.db:
            return s.record(
                self.db,
                self.cid,
                uid,
                event or f"e{uid}-{rev}",
                choice=choice,
                revision=rev,
                today=day,
            )


class Ledger(Fixture):
    def test_no_spoilers(self):
        st = s.state(self.db, self.cid)
        self.assertEqual(st["queue"], ["K01", "K02", "K03"])
        self.assertEqual(set(st["units"][0]["question"]), {"choices", "q"})
        self.assertTrue(all("quiz" not in u for u in st["units"]))

    def test_retried_and_stale_answers(self):
        first = self.answer("K01", 2)
        self.assertFalse(first["correct"])
        self.assertEqual(self.answer("K01", 2), first)
        with self.assertRaises(ValueError):
            self.answer("K01", 1)
        with self.assertRaises(ValueError):
            self.answer("K01", 2, event="other")
        self.assertEqual(len(s.history(self.db, self.cid)), 1)

    def test_review_clock(self):
        day = date(2025, 2, 1)
        self.answer("K01", 1, day=day)
        self.answer("K01", 0, 1, day)
        self.assertEqual(s.current(self.db, self.cid, "K01")["streak"], 1)
        day += timedelta(days=1)
        for rev, delay in enumerate([3, 7, 14, 30, 30], 2):
            self.assertEqual(s.state(self.db, self.cid, day)["queue"][0], "K01")
            self.answer("K01", int(rev % 2 == 0), rev, day)
            day += timedelta(days=delay)
            self.assertEqual(s.current(self.db, self.cid, "K01")["due"], str(day))

    def test_demo_is_isolated(self):
        with self.db:
            s.save_plan(self.db, s.demo())
        self.answer("K02", 2)
        self.assertFalse(s.state(self.db, s.DEMO)["history"])
        self.assertEqual(s.state(self.db, self.cid)["queue"][0], "K02")

    def test_print_layouts(self):
        folder = self.root / "exports"
        study.export(self.db, self.cid, folder)
        md = next(folder.rglob("本轮练习.md")).read_text(encoding="utf8")
        wide = print_snapshot.typeset(md, True)
        self.assertEqual(wide.count(r"\vspace*{24mm}"), 3)
        self.assertEqual(
            wide.replace(r"\vspace*{24mm}" + "\n", ""), print_snapshot.typeset(md)
        )
        self.assertNotIn(r"\input{private}", print_snapshot.typeset(r"\input{private}"))

    def test_export_priority_and_days(self):
        today = date.today()
        self.answer("K03", 2, day=today - timedelta(days=1))
        self.answer("K02", 1, day=today)
        folder = self.root / "book"
        study.export(self.db, self.cid, folder)
        with self.assertRaises(FileExistsError):
            study.export(self.db, self.cid, folder)
        daily = folder / "每日学习"
        self.assertEqual(len(list(daily.glob("*/源文件/学习记录.md"))), 2)
        page = (daily / str(today) / "源文件/本轮练习.md").read_text(encoding="utf8")
        self.assertLess(page.index("K02"), page.index("K01"))
        self.assertIn("原答", (folder / "源文件/错题本.md").read_text(encoding="utf8"))

    def test_validated_grades(self):
        entry = dict(
            real=False,
            question="Q",
            answer="A",
            expected="B",
            why="reason",
            source="practice",
            correct=False,
        )
        with self.assertRaises(ValueError):
            s.record(self.db, self.cid, "K01", "manual", manual=entry)
        self.assertFalse(s.history(self.db, self.cid))
        s.record(self.db, self.cid, "K01", "manual", manual=dict(entry, real=True))
        self.assertIn("reason", web.topic(self.db, self.cid, "K01")["brief"])
        self.assertEqual(s.state(self.db, self.cid)["units"][0]["revision"], 0)

    def test_append_and_collision(self):
        self.answer("K01", 0)
        more = dict(self.plan, units=[dict(self.plan["units"][1], id="K04")])
        s.save_plan(self.db, more, extend=True)
        self.assertEqual(len(s.course(self.db, self.cid)["units"]), 4)
        with self.assertRaises(ValueError):
            s.save_plan(
                self.db,
                dict(self.plan, units=[dict(self.plan["units"][0], title="change")]),
                extend=True,
            )
        self.assertEqual(len(s.history(self.db, self.cid)), 1)

    def test_import_vibe_keeps_threads(self):
        qdir = self.root / "data/qa"
        qdir.mkdir(parents=True)
        (self.root / "topic.json").write_text('{"slug":"archive"}')
        for q in [
            dict(id="a", q="Why?", blocks=[]),
            dict(id="b", q="Because", blocks=[], thread="t", retell=dict(qa="a")),
        ]:
            (qdir / (q["id"] + ".json")).write_text(s.dump(q))
        self.assertEqual(
            study.import_vibe(self.db, self.cid, "K01", self.root)["imported"], 2
        )
        self.assertEqual(
            study.import_vibe(self.db, self.cid, "K01", self.root)["imported"], 0
        )
        docs = dict((q["q"], q) for k, q in s.journal(self.db, self.cid))
        self.assertEqual(docs["Because"]["retell"]["qa"], docs["Why?"]["id"])
        self.assertFalse(s.history(self.db, self.cid))


class LocalAPI(Fixture):
    def setUp(self):
        super().setUp()
        server = web.LocalServer(("127.0.0.1", 0), web.Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.addr = "127.0.0.1:" + str(server.server_port)
        patcher = patch.multiple(web, ADDR=self.addr, URL="http://" + self.addr)
        patcher.start()
        self.addCleanup(patcher.stop)
        threading.Thread(target=server.serve_forever, daemon=True).start()

    def request(self, method, path, data=None, **headers):
        h = HTTPConnection(self.addr, timeout=3)
        self.addCleanup(h.close)
        h.request(
            method,
            path,
            s.dump(data) if data else None,
            {"Content-Type": "application/json", "Origin": web.URL, **headers},
        )
        r = h.getresponse()
        return r.status, json.loads(r.read())

    def test_cross_origin(self):
        self.assertEqual(
            self.request("POST", "/api/demo", Origin="https://example.org")[0], 403
        )
        self.assertEqual(
            self.request("GET", "/api/courses", Host="example.org")[0], 403
        )

    def test_web_to_cli_and_back(self):
        self.assertEqual(
            self.request(
                "POST",
                "/api/course/answer",
                dict(unit="K02", choice=1, revision=0, event="web"),
            )[0],
            200,
        )
        self.assertEqual(s.state(self.db, self.cid)["queue"][0], "K02")
        doc = dict(id="abc", q="why", blocks=[dict(t="text", md="insight")])
        self.assertEqual(
            self.request("PUT", "/t/course/K02/api/doc?path=qa%2Fabc", doc)[0], 200
        )
        self.assertEqual(s.notes(self.db, self.cid)[0]["summary"], "insight")
        self.answer("K02", 2, 1)
        st = self.request("GET", "/api/course/state")[1]
        self.assertEqual(st["units"][1]["status"], "已答对")
        self.assertEqual(len(st["history"]), 2)


if __name__ == "__main__":
    unittest.main()
