from anvil import *
from anvil.js import window

from ._anvil_designer import FlakyDoctorTemplate
from ... import flakydoctor as F
from ... import px, state


class FlakyDoctor(FlakyDoctorTemplate):
    """#flaky: paste a flaky test, tick what you noticed, get the likely causes in order. All of it happens here (flakydoctor.py):
    nothing is sent and nothing is kept. The same rules as a plain page for search engines: /flaky-test-doctor (FlakyPage.py)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.hero.set(fig="aut-flaky", title="Flaky test doctor", crumbs=[["#labs", "Labs"], [None, "Flaky test doctor"]],
                      lead="A test that passes and fails on the same code has a reason. Paste it, say what you have noticed, and get the likely causes in order, each with a way to be sure.")
        self.ticks: dict = {}
        doc = window.document
        for sid, _cause, label in F.SYMPTOMS:
            line, box = doc.createElement("label"), doc.createElement("input")
            line.className = "qx-sign"
            box.setAttribute("type", "checkbox")
            line.appendChild(box)
            line.appendChild(doc.createTextNode(label))
            self.dom_nodes["signs"].appendChild(line)
            self.ticks[sid] = box
        for text in F.UNSEEN:
            li = doc.createElement("li")
            li.textContent = text
            self.dom_nodes["unseen"].appendChild(li)
        state.set_control_attr(self.code_box, "maxlength", F.MAX_CODE)
        state.set_control_attr(self.error_box, "maxlength", F.MAX_ERROR)
        for box in (self.code_box, self.error_box):
            state.set_control_attr(box, "spellcheck", "false")
        self.out_part.visible = False

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        ticked = [sid for sid, box in self.ticks.items() if box.checked]
        if not (self.code_box.text or "").strip() and not (self.error_box.text or "").strip() and not ticked:
            state.toast("Paste the test, or tick something you noticed.", "error")
            return
        found = F.diagnose(self.code_box.text, self.error_box.text, ticked)["causes"]
        n = self.dom_nodes
        px.set_text(n["o_head"], "Start with the first one" if len(found) > 1 else "One suspect" if found else "No clue in what you gave")
        px.set_text(n["o_text"], "Most clues first. If the first confirm step comes out clean, go to the next." if found else
                    "None of the rules fits. Add the setup code and the error message, or run the test 100 times alone and 100 times with the others: the difference is a clue by itself.")
        self.causes_panel.items = [dict(c, rank=i + 1) for i, c in enumerate(found)]
        self.out_part.visible = True
        getattr(n["o_head"], "focus")()
        self.out_part.scroll_into_view(smooth=True)

    @handle("example_button", "click")
    def example_button_click(self, **event_args):
        self.code_box.text, self.error_box.text = F.EXAMPLE, F.EXAMPLE_ERROR
        for sid, box in self.ticks.items():
            box.checked = sid in F.EXAMPLE_SYMPTOMS
        self.go_button_click()
