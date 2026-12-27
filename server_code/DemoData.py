"""Demo content, so the app never looks empty: a cohort of fictional testers and quality leads with progress, challenge
attempts and credentials (they appear on the Honour Roll and their codes verify, marked as sample records).
Loaded automatically the first time anyone opens the app (ensure_loaded), removed or reloaded from
Admin -> Demo data. Removing it is remembered: it doesn't come back.

Demo users have is_demo=True and @example.com emails; they can't sign in (no password). Every demo row
is flagged is_demo=True, so remove() deletes exactly what load() added.
"""
import datetime as dt

import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C

# name, email, job title, credentials [(track, days ago, code)], xp  (fictional people; codes are sample records)
DEMO_USERS = [
    ("Priya Raman", "priya.demo@example.com", "Senior SDET, fintech", [("core", 41, "QAM-FND-2026-M7KQ2R"), ("aut", 12, "QAM-AUT-2026-T4WX9N")], 2400),
    ("Tomás Herrera", "tomas.demo@example.com", "Head of Quality Engineering, logistics", [("core", 70, "QAM-FND-2026-H3PZ8L"), ("aut", 52, "QAM-AUT-2026-R9DF2K"), ("llm", 30, "QAM-LLM-2026-B6YV4M"), ("ops", 14, "QAM-OPS-2026-C2LW7J"), ("lead", 3, "QAM-LED-2026-K5MP8W")], 4300),
    ("Grace Mwangi", "grace.demo@example.com", "Manual tester moving into automation", [("core", 18, "QAM-FND-2026-Q2NC7X")], 1300),
    ("Lukas Brenner", "lukas.demo@example.com", "Staff quality engineer, developer platform", [("core", 25, "QAM-FND-2026-J8LM3T"), ("aia", 9, "QAM-AIA-2026-W5KR6P")], 2100),
    ("Hannah Okonkwo-Lindqvist", "hannah.demo@example.com", "QA lead, Qualitätssicherungsabteilungsleiterin in training", [("core", 15, "QAM-FND-2026-F4GT9Z"), ("reg", 4, "QAM-REG-2026-N2HX8Q")], 1900),
    ("Wei Chen", "wei.demo@example.com", "AI evaluation engineer", [], 640),
]
FELLOW_CODE = "QAM-QAR-2026-D9RV3C"   # Tomás holds Foundations + 4 specialist certificates

# Tables that hold demo rows (each has an is_demo column). Children before parents.
DEMO_TABLES = ["checks", "loops", "studio_docs", "bookmarks", "lab_runs", "credentials", "exams", "attempts", "module_progress", "card_state"]


def state():
    return C.get_setting("demo", "never")  # "never" | "loaded" | "removed"


def ensure_loaded():
    """Call from the app's main data callables: loads the demo once, unless an admin removed it."""
    if state() == "never":
        _first_load()


@tables.in_transaction
def _first_load():
    """Two people can open the app for the first time at the same moment: only one of them may load the demo. The state is read again
    inside the transaction, and both write the same setting, so Anvil runs the second one again and it finds "loaded"."""
    if state() == "never":
        load()


def load():
    from . import Curriculum as K
    remove(remember=False)
    now = C.now()
    for name, email, title, creds, xp in DEMO_USERS:
        u = app_tables.users.get(email=email) or app_tables.users.add_row(email=email, enabled=False)
        u.update(display_name=name, is_demo=True, signed_up=now - dt.timedelta(days=60), job_title=title, honour_roll=True,
                 xp=xp, streak=3, last_study=now.date())
        if creds:
            mods = [mid for track, _d, _c in creds for mid in K.TRACK_BY_ID[track]["modules"]]
        else:
            mods = K.TRACK_BY_ID["core"]["modules"][:3]
        for mid in mods:
            app_tables.module_progress.add_row(user=u, module=mid, read_at=now - dt.timedelta(days=50), challenge_score=80,
                                               completed_at=now - dt.timedelta(days=45), is_demo=True)
            ch = K.MODULES[mid]["challenge"]
            app_tables.attempts.add_row(user=u, challenge=ch["id"], module=mid, score=80, created=now - dt.timedelta(days=45),
                                        answer="(Sample answer from a demo learner.)", points=[True, True, True, True, False], is_demo=True)
            for item in K.module_items(mid):
                app_tables.card_state.add_row(user=u, item=item, module=mid, box=3, due=(now + dt.timedelta(days=4)).date(),
                                              reviews=4, lapses=0, last=now - dt.timedelta(days=3), is_demo=True)
        for track, days, code in creds:
            when = now - dt.timedelta(days=days)
            app_tables.exams.add_row(user=u, track=track, started=when - dt.timedelta(minutes=40), finished=when, card_score=92,
                                     scenario_score=80, passed=True, detail={"items": []}, is_demo=True)
            app_tables.credentials.add_row(user=u, track=track, code=code, holder=name, issued=when, score=86, revoked=False, is_demo=True)
        if name.startswith("Tomás"):
            app_tables.credentials.add_row(user=u, track="fellow", code=FELLOW_CODE, holder=name, issued=now - dt.timedelta(days=1),
                                           score=100, revoked=False, is_demo=True)
        _demo_check(u, name, now)
    C.set_setting("demo", "loaded")
    return counts()


# Bug Sense Check results for the demo cohort: how many of the 16 statements each one missed (every other item).
DEMO_MISSED = {"Priya": 3, "Tomás": 1, "Grace": 7, "Lukas": 4, "Hannah": 3, "Wei": 9}


def _demo_check(u, name, now):
    from . import Check
    n = DEMO_MISSED.get(name.split(" ")[0], 4)
    missed = set(Check.ITEM_IDS[1::2][:n] + Check.ITEM_IDS[0::2][:max(0, n - 8)])
    from . import Curriculum as K
    answers = {iid: (bool(K.ITEMS[iid]["sound"]) if iid not in missed else not K.ITEMS[iid]["sound"]) for iid in Check.ITEM_IDS}
    score, by_track, miss = Check.score_answers(answers)
    app_tables.checks.add_row(code=Check._new_code(), user=u, score=score, by_track=by_track, missed=miss,
                              created=now - dt.timedelta(days=20), is_demo=True)


def remove(remember=True):
    for name in DEMO_TABLES:
        for r in getattr(app_tables, name).search(is_demo=True):
            r.delete()
    for u in app_tables.users.search(is_demo=True):
        u.delete()
    if remember:
        C.set_setting("demo", "removed")
    return counts()


def counts():
    out = {"users": len(app_tables.users.search(is_demo=True))}
    for name in DEMO_TABLES:
        out[name] = len(getattr(app_tables, name).search(is_demo=True))
    return out
