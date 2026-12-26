from anvil import *

from ._anvil_designer import HuntTestTemplate


class HuntTest(HuntTestTemplate):
    """One automated test. item = {name, ok, note}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["s"].textContent = "pass" if x["ok"] else "FAIL"
        n["s"].className = "qx-pass" if x["ok"] else "qx-fail"
        n["t"].textContent = x["name"] + (": " + x["note"] if x.get("note") else "")
