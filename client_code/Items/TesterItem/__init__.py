from anvil import *

from ._anvil_designer import TesterItemTemplate


class TesterItem(TesterItemTemplate):
    """One piece of evidence on a tester profile. item = {title, sub, lines, code, href, link}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["t"].textContent = x["title"]
        n["s"].textContent = x["sub"]
        n["more"].hidden = not (x["lines"] or x["code"])
        for text in x["lines"]:
            p = getattr(n["l"].ownerDocument, "createElement")("p")
            p.textContent = text
            n["l"].appendChild(p)
        n["c"].hidden = not x["code"]
        n["c"].textContent = x["code"]
        n["a"].setAttribute("href", x["href"])
        n["a"].textContent = x["link"]
