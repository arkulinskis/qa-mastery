import json

from anvil import *
from anvil.js import window

from ._anvil_designer import SieveTemplate


class Sieve(SieveTemplate):
    """Bugs falling through nets, in 3D. show({layers: [{name, fine, stop, tone}], floor, floorName}, alt text) draws it; a flat
    picture stays where there is no WebGL. suite_data(unit, api, e2e) works the numbers out with the Suite shape lab's model."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._data, self._engine, self._on = None, None, False
        self.add_event_handler("show", self._on_show)
        self.add_event_handler("hide", self._on_hide)

    def show(self, data, alt=""):
        self._data = json.dumps(data)
        self.dom_nodes["box"].setAttribute("aria-label", alt or "Bugs caught by each net")
        if self._engine is not None:
            self._engine.set(self._data)
        elif self._on:
            self._mount()

    def _mount(self):
        if self._engine is None and self._data:
            self._engine = window.QX.sieve(self.dom_nodes["box"], self._data)

    def _on_show(self, **event_args):
        self._on = True
        self._mount()

    def _on_hide(self, **event_args):
        self._on = False
        if self._engine is not None:
            self._engine.stop()
            self._engine = None


def suite_data(unit, api, e2e):
    return json.loads(str(window.JSON.stringify(window.QX.suite(unit, api, e2e))))
