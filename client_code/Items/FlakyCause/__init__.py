from anvil import *

from ._anvil_designer import FlakyCauseTemplate


class FlakyCause(FlakyCauseTemplate):
    """A likely cause of a flaky test. item = {rank, title, points, why, first, confirm, fix}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["n"].textContent = str(x["rank"])
        n["t"].textContent = x["title"]
        n["p"].textContent = "%d points" % x["points"]
        n["w"].innerHTML = ""
        for text in x["why"]:
            li = getattr(n["w"].ownerDocument, "createElement")("li")
            li.textContent = text
            n["w"].appendChild(li)
        n["first"].textContent = x["first"]
        n["confirm"].textContent = x["confirm"]
        n["fix"].textContent = x["fix"]
