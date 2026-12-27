"""Public tester profile (#tester): a page of practice results a member can show to somebody, with the evidence behind each one.

Off until the member turns it on. Everything on it comes from rows the server wrote itself; the member chooses the sections and adds
nothing but the name typed in their profile. Never an email address, and never a name that is only the start of one (C.shown_name).

    bugs    hunts that were finished: reports that reproduce, run again on the server while the page is made (Hunt.judge)
    tests   the first ten automated tests they passed, run again on the server as well
    labs    labs whose goal was reached. The browser reported those, so the page says "not checked again"
    certs   certificates, each with its verification page

card() makes the page for everybody: the member's preview, the public page. Class builds are left out: what somebody does in a class is
between them and the instructor. Turned off, deleted and never existed give the same answer. Deleting removes the row and the code.
"""
import secrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import bench as B
from . import common as C
from . import testscript as T
from . import FirstTests, Hunt as H, Labs
from . import hunt_answers as A

SECTIONS = ["bugs", "tests", "labs", "certs"]
MAX_BUGS, MAX_HUNTS = 24, 12
LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"
GONE = "There is no profile at this address."


def _bugs(user):
    """Reports of finished hunts that reproduce, newest hunts first."""
    out, seen = [], set()
    rows = [r for r in app_tables.hunts.search(tables.order_by("finished", ascending=False), user=user, status="done") if not H.is_class(int(r["build"])) and not r["is_demo"]]
    for r in rows[:MAX_HUNTS]:
        app, build = r["app"], int(r["build"])
        if app not in B.APPS:
            continue
        reports = H.clean_data(r["data"])["reports"]
        verdicts, _ = H._judge_all(app, A.planted(app, build), reports, quick=True)
        for rep, v in zip(reports, verdicts):
            if v["verdict"] != "found" or (app, build, v["bug"]) in seen or len(out) >= MAX_BUGS:
                continue
            seen.add((app, build, v["bug"]))
            rule = [x[1] for x in B.APPS[app]["rules"] if x[0] == rep["rule"]]
            out.append({"title": rep["title"], "app": B.APPS[app]["name"], "build": H.build_name(build), "sev": H.SEV[rep["sev"]], "steps": B.run(app, [], rep["steps"])[2],
                        "expected": rep["expected"], "actual": rep["actual"], "rule": rule[0] if rule else "", "when": C.iso(r["finished"]), "href": "#hunt/%s/%d" % (app, build)})
    return out


def _tests(user):
    out = []
    for n, r in sorted(FirstTests.mine(user).items()):
        x = FirstTests.BY_N[n]
        if T.judge(x["app"], FirstTests.targets(x), r["code"])["verdict"] == "passed":
            out.append({"title": r["name"], "app": B.APPS[x["app"]]["name"], "code": r["code"], "when": C.iso(r["created"]), "href": "#tests/%d" % n})
    return out


def _labs(user):
    first = {}
    for r in app_tables.lab_runs.search(tables.order_by("created"), user=user):
        if r["lab"] in Labs.LAB_BY_ID and r["lab"] not in first:
            first[r["lab"]] = r["created"]
    return [{"title": Labs.LAB_BY_ID[k]["title"], "goal": Labs.LAB_BY_ID[k]["goal"], "when": C.iso(v), "href": "#labs/" + k} for k, v in first.items()]


def _certs(user):
    from . import Curriculum as K
    return [{"title": K.credential_name(r["track"]), "when": C.iso(r["issued"]), "href": "#verify/" + r["code"]}
            for r in app_tables.credentials.search(tables.order_by("issued"), user=user, revoked=False)]


def card(user, name, show):
    """The page, for whoever looks: {name, sections: {id: [items]}}. Only the chosen sections are even worked out."""
    make = {"bugs": _bugs, "tests": _tests, "labs": _labs, "certs": _certs}
    return {"name": name, "sections": dict((s, make[s](user)) for s in SECTIONS if s in show)}


def _mine(me):
    return app_tables.tester_profiles.get(user=me)


def _show(v):
    return [s for s in SECTIONS if isinstance(v, (list, tuple)) and s in v]


@anvil.server.callable(require_user=True)
def my_tester_profile(show=None):
    """The member's own settings and a preview of exactly what others would see (for the sections in `show`)."""
    me = C.require_user()
    if C.rate_limited("tester_mine", 60, 600):
        return C.fail("Please wait a moment.")
    row = _mine(me)
    chosen = _show(show) if show is not None else list(row["show"] or []) if row is not None else list(SECTIONS)
    return C.ok(on=bool(row is not None and row["shown"]), exists=row is not None, code=row["code"] if row is not None and row["shown"] else "", show=chosen,
                name=C.shown_name(me), card=card(me, C.shown_name(me), chosen))


@anvil.server.callable(require_user=True)
def save_tester_profile(on, show):
    """Turn it on or off and choose the sections. The name is always the one in the member's profile."""
    me = C.require_user()
    on, show = on is True, _show(show)
    if on and not C.shown_name(me):
        return C.fail("Type the name you want to be known by in your profile first. It can't be your email address or the start of it.")
    if on and not show:
        return C.fail("Choose at least one section.")
    return _save(me, on, show)


@tables.in_transaction
def _save(me, on, show):
    me = C.lock(me)
    row = _mine(me)
    if row is None:
        code = "".join(secrets.choice(LETTERS) for _ in range(12))
        app_tables.tester_profiles.add_row(user=me, code=code, shown=on, name=C.shown_name(me), show=show, created=C.now(), updated=C.now(), is_demo=False)
    else:
        code = row["code"]
        row.update(shown=on, name=C.shown_name(me), show=show, updated=C.now())
    return C.ok(on=on, code=code if on else "")


@anvil.server.callable(require_user=True)
@tables.in_transaction
def delete_tester_profile():
    """The row and its address are gone. Turned on again later, the profile gets a new address."""
    me = C.lock(C.require_user())
    for r in app_tables.tester_profiles.search(user=me):
        r.delete()
    return C.ok()


@anvil.server.callable
def get_tester_profile(code):
    """Public, by its code. Off, deleted and wrong codes get the same answer."""
    if C.rate_limited("tester", 60, 600):
        return C.fail("Too many lookups. Please wait a few minutes.")
    code = C.text(code, 40).lower()
    row = app_tables.tester_profiles.get(code=code) if len(code) == 12 else None
    user = C.live_user(row["user"]) if row is not None else None
    if row is None or user is None or not row["shown"] or not user["enabled"]:
        return C.fail(GONE)
    name = C.shown_name(user)   # today's name: somebody who changed it is not kept under the old one
    if not name:
        return C.fail(GONE)
    return C.ok(card=card(user, name, list(row["show"] or [])))
