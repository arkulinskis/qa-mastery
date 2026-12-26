from anvil import *

from ._anvil_designer import HuntRuleTemplate


class HuntRule(HuntRuleTemplate):
    """One rule of a practice app. item = [id, title, text]."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["t"].textContent = self.item[1]
        self.dom_nodes["p"].textContent = self.item[2]
