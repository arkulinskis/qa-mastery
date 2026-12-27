from anvil import *

from ._anvil_designer import StudioCompareTemplate


class StudioCompare(StudioCompareTemplate):
    """One part of a bug report: the learner's beside a strong one, and why it is written that way. item = {label, mine, model, why}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["label"].textContent = x["label"]
        n["mine"].textContent = x["mine"] or "You left this empty."
        n["model"].textContent = x["model"]
        n["why"].textContent = x["why"]
