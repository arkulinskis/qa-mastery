"""Classroom mode (#class): an instructor gives a class its own build of a practice app and sees what each learner reports.

A class has rounds. A round is one app and one build number from Hunt.CLASS_BASE up, so a class build is never one of the public builds
and never one of somebody's own hunts. "Reset the shop" adds a round with new bugs; every hunt of an earlier round stays with the
learner who played it. Learners play it at #hunt/<app>/<build> like any other hunt (Hunt.py keeps and judges it).

What the instructor gets about a learner comes from two functions only, line() and findings(), and only for builds of this class. The
learner's own class page is made by the same two, so everybody can see exactly what is seen about them. Learners never get anything about
each other, not even how many they are. Leaving ends the sharing at once (it is worked out from the membership every time).

Free: FREE_SEATS learners a class. The class pack (items_config "classpack", one payment for one class) gives PACK_SEATS and all four apps.
Without a Stripe key nothing is offered and classes stay at FREE_SEATS.
"""
import re
import secrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import bench as B
from . import common as C
from . import Hunt as H
from . import hunt_answers as A
from . import ItemShop
from . import Lifetime

FREE_SEATS, PACK_SEATS, PACK = 8, 40, "classpack"
MAX_OWN, MAX_JOINED, MAX_ROUNDS = 6, 6, 40
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # no 0 O 1 I L


# ------------------------------------------------------------------------------------------- who may do what
def _ref(cls):
    return cls.get_id()


def has_pack(cls):
    return ItemShop._bought(cls["owner"], PACK, _ref(cls))


def seats(cls):
    return PACK_SEATS if has_pack(cls) else FREE_SEATS


def _apps(owner, pack):
    """The apps a class may use: the two free ones, and all four with the class pack or the owner's lifetime access (or while nothing is sold)."""
    return list(H.ORDER) if pack or not Lifetime.gate_on() or Lifetime.unlocked(owner, was_free=True) else list(H.FREE_APPS)


def _class(class_id):
    return C.row_by_id(app_tables.classes, class_id)


def _own(me, class_id):
    cls = _class(class_id)
    return cls if cls is not None and cls["owner"] == me else None


def _member(me, cls):
    for r in app_tables.class_members.search(classroom=cls, user=me):
        return r
    return None


def _members(cls):
    return [r for r in app_tables.class_members.search(tables.order_by("joined"), classroom=cls) if C.live_user(r["user"]) is not None]


def _teacher(cls):
    return C.shown_name(C.live_user(cls["owner"])) or "The instructor"


def _rounds(cls):
    return list(cls["rounds"] or [])


def may_play(me, app, build):
    """Hunt.py asks: is this a build of a class this person teaches or is in, or a hunt they already have?"""
    classes = [r["classroom"] for r in app_tables.class_members.search(user=me)] + list(app_tables.classes.search(owner=me))
    if any(r["app"] == app and r["build"] == build for cls in classes if cls is not None for r in _rounds(cls)):
        return True
    return len(app_tables.hunts.search(user=me, app=app, build=build)) > 0


# ------------------------------------------------------------------------------------------- what is shared
def _row(user, rnd):
    """(the hunt that counts, how many are finished): the best finished one, else the open one."""
    rows = list(app_tables.hunts.search(user=user, app=rnd["app"], build=rnd["build"]))
    done = [r for r in rows if r["status"] == "done"]
    if done:
        return max(done, key=lambda r: r["score"] or 0), len(done)
    return (rows[0] if rows else None), 0


def line(user, rnd):
    """One learner in one round, for the overview: {name, status, filed, back, bugs (which of the six), score, minutes}."""
    row, finished = _row(user, rnd)
    out = {"name": C.shown_name(user) or C.NO_NAME, "status": "none", "filed": 0, "back": 0, "bugs": [], "score": None, "minutes": 0, "tries": finished}
    if row is None:
        return out
    bugs, data = A.planted(rnd["app"], int(rnd["build"])), H.clean_data(row["data"])
    verdicts, taken = H._judge_all(rnd["app"], bugs, data["reports"], quick=True)
    out.update(status=row["status"], filed=len(verdicts), back=sum(1 for v in verdicts if v["verdict"] != "found"), bugs=sorted(bugs.index(b) for b in taken),
               score=int(row["score"] or 0) if row["status"] == "done" else None, minutes=int(round(data["seconds"] / 60.0)))
    return out


def findings(user, rnd):
    """Every report of one learner in one round, with the verdict: the words they wrote, the steps, and what the replay showed."""
    row, _ = _row(user, rnd)
    if row is None:
        return []
    app, data = rnd["app"], H.clean_data(row["data"])
    verdicts, _ = H._judge_all(app, A.planted(app, int(rnd["build"])), data["reports"])
    rules = dict((r[0], r[1]) for r in B.APPS[app]["rules"])
    out = []
    for r, v in zip(data["reports"], verdicts):
        out.append({"title": r["title"], "verdict": v["verdict"], "head": v["head"], "text": v["text"], "score": v["score"], "says": B.run(app, [], r["steps"])[2],
                    "actual": r["actual"], "expected": r["expected"], "rule": rules.get(r["rule"], ""), "sev": H.SEV[r["sev"]], "impact": r["impact"]})
    return out


def answer_key(rnd):
    """For the instructor: the six bugs of a round."""
    rules = dict((r[0], r[1]) for r in B.APPS[rnd["app"]]["rules"])
    out = []
    for i, b in enumerate(A.planted(rnd["app"], int(rnd["build"]))):
        x = A.ANSWERS[b]
        out.append({"n": i + 1, "title": x["title"], "cause": x["cause"], "how": x["how"], "rule": rules[x["rule"]], "sev": H.SEV[x["sev"]], "says": B.run(rnd["app"], [], x["steps"])[2]})
    return out


def _round_public(rnd, n):
    return {"n": n + 1, "app": rnd["app"], "app_name": B.APPS[rnd["app"]]["name"], "build": rnd["build"], "at": rnd["at"]}


def _pick(cls, n):
    """(round, index): the newest when n isn't one of them. n counts from 1."""
    rounds = _rounds(cls)
    i = C.whole(n, len(rounds), 1, len(rounds)) - 1
    return rounds[i], i


# ------------------------------------------------------------------------------------------- reading
@anvil.server.callable(require_user=True)
def my_classes():
    me = C.require_user()
    own = [{"id": c.get_id(), "name": c["name"], "people": len(_members(c)), "seats": seats(c), "app_name": B.APPS[c["app"]]["name"]}
           for c in app_tables.classes.search(tables.order_by("created"), owner=me)]
    joined = [{"id": r["classroom"].get_id(), "name": r["classroom"]["name"], "teacher": _teacher(r["classroom"]), "app_name": B.APPS[r["classroom"]["app"]]["name"]}
              for r in app_tables.class_members.search(tables.order_by("joined"), user=me) if r["classroom"] is not None]
    return C.ok(teaching=own, learning=joined, name=C.shown_name(me), free=FREE_SEATS, apps=[{"id": a, "name": B.APPS[a]["name"]} for a in _apps(me, False)])


@anvil.server.callable(require_user=True)
def get_class(class_id, round_no=None):
    """The class page. The instructor gets everybody's line and the answer key; a learner gets their own line and reports, nothing else."""
    me = C.require_user()
    cls = _class(class_id)
    own = cls is not None and cls["owner"] == me
    if cls is None or not (own or _member(me, cls) is not None):
        return C.fail("That class doesn't exist, or you are not in it.")
    rnd, i = _pick(cls, round_no)
    out = {"id": cls.get_id(), "name": cls["name"], "own": own, "round": _round_public(rnd, i), "newest": i == len(_rounds(cls)) - 1,
           "rounds": [_round_public(r, k) for k, r in enumerate(_rounds(cls))]}
    if not own:
        return C.ok(teacher=_teacher(cls), line=line(me, rnd), reports=findings(me, rnd), **out)
    pack = has_pack(cls)
    people = [dict(line(r["user"], rnd), id=r.get_id(), joined=C.iso(r["joined"])) for r in _members(cls)]
    return C.ok(code=cls["code"], people=people, key=answer_key(rnd), seats=PACK_SEATS if pack else FREE_SEATS, pack=pack, pack_seats=PACK_SEATS,
                sold=ItemShop.gate_on(), price=ItemShop.product(PACK)["price"], apps=[{"id": a, "name": B.APPS[a]["name"]} for a in _apps(me, pack)], **out)


@anvil.server.callable(require_user=True)
def class_findings(class_id, member_id, round_no=None):
    """The instructor opens one learner."""
    me = C.require_user()
    cls = _own(me, class_id)
    r = C.row_by_id(app_tables.class_members, member_id) if cls is not None else None
    if r is None or r["classroom"] != cls or C.live_user(r["user"]) is None:
        return C.fail("That person isn't in this class.")
    rnd, _ = _pick(cls, round_no)
    return C.ok(line=line(r["user"], rnd), reports=findings(r["user"], rnd))


def _by_code(code):
    code = C.text(code, 20).upper().replace("-", "").replace(" ", "")
    return app_tables.classes.get(code=code) if re.fullmatch("[%s]{8}" % LETTERS, code) else None


@anvil.server.callable(require_user=True)
def class_invite(code):
    """What somebody reads before joining: whose class it is, and what will be seen."""
    me = C.require_user()
    if C.rate_limited("class_code", 20, 600):
        return C.fail("Too many tries. Wait a few minutes, then type the code again.")
    cls = _by_code(code)
    if cls is None or C.live_user(cls["owner"]) is None:
        return C.fail("No class has that code. Ask your instructor for it again.")
    return C.ok(id=cls.get_id(), name=cls["name"], teacher=_teacher(cls), own=cls["owner"] == me, already=_member(me, cls) is not None,
                my_name=C.shown_name(me) or C.NO_NAME, app_name=B.APPS[cls["app"]]["name"], full=len(_members(cls)) >= seats(cls))


# ------------------------------------------------------------------------------------------- changing
def _new_code():
    while True:
        code = "".join(secrets.choice(LETTERS) for _ in range(8))
        if app_tables.classes.get(code=code) is None:
            return code


def _new_round(app):
    return {"app": app, "build": H.CLASS_BASE + secrets.randbelow(H.CLASS_TOP - H.CLASS_BASE + 1), "at": C.iso(C.now())}


@anvil.server.callable(require_user=True)
def create_class(name, app="kettle"):
    me = C.require_user()
    name = C.text(name, 60)
    if len(name) < 2:
        return C.fail("Give the class a name.")
    if not C.shown_name(me):
        return C.fail("Type your name in your profile first, so learners know whose class it is.")
    if app not in _apps(me, False):
        return C.fail("Pick one of the practice apps.")
    return _create(me, name, app)


@tables.in_transaction
def _create(me, name, app):
    me = C.lock(me)
    if len(app_tables.classes.search(owner=me)) >= MAX_OWN:
        return C.fail("You have %d classes. Close one first." % MAX_OWN)
    rnd = _new_round(app)
    row = app_tables.classes.add_row(name=name, code=_new_code(), owner=me, app=app, build=rnd["build"], rounds=[rnd], created=C.now(), touched=C.now(), is_demo=False)
    return C.ok(id=row.get_id())


@anvil.server.callable(require_user=True)
def join_class(code, agree):
    me = C.require_user()
    if C.rate_limited("class_join", 20, 600):
        return C.fail("Too many tries. Wait a few minutes, then try again.")
    cls = _by_code(code)
    if cls is None or C.live_user(cls["owner"]) is None:
        return C.fail("No class has that code. Ask your instructor for it again.")
    if agree is not True:
        return C.fail("Tick the box first. Nothing is shared without it.")
    if cls["owner"] == me:
        return C.fail("This is your own class. Send the code to your learners.")
    return _join(me, cls.get_id(), seats(cls))


@tables.in_transaction
def _join(me, class_id, room):
    me, cls = C.lock(me), _class(class_id)
    if cls is None:
        return C.fail("This class was closed.")
    cls["touched"] = C.now()   # the class row is the lock for its seats
    if _member(me, cls) is not None:
        return C.ok(id=class_id)
    if len(app_tables.class_members.search(user=me)) >= MAX_JOINED:
        return C.fail("You are in %d classes. Leave one first." % MAX_JOINED)
    if len(_members(cls)) >= room:
        return C.fail("This class is full. Your instructor can make room.")
    app_tables.class_members.add_row(classroom=cls, user=me, joined=C.now(), is_demo=False)
    return C.ok(id=class_id)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def leave_class(class_id):
    me = C.lock(C.require_user())
    cls = _class(class_id)
    for r in app_tables.class_members.search(classroom=cls, user=me) if cls is not None else []:
        r.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def reset_class(class_id, app, seen_build):
    """A new round with new bugs. seen_build = the build the instructor was looking at, so two clicks (or two windows) make one round."""
    me = C.require_user()
    cls = _own(me, class_id)
    if cls is None:
        return C.fail("You don't teach that class.")
    if app not in _apps(me, has_pack(cls)):
        return C.fail("Pick one of the practice apps.")
    if C.rate_limited("class_reset", 20, 3600):
        return C.fail("That's a lot of resets in one hour. Try again later.")
    return _reset(me, class_id, app, C.whole(seen_build, 0, 0, H.CLASS_TOP))


@tables.in_transaction
def _reset(me, class_id, app, seen_build):
    C.lock(me)
    cls = _own(me, class_id)
    if cls is None:
        return C.fail("You don't teach that class.")
    if int(cls["build"]) != seen_build:
        return C.ok(changed=False)
    rnd, rounds = _new_round(app), _rounds(cls)
    if len(rounds) >= MAX_ROUNDS:
        return C.fail("This class has had %d rounds. Start a new class for the next ones." % MAX_ROUNDS)
    cls.update(app=app, build=rnd["build"], rounds=rounds + [rnd], touched=C.now())
    return C.ok(changed=True)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def remove_from_class(class_id, member_id):
    me = C.lock(C.require_user())
    cls = _own(me, class_id)
    r = C.row_by_id(app_tables.class_members, member_id) if cls is not None else None
    if r is None or r["classroom"] != cls:
        return C.fail("That person isn't in this class.")
    r.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
@tables.in_transaction
def renew_class_code(class_id):
    """A new code; the old one stops working. People who joined stay."""
    me = C.lock(C.require_user())
    cls = _own(me, class_id)
    if cls is None:
        return C.fail("You don't teach that class.")
    cls["code"] = _new_code()
    return C.ok(code=cls["code"])


@anvil.server.callable(require_user=True)
def close_class(class_id):
    """Ends the class for everybody. Hunts stay with the learners. A class with the pack is emptied and kept: the pack belongs to it."""
    me = C.require_user()
    cls = _own(me, class_id)
    if cls is None:
        return C.fail("You don't teach that class.")
    return _close(me, class_id, has_pack(cls))


@tables.in_transaction
def _close(me, class_id, keep):
    C.lock(me)
    cls = _own(me, class_id)
    if cls is None:
        return C.fail("You don't teach that class.")
    cls["touched"] = C.now()
    for r in app_tables.class_members.search(classroom=cls):
        r.delete()
    if not keep:
        cls.delete()
    return C.ok(kept=keep)
