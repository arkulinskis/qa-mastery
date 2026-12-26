import json

from anvil import *
from anvil.js import window

from ._anvil_designer import HuntAppTemplate
from ... import bench, state

# a few moves, so the picture shows the app in use (on a correct build: nothing is given away)
SHOW = {"kettle": [["add", "pot"], ["add", "mint"], ["set", "code", "POT5"], ["apply"]], "rooms": [["set", "room", "fir"], ["set", "day", "Tue"]],
        "copper": [["set", "to", "bo"], ["set", "amount", "80"], ["send"]], "fern": [["ask", "window"], ["ask", "delivery"]]}


class HuntApp(HuntAppTemplate):
    """One practice app on #hunt. item = an app from get_hunts()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["name"].textContent = x["name"]
        n["who"].textContent = x["who"]
        n["blurb"].textContent = x["blurb"]
        n["bugs"].textContent = "%d planted bugs" % x["bugs"]
        n["tests"].textContent = "%d of %d team tests green" % (x["tests"], x["tests"])
        n["mins"].textContent = "about %d minutes" % x["minutes"]
        n["go"].setAttribute("href", "#hunt/%s/%d" % (x["id"], x["next"]))
        n["go"].textContent = ("Go on with build %d" if x["started"] else "Hunt in build %d") % x["next"]
        if x["locked"]:
            n["badge"].hidden = False
            n["badge"].textContent = "Lifetime access"
        if x["done"]:
            n["done"].hidden = False
            n["done"].textContent = "Done: " + ", ".join("build %d, %d of %d bugs, score %d" % (d["build"], d["found"], d["planted"], d["score"]) for d in x["done"])
        s, err, says = bench.run(x["id"], [], SHOW[x["id"]])
        window.QX.still(n["shot"], json.dumps(bench.view(x["id"], s)))
