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
import print_snapshot
import store as s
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


class Mentor(Fixture):
    def test_standalone_starter(self):
        import build_starter

        page = build_starter.PAGE.read_text(encoding="utf-8")
        self.assertEqual(page, build_starter.render(page))
        self.assertNotIn("../assets/", page)
        self.assertNotIn("<script src=", page)
    def test_handoff_has_no_private_attempts_or_answers(self):
        self.answer("K01", 2)
        state = s.state(self.db, self.cid)
        u = state["units"][0]
        u["lesson"] = "DO_NOT_EXPORT_LESSON"
        u["source"] = "DO_NOT_EXPORT_PATH"
        state["notes"] = [{"q": "DO_NOT_EXPORT_NOTE"}]
        u["last"]["answer"] = "DO_NOT_EXPORT_RESPONSE"
        u["last"]["expected"] = "DO_NOT_EXPORT_KEY"
        card = study.handoff(state)
        self.assertIn("私人大学导师", card)
        self.assertIn(u["title"], card)
        self.assertNotIn(u["question"]["q"], card)
        self.assertNotIn("DO_NOT_EXPORT", card)
        full = study.handoff(state, "K01", True)
        self.assertIn(u["question"]["q"], full)
        self.assertNotIn("DO_NOT_EXPORT", full)
        self.assertEqual(len(s.history(self.db, self.cid)), 1)

    def test_handoff_respects_time_and_unit(self):
        state = s.state(self.db, self.cid)
        self.assertIn("新课", study.handoff(state))
        with self.assertRaises(ValueError):
            study.handoff(state, "unknown")
        state["queue"] = []
        state["daily"]["remaining"] = 0
        card = study.handoff(state, "K02")
        self.assertIn(state["units"][1]["title"], card)
        self.assertIn("计划已结束", card)
        self.assertIn("还剩 0 分钟", card)

    def test_handoff_prefers_pending_written_question(self):
        state = s.state(self.db, self.cid)
        unit = state["units"][0]
        unit["writtenReview"] = {"q": "WRITTEN", "source": "PRIVATE_SOURCE"}
        card = study.handoff(state, question=True)
        self.assertIn("WRITTEN", card)
        self.assertNotIn("PRIVATE_SOURCE", card)
        self.assertNotIn(unit["question"]["q"], card)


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


class ReviewDay(Fixture):
    def test_budget_resets_and_does_not_charge_twice(self):
        day = date(2026, 1, 5)
        today = lambda: s.state(self.db, self.cid, day)
        s.set_budget(self.db, self.cid, 15, day)
        self.assertEqual(today()["queue"], ["K01", "K02"])
        self.answer("K01", 2, 0, day)
        self.answer("K01", 0, 1, day)
        self.assertEqual(today()["daily"]["used"], 8)
        self.assertEqual(today()["queue"], ["K02"])
        self.answer("K02", 0, 0, day)
        self.assertEqual(today()["daily"]["remaining"], 0)
        self.assertEqual(today()["queue"], [])
        tomorrow = s.state(self.db, self.cid, day + timedelta(days=1))
        self.assertEqual(tomorrow["daily"]["limit"], 25)
        self.assertEqual(tomorrow["daily"]["used"], 0)
        self.assertEqual(tomorrow["units"][0]["index"], 0)
        self.assertEqual(tomorrow["queue"][0], "K01")
        self.assertEqual(s.set_budget(self.db, self.cid, 5, day)["queue"], [])
        for invalid in (-1, 1441, True, 1.25):
            with self.assertRaises(ValueError):
                s.set_budget(self.db, self.cid, invalid, day)

    def test_teacher_priority_deadline_and_short_day(self):
        day = date(2026, 1, 5)
        self.plan["units"][2]["priority"] = True
        cid = s.save_plan(self.db, dict(self.plan, id="short", deadline="2026-01-08"))
        self.assertEqual(s.set_budget(self.db, cid, 10, day)["queue"], ["K03"])
        self.assertEqual(s.set_budget(self.db, cid, 2, day)["queue"], [])
        for i in range(2):
            s.record(
                self.db,
                cid,
                "K01",
                f"d{i}",
                revision=i,
                choice=1 - i,
                today=day + timedelta(days=i),
            )
        self.assertEqual(s.current(self.db, cid, "K01")["due"], "2026-01-07")
        self.assertEqual(
            s.state(self.db, cid, day + timedelta(days=2))["queue"][0], "K01"
        )

    def test_guess_hint_and_consulted_require_new_attempt(self):
        day = date(2026, 2, 8)
        for i, kwargs in enumerate(
            [
                {"confidence": "guess"},
                {"confidence": "unsure"},
                {"hints": 1},
                {"consulted": True},
            ]
        ):
            cid = s.save_plan(self.db, dict(self.plan, id=f"guess{i}"))
            params = dict(revision=0, choice=1, shown=0, today=day, **kwargs)
            r = s.record(self.db, cid, "K01", "a", **params)
            self.assertEqual(r, s.record(self.db, cid, "K01", "a", **params))
            with self.assertRaises(ValueError):
                s.record(self.db, cid, "K01", "a", revision=0, choice=1, today=day)
            st = s.state(self.db, cid, day)
            self.assertEqual(st["daily"]["independent"], 0)
            self.assertEqual(st["units"][0]["status"], "待独立验证")
            self.assertEqual(st["activeErrors"], [])
            later = day + timedelta(days=1)
            self.assertEqual(s.state(self.db, cid, later)["units"][0]["index"], 0)
            with self.assertRaises(ValueError):
                s.record(
                    self.db, cid, "K01", "b", choice=0, revision=1, shown=1, today=later
                )
            s.record(
                self.db, cid, "K01", "b", choice=1, revision=1, shown=0, today=later
            )
            self.assertEqual(s.current(self.db, cid, "K01")["streak"], 1)
            self.assertEqual(
                s.state(self.db, cid, later)["units"][0]["retryIndices"], []
            )

    def test_legacy_row_and_repeated_error(self):
        self.answer("K01", 2)
        raw = s.history(self.db, self.cid)[0]
        old = {
            key: raw[key]
            for key in (
                "mode",
                "question",
                "choice",
                "revision",
                "answer",
                "correct",
                "expected",
                "why",
                "source",
            )
        }
        self.db.execute("UPDATE attempts SET detail=?", (s.dump(old),))
        self.assertEqual(s.state(self.db, self.cid)["history"][0]["index"], 0)
        s.record(self.db, self.cid, "K01", "wrong2", choice=2, revision=1, retry=0)
        s.record(
            self.db, self.cid, "K01", "help", choice=1, revision=2, retry=0, hints=1
        )
        self.assertEqual(s.state(self.db, self.cid)["activeErrors"], ["wrong2"])
        s.record(self.db, self.cid, "K01", "solved", choice=1, revision=3, retry=0)
        self.assertEqual(s.state(self.db, self.cid)["activeErrors"], [])
        self.assertEqual(len(s.history(self.db, self.cid)), 4)
        self.assertNotIn("index", s.history(self.db, self.cid)[0])

    def test_manual_question_identity(self):
        row = dict(
            real=True,
            question="算路程",
            answer="3m",
            expected="6m",
            why="相乘",
            source="题册 1",
            correct=False,
        )

        def record(event, **kw):
            s.record(self.db, self.cid, "K01", event, manual=dict(row, **kw))

        record("paper")
        self.db.commit()
        with patch.object(sys, "argv", ["sw", "today", self.cid]):
            next_item = study.main()["next"]
        self.assertEqual(next_item["mode"], "review")
        self.assertEqual(next_item["question"], {"q": "算路程"})
        self.assertNotIn("index", next_item)
        record("other", correct=True, source="题册 2", answer="6m")
        record("help", correct=True, consulted=True, answer="6m")
        self.assertEqual(s.state(self.db, self.cid)["activeErrors"], ["paper"])
        record("fixed", correct=True, answer="6m")
        self.assertEqual(s.state(self.db, self.cid)["activeErrors"], [])

    def test_export_counts_evidence_and_correction(self):
        s.set_budget(self.db, self.cid, 8)
        self.answer("K01", 2)
        s.record(
            self.db, self.cid, "K01", "tip", choice=1, revision=1, retry=0, hints=2
        )
        s.record(self.db, self.cid, "K01", "done", choice=1, revision=2, retry=0)
        root = self.root / "summary"
        study.export(self.db, self.cid, root)
        log = next(root.rglob("学习记录.md")).read_text(encoding="utf8")
        self.assertIn("提示 2 次", log)
        self.assertIn("独立答对", log)
        self.assertIn(
            "已独立订正", next(root.rglob("错题本.md")).read_text(encoding="utf8")
        )
        plan = next(root.rglob("备考计划.md")).read_text(encoding="utf8")
        self.assertIn("今天暂缓", plan)
        self.assertNotIn("本轮优先顺序", plan)

    def test_end_of_budget_pauses_even_after_error(self):
        s.set_budget(self.db, self.cid, 8)
        self.answer("K01", 2)
        state = s.state(self.db, self.cid)
        self.assertFalse(state["queue"])
        self.assertEqual(state["daily"]["remaining"], 0)
        self.assertEqual(len(state["activeErrors"]), 1)
        self.assertEqual(s.retry_item(self.db, self.cid, "K01", 0)["revision"], 1)
        self.assertEqual(
            s.state(self.db, self.cid, date.today() + timedelta(days=1))["queue"][0],
            "K01",
        )

    def test_chat_does_not_reveal_last_note(self):
        with self.db:
            s.put_doc(
                self.db,
                self.cid,
                "K01",
                dict(id="q9", q="spoiler", blocks=[dict(t="text", md="spoiler")]),
            )
        with patch.object(sys, "argv", ["sw", "today", self.cid]):
            item = study.main()
        self.assertNotIn("spoiler", s.dump(item))
        self.assertEqual(item["recentNotes"][0]["id"], "q9")
        self.assertIn("spoiler", s.dump(s.notes(self.db, self.cid)))

    def test_tsv_cli(self):
        path = self.root / "test.tsv"
        path.write_text("one\t1\n*two\t2\t提示\nthree\t3", encoding="utf-8-sig")
        with patch.object(
            sys, "argv", ["sw", "cards", str(path), "小测", "--minutes", "3"]
        ):
            cid = study.main()
        st = s.state(self.db, cid)
        self.assertEqual(st["queue"], ["C02"])
        self.assertTrue(st["recallFirst"])
        self.assertEqual(st["units"][1]["hints"], ["提示"])
        self.assertNotIn("key", st["units"][1]["question"])
        with self.db:
            s.record(
                self.db,
                cid,
                "C02",
                "done",
                choice=st["units"][1]["question"]["choices"].index("2"),
                revision=0,
            )
        self.assertEqual(s.state(self.db, cid)["daily"]["independent"], 1)

    def test_today_is_compact(self):
        with patch.object(sys, "argv", ["sw", "today", self.cid]):
            today = study.main()
        self.assertEqual(today["next"]["index"], 0)
        for unwanted in ["key", "why", "lesson", "hints", "quiz", "history"]:
            self.assertNotIn(unwanted, today["next"])
        self.assertNotIn("history", today)
        with self.db:
            s.set_budget(self.db, self.cid, 0)
        with patch.object(sys, "argv", ["sw", "today", self.cid]):
            self.assertIsNone(study.main()["next"])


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
            s.dump(data).encode("utf8") if data else None,
            {"Content-Type": "application/json", "Origin": web.URL, **headers},
        )
        r = h.getresponse()
        return r.status, json.loads(r.read())

    def test_generate_preview_and_import_without_overwrite(self):
        with patch.object(
            web, "answer", return_value=dict(text=s.dump(self.plan))
        ) as ai:
            code, payload = self.request(
                "POST", "/api/generate", dict(title="课程草稿", minutes=15)
            )
        self.assertEqual(code, 200)
        self.assertTrue(ai.call_args.kwargs["planning"])
        draft = payload["plan"]
        self.assertNotEqual(draft["id"], self.cid)
        self.assertEqual(len(s.courses(self.db)), 1)
        self.assertEqual(self.request("POST", "/api/import", draft)[0], 200)
        self.assertEqual(len(s.courses(self.db)), 2)
        self.assertEqual(
            self.request("POST", "/api/import", dict(draft, title="尝试覆盖"))[0], 400
        )
        self.assertEqual(self.request("POST", "/api/import", s.demo())[0], 400)
        with patch.object(web, "answer", return_value=dict(text="unusable")):
            self.assertEqual(
                self.request("POST", "/api/generate", dict(title="坏数据"))[0], 400
            )
        self.assertEqual(len(s.courses(self.db)), 2)

    def test_web_budget_and_untrusted_choice(self):
        st = self.request("POST", "/api/course/budget", dict(minutes=15))[1]
        self.assertEqual(st["queue"], ["K01", "K02"])
        for bad in [
            dict(confidence="bad"),
            dict(consulted=1),
            dict(shown=1),
            dict(hints=9),
            dict(retry=1),
        ]:
            code, _ = self.request(
                "POST",
                "/api/course/answer",
                dict(unit="K01", choice=1, revision=0, event="web", **bad),
            )
            self.assertEqual(code, 400)
        self.assertFalse(s.history(self.db, self.cid))

    def test_cards_never_call_a_model(self):
        with patch.object(web, "answer") as model:
            response, data = self.request(
                "POST",
                "/api/cards",
                dict(title="我的练习", material="A | 甲\nB｜乙\n*C\t丙\t提示\nD | 甲"),
            )
            model.assert_not_called()
        self.assertEqual(response, 200)
        draft = data["plan"]
        self.assertEqual(len(s.courses(self.db)), 1)
        for unit, wanted in zip(draft["units"], "甲乙丙甲"):
            q = unit["quiz"][0]
            self.assertEqual(len(set(q["choices"])), 3)
            self.assertEqual(q["choices"][q["key"]], wanted)
        self.assertEqual(self.request("POST", "/api/import", draft)[0], 200)
        self.assertEqual(s.state(self.db, draft["id"])["queue"][0], "C03")

    def test_invalid_cards_give_local_feedback(self):
        for material in (
            "a|1\na|2\nc|3",
            "a|1\nb|1\nc|2",
            "a|1\nb|2",
            "a|1\nwrong line\nc|3",
            "a|1\nb|2\nc|",
        ):
            status, info = self.request(
                "POST", "/api/cards", dict(title="练习", material=material)
            )
            self.assertEqual(status, 400)
            self.assertTrue(info["error"])
        self.assertEqual(len(s.courses(self.db)), 1)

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
        self.assertEqual(st["units"][1]["status"], "原题待复做")
        self.assertEqual(st["activeErrors"], ["web"])
        item = self.request("GET", "/api/course/retry?unit=K02&index=0")[1]
        self.assertEqual(item["revision"], 2)
        self.assertNotIn("key", item["question"])
        ret = self.request(
            "POST",
            "/api/course/answer",
            dict(unit="K02", choice=0, revision=2, shown=0, retry=0, event="web2"),
        )[1]
        self.assertEqual(ret["state"]["activeErrors"], [])
        self.assertEqual(ret["state"]["units"][1]["status"], "已答对")
        self.assertEqual(
            self.request("GET", "/api/course/retry?unit=K02&index=0")[0], 400
        )
        self.assertEqual(len(st["history"]), 2)


if __name__ == "__main__":
    unittest.main()
