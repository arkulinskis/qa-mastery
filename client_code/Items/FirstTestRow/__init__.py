from anvil import *

from ._anvil_designer import FirstTestRowTemplate


class FirstTestRow(FirstTestRowTemplate):
    """One of the ten first tests. item = {n, title, app, state: "" | "draft" | "done", name}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["link"].setAttribute("href", "#tests/%d" % x["n"])
        n["n"].textContent = str(x["n"])
        n["n"].className = "qx-ftn" + (" qx-ftdone" if x["state"] == "done" else "")
        n["t"].textContent = x["title"]
        n["a"].textContent = x["name"] if x["state"] == "done" and x["name"] else x["app"]
        n["s"].textContent = {"done": "Passed", "draft": "Started"}.get(x["state"], "")
