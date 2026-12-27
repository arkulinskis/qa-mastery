from anvil import *

from ._anvil_designer import ClassReportTemplate


class ClassReport(ClassReportTemplate):
    """One report of a learner in a class. item = {title, verdict, head, text, score, says, actual, expected, rule, sev, impact}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        good = x["verdict"] == "found"
        n["t"].textContent = x["title"]
        n["h"].textContent = "%s, %d of 100" % (x["head"], x["score"]) if good else x["head"]
        n["h"].className = "qx-pass2" if good else "qx-todo"
        n["x"].textContent = x["text"]
        n["s"].textContent = "Steps: " + ", then ".join(x["says"]) + "."
        n["e"].textContent = "Expected \"%s\", saw \"%s\". %s severity%s." % (x["expected"], x["actual"], x["sev"], ", rule: " + x["rule"] if x["rule"] else "")
        n["i"].textContent = "Who it hurts: " + x["impact"] if x["impact"] else ""
