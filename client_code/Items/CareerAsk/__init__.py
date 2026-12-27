from anvil import *

from ._anvil_designer import CareerAskTemplate


class CareerAsk(CareerAskTemplate):
    """Something job ads ask for. item = {term, said, module, learn}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        said = x["said"]
        n["t"].textContent = x["term"]
        n["s"].textContent = ("You said it in line %s" % ", ".join(str(i) for i in said)) if said else "Still to learn"
        n["s"].className = "qx-pass2" if said else "qx-todo"
        n["l"].textContent = "" if said else x["learn"]
        n["a"].hidden = bool(said)
        n["a"].setAttribute("href", "#module/" + x["module"])
