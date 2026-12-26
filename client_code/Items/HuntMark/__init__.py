from anvil import *

from ._anvil_designer import HuntMarkTemplate


class HuntMark(HuntMarkTemplate):
    """One mark of a report. item = {label, got, of, note}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["l"].textContent = x["label"]
        n["p"].textContent = "%d of %d" % (x["got"], x["of"])
        n["t"].textContent = x["note"]
        n["t"].hidden = not x["note"]
