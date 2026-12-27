from anvil import *

from ._anvil_designer import ReleaseRowTemplate


class ReleaseRow(ReleaseRowTemplate):
    """One risk after comparing. item = {name, mine, ours, say, why}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["t"].textContent = x["name"]
        n["mine"].textContent = str(x["mine"])
        n["ours"].textContent = str(x["ours"])
        n["mb"].style.width = "%d%%" % int(round(x["mine"] / 0.6))
        n["ob"].style.width = "%d%%" % int(round(x["ours"] / 0.6))
        n["say"].textContent = x["say"]
        n["why"].textContent = x["why"]
