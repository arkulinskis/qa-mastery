import json

import anvil.media
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import FirstTestsTemplate
from ... import bench, px, router, state
from ... import testscript as T

KEY = "first-tests"
WORDS = """test "what this test protects"
# a note for people
press "Add" on "Mint tea"
double-click "Place order"
type "LEAF10" in "Discount code"
choose "Express" in "Delivery"
ask "Where is my order?"
reload
expect "Total" to be "10.00"
expect "Total" not to be "0.00"
expect "Message" to contain "LEAF10"

One test, many rows:
for each amount, fee
| 10 | 0.50
| 50 | 1.00
type "{amount}" in "Amount in EUR"
expect "Fee" to be "{fee}\""""


class FirstTests(FirstTestsTemplate):
    """Your first ten automated tests. #tests = the ten and the suite so far · #tests/<n> = the workbench.

    The learner writes the test for a person first, then turns it into the small practice language of testscript.py. The text box is the
    truth: after every change the lines are run here on the correct build and the app beside it shows where they lead; using the app adds
    a line. check_first_test (server) gives the verdict: green on the correct build, red on the one with the bug. Drafts stay in this
    browser; members' tests that pass are kept on the server, a visitor's are sent again after signing in."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.n, self.tries, self.hinted = 0, 0, 0
        self.x: dict = {}
        self.list_part.visible = self.work_part.visible = False
        try:
            self.kept = json.loads(str(state.store_get(KEY) or "{}"))
        except ValueError:   # something else wrote under this name: start fresh
            self.kept = {}
        if not isinstance(self.kept, dict):
            self.kept = {}
        d = anvil.server.call("get_first_tests")
        self.lessons, self.signed_in, self.xp = d["lessons"], d["signed_in"], d["xp"]
        self.done = dict((x["n"], x) for x in d["done"])
        if self.signed_in:
            self._bring()
        want = str(args[0]) if args else ""
        if want.isdigit() and 1 <= int(want) <= len(self.lessons):
            self._work(int(want))
        else:
            self._list()

    # ------------------------------------------------------------------------------------------- what is kept
    def _bring(self):
        """Tests passed as a visitor, now signed in: have the server run and keep them."""
        for x in self.lessons:
            k = self.kept.get(str(x["n"])) or {}
            if k.get("passed") and x["n"] not in self.done:
                r = anvil.server.call("check_first_test", x["n"], k["passed"], k.get("manual"), px.today())
                if r.get("ok") and r["saved"]:
                    self.done[x["n"]] = {"n": x["n"], "name": T.parse(k["passed"])["name"], "code": k["passed"], "manual": k.get("manual")}

    def _draft(self, n):
        return self.kept.get(str(n)) or {}

    def _codes(self):
        """{n: code} of everything that passed."""
        if self.signed_in:
            return dict((n, x["code"]) for n, x in self.done.items())
        return dict((int(k), v["passed"]) for k, v in self.kept.items() if v.get("passed"))

    def _keep(self, **change):
        k = dict(self._draft(self.n))
        k.update(change)
        self.kept[str(self.n)] = k
        state.store_set(KEY, json.dumps(self.kept))

    # ------------------------------------------------------------------------------------------- the ten
    def _list(self):
        codes = self._codes()
        many = len(codes)
        nxt = [x["n"] for x in self.lessons if x["n"] not in codes]
        self.hero.set(fig="aut-shape", title="Your first ten automated tests", crumbs=[["#labs", "Labs"], [None, "First ten tests"]],
                      lead="Write a test for a person, then turn it into code, ten times. Each one really runs: it has to pass on a working app and fail on the same app with a bug in it.",
                      actions=[{"href": "#tests/%d" % nxt[0], "text": "Start with test 1" if not many else "Go on with test %d" % nxt[0], "kind": "primary"}] if nxt else [])
        rows = []
        for x in self.lessons:
            done = x["n"] in codes
            rows.append({"n": x["n"], "title": x["title"], "app": x["app_name"], "state": "done" if done else "draft" if self._draft(x["n"]).get("manual") else "",
                         "name": T.parse(codes[x["n"]])["name"] if done else ""})
        self.rows_panel.items = rows
        n = self.dom_nodes
        px.set_text(n["s_text"], "%d of 10 tests so far. Run them together and see how many of the bugs we know about your suite would catch." % many if many
                    else "Tests that pass end up here, as one suite you can run.")
        px.set_text(n["s_kept"], "Kept in your account. Drafts stay in this browser." if self.signed_in else "Kept in this browser only. With a free account they are kept for you.")
        self.suite_box.visible = False
        self.suite_button.visible = self.save_button.visible = bool(many)
        self.list_part.visible = True

    @handle("suite_button", "click")
    def suite_button_click(self, **event_args):
        r = state.call("first_suite", dict((str(k), v) for k, v in self._codes().items()))
        if not r:
            return
        self.suite_panel.items = [{"name": x["app"] + ": " + x["name"], "ok": x["ok"]} for x in r["tests"]]
        self.suite_box.visible = True
        bits = ["%d of the %d in %s" % (a["caught"], a["of"], a["name"]) for a in r["apps"]]
        px.set_text(self.dom_nodes["s_head"], "Your suite: %d of %d green" % (len([1 for x in r["tests"] if x["ok"]]), len(r["tests"])))
        px.set_text(self.dom_nodes["s_text"], "Put in one at a time, it catches these known bugs: %s. A handful of tests never catches everything; that is why testers also explore." % ", ".join(bits)
                    if bits else "None of the tests is green yet.")

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        codes = self._codes()
        groups = {}
        for x in self.lessons:
            if x["n"] in codes:
                groups.setdefault(x["app"], []).append(T.parse(codes[x["n"]]))
        out = ["// Written in QA Mastery's first ten automated tests, on practice apps that are invented products.",
               "// Shown for learning: this file was never run. The practice apps have no address of their own.",
               "import { test, expect } from '@playwright/test';", ""]
        for app in ["kettle", "rooms", "copper", "fern"]:
            if app in groups:
                out += ["// " + bench.APPS[app]["name"]] + T.playwright(app, groups[app]).split("\n")[2:]   # its own import line is there already
        anvil.media.download(anvil.BlobMedia("text/plain", "\n".join(out).encode("utf-8"), name="first-tests.spec.ts"))

    # ------------------------------------------------------------------------------------------- the workbench
    def _work(self, n):
        self.n, self.x = n, self.lessons[n - 1]
        x, d, nodes = self.x, self._draft(n), self.dom_nodes
        kept = self.done.get(n) or {}
        px.title("Test %d: %s" % (n, x["title"]))
        px.set_text(nodes["w_title"], "%d. %s" % (n, x["title"]))
        px.set_text(nodes["w_need"], "%s. %s" % (x["app_name"], x["need"]))
        px.set_text(nodes["w_learn"], x["learn"])
        px.set_text(nodes["words"], WORDS)
        self.rules_panel.items = x["rules"]
        m = d.get("manual") or kept.get("manual") or {}
        self.title_box.text, self.steps_box.text, self.expected_box.text = m.get("title") or "", m.get("steps") or "", m.get("expected") or ""
        for box, top in ((self.title_box, 120), (self.steps_box, 1200), (self.expected_box, 300), (self.code_box, T.MAX_CODE)):
            state.set_control_attr(box, "maxlength", top)
        state.set_control_attr(self.code_box, "id", "qx-code")
        state.set_control_attr(self.code_box, "spellcheck", "false")
        self.steps_box.placeholder = "Put one Mint tea in the basket" if n == 1 else ""
        self.code_box.text = d.get("code") or kept.get("code") or x["start"]
        self.point_line.visible = self.verdict_box.visible = self.way_part.visible = self.way_button.visible = False
        self._stage(bool(m) and bool(d.get("code") or kept.get("code")))
        self.work_part.visible = True
        self._refresh()

    def _stage(self, coding):
        self.manual_part.visible, self.code_part.visible = not coding, coding
        self.newest.visible = False   # _refresh shows it again when there is a line
        self.dom_nodes["side"].classList.toggle("qx-first", not coding)  # on a phone the form comes before the shop while writing for a person
        self.turn_button.text = "Go to the code" if (self.code_box.text or "").strip() else "Turn it into code"

    def _manual(self):
        return {"title": (self.title_box.text or "").strip(), "steps": (self.steps_box.text or "").strip(), "expected": (self.expected_box.text or "").strip()}

    def edit_manual(self, event):
        self._stage(False)
        state.focus(self.title_box)

    @handle("turn_button", "click")
    def turn_button_click(self, **event_args):
        m = self._manual()
        if len(m["title"]) < 5 or not m["steps"] or not m["expected"]:
            state.toast("Write all three first: what it protects, the steps, and what you should see.", "error")
            return
        if not (self.code_box.text or "").strip():
            steps = [x.strip().lstrip("0123456789.-) ") for x in m["steps"].split("\n") if x.strip()][:20]
            out = ['test "%s"' % m["title"].replace('"', "'")]
            for i, x in enumerate(steps):
                out += ["# %d. %s" % (i + 1, x), ""]
            self.code_box.text = "\n".join(out + ["# Expected: " + " ".join(m["expected"].split()), ""])
        self._keep(manual=m, code=self.code_box.text)
        self._stage(True)
        self._refresh()
        if window.innerWidth <= 980:   # one column: the shop is above the code, so go there first
            window.scrollTo(0, 0)
        else:
            state.focus(self.code_box)

    def _refresh(self):
        """Run the lines so far on the correct build and show where they lead."""
        app, test = self.x["app"], T.parse(self.code_box.text)
        self.test = test
        r = T.run(app, [], test)
        self.s = r["runs"][0]["s"]
        self.bench.draw(bench.view(app, self.s))
        n, many = self.dom_nodes, len([x for x in T.steps(test) if x["kind"] != "expect"])
        px.set_text(n["w_state"], state.plural(many, "step") + " so far" if many else "A fresh start")
        written = [t.strip() for t in (self.code_box.text or "").split("\n") if t.strip() and not t.strip().startswith("#") and not t.strip().lower().startswith("test ")]
        self.newest.visible = bool(written) and self.code_part.visible   # css shows it on narrow screens only, where the code is out of view
        px.set_text(n["w_last"], written[-1] if written else "")
        at, why = T.why(r)
        bad = bool(test["errors"]) or bool(at)
        if test["errors"]:
            say = "Line %d: %s" % (test["errors"][0][0], test["errors"][0][1])
        elif at:
            say = "Line %d: %s" % (at, why)
        elif not T.steps(test):
            say = "Click in the app, or type the line for your first step."
        elif not T.checks(test):
            say = "So far so good. Now the check: press Check a value."
        else:
            say = "Green on the correct build. Run it on both builds."
        px.set_text(n["c_say"], say)
        n["c_say"].className = "qx-codesay" + (" qx-codebad" if bad else "")
        px.set_text(n["pw"], T.playwright(app, [test]) if T.steps(test) and not test["errors"] else "Write a line first.")

    @handle("code_box", "change")
    def code_box_change(self, **event_args):
        self._keep(code=self.code_box.text)
        self._refresh()

    def _add(self, line, check=False):
        """Put a line in: an action under the next step that has no code yet, a check at the end."""
        lines = (self.code_box.text or "").split("\n")
        code = [i for i, t in enumerate(lines) if t.strip() and not t.strip().startswith("#") and not t.strip().lower().startswith("test ")]
        last = code[-1] if code else -1
        at = None
        if not check:
            for i, t in enumerate(lines):
                if i > last and t.strip().startswith("# ") and t.strip()[2:3].isdigit():
                    at = i + 1
                    break
            if at is None and last >= 0:
                at = last + 1
        if at is None:
            while lines and not lines[-1].strip():
                lines.pop()
            at = len(lines)
        if at < len(lines) and not lines[at].strip():
            lines[at] = line
        else:
            lines.insert(at, line)
        self.code_box.text = "\n".join(lines)
        self.code_box_change()

    @handle("bench", "did")
    def bench_did(self, act, **event_args):
        if self.manual_part.visible:
            _, err = bench.do(self.x["app"], self.s, act)   # looking around before the code: nothing is written down
            if not err:
                self.bench.draw(bench.view(self.x["app"], self.s))
            return
        line = T.line_for(self.x["app"], self.s, act)
        if self.test["errors"] or T.why(T.run(self.x["app"], [], self.test))[0]:
            state.toast("Repair the line that is marked first. The app is waiting there.", "error")
            self.bench.draw(bench.view(self.x["app"], self.s))
        elif line:
            self._add(line)

    @handle("check_button", "click")
    def check_button_click(self, **event_args):
        self.bench.flush()
        if self.manual_part.visible:
            state.toast("Write the test for a person first.")
            return
        self.point_line.visible = True
        self.bench.point(True)

    def see_code(self, event):
        self.code_box.scroll_into_view(smooth=True)

    def point_cancel(self, event):
        self.point_line.visible = False
        self.bench.point(False)

    @handle("bench", "pointed")
    def bench_pointed(self, field, **event_args):
        self.point_cancel(None)
        self._add('expect "%s" to be ""' % bench.seen(self.x["app"], self.s)[field][0], check=True)
        el = state.control(self.code_box)
        getattr(el, "focus")()
        at = len(self.code_box.text) - 1
        el.setSelectionRange(at, at)

    @handle("undo_button", "click")
    def undo_button_click(self, **event_args):
        lines = (self.code_box.text or "").split("\n")
        for i in reversed(range(len(lines))):
            t = lines[i].strip()
            if t and not t.startswith("#") and not t.lower().startswith("test "):
                lines[i] = ""
                self.code_box.text = "\n".join(lines)
                self.code_box_change()
                return

    # ------------------------------------------------------------------------------------------- the verdict
    @handle("run_button", "click")
    def run_button_click(self, **event_args):
        self.bench.flush()
        code, m = self.code_box.text, self._manual()
        self.run_button.enabled = False
        try:
            r = state.call("check_first_test", self.n, code, m, px.today())
        finally:
            self.run_button.enabled = True
        if not r:
            return
        v, n = r["result"], self.dom_nodes
        good = v["verdict"] == "passed"
        px.set_text(n["v_head"], v["head"])
        px.set_text(n["v_text"], v["text"])
        self.verdict_box.classes["qx-ok"] = good
        self.verdict_box.visible, self.bug_part.visible = True, good
        if good:
            b = v["bug"]
            px.set_text(n["b_title"], "The bug it caught: " + b["title"] + (" (and %d more)" % b["more"] if b["more"] else ""))
            px.set_text(n["b_cause"], b["cause"])
            px.set_text(n["b_how"], b["how"])
            last = self.n == len(self.lessons)
            n["b_next"].setAttribute("href", "#tests" if last else "#tests/%d" % (self.n + 1))
            px.set_text(n["b_next"], "Run all ten as a suite" if last else "Next: " + self.lessons[self.n]["title"])
            self._way(v["way"])
            self._keep(passed=code, code=code, manual=m)
            if r["xp_gained"]:
                state.toast("+%d XP" % r["xp_gained"], "ok")
            if last:
                px.confetti()
        else:
            self.tries += 1
            self.way_button.visible = self.tries >= 2
        self.verdict_box.scroll_into_view(smooth=True)

    def _way(self, text):
        px.set_text(self.dom_nodes["way"], text)
        self.way_part.visible, self.way_button.visible = True, False

    @handle("way_button", "click")
    def way_button_click(self, **event_args):
        r = state.call("show_first_test", self.n, self.code_box.text)
        if r:
            self._way(r["way"])

    @handle("hint_button", "click")
    def hint_button_click(self, **event_args):
        hints, box = self.x["hints"], self.dom_nodes["hints"]
        if self.hinted < len(hints):
            li = getattr(box.ownerDocument, "createElement")("li")
            li.textContent = hints[self.hinted]
            box.appendChild(li)
            self.hinted += 1
        self.hint_button.visible = self.hinted < len(hints)
