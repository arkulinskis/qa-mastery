import json

import anvil.media
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import HuntTemplate
from ... import bench, lifetime, px, router, state

PARTS = ["day_part", "list_part", "play_part", "result_part", "missing_part"]
TABS = ["rules", "steps", "report", "tests"]


class Hunt(HuntTemplate):
    """Bug Hunt. #hunt = the practice apps · #hunt/<app>/<build> = play · #hunt/result/<id> = a finished hunt ·
    #hunt/today = the bug of the day: one screen, one wrong value.

    The app runs here (bench.py) while the learner explores; every action is a step in self.data["sessions"][-1]. A report is a
    choice of those steps, one thing on the screen, a rule and an expected value: hunt_report replays it on the server and says
    whether a developer could reproduce it. hunt_finish works out the debrief from the raw steps. The hunt is kept in this
    browser after every step, and on the server for members after every report and every fresh start."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.app = self.build = self.s = self.field = None
        self.data: dict = {"sessions": [[]], "reports": [], "seconds": 0, "timed": False}
        self.filed: list = []
        self.says: list = []
        self.ticks: list = []
        self._show()
        if len(args) >= 2 and args[0] == "result":
            self._open_result(args[1])
        elif len(args) >= 2:
            self._open(args[0], args[1])
        elif args and args[0] == "today":
            self._today()
        else:
            self._list()

    def _show(self, part=None):
        for p in PARTS:
            getattr(self, p).visible = p == part

    # ------------------------------------------------------------------------------------------- the list
    def _list(self):
        self.hero.set(fig="core-explore", title="Bug Hunt", crumbs=[["#labs", "Labs"], [None, "Bug Hunt"]],
                      lead="Working apps with bugs planted in them, and a team whose tests are all green. Explore, report what breaks the rules, "
                           "and a developer replays your steps on a fresh copy.")
        d = state.call("get_hunts")
        if not d:
            return
        n, w = self.dom_nodes, d["week"]
        px.set_text(n["week_head"], "Build of the week: %s" % w["name"])
        px.set_text(n["week_text"], "Your best this week: %d of %d bugs, score %d." % (w["best"]["found"], w["best"]["planted"], w["best"]["score"]) if w["best"]
                    else "The same app, six other bugs. Free for everyone, new on Monday.")
        n["week_go"].setAttribute("href", "#hunt/%s/%d" % (w["app"], w["build"]))
        self.apps_panel.items = d["apps"]
        self._show("list_part")

    # ------------------------------------------------------------------------------------------- the bug of the day
    def _today(self):
        d = state.call("get_bug_today")
        if not d:
            return
        self.today, self.tries, n = d, 0, self.dom_nodes
        self.day_from = window.Date.now()
        px.title("Bug of the day")
        px.set_text(n["d_where"], "%s, %s" % (d["app"]["name"], d["app"]["who"][0].lower() + d["app"]["who"][1:]))
        self.day_steps.items = [{"n": i + 1, "say": t} for i, t in enumerate(d["says"])]
        self.day_rules.items = d["rules"]
        self.day_bench.draw(d["view"])
        self.day_bench.point(True)
        self.day_answer.visible = False
        self._show("day_part")
        kept = str(state.store_get("bug-today") or "").split("|")
        if len(kept) >= 2 and kept[0] == d["day"]:
            self._day_result(anvil.server.call("answer_bug_today", d["day"], "", True), kept[1], int(kept[2]) if len(kept) > 2 and kept[2].isdigit() else 0)

    @handle("day_bench", "pointed")
    def day_bench_pointed(self, field, **event_args):
        r = state.call("answer_bug_today", self.today["day"], field)
        if not r:
            return
        self.tries += 1
        if r["right"]:
            how = "first" if self.tries == 1 else "later"
            secs = max(1, int(round((window.Date.now() - self.day_from) / 1000)))
            state.store_set("bug-today", "%s|%s|%d" % (self.today["day"], how, secs))
            self._day_result(r, how, secs)
        else:
            px.set_text(self.dom_nodes["d_say"], "%s is right. Check the numbers against the rules and point again." % r["label"])

    def day_give_up(self, event):
        r = state.call("answer_bug_today", self.today["day"], "", True)
        if r:
            state.store_set("bug-today", self.today["day"] + "|shown")
            self._day_result(r, "shown")

    def _day_result(self, r, how, secs=0):
        if not r.get("ok"):
            return
        n = self.dom_nodes
        self.day_bench.point(False)
        self.day_bench.mark(r["field"])
        self.day_ask.visible, self.day_answer.visible = False, True
        px.set_text(n["d_head"], {"first": "Found on the first try", "later": "Found it", "shown": "Here it is"}.get(how, "Here it is") + (" in %s" % state.plural(secs, "second") if secs and secs < 600 else ""))
        px.set_text(n["d_title"], r["title"])
        px.set_text(n["d_want"], "%s shows \"%s\". It should be \"%s\"." % (r["label"], r["shown"], r["want"]))
        px.set_text(n["d_rule"], "%s: %s" % (r["rule"], r["rule_text"]))
        px.set_text(n["d_cause"], r["cause"])
        px.set_text(n["d_how"], r["how"])
        px.set_text(n["d_mod"], r["module_title"])
        n["d_mod"].setAttribute("href", "#module/" + r["module"])

    # ------------------------------------------------------------------------------------------- playing
    def _missing(self, head, text, offer=False):
        px.set_text(self.dom_nodes["m_head"], head)
        px.set_text(self.dom_nodes["m_text"], text)
        self.offer_button.visible = offer
        self._show("missing_part")

    def _open(self, app, build):
        r = anvil.server.call("get_hunt", app, build)
        if not r.get("ok"):
            if r.get("locked"):
                self._missing("%s, build %d is part of lifetime access" % (r["app"]["name"], r["build"]), "Two builds of Corner Kettle and Roomlight and the build of the week stay free.",
                              lifetime.gate_on() and state.me() is not None)
            else:
                self._missing("No such build", r.get("error") or "")
            return
        self.d, self.app, self.build, self.bugs = r, r["app"]["id"], r["build"], r["bugs"]
        self.key = "hunt-%s-%d" % (self.app, self.build)
        kept = self._kept()
        if r["data"] and not (kept and len(kept["reports"]) >= len(r["data"]["reports"])):
            kept = dict(r["data"])
        if kept:
            self.data = kept
            if not self.data["sessions"]:
                self.data["sessions"] = [[]]
        n = self.dom_nodes
        px.title("Bug Hunt: " + r["app"]["name"])
        px.set_text(n["p_title"], "%s, %s" % (r["app"]["name"], r["build_name"][0].lower() + r["build_name"][1:]))
        px.set_text(n["p_charter"], r["app"]["charter"])
        self.rules_panel.items = r["rules"]
        self.rule_box.items = [("%s: %s" % (x[1], x[2] if len(x[2]) < 70 else x[2][:67] + "..."), x[0]) for x in r["rules"]]
        self.rule_box.include_placeholder, self.rule_box.placeholder = True, "Pick a rule"
        self.sev_box.items = [("High: money, data or trust is lost", "3"), ("Medium: something real doesn't work", "2"), ("Low: confusing or cosmetic", "1")]
        self.sev_box.selected_value = "2"
        self.tests_panel.items = [{"name": t["name"], "ok": t["ok"]} for t in r["suite"]]
        green = sum(1 for t in r["suite"] if t["ok"])
        px.set_text(n["tests_note"], "The team's own suite, just run on this build: %d of %d pass. There are %d bugs in it all the same." % (green, len(r["suite"]), r["count"]))
        state.set_control_attr(self.title_box, "maxlength", "140")
        state.set_control_attr(self.expected_box, "maxlength", "200")
        self.point_line.visible = self.verdict_box.visible = self.form_part.visible = False
        for x in self.data["reports"]:
            self.filed.append({"title": x["title"], "verdict": x.get("verdict") or "sent", "head": x.get("head") or "Sent", "score": x.get("score") or 0})
        self._replay()
        self._tab("rules")
        self._draw_count()
        self._show("play_part")
        self.timer.interval = 1
        if self.data.get("finished"):
            self._finish(ask=False)   # finished as a guest, now signed in: keep the result
        elif self.filed and self.filed[0]["verdict"] == "sent":   # came from the server: ask it again what became of each report
            self._refresh_filed()

    def _refresh_filed(self):
        r = anvil.server.call("hunt_state", self.app, self.build, self._out())
        if r.get("ok"):
            for f, x, v in zip(self.filed, self.data["reports"], r["reports"]):
                f.update(verdict=v["verdict"], head=v["head"], score=v["score"])
                x.update(verdict=v["verdict"], head=v["head"], score=v["score"])
            self._draw_count()

    def _kept(self):
        raw = state.store_get(self.key)
        try:
            d = json.loads(str(raw)) if raw else None
            return d if d and isinstance(d.get("sessions"), list) and isinstance(d.get("reports"), list) else None
        except ValueError:   # something else wrote under this name: start fresh
            return None

    def _keep(self):
        state.store_set(self.key, json.dumps(self.data))

    def _out(self):
        return {"sessions": [x for x in self.data["sessions"] if x], "reports": self.data["reports"], "seconds": int(self.data.get("seconds") or 0),
                "timed": bool(self.data.get("timed"))}

    def _replay(self):
        """Put the app in the state of the current session (after opening a hunt that was left)."""
        self.s, err, self.says = bench.run(self.app, self.bugs, self.data["sessions"][-1])
        if err:
            self.data["sessions"][-1] = self.data["sessions"][-1][:err[0]]
        self._draw()

    def _draw(self):
        self.bench.draw(bench.view(self.app, self.s))
        n, many = self.dom_nodes, len(self.says)
        if self.tab == "steps":
            self._draw_steps()
        px.set_text(n["session_note"], "%s since the last fresh start" % state.plural(many, "step") if many else "A fresh start")

    tab = "rules"

    def _draw_steps(self):
        many = len(self.says)
        self.steps_panel.items = [{"n": i + 1, "say": t} for i, t in enumerate(self.says)]
        px.set_text(self.dom_nodes["steps_note"], "Everything you did since the last fresh start. A report starts from here." if many else
                    "Nothing yet. Every button you press and everything you type in the app is written down here.")

    def _draw_count(self):
        found = sum(1 for f in self.filed if f["verdict"] == "found")
        total = self.d["count"]
        self.dom_nodes["dots"].innerHTML = "".join('<i class="on"></i>' if i < found else "<i></i>" for i in range(total))
        px.set_text(self.dom_nodes["p_count"], "%d of %d bugs reported" % (found, total))
        self.filed_panel.items = list(reversed(self.filed))
        self.no_reports.visible = not self.filed
        self.tab_report.text = "Reports (%d)" % len(self.filed) if self.filed else "Reports"

    @handle("bench", "did")
    def bench_did(self, act, **event_args):
        if len(self.says) >= bench.MAX_STEPS:
            state.toast("That's %d steps. Press Start over: a bug is easier to pin down from a fresh start." % bench.MAX_STEPS)
            return
        say, err = bench.do(self.app, self.s, act)
        if err:
            return
        self.data["sessions"][-1].append(act)
        self.says.append(say)
        self._draw()
        self._keep()

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        if self.data["sessions"][-1]:
            self.data["sessions"].append([])
            self.data["sessions"] = self.data["sessions"][-30:]
            self._keep()
            if state.me():
                anvil.server.call_s("hunt_save", self.app, self.build, self._out())
        self._stop_pointing()
        self._replay()

    # ---- tabs
    def _tab(self, name):
        self.tab = name
        for t in TABS:
            on = t == name
            getattr(self, t + "_part").visible = on
            b = getattr(self, "tab_" + t)
            b.role = ["qx-tab", "qx-tab-on"] if on else ["qx-tab"]
            state.set_control_attr(b, "aria-pressed", "true" if on else "false")
        if name == "steps":
            self._draw_steps()

    @handle("tab_rules", "click")
    def tab_rules_click(self, **event_args):
        self._tab("rules")

    @handle("tab_steps", "click")
    def tab_steps_click(self, **event_args):
        self._tab("steps")

    @handle("tab_report", "click")
    def tab_report_click(self, **event_args):
        self._tab("report")

    @handle("tab_tests", "click")
    def tab_tests_click(self, **event_args):
        self._tab("tests")

    # ---- a report
    @handle("found_button", "click")
    def found_button_click(self, **event_args):
        self.bench.flush()
        if not self.says:
            state.toast("Use the app first: a report needs at least one step.", "error")
            return
        self.point_line.visible = True
        self.bench.point(True)

    def point_cancel(self, event):
        self._stop_pointing()

    def _stop_pointing(self):
        self.point_line.visible = False
        self.bench.point(False)
        self.bench.mark("")

    @handle("bench", "pointed")
    def bench_pointed(self, field, **event_args):
        self._stop_pointing()
        self.field = field
        label, text = bench.seen(self.app, self.s)[field]
        self.actual = text
        self.bench.mark(field)
        n = self.dom_nodes
        px.set_text(n["a_label"], "%s shows" % label)
        px.set_text(n["a_text"], text)
        self.acts = list(self.data["sessions"][-1])
        self.ticks = [{"n": i + 1, "say": t, "on": True} for i, t in enumerate(self.says)]
        self.ticks_panel.items = self.ticks
        self.verdict_box.visible = False
        self.marks_panel.items = []
        self.form_part.visible = True
        self._tab("report")
        self.dom_nodes["side"].scrollTop = 0
        self.form_part.scroll_into_view(smooth=True)
        state.focus(self.title_box)

    def _tick(self, on):
        for t in self.ticks:
            t["on"] = on
        self.ticks_panel.items = self.ticks

    @handle("all_button", "click")
    def all_button_click(self, **event_args):
        self._tick(True)

    @handle("none_button", "click")
    def none_button_click(self, **event_args):
        self._tick(False)

    @handle("drop_button", "click")
    def drop_button_click(self, **event_args):
        self._clear_form()

    def _clear_form(self):
        self.form_part.visible = False
        self.title_box.text = self.expected_box.text = self.impact_box.text = ""
        self.rule_box.selected_value, self.sev_box.selected_value = None, "2"
        self.bench.mark("")

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        steps = [a for a, t in zip(self.acts, self.ticks) if t["on"]]
        if not (self.title_box.text or "").strip() or not self.rule_box.selected_value or not (self.expected_box.text or "").strip():
            state.toast("Fill in the title, the rule and what it should show.", "error")
            return
        if not steps:
            state.toast("Tick at least one step.", "error")
            return
        if len(steps) > 40:
            state.toast("Forty steps is the most a developer will follow. Untick some, or start over and go straight to it.", "error")
            return
        rep = {"steps": steps, "field": self.field, "actual": self.actual, "expected": self.expected_box.text.strip(), "rule": self.rule_box.selected_value,
               "title": self.title_box.text.strip(), "impact": (self.impact_box.text or "").strip(), "sev": int(self.sev_box.selected_value or 2)}
        self.send_button.enabled = False
        try:
            r = state.call("hunt_report", self.app, self.build, self._out(), rep)
        finally:
            self.send_button.enabled = True
        if not r:
            return
        v = r["result"]
        rep.update(verdict=v["verdict"], head=v["head"], score=v["score"])
        self.data["reports"].append(rep)
        self._keep()
        self.filed.append({"title": rep["title"], "verdict": v["verdict"], "head": v["head"], "score": v["score"]})
        good = v["verdict"] == "found"
        px.set_text(self.dom_nodes["v_head"], "%s: %d of 100" % (v["head"], v["score"]) if good else v["head"])
        px.set_text(self.dom_nodes["v_text"], v["text"] + ("" if good else " You can correct the report and send it again."))
        self.verdict_box.classes["qx-ok"] = good
        self.verdict_box.visible = True
        self.marks_panel.items = v["marks"]
        if good:
            self._clear_form()
            if r["found"] >= r["count"]:
                state.toast("That was the last one. Finish to see your score.", "ok")
        self._draw_count()
        self.dom_nodes["side"].scrollTop = 0
        self.verdict_box.scroll_into_view(smooth=True)

    # ---- the clock
    @handle("timed_button", "click")
    def timed_button_click(self, **event_args):
        self.data["timed"], self.data["seconds"] = True, 0
        self._keep()
        self._clock()

    def _clock(self):
        n = self.dom_nodes["p_clock"]
        n.hidden = not self.data.get("timed")
        self.timed_button.visible = not self.data.get("timed")
        if self.data.get("timed"):
            left = self.d["interview"] - int(self.data["seconds"])
            n.textContent = "%d:%02d left" % (left // 60, left % 60) if left > 0 else "Time is up: finish when you like"

    @handle("timer", "tick")
    def timer_tick(self, **event_args):
        if self.play_part.visible and not window.document.hidden:
            self.data["seconds"] = int(self.data.get("seconds") or 0) + 1
            self._clock()

    # ------------------------------------------------------------------------------------------- the debrief
    @handle("finish_button", "click")
    def finish_button_click(self, **event_args):
        if not self.data["reports"]:
            state.toast("File at least one report first. The answers are for people who have looked.", "error")
            return
        self._finish(ask=True)

    def _finish(self, ask):
        left = self.d["count"] - sum(1 for f in self.filed if f["verdict"] == "found")
        if ask and left and not confirm("%s still not reported. Finishing shows where they all are, and closes this build." % (
                "One bug is" if left == 1 else "%d bugs are" % left), title="Finish this hunt?", buttons=[("Keep looking", False), ("Finish", True)]):
            return
        r = state.call("hunt_finish", self.app, self.build, self._out(), px.today())
        if not r:
            return
        if r["saved"]:
            state.store_set(self.key, None)
            if r["xp_gained"]:
                state.toast("+%d XP" % r["xp_gained"], "ok")
        else:
            self.data["finished"] = True
            self._keep()
        self._result(r["debrief"], r["data"], self.d["app"], self.build, r["saved"])

    def _open_result(self, hunt_id):
        if state.me() is None:
            state.toast("Sign in to see your own hunts.", "error")
            return self._list()
        r = anvil.server.call("hunt_result", hunt_id)
        if not r.get("ok"):
            return self._missing("No such hunt", r.get("error") or "")
        self._result(r["debrief"], r["data"], r["app"], r["build"], True)

    def _result(self, d, data, app, build, saved):
        self.timer.interval = 0
        self.last = (d, data, app, build)
        n = self.dom_nodes
        px.title("Debrief: " + app["name"])
        px.set_text(n["r_title"], "You caught all %d" % d["planted"] if d["found"] == d["planted"] else "You caught %d of %d" % (d["found"], d["planted"]))
        px.set_text(n["r_score"], d["score"])
        bits = []
        if d["past"]:
            bits.append("%s on your screen and went unreported." % ("One bug was" if d["past"] == 1 else "%d bugs were" % d["past"]))
        if d["missed"]:
            bits.append("%s you never got to." % ("One" if d["missed"] == 1 else "%d" % d["missed"]))
        if d["sent_back"]:
            bits.append("%s sent back." % ("One report was" if d["sent_back"] == 1 else "%d reports were" % d["sent_back"]))
        px.set_text(n["r_text"], " ".join(bits) or "Nothing left behind and nothing sent back.")
        mins = max(1, int(round(d["seconds"] / 60.0)))
        px.set_text(n["r_time"], "%s in %s, about %s%s." % (state.plural(d["steps"], "step"), state.plural(max(1, d["sessions"]), "session"), state.plural(mins, "minute"),
                                                           (", inside the 20 minutes" if d["in_time"] else ", over the 20 minutes") if d["timed"] else ""))
        nxt = build + 1 if build < 1000 else 1
        n["r_next"].setAttribute("href", "#hunt/%s/%d" % (app["id"], nxt))
        px.set_text(n["r_next"], "Same app, other bugs")
        self.guest_note.visible = not saved
        self.sieve.show({"layers": [{"name": "Reported", "fine": 0.95, "stop": d["found"], "tone": "good"}, {"name": "Walked past", "fine": 0.35, "stop": d["past"], "tone": "warn"}],
                         "floor": d["missed"], "floorName": "Never reached"},
                        "%d bugs reported, %d walked past, %d never reached" % (d["found"], d["past"], d["missed"]))
        px.set_text(n["r_bugs"], "The %d bugs in this build" % d["planted"])
        self.bugs_panel.items = d["items"]
        self.after_part.visible = bool(d["tests"])
        px.set_text(n["r_tests"], "The team's %d tests were green the whole time. Each report that reproduces is already a test: fixed steps and one expected value. "
                    "Added to the suite, they fail today and pass once the bug is fixed." % d["suite"])
        self.after_panel.items = [{"name": "the team's own %d tests" % d["suite"], "ok": True}] + [
            {"name": t["name"], "ok": False, "note": "expected \"%s\", got \"%s\"" % (t["want"], t["got"])} for t in d["tests"]]
        self.save_button.visible = bool(d["tests"])
        self._show("result_part")
        window.scrollTo(0, 0)
        if d["found"] == d["planted"]:
            px.confetti()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        d, data, app, build = self.last
        rules = dict((r[0], r) for r in bench.APPS[app["id"]]["rules"])
        sev = {3: "High", 2: "Medium", 1: "Low"}
        out = ["# Bug reports: %s" % app["name"], "", "Practice app from QA Mastery's Bug Hunt (planted bugs, invented product). Every report below was replayed on a fresh build and reproduced.", ""]
        for rep, v in zip(data["reports"], d["reports"]):
            if v["verdict"] != "found":
                continue
            rule = rules.get(rep["rule"])
            out += ["## " + rep["title"], "", "**Severity:** " + sev[rep["sev"]], "", "**Steps from a fresh start**", ""]
            out += ["%d. %s" % (i + 1, s) for i, s in enumerate(v["says"])]
            out += ["", "**Expected:** " + rep["expected"], "", "**Actual:** " + v["shown"], ""]
            if rule:
                out += ["**Rule:** %s. %s" % (rule[1], rule[2]), ""]
            if rep["impact"]:
                out += ["**Impact:** " + rep["impact"], ""]
        anvil.media.download(anvil.BlobMedia("text/markdown", "\n".join(out).encode("utf-8"), name="bug-reports-%s.md" % app["id"]))

    @handle("offer_button", "click")
    def offer_button_click(self, **event_args):
        lifetime.offer("This build")
