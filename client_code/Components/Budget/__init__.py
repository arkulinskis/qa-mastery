from anvil import *

from ._anvil_designer import BudgetTemplate
from ..Sieve import suite_data

BUDGET = 15   # pipeline minutes a run may take
STEP = {"u": 250, "a": 50, "e": 15}
TOP = {"u": 3000, "a": 800, "e": 240}


class Budget(BudgetTemplate):
    """Spend 15 pipeline minutes on three layers of tests and watch which of 40 bugs reach the users (QX.suite: the same model as
    the Suite shape lab, so the lab and the landing can never disagree)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.n = {"u": 200, "a": 50, "e": 150}
        self._draw()

    def _draw(self):
        n, d = self.n, suite_data(self.n["u"], self.n["a"], self.n["e"])
        nodes = self.dom_nodes
        for k in ("u", "a", "e"):
            nodes[k].textContent = "%d" % n[k]
        mins = d["minutes"]
        over = mins > BUDGET
        nodes["meter"].className = "qx-meter qx-over" if over else "qx-meter"
        nodes["fill"].style.transform = "scaleX(%.3f)" % min(1.0, mins / BUDGET)
        time = "%.0f of your %d pipeline minutes used" % (mins, BUDGET)
        if over:
            text = "%s: over budget. %d of 40 bugs still get through." % (time, d["floor"])
        elif d["ok"]:
            text = "%s. Only %d of 40 bugs get through. That is a healthy shape." % (time, d["floor"])
        else:
            text = "%s. %d of 40 bugs get through." % (time, d["floor"])
        nodes["say"].textContent = text
        self.sieve.show(d, "Of 40 bugs, unit tests catch %d, API tests %d, end-to-end tests %d, and %d reach the users." % (
            d["layers"][0]["stop"], d["layers"][1]["stop"], d["layers"][2]["stop"], d["floor"]))

    def _set(self, u, a, e):
        self.n = {"u": u, "a": a, "e": e}
        self._draw()

    def _move(self, k, by):
        v = max(0, min(TOP[k], self.n[k] + by * STEP[k]))
        if v != self.n[k]:
            self.n[k] = v
            self._draw()

    @handle("cone_button", "click")
    def cone_button_click(self, **event_args):
        self._set(200, 50, 150)

    @handle("unit_button", "click")
    def unit_button_click(self, **event_args):
        self._set(3000, 0, 0)

    @handle("mix_button", "click")
    def mix_button_click(self, **event_args):
        self._set(1500, 300, 60)

    def unit_less(self, event):
        self._move("u", -1)

    def unit_more(self, event):
        self._move("u", 1)

    def api_less(self, event):
        self._move("a", -1)

    def api_more(self, event):
        self._move("a", 1)

    def e2e_less(self, event):
        self._move("e", -1)

    def e2e_more(self, event):
        self._move("e", 1)
