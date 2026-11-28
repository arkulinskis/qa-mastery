"""Labs: hands-on simulators that run in the browser (theme/assets/px-labs.js). The server lists them and records runs.

A lab run is saved when the learner reaches the lab's goal (the engine decides; score 0-100). The first completed run
of each lab gives LAB_XP. Labs work for visitors too; only members' runs are saved.
"""
import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Curriculum as K
from . import Learning as L

LAB_XP = 15

LABS = [
    {"id": "pyramid", "title": "Suite shape lab", "module": "aut-shape", "fig": "pyramid", "minutes": 8,
     "blurb": "Spend a team's test budget across unit, API and end-to-end tests. Watch pipeline minutes, flaky failures, upkeep and the bugs each layer catches.",
     "goal": "Catch at least 90% of the seeded bugs with a pipeline under 15 minutes and fewer than one flaky failure a day."},
    {"id": "flaky", "title": "Flaky suite simulator", "module": "aut-flaky", "fig": "flaky", "minutes": 10,
     "blurb": "A suite of a few hundred tests, each one a little flaky. See how fast the whole run stops being green, then try retries and quarantine.",
     "goal": "Get the suite to a 95% green run rate without letting retries hide the one real, intermittent bug."},
    {"id": "mutant", "title": "Mutant hunt", "module": "aia-gen", "fig": "mutant", "minutes": 10,
     "blurb": "A shipping-fee function and eight mutants of it, the kind of small slips an AI or a tired human makes. Pick test inputs until every mutant dies.",
     "goal": "Kill all eight mutants with six test cases or fewer."},
    {"id": "evals", "title": "Eval set sizer", "module": "llm-evals", "fig": "evals", "minutes": 8,
     "blurb": "Your assistant passes 86% of its evals. A new prompt might drop that to 81%. How many eval cases do you need before the difference is real and not noise?",
     "goal": "Size an eval set that catches a 5-point regression at least 80% of the time with under 5% false alarms."},
    {"id": "census", "title": "Bug census", "module": "lead-metrics", "fig": "census", "minutes": 8,
     "blurb": "Two testers explore the same release on their own. From how many bugs each found and how many they both found, estimate how many are still hiding.",
     "goal": "Estimate the hidden bugs within 20% of the truth in three different releases."},
]
LAB_BY_ID = {x["id"]: x for x in LABS}


def lab_public(x):
    m = K.MODULES.get(x["module"])
    return dict(x, module_title=m["title"] if m else "", track=m["track"] if m else "",
                track_title=K.TRACK_BY_ID[m["track"]]["title"] if m else "")


@anvil.server.callable
def get_labs():
    me = C.me()
    best = {}
    if me is not None:
        for r in app_tables.lab_runs.search(user=me):
            best[r["lab"]] = max(best.get(r["lab"], 0), int(r["score"] or 0))
    out = []
    for x in LABS:
        d = lab_public(x)
        d["best"] = best.get(x["id"]) if me is not None else None
        out.append(d)
    return {"labs": out, "signed_in": me is not None}


@anvil.server.callable
def get_lab(lab_id):
    x = LAB_BY_ID.get(lab_id)
    if x is None:
        return C.fail("That lab doesn't exist.")
    me = C.me()
    d = lab_public(x)
    d["best"] = None
    if me is not None:
        scores = [int(r["score"] or 0) for r in app_tables.lab_runs.search(user=me, lab=lab_id)]
        d["best"] = max(scores) if scores else None
    others = [lab_public(y) for y in LABS if y["id"] != lab_id]
    return C.ok(lab=d, others=others, signed_in=me is not None)


@anvil.server.callable(require_user=True)
def save_lab_run(lab_id, score, detail=None, client_day=None):
    me = C.require_user()
    if lab_id not in LAB_BY_ID:
        return C.fail("That lab doesn't exist.")
    try:
        score = max(0, min(100, int(score)))
    except (TypeError, ValueError):
        return C.fail("The lab score must be a number.")
    if C.rate_limited("lab", 60, 3600):
        return C.fail("That's a lot of lab runs in one hour. Take a short break.")
    clean: dict = {}
    if isinstance(detail, dict):
        for k, v in list(detail.items())[:12]:
            if isinstance(v, (int, float, bool)):
                clean[str(k)[:40]] = v
            elif isinstance(v, str):
                clean[str(k)[:40]] = v[:200]
    first = len(app_tables.lab_runs.search(user=me, lab=lab_id)) == 0
    app_tables.lab_runs.add_row(user=me, lab=lab_id, score=score, detail=clean, created=C.now(), is_demo=False)
    gained = LAB_XP if first else 2
    L.add_xp(me, gained, L.today(client_day))
    return C.ok(first=first, xp_gained=gained, xp=me["xp"])
