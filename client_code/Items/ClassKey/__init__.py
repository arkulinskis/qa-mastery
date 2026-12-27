from anvil import *

from ._anvil_designer import ClassKeyTemplate


class ClassKey(ClassKeyTemplate):
    """One planted bug, for the instructor. item = {n, title, cause, how, rule, sev, says}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["n"].textContent = str(x["n"])
        n["t"].textContent = x["title"]
        n["r"].textContent = "%s severity. Rule: %s." % (x["sev"], x["rule"])
        n["c"].textContent = x["cause"]
        n["s"].textContent = "Shortest way: " + ", then ".join(x["says"]) + "."
