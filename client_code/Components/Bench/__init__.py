import json

import anvil.js
from anvil import *
from anvil.js import window

from ._anvil_designer import BenchTemplate


class Bench(BenchTemplate):
    """A practice app on its device: draw(bench.view(...)), point(True) to let the learner point at what is wrong, mark(field).
    Raises did(act) and pointed(field). What the app does is decided in bench.py; the JavaScript only paints."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._dev = window.QX.device(self.dom_nodes["box"], anvil.js.report_exceptions(self._did), anvil.js.report_exceptions(self._pointed))

    def _did(self, text):
        self.raise_event("did", act=json.loads(str(text)))

    def _pointed(self, field):
        self.raise_event("pointed", field=str(field))

    def draw(self, view):
        self._dev.draw(json.dumps(view))

    def point(self, on):
        self._dev.point(bool(on))

    def mark(self, field):
        self._dev.mark(field or "")

    def flush(self):
        """Text that was typed but not confirmed yet becomes a step."""
        self._dev.flush()
