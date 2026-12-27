import json

import anvil.js
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import ReleaseTemplate
from ... import px, router, state

KEY = "release-split"


class Release(ReleaseTemplate):
    """#release and #release/<id>: two hours before a release, split the minutes over the risks, then compare with this course's worked
    answer (server_code/Release.py). No score. The split is kept in this browser only."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.hero.set(fig="riskplan", title="Two hours before release", crumbs=[["#labs", "Labs"], [None, "Two hours before release"]],
                      lead="You can't test it all. Give each risk its minutes, then see how this course would have spent them, and why.")
        self.d = anvil.server.call("get_releases")
        try:
            self.kept = json.loads(str(state.store_get(KEY) or "{}"))
        except ValueError:   # something else wrote under this name: start fresh
            self.kept = {}
        if not isinstance(self.kept, dict):
            self.kept = {}
        self.risks_panel.add_event_handler("x-minutes", self._minutes)
        self.buttons = []
        for i, x in enumerate(self.d["items"]):
            b = window.document.createElement("button")
            b.textContent = "Release %d" % (i + 1)
            b.setAttribute("type", "button")
            b.setAttribute("data-id", x["id"])
            b.setAttribute("title", x["title"])
            self.buttons.append(b)
            b.addEventListener("click", anvil.js.report_exceptions(self._pick))
            self.dom_nodes["pick"].appendChild(b)
        ids = [x["id"] for x in self.d["items"]]
        self._open(args[0] if args and args[0] in ids else ids[0])

    def _pick(self, event):
        self._open(str(event.currentTarget.getAttribute("data-id")))
        router.replace("release", self.x["id"])

    def _open(self, rid):
        self.x = [x for x in self.d["items"] if x["id"] == rid][0]
        for b in self.buttons:
            on = str(b.getAttribute("data-id")) == rid
            b.className = "on" if on else ""
            b.setAttribute("aria-pressed", "true" if on else "false")
        px.set_text(self.dom_nodes["r_title"], self.x["title"])
        px.set_text(self.dom_nodes["r_story"], self.x["story"])
        mine = self.kept.get(rid) or {}
        self.risks = [dict(r, min=int(mine.get(r["id"]) or 0), step=self.d["step"], top=self.d["top"]) for r in self.x["risks"]]
        self.risks_panel.items = self.risks
        self.answer_part.visible = False
        self._left()

    def _left(self):
        left = self.d["total"] - sum(r["min"] for r in self.risks)
        px.set_text(self.dom_nodes["left"], "%d of %d minutes left" % (left, self.d["total"]) if left else "All %d minutes are spent" % self.d["total"])
        self.dom_nodes["meter"].style.transform = "scaleX(%.3f)" % (1 - left / float(self.d["total"]))
        for row in self.risks_panel.get_components():
            getattr(row, "show")(left > 0)

    def _minutes(self, risk, change, **event_args):
        left = self.d["total"] - sum(r["min"] for r in self.risks)
        for r in self.risks:
            if r["id"] == risk and 0 <= r["min"] + change <= r["top"] and change <= left:
                r["min"] += change
        self.kept[self.x["id"]] = dict((r["id"], r["min"]) for r in self.risks)
        state.store_set(KEY, json.dumps(self.kept))
        self._left()

    @handle("reset_button", "click")
    def reset_button_click(self, **event_args):
        self.kept[self.x["id"]] = {}
        state.store_set(KEY, json.dumps(self.kept))
        self._open(self.x["id"])

    @handle("compare_button", "click")
    def compare_button_click(self, **event_args):
        r = state.call("compare_release", self.x["id"], dict((x["id"], x["min"]) for x in self.risks))
        if not r:
            return
        self.rows_panel.items = r["rows"]
        box = self.dom_nodes["sources"]
        box.innerHTML = ""
        for s in r["sources"]:
            li, a = window.document.createElement("li"), window.document.createElement("a")
            a.textContent = s["label"]
            for k, v in (("href", s["url"]), ("target", "_blank"), ("rel", "noopener")):
                a.setAttribute(k, v)
            li.appendChild(a)
            box.appendChild(li)
        self.answer_part.visible = True
        getattr(self.dom_nodes["a_head"], "focus")()
        self.answer_part.scroll_into_view(smooth=True)
