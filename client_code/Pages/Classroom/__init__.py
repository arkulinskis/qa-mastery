import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import ClassroomTemplate
from ... import items, px, router, state
from ...Dialogs.LinkBox import LinkBox

SEES = ["the name in your profile: %s", "in this class's rounds: every report you send, with its title, steps, values, severity and who it hurts", "what became of each report, how many of the six bugs you found and your score",
        "the minutes you spent on the round"]


class Classroom(ClassroomTemplate):
    """#class = my classes · #class/join/<code> = what I would share, then join · #class/<id> = one class (server_code/Classroom.py).

    The instructor resets the practice shop for everybody (a new round with other bugs) and opens each learner's reports. A learner sees
    their own page exactly as the instructor does. Playing happens in Bug Hunt (#hunt/<app>/<build>)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.args = args
        for p in ("list_part", "join_part", "class_part", "missing_part"):
            getattr(self, p).visible = False
        self.people_panel.add_event_handler("x-open", self._open_member)
        self.people_panel.add_event_handler("x-remove", self._remove_member)
        if len(args) >= 2 and args[0] == "join":
            self._invite(args[1])
        elif args and args[0] != "join":
            self.cid = args[0]
            self._class()
        else:
            self._list()

    def _missing(self, text):
        px.set_text(self.dom_nodes["x_text"], text)
        self.missing_part.visible = True

    # ------------------------------------------------------------------------------------------- my classes
    def _list(self):
        self.hero.set(fig="lead-org", title="Classroom", crumbs=[["#hunt", "Bug Hunt"], [None, "Classroom"]],
                      lead="An instructor opens a class and everybody gets the same practice app with the same six bugs. Reset it, and there are six others.")
        d = state.call("my_classes")
        if not d:
            return
        self.learning_panel.items = [{"id": c["id"], "name": c["name"], "line": "%s, with %s" % (c["app_name"], c["teacher"])} for c in d["learning"]]
        self.no_learning.visible = not d["learning"]
        self.teaching_panel.items = [{"id": c["id"], "name": c["name"], "line": "%s, %d of %d places taken" % (c["app_name"], c["people"], c["seats"])} for c in d["teaching"]]
        px.set_text(self.dom_nodes["t_text"], "Up to %d learners in a class, free. You get a code to hand out." % d["free"])
        self.new_app_box.items = [(a["name"], a["id"]) for a in d["apps"]]
        state.set_control_attr(self.name_box, "maxlength", 60)
        state.set_control_attr(self.code_box, "maxlength", 12)
        self.list_part.visible = True

    @handle("create_button", "click")
    def create_button_click(self, **event_args):
        r = state.call("create_class", self.name_box.text, self.new_app_box.selected_value)
        if r:
            router.go("class", r["id"])

    @handle("code_box", "pressed_enter")
    @handle("look_button", "click")
    def look_button_click(self, **event_args):
        code = (self.code_box.text or "").strip()
        if code:
            router.go("class", "join", code)

    # ------------------------------------------------------------------------------------------- joining
    def _invite(self, code):
        r = anvil.server.call("class_invite", code)
        if not r.get("ok"):
            return self._missing(r["error"])
        if r["own"] or r["already"]:
            self.cid = r["id"]
            router.replace("class", r["id"])
            return self._class()
        n = self.dom_nodes
        self.code = code
        px.title("Join " + r["name"])
        px.set_text(n["j_title"], "Join %s" % r["name"])
        px.set_text(n["j_text"], "A class by %s, with the practice app %s.%s" % (r["teacher"], r["app_name"], " It is full at the moment." if r["full"] else ""))
        for i, text in enumerate(SEES):
            li = window.document.createElement("li")
            li.textContent = text % r["my_name"] if not i else text
            n["j_sees"].appendChild(li)
        self.join_button.enabled = not r["full"]
        self.join_part.visible = True

    @handle("join_button", "click")
    def join_button_click(self, **event_args):
        r = state.call("join_class", self.code, bool(self.agree_box.checked))
        if r:
            router.go("class", r["id"])

    # ------------------------------------------------------------------------------------------- one class
    def _class(self, round_no=None):
        r = anvil.server.call("get_class", self.cid, round_no)
        if not r.get("ok"):
            return self._missing(r["error"])
        self.c, n = r, self.dom_nodes
        rnd = r["round"]
        px.title(r["name"])
        px.set_text(n["c_title"], r["name"])
        px.set_text(n["c_sub"], "%s, round %d, since %s%s" % (rnd["app_name"], rnd["n"], px.date(rnd["at"], "long"), "" if r["newest"] else " (an earlier round)"))
        self.round_box.items = [("%d: %s" % (x["n"], x["app_name"]), x["n"]) for x in reversed(r["rounds"])]
        self.round_box.selected_value = rnd["n"]
        self.round_part.visible = len(r["rounds"]) > 1
        n["c_play"].setAttribute("href", "#hunt/%s/%d" % (rnd["app"], rnd["build"]))
        px.set_text(n["c_play"], "Open the practice app" if r["own"] else "Hunt for bugs")
        self.learner_part.visible, self.teacher_part.visible = not r["own"], r["own"]
        if r["own"]:
            self._teacher(r)
        else:
            self._learner(r)
        self.class_part.visible = True

    def _learner(self, r):
        n, x = self.dom_nodes, r["line"]
        px.set_text(n["l_head"], "What %s sees about you" % r["teacher"])
        px.set_text(n["l_line"], "%s: not started." % x["name"] if x["status"] == "none" else "%s: %s, %d of 6 bugs found, %s%s." % (
            x["name"], state.plural(x["filed"], "report"), len(x["bugs"]), state.plural(x["minutes"], "minute"), ", score %d" % x["score"] if x["score"] is not None else ", not finished"))
        self.mine_panel.items = r["reports"]
        px.set_text(n["l_note"], "This is all of it, for every round. If you leave, it ends at once; your hunts stay in your account.")

    def _teacher(self, r):
        n, many = self.dom_nodes, len(r["people"])
        px.set_text(n["p_head"], "%d of %d learners" % (many, r["seats"]))
        hit = [len([1 for p in r["people"] if i in p["bugs"]]) for i in range(6)]
        px.set_text(n["p_text"], "Nobody has joined yet. Hand out the code." if not many else
                    "Each dot is one of the six bugs. Found by nobody so far: %s." % (", ".join(str(i + 1) for i in range(6) if not hit[i]) or "none, all six were found by somebody"))
        self.people_panel.items = r["people"]
        self.key_panel.items = r["key"]
        self.found_part.visible = False
        px.set_text(n["code"], r["code"][:4] + "-" + r["code"][4:])
        self.app_box.items = [(a["name"], a["id"]) for a in r["apps"]]
        ids = [a["id"] for a in r["apps"]]
        now = r["rounds"][-1]["app"]
        self.app_box.selected_value = now if now in ids else ids[0]
        self.pack_part.visible = r["sold"] and not r["pack"]
        px.set_text(n["k_head"], "Room for %d learners" % r["pack_seats"])
        px.set_text(n["k_text"], "This class has %d free places. The class pack is one payment of $%d for this class: up to %d learners and all four practice apps." % (r["seats"], r["price"], r["pack_seats"]))

    @handle("round_box", "change")
    def round_box_change(self, **event_args):
        self._class(self.round_box.selected_value)

    def _open_member(self, member, **event_args):
        r = state.call("class_findings", self.cid, member, self.c["round"]["n"])
        if r:
            px.set_text(self.dom_nodes["f_head"], "Reports by " + r["line"]["name"])
            self.found_panel.items = r["reports"]
            self.found_part.visible = True
            getattr(self.dom_nodes["f_head"], "focus")()
            self.found_part.scroll_into_view(smooth=True)

    def _remove_member(self, member, name, **event_args):
        if confirm("%s keeps their own hunts. With the code they can join again." % name, title="Remove %s?" % name, buttons=[("Cancel", False), ("Remove", True)]):
            if state.call("remove_from_class", self.cid, member):
                self._class(self.c["round"]["n"])

    @handle("reset_button", "click")
    def reset_button_click(self, **event_args):
        if confirm("Everybody gets a fresh %s with six other bugs. What they found so far stays with them, and you can still open it under Round." % dict((v, k) for k, v in self.app_box.items)[self.app_box.selected_value],
                   title="Reset for the class?", buttons=[("Cancel", False), ("Reset", True)]):
            r = state.call("reset_class", self.cid, self.app_box.selected_value, self.c["rounds"][-1]["build"])
            if r:
                self._class()
                state.toast("Round %d is open" % self.c["round"]["n"] if r["changed"] else "Somebody already reset it. This is the newest round.", "ok")

    @handle("renew_button", "click")
    def renew_button_click(self, **event_args):
        if confirm("The old code and link stop working. People who joined stay.", title="Make a new code?", buttons=[("Cancel", False), ("New code", True)]):
            r = state.call("renew_class_code", self.cid)
            if r:
                self.c["code"] = r["code"]
                px.set_text(self.dom_nodes["code"], r["code"][:4] + "-" + r["code"][4:])

    @handle("link_button", "click")
    def link_button_click(self, **event_args):
        url = str(window.location.origin) + str(window.location.pathname) + "#class/join/" + self.c["code"]
        try:
            window.navigator.clipboard.writeText(url)
            state.toast("Copied", "ok")
        except Exception:
            alert(LinkBox(link=url), buttons=[], role="app-dialog")

    @handle("pack_button", "click")
    def pack_button_click(self, **event_args):
        items.offer("classpack", self.cid, back="#class/" + self.cid)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        if confirm("Everybody is taken out and you no longer see their reports. This can't be undone.", title="Close %s?" % self.c["name"], buttons=[("Cancel", False), ("Close it", True)]):
            r = state.call("close_class", self.cid)
            if r:
                state.toast("Emptied. The class pack stays with this class, so you can use it again." if r["kept"] else "Closed", "ok")
                router.go("class")

    @handle("leave_button", "click")
    def leave_button_click(self, **event_args):
        if confirm("The instructor stops seeing your reports at once. Your hunts stay in your account.", title="Leave %s?" % self.c["name"], buttons=[("Stay", False), ("Leave", True)]):
            if state.call("leave_class", self.cid):
                state.toast("You left the class", "ok")
                router.go("class")
