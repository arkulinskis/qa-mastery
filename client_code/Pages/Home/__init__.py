from anvil import *
from anvil.js import window

from ._anvil_designer import HomeTemplate
from ... import px, state


def _greeting():
    h = window.Date().getHours()
    return "Good morning" if h < 12 else "Good afternoon" if h < 18 else "Good evening"


class Home(HomeTemplate):
    """#home (Operate): the member's dashboard from get_dashboard: rank, XP and streak; one next step (review or module);
    the Bug Hunt with the member's own totals in the 3D sieve; programs; this week's plan; practice rooms; case of the day; credentials and
    Honour Roll only when there is something to show."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        code, claimed = state.store_get("check_code"), state.store_get("check_claimed")
        if code and code != claimed:  # a readiness check taken before signing in joins the account
            state.call_quiet("claim_check", code)
            state.store_set("check_claimed", code)
        d = state.call("get_dashboard", px.today())
        if d:
            self._draw(d)

    def _draw(self, d):
        me, n = d["me"], self.dom_nodes
        r = me["rank"]
        first = ((state.me() or {}).get("name") or "").split(" ")[0]
        px.set_text(n["greeting"], "%s, %s" % (_greeting(), first) if first else _greeting())
        bits = [me["title"]] if me.get("title") else []
        if d["learned"]:
            bits.append("%d of %d drills learned" % (d["learned"], d["total_items"]))
        if d["modules_done"]:
            bits.append("%d of %d modules complete" % (d["modules_done"], d["modules_total"]))
        if d["credentials"]:
            bits.append(state.plural(len(d["credentials"]), "credential"))
        px.set_text(n["sub"], " · ".join(bits) or "Pick up one module, then go and hunt for bugs.")
        px.set_text(n["rank"], r["rank"])
        px.set_text(n["xp"], "%d XP" % me["xp"])
        into = 100 if not r["next_at"] else int(round(100.0 * (me["xp"] - r["floor"]) / (r["next_at"] - r["floor"])))
        self.rank_bar.pct = into
        px.set_text(n["next_rank"], "%d XP to %s" % (r["next_at"] - me["xp"], r["next"]) if r["next"] else "The highest rank")
        px.set_text(n["streak"], state.plural(me["streak"], "day") if me["streak"] else "Study today to start a streak")
        self.week_panel.items = d["week"]
        self._lead(d)
        self._hunt(d["hunt"])
        self._plan(d.get("plan"))
        tracks = {t["id"]: t for t in d["tracks"]}
        self.exams_panel.items = [tracks[i] for i in d["ready_exam"] if i in tracks]
        self.exams_panel.visible = bool(d["ready_exam"])
        going = [t for t in d["tracks"] if t["status"].get("started") or t["status"].get("certified")]
        self.tracks_panel.items = going or d["tracks"][:3]   # a new member sees three to choose from, not ten rows of 0%
        self.creds_panel.items = d["credentials"]
        self.creds_part.visible = bool(d["credentials"])
        c = d["case"]
        self.case_tone.text, self.case_tone.role = px.tone_badge(c["tone"])
        px.set_text(n["case_where"], "%s · %s" % (c["company"], c["year"]))
        px.set_text(n["case_title"], c["title"])
        px.set_text(n["case_summary"], c["summary"])
        n["case_link"].setAttribute("href", "#cases/" + c["id"])
        self._practice(d.get("check"), d.get("loop"))
        self.honour_panel.items = [dict(h, compact=True) for h in d["honour"]]
        self.honour_part.visible = bool(d["honour"])

    def _lead(self, d):
        """One next step: what is due, else the module to carry on with; the other one is a quiet link beside it."""
        n, due, nx = self.dom_nodes, d["due"], d.get("next")
        self.lead_steps.visible = False
        px.set_text(n["due_text"], "%s due today" % state.plural(due, "drill") if due else "No drills due today.")
        n["lead_then"].hidden = True
        n["next_img"].innerHTML = px.fig((nx or {}).get("fig") or "core-risk")
        if nx:
            st, where = nx["status"], "%s, module %d" % (nx["track"], nx["n"])
            go = "Continue" if st["pct"] else "Begin"
        if due:
            px.set_text(n["lead_title"], "Review %s" % state.plural(due, "drill"))
            px.set_text(n["lead_where"], "About %s" % state.plural(max(1, int(round(due * 0.25))), "minute"))
            px.set_text(n["lead_text"], "They come back just before you would forget them. A few minutes of recall keeps them for months.")
            self._go(n["lead_go"], "#study/review", "Start review")
            if nx:
                n["lead_then"].hidden = False
                n["lead_then"].setAttribute("href", "#module/" + nx["id"])
                px.set_text(n["lead_then"], "Then %s: %s" % ("continue" if st["pct"] else "begin", nx["title"]))
        elif nx:
            px.set_text(n["lead_title"], nx["title"])
            px.set_text(n["lead_where"], where)
            px.set_text(n["lead_text"], nx["summary"])
            self.lead_steps.visible = True
            self._step(n["st_read"], st["read"], "Briefing")
            self._step(n["st_drill"], st["learned"] == st["total"], "Drills %d/%d" % (st["learned"], st["total"]))
            self._step(n["st_ch"], st["challenge_passed"], "Challenge")
            self._go(n["lead_go"], "#module/" + nx["id"], go)
        else:
            px.set_text(n["lead_title"], "Every program you started is complete")
            px.set_text(n["lead_where"], "")
            px.set_text(n["lead_text"], "Choose the next program and keep building toward the Quality Architect credential.")
            self._go(n["lead_go"], "#tracks", "Browse programs")

    def _go(self, node, href, label):
        node.setAttribute("href", href)
        px.set_text(node, label)

    def _hunt(self, h):
        n, wk, op = self.dom_nodes, h["week"], h["open"]
        lost = h["planted"] - h["found"]
        if h["done"]:
            px.set_text(n["hunt_title"], "You caught %d of %d planted bugs" % (h["found"], h["planted"]))
            px.set_text(n["hunt_text"], "%s finished. %s on your screen without a report, and %d never came up." % (
                state.plural(h["done"], "build"), "%d were" % h["past"] if h["past"] != 1 else "1 was", lost - h["past"]))
            data = {"layers": [{"name": "Reported", "fine": 0.95, "stop": h["found"], "tone": "good"},
                               {"name": "Walked past", "fine": 0.35, "stop": h["past"], "tone": "warn"}],
                    "floor": lost - h["past"], "floorName": "Never reached"}
        else:
            px.set_text(n["hunt_title"], "Six bugs are loose in a real little app")
            px.set_text(n["hunt_text"], "Its own tests are green. Use the app, point at what is wrong, and write the shortest steps that show it. "
                        "Your report is run again to see if it holds.")
            data = {"layers": [{"name": "Reported", "fine": 0.95, "stop": 2, "tone": "good"}, {"name": "Walked past", "fine": 0.35, "stop": 3, "tone": "warn"}],
                    "floor": 1, "floorName": "Never reached"}
        self.sieve_note.visible = not h["done"]
        self.sieve.show(data, "%s%d bugs reported, %d walked past, %d never reached" % (
            "" if h["done"] else "Example: ", data["layers"][0]["stop"], data["layers"][1]["stop"], data["floor"]))
        self.hunt_gap.visible = bool(h["gap"])
        if h["gap"]:
            n["hunt_gap_link"].setAttribute("href", "#module/" + h["gap"]["id"])
            px.set_text(n["hunt_gap_link"], h["gap"]["title"])
        if op:
            self._go(n["hunt_go"], "#hunt/%s/%d" % (op["app"], op["build"]), "Carry on with %s" % op["name"])
        else:
            self._go(n["hunt_go"], "#hunt" if h["done"] else "#hunt/kettle/1", "Pick a build" if h["done"] else "Start with Corner Kettle")
        self._go(n["hunt_week"], "#hunt/%s/%d" % (wk["app"], wk["build"]), "This week's build: %s%s" % (wk["name"], ", done" if wk["done"] else ""))

    def _practice(self, c, lp):
        n = self.dom_nodes
        n["check_val"].hidden = not c
        if c:
            n["check_link"].setAttribute("href", "#check/" + c["code"])
            weak = (" · gaps: " + ", ".join(c["weak"])) if c.get("weak") else ""
            px.set_text(n["check_sub"], "%s · %s%s" % (c["band"], px.date(c["created"], "short"), weak))
            px.set_text(n["check_val"], "%d/%d" % (c["score"], c["of"]))
        n["loop_val"].hidden = not lp
        if lp:
            n["loop_link"].setAttribute("href", "#loop/" + lp["id"])
            px.set_text(n["loop_sub"], "%s · %s · average %d%%" % (lp["title"], px.date(lp["finished"], "short"), lp["score"]))
            px.set_text(n["loop_val"], lp["verdict"])

    def _plan(self, p):
        self.plan_card.visible, self.noplan_card.visible = bool(p), not p
        self.plan_link.visible = bool(p)
        if not p:
            return
        w = p.get("week")
        if w:
            meta = "Week %d of %d · %s" % (w["n"], p["total_weeks"], p["goal_label"])
            if p.get("behind"):
                meta += " · %s behind" % state.plural(p["behind"], "week")
            self.plan_panel.items = w["steps"]
        else:
            meta = "Every step done. Time to aim for the next credential."
            self.plan_panel.items = []
        px.set_text(self.dom_nodes["plan_meta"], meta)

    def _step(self, node, ok, label):
        node.className = "ui-badge good" if ok else "ui-badge"
        node.innerHTML = '<i class="ic ic-%s"></i>' % ("check" if ok else "clock")
        node.appendChild(window.document.createTextNode(label))
