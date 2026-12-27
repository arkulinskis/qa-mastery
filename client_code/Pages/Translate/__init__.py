import anvil.media
from anvil import *
from anvil.js import window

from ._anvil_designer import TranslateTemplate
from ... import careerwords as W
from ... import px, state
from ...Dialogs.LinkBox import LinkBox


class Translate(TranslateTemplate):
    """#translate: the learner's own experience in the words of job ads (careerwords.py). Runs here; nothing is sent or kept."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.hero.set(fig="lead", title="Career translator", crumbs=[["#labs", "Labs"], [None, "Career translator"]],
                      lead="You may have done more testing than your CV says. Write down what you did; get it back with the words test and automation job ads use, and a list of what they would still ask.")
        state.set_control_attr(self.text_box, "maxlength", W.MAX_TEXT)
        state.set_control_attr(self.ad_box, "maxlength", W.MAX_AD)
        self.out_part.visible = False

    @handle("go_button", "click")
    def go_button_click(self, **event_args):
        if len((self.text_box.text or "").strip()) < 10:
            state.toast("Write at least one line about something you did.", "error")
            return
        r = self.result = W.translate(self.text_box.text, self.ad_box.text)
        n = self.dom_nodes
        self.lines_panel.items = r["lines"]
        self.asks_panel.items = r["asks"]
        have = len([a for a in r["asks"] if a["said"]])
        px.set_text(n["a_head"], "What this ad asks for" if r["from_ad"] else "What automation job ads often ask for")
        if not r["asks"]:
            px.set_text(n["a_text"], "None of the terms we know is in this ad. Paste the part with the tasks and requirements.")
        else:
            px.set_text(n["a_text"], "Your lines show %d of %d. The rest is still to learn, or something you did and didn't write down. Add it only if it is true." % (have, len(r["asks"]))
                        + ("" if r["from_ad"] else " This is a general list of ours; paste a real ad to see what that one wants."))
        self.out_part.visible = True
        getattr(n["l_head"], "focus")()
        self.out_part.scroll_into_view(smooth=True)

    @handle("example_button", "click")
    def example_button_click(self, **event_args):
        if (self.text_box.text or "").strip() and self.text_box.text != W.EXAMPLE and not confirm("Replace your lines with an example?", buttons=[("Keep mine", False), ("Replace", True)]):
            return
        self.text_box.text = W.EXAMPLE
        self.go_button_click()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        text = W.as_text(self.result)
        try:
            window.navigator.clipboard.writeText(text)
            state.toast("Copied", "ok")
        except Exception:
            alert(LinkBox(link=text), buttons=[], role="app-dialog")

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        anvil.media.download(anvil.BlobMedia("text/plain", W.as_text(self.result).encode("utf-8"), name="my-experience.txt"))
