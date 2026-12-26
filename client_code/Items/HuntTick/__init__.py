from anvil import *

from ._anvil_designer import HuntTickTemplate


class HuntTick(HuntTickTemplate):
    """A step that can be left out of a report. item = {n, say, on} (on is kept up to date for the page)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["n"].textContent = str(self.item["n"])
        self.box.text = self.item["say"]
        self.box.checked = self.item["on"]

    @handle("box", "change")
    def box_change(self, **event_args):
        self.item["on"] = self.box.checked
        self.parent.raise_event("x-ticked")
