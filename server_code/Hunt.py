"""Bug Hunt (#hunt): working practice apps with planted bugs, and a judge that replays what the learner reports.

The apps are pure Python in client_code/bench.py: the browser runs them, and this module runs the very same code. A report is
a list of steps from a fresh start, one thing on the screen, the rule it breaks and the expected value. The judge replays the
steps on a fresh copy of the build and on a copy without bugs. No AI, no opinion: a report counts when the difference shows.

    judge(app, bugs, report, taken)   one report -> verdict (found | duplicate | fine | norepro | blocked) + marks out of 100
    debrief(app, build, data)         the whole hunt, recomputed from the raw steps: found, walked past, never reached, score

What stays secret until a hunt is finished: how many reports are still missing is told, what they are is not (hunt_answers.py).
Table hunts: user, app, build, status (open | done), data (the raw steps and reports), score, found, planted, started, finished,
created, is_demo. Free: two builds of Corner Kettle and Roomlight, and the build of the week. The rest is the lifetime unlock.
"""
import datetime as dt

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import bench as B
from . import common as C
from . import Curriculum as K
from . import Lifetime
from . import redpen
from . import hunt_answers as A

MAX_REPORT_STEPS = 40
MAX_SESSIONS, MAX_REPORTS, MAX_BUILD = 30, 25, 400
WEEK_BASE = 1000                      # build number 1000 + n = the build of the week n
CLASS_BASE, CLASS_TOP = 100000, 999999   # builds of one class each (Classroom.py): only the people in that class can open them
FREE_APPS, FREE_BUILDS = ("kettle", "rooms"), 2
XP_FINISH, XP_BUG = 10, 5
GONE = "(not on the screen)"

INFO = {
    "kettle": {"who": "A small online tea shop, two days before its spring sale", "minutes": 20,
               "blurb": "Baskets, two discount codes, delivery and a receipt. Small rules that touch the same total.",
               "charter": "Explore how discounts, delivery and gift wrap change the total, to find customers who pay the wrong amount."},
    "rooms": {"who": "Meeting rooms for an office of eighty people", "minutes": 25,
              "blurb": "Bookings, repeats, clashes and a clock change. Everything here is about time and limits.",
              "charter": "Explore booking, moving and cancelling near other bookings, to find rooms given away twice or refused for no reason."},
    "copper": {"who": "An app that sends money abroad", "minutes": 30,
               "blurb": "Fees with a floor and a ceiling, daily limits, exchange rates, a bad connection and an undo.",
               "charter": "Explore sending, losing the connection and undoing, to find money that appears, disappears or moves twice."},
    "fern": {"who": "A shop's support assistant in three languages", "minutes": 30,
             "blurb": "It answers, names its source and can pay refunds. Check what it says against the policy and against the books. "
                      "The answers are scripted, not a live AI model, so what you find can be repeated.",
             "charter": "Explore the same questions across customers, languages and long conversations, to find answers and refunds the policy doesn't allow."},
}
ORDER = ["kettle", "rooms", "copper", "fern"]
SEV = {3: "High", 2: "Medium", 1: "Low"}


# ------------------------------------------------------------------------------------------- builds
def week_build(day=None):
    """The build number of this week (it changes on Mondays)."""
    day = day or C.now().date()
    return WEEK_BASE + (day - dt.date(2026, 1, 5)).days // 7


def week_app(build):
    return FREE_APPS[build % 2]


def is_class(build):
    return build >= CLASS_BASE


def is_free(app, build):
    if is_class(build):
        return False
    if build >= WEEK_BASE:
        return build == week_build() and app == week_app(build)
    return app in FREE_APPS and build <= FREE_BUILDS


def valid(app, build):
    if app not in B.APPS or isinstance(build, bool) or not isinstance(build, int):
        return False
    if is_class(build):
        return build <= CLASS_TOP
    return 1 <= build <= MAX_BUILD or (WEEK_BASE < build <= week_build() and app == week_app(build))


def build_name(build):
    if is_class(build):
        return "Your class's build"
    return "Build of the week" if build >= WEEK_BASE else "Build %d" % build


def _num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def _open_to(me, app, build):
    """None when this person may play the build, else the message that says why not."""
    if is_class(build):
        from . import Classroom
        if me is None:
            return "This build belongs to a class. Sign in to open it."
        return None if Classroom.may_play(me, app, build) else "This build belongs to a class you are not in."
    if is_free(app, build) or not Lifetime.gate_on():
        return None
    if me is None:
        return "Sign in to open this build."
    if Lifetime.unlocked(me, was_free=True) or _my_done(me, app, build):   # a finished hunt stays open for good
        return None
    return Lifetime.LOCKED_MESSAGE


def _my_done(me, app, build):
    return len(app_tables.hunts.search(user=me, app=app, build=build, status="done")) > 0


# ------------------------------------------------------------------------------------------- cleaning what the browser sends
def clean_steps(steps, limit):
    out = []
    for a in (steps if isinstance(steps, (list, tuple)) else [])[:limit]:
        if isinstance(a, (list, tuple)) and 1 <= len(a) <= 3:
            out.append([str(x)[:40] for x in a])
    return out


def clean_report(r):
    r = r if isinstance(r, dict) else {}
    return {"steps": clean_steps(r.get("steps"), MAX_REPORT_STEPS), "field": C.text(r.get("field"), 40), "actual": C.text(r.get("actual"), 200),
            "expected": C.text(r.get("expected"), 200), "rule": C.text(r.get("rule"), 6), "title": C.text(r.get("title"), 140),
            "impact": C.text(r.get("impact"), 500), "sev": min(3, max(1, _num(r.get("sev")) or 2))}


def clean_data(data):
    data = data if isinstance(data, dict) else {}
    ses = [clean_steps(x, B.MAX_STEPS) for x in (data.get("sessions") or [])[:MAX_SESSIONS]]
    return {"sessions": [x for x in ses if x], "reports": [clean_report(r) for r in (data.get("reports") or [])[:MAX_REPORTS]],
            "seconds": min(86400, max(0, _num(data.get("seconds")))), "timed": bool(data.get("timed"))}


# ------------------------------------------------------------------------------------------- the judge
def _at(app, bugs, steps, field):
    """(what the field shows after the steps, error)"""
    s, err, _ = B.run(app, bugs, steps)
    if err:
        return None, err
    return B.seen(app, s).get(field, ("", GONE))[1], None


def _causes(app, bugs, steps, field, shown):
    """Which planted bugs make the field differ: take one away, and see if the field changes."""
    out = []
    for b in bugs:
        v, err = _at(app, [x for x in bugs if x != b], steps, field)
        if err or v != shown:
            out.append(b)
    if not out:   # two bugs with the same effect cover for each other: then look at each one alone
        right, _ = _at(app, [], steps, field)
        out = [b for b in bugs if _at(app, [b], steps, field)[0] != right]
    return out


PAIRS_UP_TO = 16   # trying every pair gets slow on long reports


def shortest(app, bugs, steps, field, bug):
    """Leave out every step that isn't needed to show this bug: one at a time from the last to the first, then two at a time
    (adding a thing and taking it away again only goes together)."""
    def shows(less):
        shown, err = _at(app, bugs, less, field)
        if err or shown == _at(app, [], less, field)[0]:
            return False
        without, err2 = _at(app, [b for b in bugs if b != bug], less, field)
        return bool(err2) or without != shown

    def singles(keep):
        for i in range(len(keep) - 1, -1, -1):
            less = keep[:i] + keep[i + 1:]
            if shows(less):
                keep = less
        return keep

    keep = singles(list(steps))
    again = len(keep) <= PAIRS_UP_TO
    while again:
        again = False
        for a in range(len(keep) - 1, 0, -1):
            for b in range(a - 1, -1, -1):
                less = keep[:b] + keep[b + 1:a] + keep[a + 1:]
                if less and shows(less):
                    keep, again = singles(less), True
                    break
            if again:
                break
    return keep


def _numbers(text):
    out, cur = [], ""
    for ch in str(text).replace(",", ".") + " ":
        if ch in "0123456789" or (ch in ".:" and cur):
            cur += ch
        elif cur:
            out.append(cur.strip(".:"))
            cur = ""
    return [n[:-3] if n.endswith(".00") else n for n in out]


def _marks(report, bug, need, right):
    """The five marks of a report that reproduces: [(id, label, got, out of, note)]"""
    notes = redpen.grade("bug", {"title": report["title"]})["notes"]
    good_title = not any(n["field"] == "title" and n["level"] != "good" for n in notes) and len(report["title"].split()) >= 4
    used = max(1, len(report["steps"]))
    want, typed = _numbers(right), _numbers(report["expected"])
    if want:
        exp_ok = all(n in typed for n in want)
        exp_note = "A correct build shows \"%s\"." % right if not exp_ok else "Matches a correct build."
    else:
        exp_ok = len(report["expected"].split()) >= 2
        exp_note = "A correct build shows \"%s\". Compare it with your words." % right
    rule_ok = report["rule"] == A.ANSWERS[bug]["rule"]
    steps_got = int(round(20.0 * min(1.0, float(max(1, need)) / used)))
    return [("repro", "A developer can reproduce it", 40, 40, "Replayed on a fresh build."),
            ("rule", "Names the rule it breaks", 20 if rule_ok else 0, 20, "" if rule_ok else "Another rule fits better: read the list again after the hunt."),
            ("expected", "Says what should happen", 10 if exp_ok else 0, 10, exp_note),
            ("steps", "No steps too many", steps_got, 20, "%d of your %d steps are needed." % (max(1, need), used) if need < used else "Every step is needed."),
            ("title", "A title someone can triage", 10 if good_title else 0, 10, "" if good_title else "Say where it happens and what goes wrong, in five words or more.")]


def judge(app, bugs, report, taken=(), quick=False):
    """quick: only the verdict and the bug, without the marks (looking for the shortest route is the slow part)."""
    steps, field = report["steps"], report["field"]
    if not steps or not field:
        return {"verdict": "blocked", "head": "There is nothing to replay yet", "text": "Pick the steps and point at what is wrong.", "marks": [], "score": 0}
    shown, err = _at(app, bugs, steps, field)
    if err:
        return {"verdict": "blocked", "head": "The developer got stuck at step %d" % (err[0] + 1),
                "text": "On a fresh build, %s. A step that was needed is probably missing." % err[1], "marks": [], "score": 0}
    right, err = _at(app, [], steps, field)
    if err:
        right = "(a correct build doesn't get this far: %s)" % err[1]
    if shown == right:
        if shown == report["actual"]:
            return {"verdict": "fine", "head": "Works as specified", "text": "\"%s\" is what the rules ask for here. Which rule made you doubt it?" % shown,
                    "marks": [], "score": 0}
        return {"verdict": "norepro", "head": "Cannot reproduce", "text": "After your steps on a fresh build the developer sees \"%s\", not \"%s\". Something you did "
                "earlier matters and isn't in the steps." % (shown, report["actual"]), "marks": [], "score": 0}
    causes = _causes(app, bugs, steps, field, shown)
    new = [b for b in causes if b not in taken]
    if not causes:
        return {"verdict": "norepro", "head": "Something is off, but not from one cause", "text": "Two faults meet in these steps. Try to show one of them with fewer steps.",
                "marks": [], "score": 0}
    if not new:
        return {"verdict": "duplicate", "head": "Already filed", "text": "You reported this one before. One report per bug keeps the list readable.", "marks": [], "score": 0,
                "bug": causes[0]}
    new.sort(key=lambda b: A.ANSWERS[b]["rule"] != report["rule"])
    bug = new[0]
    if quick:
        return {"verdict": "found", "head": "Reproduced", "bug": bug, "marks": [], "score": 0}
    need = len(shortest(app, bugs, steps, field, bug))
    marks = _marks(report, bug, need, right)
    text = "On a fresh build it shows \"%s\", a correct build shows \"%s\"." % (shown, right)
    if len(new) > 1:
        text += " Two faults meet in these steps; this report counts for one. Show the other with steps of its own."
    return {"verdict": "found", "head": "Reproduced", "text": text, "bug": bug, "shown": shown, "right": right, "need": need,
            "marks": [{"id": m[0], "label": m[1], "got": m[2], "of": m[3], "note": m[4]} for m in marks], "score": sum(m[2] for m in marks)}


def _judge_all(app, bugs, reports, quick=False):
    out, taken = [], []
    for r in reports:
        v = judge(app, bugs, r, taken, quick)
        if v["verdict"] == "found":
            taken.append(v["bug"])
        out.append(v)
    return out, taken


def _public(v, tell=False):
    """A verdict without the code of the bug (that would give the list away while the hunt is on)."""
    return dict((k, x) for k, x in v.items() if tell or k != "bug")


# ------------------------------------------------------------------------------------------- the debrief
def walked_past(app, bugs, bug, sessions):
    """The first moment this bug showed on the learner's screen: {session, step, say, label, shown} or None."""
    rest = [b for b in bugs if b != bug]
    for si, steps in enumerate(sessions):
        s, t = B.fresh(app, bugs), B.fresh(app, rest)
        for i, act in enumerate(steps):
            say, err = B.do(app, s, act)
            _, err2 = B.do(app, t, act)
            if err:
                break
            a, b = B.seen(app, s), B.seen(app, t)
            if err2:
                break
            for f in a:
                if f not in b or a[f][1] != b[f][1]:
                    return {"session": si + 1, "step": i + 1, "say": say, "label": a[f][0], "shown": a[f][1]}
    return None


def points(caught, total, scores, noise):
    """The score, 0 to 100: 60 for the bugs caught (high counts 3, medium 2, low 1), 40 for the average report, minus 2 for every
    report that was sent back (at most 10)."""
    share = float(caught) / total if total else 0.0
    average = float(sum(scores)) / len(scores) if scores else 0.0
    return max(0, int(round(60 * share + 0.4 * average - min(10, 2 * noise))))


def debrief(app, build, data):
    bugs = A.planted(app, build)
    verdicts, taken = _judge_all(app, bugs, data["reports"])
    rules = dict((r[0], r) for r in B.APPS[app]["rules"])
    items: list = []
    for b in bugs:
        x = A.ANSWERS[b]
        steps, says = x["steps"], B.run(app, bugs, x["steps"])[2]
        state, past = "found" if b in taken else "missed", None
        if b not in taken:
            past = walked_past(app, bugs, b, data["sessions"])
            state = "past" if past else "missed"
        items.append({"state": state, "title": x["title"], "cause": x["cause"], "how": x["how"], "sev": SEV[x["sev"]], "w": x["sev"], "module": x["module"],
                      "module_title": K.MODULES[x["module"]]["title"], "rule": rules[x["rule"]][1], "rule_text": rules[x["rule"]][2],
                      "steps": says, "past": past})
    tests = []
    for r, v in zip(data["reports"], verdicts):
        if v["verdict"] == "found":
            tests.append({"name": r["title"] or "Untitled report", "want": v["right"], "got": v["shown"]})
    noise = sum(1 for v in verdicts if v["verdict"] != "found")
    total, caught = sum(x["w"] for x in items), sum(x["w"] for x in items if x["state"] == "found")
    order = {"found": 0, "past": 1, "missed": 2}
    items.sort(key=lambda x: (order[x["state"]], -x["w"]))
    return {"score": points(caught, total, [v["score"] for v in verdicts if v["verdict"] == "found"], noise), "items": items,
            "found": len(taken), "past": sum(1 for x in items if x["state"] == "past"), "missed": sum(1 for x in items if x["state"] == "missed"),
            "planted": len(bugs), "sent_back": noise,
            "reports": [dict(_public(v), says=B.run(app, bugs, r["steps"])[2]) for r, v in zip(data["reports"], verdicts)], "tests": tests, "suite": len(B.APPS[app]["suite"]),
            "steps": sum(len(x) for x in data["sessions"]), "sessions": len(data["sessions"]), "seconds": data["seconds"], "timed": data["timed"],
            "in_time": data["seconds"] <= INTERVIEW_SECONDS}


INTERVIEW_SECONDS = 20 * 60


# ------------------------------------------------------------------------------------------- rows
def _open_row(me, app, build):
    for r in app_tables.hunts.search(user=me, app=app, build=build, status="open"):
        return r
    return None


def merge(old, new):
    """Two devices (or two quick clicks) saving the same hunt lose nothing: sessions and reports only the stored copy has stay in."""
    old = clean_data(old)
    ses = [x for x in old["sessions"] if not any(y[:len(x)] == x for y in new["sessions"])]
    reps = [r for r in old["reports"] if r not in new["reports"]]
    return {"sessions": (ses + new["sessions"])[-MAX_SESSIONS:], "reports": (reps + new["reports"])[:MAX_REPORTS],
            "seconds": max(old["seconds"], new["seconds"]), "timed": old["timed"] or new["timed"]}


@tables.in_transaction
def _keep(me, app, build, data):
    me = C.lock(me)
    return _put(me, app, build, data)


def _put(me, app, build, data):
    """Inside a transaction that has locked the member's row."""
    row = _open_row(me, app, build)
    if row is not None:
        data = merge(row["data"], data)
    if row is None:
        return app_tables.hunts.add_row(user=me, app=app, build=build, status="open", data=data, score=None, found=None, planted=A.PER_BUILD,
                                        started=C.now(), finished=None, created=C.now(), is_demo=False)
    row["data"] = data
    return row


def _brief(app):
    return dict(INFO[app], id=app, name=B.APPS[app]["name"])


def _best(rows):
    out = {}
    for r in rows:
        k = (r["app"], int(r["build"]))
        if r["status"] == "done" and (k not in out or (r["score"] or 0) > out[k]["score"]):
            out[k] = {"build": k[1], "score": int(r["score"] or 0), "found": int(r["found"] or 0), "planted": int(r["planted"] or 0),
                      "finished": C.iso(r["finished"])}
    return out


def summary(me):
    """For Home: every bug planted in this member's finished builds (best try each) by where it got away, the module that would
    have caught most of the lost ones, and what is open."""
    rows = [r for r in app_tables.hunts.search(tables.order_by("created", ascending=False), user=me)]
    best = _best(rows)
    past, gaps = 0, {}
    for k, x in best.items():
        row = [r for r in rows if (r["app"], int(r["build"])) == k and r["status"] == "done" and int(r["score"] or 0) == x["score"]][0]
        kept = row["data"] or {}
        past += _num(kept.get("past"))
        for m in kept.get("gaps") or []:
            gaps[m] = gaps.get(m, 0) + 1
    gap = sorted([m for m in gaps if m in K.MODULES], key=lambda m: (-gaps[m], m))[:1]
    open_rows = [r for r in rows if r["status"] == "open"]
    wk = week_build()
    return {"done": len(best), "found": sum(x["found"] for x in best.values()), "planted": sum(x["planted"] for x in best.values()), "past": past,
            "gap": {"id": gap[0], "title": K.MODULES[gap[0]]["title"]} if gap else None,
            "open": {"app": open_rows[0]["app"], "build": int(open_rows[0]["build"]), "name": B.APPS[open_rows[0]["app"]]["name"]} if open_rows else None,
            "week": {"app": week_app(wk), "build": wk, "name": B.APPS[week_app(wk)]["name"], "done": (week_app(wk), wk) in best}}


# ------------------------------------------------------------------------------------------- public callables
@anvil.server.callable
def get_hunts():
    """Public: the practice apps, the build of the week, and the member's own results."""
    me = C.me()
    rows = list(app_tables.hunts.search(user=me)) if me is not None else []
    best = _best(rows)
    opened = set((r["app"], int(r["build"])) for r in rows if r["status"] == "open")
    wk = week_build()
    apps = []
    for a in ORDER:
        mine = sorted([v for k, v in best.items() if k[0] == a and k[1] < WEEK_BASE], key=lambda v: v["build"])
        nxt = 1
        while any(m["build"] == nxt for m in mine):
            nxt += 1
        apps.append(dict(_brief(a), done=mine, next=nxt, started=(a, nxt) in opened, free=is_free(a, nxt), bugs=A.PER_BUILD,
                         tests=len(B.APPS[a]["suite"]), locked=_open_to(me, a, nxt) is not None))
    w = week_app(wk)
    return {"apps": apps, "signed_in": me is not None, "week": {"app": w, "name": B.APPS[w]["name"], "build": wk, "best": best.get((w, wk))}}


@anvil.server.callable
def get_hunt(app, build):
    """Public for the free builds: everything the page needs to run the app. The bug codes mean nothing without hunt_answers."""
    build = _num(build)
    if not valid(app, build):
        return C.fail("That build doesn't exist.")
    me = C.me()
    why = _open_to(me, app, build)
    if why:
        return dict(C.fail(why), locked=True, app=_brief(app), build=build)
    bugs = A.planted(app, build)
    row = _open_row(me, app, build) if me is not None else None
    done = None
    if me is not None:
        rows = [r for r in app_tables.hunts.search(user=me, app=app, build=build, status="done")]
        if rows:
            best = max(rows, key=lambda r: r["score"] or 0)
            done = {"id": best.get_id(), "score": int(best["score"] or 0)}
    return C.ok(app=_brief(app), build=build, build_name=build_name(build), bugs=bugs, count=len(bugs), rules=[list(r) for r in B.APPS[app]["rules"]],
                suite=B.suite(app, bugs), data=row["data"] if row is not None else None, done=done, signed_in=me is not None,
                interview=INTERVIEW_SECONDS)


@anvil.server.callable
def hunt_report(app, build, data, report):
    """Judge one report. data = the hunt so far; for members it is kept, so a hunt can go on elsewhere."""
    build, me = _num(build), C.me()
    if not valid(app, build):
        return C.fail("That build doesn't exist.")
    why = _open_to(me, app, build)
    if why:
        return C.fail(why)
    if C.rate_limited("hunt_report", 60, 600):
        return C.fail("That's a lot of reports in ten minutes. Look around a little more, then come back.")
    data, report = clean_data(data), clean_report(report)
    if len(data["reports"]) >= MAX_REPORTS:
        return C.fail("This hunt has %d reports. Finish it to see how you did." % MAX_REPORTS)
    if len(report["title"]) < 5:
        return C.fail("Give the report a title first.")
    if not report["expected"]:
        return C.fail("Write what should have happened.")
    if report["rule"] not in [r[0] for r in B.APPS[app]["rules"]]:
        return C.fail("Pick the rule it breaks.")
    bugs = A.planted(app, build)
    _, taken = _judge_all(app, bugs, data["reports"])
    v = judge(app, bugs, report, taken)
    data["reports"].append(report)
    if me is not None:
        _keep(me, app, build, data)
    return C.ok(result=_public(v), found=len(taken) + (1 if v["verdict"] == "found" else 0), count=len(bugs))


@anvil.server.callable
def hunt_state(app, build, data):
    """What became of the reports of a hunt that is opened again."""
    build = _num(build)
    if not valid(app, build):
        return C.fail("That build doesn't exist.")
    why = _open_to(C.me(), app, build)
    if why:
        return C.fail(why)
    if C.rate_limited("hunt_state", 60, 600):
        return C.fail("Please wait a few minutes.")
    verdicts, _ = _judge_all(app, A.planted(app, build), clean_data(data)["reports"])
    return C.ok(reports=[{"verdict": v["verdict"], "head": v["head"], "score": v["score"]} for v in verdicts])


@anvil.server.callable(require_user=True)
def hunt_save(app, build, data):
    """Keep a hunt that isn't finished (when a session is started over, or a guest's hunt after signing in)."""
    me, build = C.require_user(), _num(build)
    if not valid(app, build):
        return C.fail("That build doesn't exist.")
    why = _open_to(me, app, build)
    if why:
        return C.fail(why)
    data = clean_data(data)
    if C.rate_limited("hunt_save", 200, 3600):
        return C.fail("Too many saves in one hour. The hunt stays in this browser.")
    if data["sessions"] or data["reports"]:
        _keep(me, app, build, data)
    return C.ok()


@tables.in_transaction
def _finish(me, app, build, data, client_day):
    """Close the hunt once: (debrief, the data it was worked out from, XP). A second click on Finish finds the closed hunt."""
    from . import Learning as L
    me = C.lock(me)
    done = list(app_tables.hunts.search(user=me, app=app, build=build, status="done"))
    if _open_row(me, app, build) is None:
        for r in done:
            old = clean_data(r["data"])
            if old["sessions"] == data["sessions"] and old["reports"] == data["reports"]:
                return debrief(app, build, old), old, 0
    row = _put(me, app, build, data)
    data = clean_data(row["data"])
    d = debrief(app, build, data)
    lost = [i for i in d["items"] if i["state"] != "found"]
    row["data"] = dict(data, past=d["past"], gaps=sorted(set(i["module"] for i in lost)))   # for Home; clean_data drops both
    row.update(status="done", score=d["score"], found=d["found"], planted=d["planted"], finished=C.now())
    if done:
        return d, data, 0
    gained = XP_FINISH + XP_BUG * d["found"]
    L.add_xp(me, gained, L.today(client_day))
    return d, data, gained


@anvil.server.callable
def hunt_finish(app, build, data, client_day=None):
    """The debrief: everything is worked out again from the raw steps. Members keep the result."""
    build, me = _num(build), C.me()
    if not valid(app, build):
        return C.fail("That build doesn't exist.")
    why = _open_to(me, app, build)
    if why:
        return C.fail(why)
    if C.rate_limited("hunt_finish", 20, 600):
        return C.fail("Please wait a few minutes before the next debrief.")
    data = clean_data(data)
    if not data["reports"]:
        return C.fail("File at least one report first. The answers are for people who have looked.")
    if me is None:
        d, gained = debrief(app, build, data), 0
    else:
        d, data, gained = _finish(me, app, build, data, client_day)
    return C.ok(debrief=d, data=data, xp_gained=gained, saved=me is not None)


@anvil.server.callable(require_user=True)
def hunt_result(hunt_id):
    """A finished hunt of the member's own, worked out again."""
    me = C.require_user()
    row = C.row_by_id(app_tables.hunts, hunt_id)
    if row is None or row["user"] != me or row["status"] != "done":
        return C.fail("That hunt isn't yours, or it isn't finished.")
    data = clean_data(row["data"])
    return C.ok(debrief=debrief(row["app"], int(row["build"]), data), data=data, app=_brief(row["app"]), build=int(row["build"]))


@anvil.server.callable(require_user=True)
def hunt_delete(app, build):
    """Throw an unfinished hunt away and start again."""
    me = C.require_user()
    row = _open_row(me, app, _num(build))
    if row is not None:
        row.delete()
    return C.ok()


# ------------------------------------------------------------------------------------------- the bug of the day
def day_pick(day):
    """(app, bug code) of a date, the same for everyone. Bugs of the four first builds never come up, so it spoils no first hunt."""
    n = (day - dt.date(2026, 1, 5)).days
    app = ORDER[n % len(ORDER)]
    # only bugs that leave most of the screen right, or any click would do
    good = [b for b in A.pool(app) if b not in A.FIRST[app] and 2 * len(_bug_screen(app, b)[3]) <= len(_bug_screen(app, b)[2])]
    return app, good[(n // len(ORDER)) % len(good)]


def _bug_screen(app, bug):
    """(state, what was done, {field: (label, text)}, {wrong field: what it should show}) after the proof steps of one bug."""
    steps = A.ANSWERS[bug]["steps"]
    s, _, says = B.run(app, [bug], steps)
    shown, want = B.seen(app, s), B.seen(app, B.run(app, [], steps)[0])
    return s, says, shown, dict((f, want[f][1] if f in want else "nothing") for f in shown if f not in want or want[f][1] != shown[f][1])


def _day_screen(day):
    app, bug = day_pick(day)
    return (app, bug) + _bug_screen(app, bug)


@anvil.server.callable
def get_bug_today():
    """Public: one screen with one bug on it, and the steps that led there."""
    day = C.now().date()
    app, _, s, says, _, _ = _day_screen(day)
    return {"day": day.isoformat(), "app": _brief(app), "view": B.view(app, s), "says": says, "rules": [list(r) for r in B.APPS[app]["rules"]]}


@anvil.server.callable
def answer_bug_today(day, field, give_up=False):
    """Public: is this the wrong value? Says why only when it is right, or when the learner gives up."""
    today = C.now().date()
    if day != today.isoformat():
        return C.fail("A new bug is out. Reload the page.")
    app, bug, _, _, shown, wrong = _day_screen(today)
    if not give_up and field not in shown:
        return C.fail("Point at a value on the screen.")
    if not give_up and field not in wrong:
        return C.ok(right=False, label=shown[field][0])
    x = A.ANSWERS[bug]
    if give_up or field not in wrong:
        field = x["field"]
    rule = [r for r in B.APPS[app]["rules"] if r[0] == x["rule"]][0]
    return C.ok(right=not give_up, field=field, label=shown[field][0], shown=shown[field][1], want=wrong[field], title=x["title"], cause=x["cause"], how=x["how"],
                rule=rule[1], rule_text=rule[2], module=x["module"], module_title=K.MODULES[x["module"]]["title"])
