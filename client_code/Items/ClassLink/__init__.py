from anvil import *

from ._anvil_designer import ClassLinkTemplate


class ClassLink(ClassLinkTemplate):
    """One of my classes. item = {id, name, line}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["a"].setAttribute("href", "#class/" + x["id"])
        n["t"].textContent = x["name"]
        n["l"].textContent = x["line"]
