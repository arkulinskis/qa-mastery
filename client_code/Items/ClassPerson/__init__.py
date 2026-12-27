from anvil import *

from ._anvil_designer import ClassPersonTemplate


class ClassPerson(ClassPersonTemplate):
    """One learner, for the instructor. item = {id, name, status, filed, back, bugs, score, minutes, tries}. Raises x-open(member) and x-remove(member, name)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["t"].textContent = x["name"]
        n["dots"].innerHTML = "".join('<i class="on"></i>' if i in x["bugs"] else "<i></i>" for i in range(6))
        found = len(x["bugs"])
        n["dots"].setAttribute("role", "img")
        n["dots"].setAttribute("aria-label", "%d of 6 bugs found%s" % (found, ": number " + ", ".join(str(i + 1) for i in x["bugs"]) if found else ""))
        if x["status"] == "none":
            n["s"].textContent = "Not started"
        else:
            bits = ["%d reports" % x["filed"] if x["filed"] != 1 else "1 report"]
            if x["back"]:
                bits.append("%d sent back" % x["back"])
            bits.append("%d min" % x["minutes"])
            bits.append("finished, score %d" % x["score"] if x["score"] is not None else "still playing")
            n["s"].textContent = ", ".join(bits)
        n["open"].hidden = not x["filed"]
        n["open"].setAttribute("aria-label", "Open the reports of " + x["name"])
        n["out"].setAttribute("aria-label", "Remove %s from the class" % x["name"])

    def open_click(self, event):
        self.parent.raise_event("x-open", member=self.item["id"])

    def out_click(self, event):
        self.parent.raise_event("x-remove", member=self.item["id"], name=self.item["name"])
