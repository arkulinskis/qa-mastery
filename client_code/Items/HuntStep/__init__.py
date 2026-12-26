from anvil import *

from ._anvil_designer import HuntStepTemplate


class HuntStep(HuntStepTemplate):
    """One thing the learner did in this session. item = {n, say}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["n"].textContent = str(self.item["n"])
        self.dom_nodes["say"].textContent = self.item["say"]
