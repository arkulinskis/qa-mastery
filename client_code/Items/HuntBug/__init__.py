from anvil import *
from anvil.js import window

from ._anvil_designer import HuntBugTemplate

STATE = {"found": ("Reported and reproduced", "#15803d"), "past": ("It was on your screen, and you walked past it", "#d97706"), "missed": ("You never got to it", "#dc2626")}


class HuntBug(HuntBugTemplate):
    """One planted bug in the debrief. item = an entry of debrief["items"] (server_code/Hunt.py)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["ic"].innerHTML = window.PX.beetle(34)
        n["ic"].style.color = STATE[x["state"]][1]
        n["title"].textContent = x["title"]
        n["state"].textContent = "%s. %s severity." % (STATE[x["state"]][0], x["sev"])
        n["state"].className = "qx-state qx-s-" + x["state"]
        if x["past"]:
            p = x["past"]
            n["past"].hidden = False
            n["past"].textContent = "In session %d, step %d (%s), %s showed \"%s\"." % (p["session"], p["step"], p["say"], p["label"], p["shown"])
        n["rule"].textContent = x["rule"] + ":"
        n["rule_text"].textContent = x["rule_text"]
        n["cause"].textContent = x["cause"]
        n["how"].textContent = x["how"]
        n["mod"].textContent = x["module_title"]
        n["mod"].setAttribute("href", "#module/" + x["module"])
        for say in x["steps"]:
            li = window.document.createElement("li")
            li.textContent = say
            n["steps"].appendChild(li)
