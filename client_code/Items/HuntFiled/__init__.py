from anvil import *

from ._anvil_designer import HuntFiledTemplate


class HuntFiled(HuntFiledTemplate):
    """A report that was sent. item = {title, verdict, head, score}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        good = x["verdict"] == "found"
        n["ic"].className = "ic ic-check qx-s-found" if good else "ic ic-x qx-s-missed"
        n["t"].textContent = x["title"]
        n["s"].textContent = x["head"]
        n["p"].textContent = str(x["score"]) if good else ""
