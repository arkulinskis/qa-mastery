from anvil import *

from ._anvil_designer import CareerLineTemplate


class CareerLine(CareerLineTemplate):
    """One line of experience. item = {n, text, terms, out, skipped}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["n"].textContent = str(x["n"])
        n["out"].textContent = x["out"]
        n["note"].textContent = " ".join((["Also: " + ", ".join(x["terms"][2:]) + "."] if len(x["terms"]) > 2 else []) + (["The part that says you have not done it yet adds nothing."] if x["skipped"] else [])
                                         + (["No testing term fits. It stays as you wrote it."] if not x["terms"] and not x["skipped"] else []))
