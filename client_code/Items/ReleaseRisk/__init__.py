from anvil import *

from ._anvil_designer import ReleaseRiskTemplate


class ReleaseRisk(ReleaseRiskTemplate):
    """One risk to spend minutes on. item = {id, name, facts, min, step, top}. Raises x-minutes(risk, change) on its parent."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["t"].textContent = x["name"]
        n["f"].textContent = x["facts"]
        n["f"].hidden = not x["facts"]
        n["less"].setAttribute("aria-label", "Less time for: " + x["name"])
        n["more"].setAttribute("aria-label", "More time for: " + x["name"])
        self.show(True)

    def show(self, room):
        """room: are there minutes left to give?"""
        x, n = self.item, self.dom_nodes
        n["m"].textContent = str(x["min"])
        n["less"].disabled = x["min"] <= 0
        n["more"].disabled = x["min"] >= x["top"] or not room

    def less_click(self, event):
        self.parent.raise_event("x-minutes", risk=self.item["id"], change=-self.item["step"])

    def more_click(self, event):
        self.parent.raise_event("x-minutes", risk=self.item["id"], change=self.item["step"])
