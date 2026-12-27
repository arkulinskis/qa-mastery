import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import TesterTemplate
from ... import px, router, state
from ...Dialogs.LinkBox import LinkBox

SECTIONS = ["bugs", "tests", "labs", "certs"]


class Tester(TesterTemplate):
    """#tester = my own tester profile: choose what is on it, look at it, turn it on or off, delete it. #tester/<code> = the page others see.
    Both draw the same card, made by the server from what it recorded itself (server_code/Tester.py)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.mine_part.visible = self.card_part.visible = self.missing_part.visible = False
        if args:
            self._public(args[0])
        elif state.me() is None:
            router.remember_after("#tester")
            self._missing("Sign in to make your own. A profile you were sent has a longer address.")
        else:
            self.hero.set(fig="director", title="Your tester profile", crumbs=[["#profile", "Your profile"], [None, "Tester profile"]],
                          lead="One page to show somebody what you can do: the bugs you found, the tests you wrote, with the evidence. It is off until you turn it on.")
            r = state.call("my_tester_profile")
            if r:
                for s in SECTIONS:
                    getattr(self, "show_" + s).checked = s in r["show"]
                    getattr(self, "show_" + s).add_event_handler("change", self._changed)
                self._mine(r)
                self.mine_part.visible = self.card_part.visible = True

    def _missing(self, text):
        px.set_text(self.dom_nodes["x_text"], text)
        self.missing_part.visible = True

    def _public(self, code):
        r = anvil.server.call("get_tester_profile", code)
        if not r.get("ok"):
            return self._missing(r["error"])
        px.title("Tester profile: " + r["card"]["name"])
        self._card(r["card"], "Tester profile")
        self.card_part.visible = True

    # ------------------------------------------------------------------------------------------- the page itself
    def _card(self, card, note):
        n, sec = self.dom_nodes, card["sections"]
        px.set_text(n["c_note"], note)
        px.set_text(n["c_name"], card["name"] or "(no name yet)")
        rows = {
            "bugs": [{"title": x["title"], "sub": "%s, %s. %s severity. %s" % (x["app"], x["build"][0].lower() + x["build"][1:], x["sev"], px.date(x["when"], "month")),
                      "lines": ["%d. %s" % (i + 1, t) for i, t in enumerate(x["steps"])] + ["Expected: " + x["expected"], "Actual: " + x["actual"]] + (["Rule: " + x["rule"]] if x["rule"] else []),
                      "code": "", "href": x["href"], "link": "Open this build and try it"} for x in sec.get("bugs") or []],
            "tests": [{"title": x["title"], "sub": "%s. %s" % (x["app"], px.date(x["when"], "month")), "lines": [], "code": x["code"], "href": x["href"], "link": "Open the exercise"} for x in sec.get("tests") or []],
            "labs": [{"title": x["title"], "sub": x["goal"] + " " + px.date(x["when"], "month"), "lines": [], "code": "", "href": x["href"], "link": "Open the lab"} for x in sec.get("labs") or []],
            "certs": [{"title": x["title"], "sub": px.date(x["when"], "month"), "lines": [], "code": "", "href": x["href"], "link": "Verify it"} for x in sec.get("certs") or []]}
        for s in SECTIONS:
            getattr(self, s + "_part").visible = bool(rows[s])
            getattr(self, s + "_panel").items = rows[s]
        self.empty_part.visible = not any(rows[s] for s in SECTIONS)

    # ------------------------------------------------------------------------------------------- my own settings
    def _chosen(self):
        return [s for s in SECTIONS if getattr(self, "show_" + s).checked]

    def _mine(self, r):
        n = self.dom_nodes
        self.on, self.exists = r["on"], r["exists"]
        px.set_text(n["m_head"], "It is on" if r["on"] else "It is off")
        px.set_text(n["m_text"], "People with the address see the page below. Changes count once you save them." if r["on"] else
                    "Nobody can see it. The page below is a preview, only for you." if r["name"] else
                    "Nobody can see it. To turn it on, type the name you want to be known by in your profile first.")
        self.on_button.text = "Save changes" if r["on"] else "Turn it on"
        self.off_button.visible, self.delete_button.visible = r["on"], r["exists"]
        self.link_box.visible = r["on"]
        if r["on"]:
            self.url = str(window.location.origin) + str(window.location.pathname) + "#tester/" + r["code"]
            n["link"].setAttribute("href", "#tester/" + r["code"])
            px.set_text(n["link"], self.url)
        self._card(r["card"], "Preview, exactly as others would see it")

    def _reload(self, *show):
        r = state.call("my_tester_profile", *show)
        if r:
            self._mine(r)

    def _changed(self, **event_args):
        self._reload(self._chosen())

    @handle("on_button", "click")
    def on_button_click(self, **event_args):
        was = self.on
        if state.call("save_tester_profile", True, self._chosen()):
            self._reload()
            state.toast("Saved" if was else "Your profile is on", "ok")

    @handle("off_button", "click")
    def off_button_click(self, **event_args):
        if state.call("save_tester_profile", False, self._chosen()):
            self._reload()
            state.toast("Off. The address shows nothing now.", "ok")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The address stops working for good. Your hunts, tests and certificates stay in your account.", title="Delete the profile?", buttons=[("Keep it", False), ("Delete", True)]):
            if state.call("delete_tester_profile"):
                self._reload()
                state.toast("Deleted", "ok")

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        try:
            window.navigator.clipboard.writeText(self.url)
            state.toast("Copied", "ok")
        except Exception:
            alert(LinkBox(link=self.url), buttons=[], role="app-dialog")
