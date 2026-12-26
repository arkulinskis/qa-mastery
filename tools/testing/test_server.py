"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
shutil.copy(PROJECT / "client_code" / "redpen.py", _tmp / "app" / "redpen.py")  # a client module the server imports (one package in Anvil)
shutil.copy(PROJECT / "client_code" / "bench.py", _tmp / "app" / "bench.py")
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
M["bench"] = importlib.import_module("app.bench")
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "", "a name never comes from the email address"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5 and ov["learners"] == 0
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- demo data
K = M["Curriculum"]
as_user(None)
hon = call("get_honour_roll")
assert M["DemoData"].state() == "loaded", "demo loads on first visit"
assert len(hon["items"]) == 5 and all(i["demo"] for i in hon["items"])
as_user(admin)
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.users.search(is_demo=True) and not T.credentials.search()
as_user(None)
call("get_honour_roll")
assert M["DemoData"].state() == "removed", "removed demo data doesn't come back by itself"
as_user(admin)
ok(call("demo_load"))
n_creds = len(T.credentials.search())
ok(call("demo_load"))
assert len(T.credentials.search()) == n_creds, "reloading replaces the demo instead of doubling it"
assert call("get_credential", M["DemoData"].FELLOW_CODE)["title"] == "Quality Architect"

# ---------------------------------------------------------------------------------- curriculum (public)
assert len(K.TRACKS) == 10 and len(K.MODULES) == 40
for mid, m in K.MODULES.items():
    assert len(m["cards"]) >= 5 and len(m["calls"]) == 4 and len(m["challenge"]["rubric"]) >= 4, mid
    assert len(m["example"]["steps"]) >= 4 and m["example"]["result"], mid
    assert all(c in M["content_cases"].CASE_BY_ID for c in m["cases"]), mid
    assert m["fig"] and m["challenge"]["fig"] and len(m["sources"]) >= 2, mid
    assert not m.get("lab") or m["lab"] in M["Labs"].LAB_BY_ID, mid
for t in K.TRACKS:
    assert len(t["capstone"]["rubric"]) >= 4 and t["fig"]
assert len(set(K.CHALLENGES)) == 40 + 10
assert len(K.ITEMS) == 40 * 10
FIRST_LIB = M["content_library"].RESOURCES[0][0]
# Bug Sense Check: 16 statements, one green and one red per core program (the first eight)
CK = M["Check"]
assert len(CK.ITEM_IDS) == 16 and len(set(CK.ITEM_IDS)) == 16
for t in K.TRACKS[:8]:
    mine_items = [K.ITEMS[i] for i in CK.ITEM_IDS if K.ITEMS[i]["track"] == t["id"]]
    assert len(mine_items) == 2 and {bool(i["sound"]) for i in mine_items} == {True, False}, t["id"]
# Bug Report Clinic: the weak drafts grade D, the model answers A or B
RP, SB = importlib.import_module("app.redpen"), M["Studio"]
for b in SB.BRIEFS:
    assert b["module"] in K.MODULES, b["id"]
    assert RP.grade(b["kind"], b["start"])["grade"] == "D", b["id"]
    assert RP.grade(b["kind"], b["model"])["grade"] in ("A", "B"), b["id"]
assert RP.grade("bug", {})["notes"][0]["id"] == "bug-empty" and RP.grade("plan", {})["notes"][0]["id"] == "plan-empty"
# Interview Day: every pooled challenge exists
for f in M["Loops"].LOOPS.values():
    for _persona, pool in f["rounds"].values():
        assert pool and all(c in K.CHALLENGES for c in pool), pool
# Labs point at real modules that name them
for lab in M["Labs"].LABS:
    assert K.MODULES[lab["module"]].get("lab") == lab["id"], lab["id"]
as_user(None)
cat = call("get_catalog")
assert len(cat["tracks"]) == 10 and "status" not in cat["tracks"][0] and cat["totals"]["items"] == len(K.ITEMS)
tr = ok(call("get_track", "aut"))["track"]
assert tr["code"] == "AUT" and len(tr["modules"]) == 4 and "status" not in tr
bad(call("get_track", "nope"))
mod = ok(call("get_module", "aut-flaky"))["module"]
assert mod["briefing"] and mod["sources"] and mod["next"]["id"] == "aut-data" and mod["lab"] == "flaky" and mod["reading"] and "status" not in mod
bad(call("get_module", "nope"))
cs = call("get_cases")["cases"]
assert len(cs) >= 20 and any(c["modules"] for c in cs)
assert all(c["sources"] for c in M["content_cases"].CASES)
case = ok(call("get_case", "sonos"))["case"]
assert case["story"] and case["sources"] and case["next"]
bad(call("get_case", "nope"))
for fn, args in [("get_dashboard", ()), ("get_study", ("review",)), ("rate_item", ("core-toolkit:c1", True)), ("mark_read", ("core-toolkit",)),
                 ("get_challenge", ("ch-core-toolkit",)), ("submit_challenge", ("ch-core-toolkit", "x" * 50, [True])), ("get_exam", ("core",)),
                 ("submit_exam", ("x", {}, "y", [], True)), ("my_credentials", ()), ("admin_credentials", ()), ("admin_set_revoked", ("x", True)),
                 ("toggle_bookmark", (FIRST_LIB,)), ("save_lab_run", ("flaky", 100)), ("get_plan", ()), ("save_plan", ("tester", 5, "ai")),
                 ("restart_plan", ())]:
    assert denied(fn, *args), fn
nf = call("get_credential", "QAM-NOPE-0000-AAAAAA")
assert nf["found"] is False

# ---------------------------------------------------------------------------------- learning
as_user(ana)
today = dt.date.today().isoformat()
d = call("get_dashboard", today)
assert d["due"] == 0 and d["next"]["id"] == "core-toolkit" and d["me"]["rank"]["rank"] == "Bug Spotter" and len(d["tracks"]) == 10
assert len(d["honour"]) >= 1 and d["case"]["id"]
st = ok(call("get_study", "core-toolkit", today))
assert len(st["items"]) == len(K.module_items("core-toolkit")) and all(i["box"] is None for i in st["items"])
assert any(i["kind"] == "advice" and "sound" in i for i in st["items"])
bad(call("get_study", "nope"))
bad(call("rate_item", "nope:c1", True))
r1 = ok(call("rate_item", "core-toolkit:c1", True, today))
assert r1["box"] == 1 and r1["due"] > today and not r1["module_completed"]
r2 = ok(call("rate_item", "core-toolkit:c2", False, today))
assert r2["box"] == 0 and r2["due"] == today
assert ok(call("get_study", "review", today))["items"][0]["id"] == "core-toolkit:c2", "a missed card is due today"
ok(call("rate_item", "core-toolkit:c1", False, today))
assert T.card_state.get(user=ana, item="core-toolkit:c1")["lapses"] == 1
bad(call("mark_read", "nope"))
assert ok(call("mark_read", "core-toolkit", today))["first"] is True
assert ok(call("mark_read", "core-toolkit", today))["first"] is False
ch = ok(call("get_challenge", "ch-core-toolkit"))
assert "model" not in ch["challenge"] and "rubric" not in ch["challenge"] and ch["challenge"]["criteria"] >= 4, "no answers before writing"
bad(call("reveal_challenge", "ch-core-toolkit", "too short"))
assert ok(call("reveal_challenge", "ch-core-toolkit", "I would delegate the pricing test and slow down the acquisition."))["model"]
assert ch["best"] == 0 and ch["module"]["id"] == "core-toolkit"
bad(call("get_challenge", "cap-core"), "capstones are only in exams")
bad(call("submit_challenge", "ch-core-toolkit", "too short", [True]))
low = ok(call("submit_challenge", "ch-core-toolkit", "I would delegate the pricing test and slow down the acquisition.", [True, False, False, False, False], today))
assert low["score"] == 20 and not low["passed"]
hi = ok(call("submit_challenge", "ch-core-toolkit", "Pricing test delegated this week; acquisition gets diligence and a board date; commissions wait.", [True, True, True, True, "yes"], today))
assert hi["score"] == 100 and hi["passed"] and not hi["module_completed"], "cards are not all learned yet"
for item in K.module_items("core-toolkit"):
    last = ok(call("rate_item", item, True, today))
assert last["module_completed"] and last["module_title"]
assert T.module_progress.get(user=ana, module="core-toolkit")["completed_at"] is not None
assert ana["xp"] > 0 and ana["streak"] == 1
assert call("get_me")["xp"] == ana["xp"]
d = call("get_dashboard", today)
assert d["modules_done"] == 1 and d["next"]["id"] == "core-risk"
assert ok(call("get_module", "core-toolkit"))["module"]["status"]["complete"]
assert ok(call("get_track", "core"))["track"]["status"]["modules_done"] == 1
assert call("get_dashboard", "1999-01-01")["me"]["xp"] == ana["xp"], "a silly client date falls back to UTC"
as_user(bob)
assert call("get_dashboard", today)["modules_done"] == 0, "progress is per person"

# ---------------------------------------------------------------------------------- exams + credentials
as_user(ana)
locked = ok(call("get_exam", "core"))
assert locked["state"] == "locked" and len(locked["missing"]) == 3
bad(call("get_exam", "nope"))
# complete every Foundations module the quick way (read + challenge + learn all)
for mid in K.TRACK_BY_ID["core"]["modules"]:
    ok(call("mark_read", mid, today))
    ok(call("submit_challenge", K.MODULES[mid]["challenge"]["id"], "A considered answer that covers the main points well.", [True] * 6, today))
    for item in K.module_items(mid):
        ok(call("rate_item", item, True, today))
ex = ok(call("get_exam", "core"))
assert ex["state"] == "ready" and len(ex["items"]) == K.EXAM_ITEMS and "model" not in ex["capstone"] and not ex["marking"]
assert ok(call("get_exam", "core"))["exam_id"] == ex["exam_id"], "an open exam is reused"
ratings = {i["id"]: True for i in ex["items"]}
as_user(bob)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "someone else's exam")
as_user(ana)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, False), "honour code")
bad(call("submit_exam", ex["exam_id"], {}, "x" * 100, [True] * 5, True), "every item rated")
bad(call("submit_exam", ex["exam_id"], ratings, "short", [True] * 5, True), "scenario answer")
half = dict(ratings)
for k in list(half)[:4]:
    half[k] = False
res = ok(call("submit_exam", ex["exam_id"], half, "My plan for the first ninety days covers safety, guidance, the product line and the team." * 2, [True] * 5, True, today))
assert not res["passed"] and res["drill"] == 67 and res["code"] is None
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "already submitted")
assert ok(call("get_exam", "core"))["state"] == "cooldown"
assert T.card_state.get(user=ana, item=list(half)[0])["box"] == 0, "missed exam items go back to box 0"
for r in T.exams.search(user=ana):  # pretend the cooldown has passed
    r["finished"] = r["finished"] - dt.timedelta(hours=1)
ex2 = ok(call("get_exam", "core"))
bad(call("reveal_exam", ex2["exam_id"], "short"))
as_user(bob)
bad(call("reveal_exam", ex2["exam_id"], "x" * 100), "someone else's exam")
as_user(ana)
first = "The first answer handed in is the one that counts, with its priorities and its order. " * 2
assert ok(call("reveal_exam", ex2["exam_id"], first))["rubric"]
assert ok(call("reveal_exam", ex2["exam_id"], "A second try after reading the model answer. " * 3))["answer"] == first.strip()
assert ok(call("get_exam", "core"))["written"] == first.strip()
assert ex2["state"] == "ready" and ex2["exam_id"] != ex["exam_id"]
res = ok(call("submit_exam", ex2["exam_id"], {i["id"]: True for i in ex2["items"]}, "A complete answer to the capstone scenario with priorities and order." * 2, [True] * 5, True, today))
assert res["passed"] and res["code"].startswith("QAM-FND-") and res["fellow"] is None
assert ok(call("get_exam", "core"))["state"] == "certified"
mine = call("my_credentials")
assert len(mine["items"]) == 1 and mine["fellow"]["core"] and not mine["fellow"]["have"]
pub = call("get_credential", res["code"].lower())
assert pub["found"] and pub["holder"] == "Ana" and pub["status"] == "valid" and pub["mine"] and pub["modules"]
assert "email" not in pub
as_user(None)
assert call("get_credential", res["code"])["mine"] is False
# Quality Architect: Foundations + four specialist certificates
for track in ("aut", "aia", "llm"):
    Ex = M["Exams"]
    Ex.issue(ana, track, 90)
assert Ex.maybe_fellow(ana) is None, "three specialist certificates are not enough"
Ex.issue(ana, "ops", 90)
assert Ex.maybe_fellow(ana) is not None and K.user_credentials(ana).get("fellow")
assert Ex.maybe_fellow(ana) is None, "only one fellowship"
# honour roll is opt-in
as_user(ana)
assert all(i["name"] != "Ana" for i in call("get_honour_roll")["items"])
me2 = ok(call("update_profile", "Ana Lima", "Backend engineer", True))["me"]
assert me2["title"] == "Backend engineer" and me2["honour_roll"]
assert any(i["name"] == "Ana Lima" for i in call("get_honour_roll")["items"]), "a holder equal to the start of the email shows the typed name"
# admin: list and revoke
as_user(ana)
assert denied("admin_credentials")
as_user(admin)
lst = call("admin_credentials", "ana")
assert lst["total"] >= 5 and lst["items"][0]["email"] == "ana@example.com"
ok(call("admin_set_revoked", res["code"], True))
assert call("get_credential", res["code"])["status"] == "revoked"
bad(call("admin_set_revoked", "nope", True))
ok(call("admin_set_revoked", res["code"], False))
ov = call("admin_overview")
assert ov["credentials"] >= 5 and ov["attempts"] >= 6 and ov["exams"] == 2 and ov["modules_done"] == 4


# ---------------------------------------------------------------------------------- library, labs, plans
LIB = M["content_library"]
assert len(LIB.RESOURCES) >= 60 and len(LIB.RES_BY_ID) == len(LIB.RESOURCES), "resource ids are unique"
assert all(r[3] in LIB.KINDS and r[4] in ("free", "paid") and r[5].startswith("https://") for r in LIB.RESOURCES)
valid_tracks = {t["id"] for t in K.TRACKS} | {"start"}
assert all(set(r[6]) <= valid_tracks for r in LIB.RESOURCES)
for t in K.TRACKS:
    assert any(t["id"] in r[6] for r in LIB.RESOURCES), "every program has reading: " + t["id"]
as_user(None)
lib = call("get_library")
assert lib["items"] and lib["saved"] == [] and not lib["signed_in"] and len(lib["tracks"]) == 10
as_user(ana)
assert ok(call("toggle_bookmark", FIRST_LIB))["saved"] is True
assert call("get_library")["saved"] == [FIRST_LIB]
assert ok(call("toggle_bookmark", FIRST_LIB))["saved"] is False
bad(call("toggle_bookmark", "nope"))
as_user(bob)
assert call("get_library")["saved"] == [], "reading lists are per person"

as_user(None)
labs = call("get_labs")
assert len(labs["labs"]) == 5 and all(x["best"] is None and x["module_title"] for x in labs["labs"])
assert ok(call("get_lab", "flaky"))["lab"]["track"] == "aut"
bad(call("get_lab", "nope"))
as_user(ana)
xp0 = ana["xp"]
r = ok(call("save_lab_run", "flaky", 100, {"seq": True, "k": 60, "junk": {"nested": 1}}, today))
assert r["first"] and r["xp_gained"] == M["Labs"].LAB_XP and ana["xp"] == xp0 + M["Labs"].LAB_XP
assert T.lab_runs.search(user=ana)[0]["detail"] == {"seq": True, "k": 60}, "only simple values are kept"
assert ok(call("save_lab_run", "flaky", "250"))["first"] is False
assert max(x["score"] for x in T.lab_runs.search(user=ana)) == 100, "scores are capped at 100"
bad(call("save_lab_run", "nope", 100))
bad(call("save_lab_run", "mutant", "lots"))
assert ok(call("get_lab", "flaky"))["lab"]["best"] == 100

as_user(bob)
pl = call("get_plan")
assert pl["plan"] is None and pl["schedule"] is None and len(pl["options"]["backgrounds"]) == 5
bad(call("save_plan", "astronaut", 5, "ai"))
bad(call("save_plan", "tester", 7, "ai"))
bad(call("save_plan", "tester", 5, "fame"))
pl = ok(call("save_plan", "tester", 5, "ai", today))
sch = pl["schedule"]
assert pl["plan"]["goal"] == "ai" and sch["total_steps"] == 40 + 10 and sch["done_steps"] == 0 and sch["weeks"][0]["current"]
assert sch["weeks"][0]["steps"][0]["id"] == "core-toolkit" and sch["next"]["id"] == "core-toolkit"
assert all(w["minutes"] <= 5 * 60 or len(w["steps"]) == 1 for w in sch["weeks"]), "weeks fit the hours"
assert sch["warmup"], "warm-up resources for the background"
slow = ok(call("save_plan", "tester", 3, "ai", today))["schedule"]
assert slow["total_weeks"] > sch["total_weeks"], "fewer hours = more weeks"
lead = ok(call("save_plan", "lead", 5, "lead", today))["schedule"]
order = [s["track_id"] for w in lead["weeks"] for s in w["steps"]]
assert order.index("lead") < order.index("nfr"), "stepping up to lead starts with the leadership program"
assert call("get_dashboard", today)["plan"]["week"]["n"] == 1
ok(call("restart_plan", today))
as_user(ana)
assert call("get_dashboard", today)["plan"] is None, "plans are per person"
bad(call("restart_plan", today), "no plan yet")
ok(call("save_plan", "dev", 8, "interview", today))
done_plan = call("get_plan")["schedule"]
assert done_plan["done_steps"] >= 5, "progress already made counts (4 modules + the Foundations exam)"

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
# ---------------------------------------------------------------------------------- Bug Hunt
import test_hunt  # noqa: E402
test_hunt.check(M)
H, A = M["Hunt"], M["hunt_answers"]
as_user(None)
hs = call("get_hunts")
assert len(hs["apps"]) == 4 and not hs["signed_in"] and hs["week"]["app"] in ("kettle", "rooms")
g = ok(call("get_hunt", "kettle", 1))
assert len(g["bugs"]) == 6 and all(t["ok"] for t in g["suite"]) and "title" not in json.dumps(g["bugs"])
bad(call("get_hunt", "kettle", 0)); bad(call("get_hunt", "nope", 1)); bad(call("get_hunt", "kettle", "x")); bad(call("get_hunt", "kettle", 100000))
good = {"steps": [["add", "earl"], ["set", "code", "LEAF10"], ["apply"], ["apply"]], "field": "disc", "actual": "-1.20", "expected": "-0.60", "rule": "K4",
        "title": "Checkout: LEAF10 is taken off twice when applied twice", "sev": 3}
data: dict = {"sessions": [[["add", "mint"], ["add", "mint"]] + good["steps"]], "reports": [], "seconds": 300}
v = ok(call("hunt_report", "kettle", 1, data, good))["result"]
assert v["verdict"] == "found" and v["score"] == 100 and "bug" not in v, v
padded = dict(good, steps=[["add", "mint"], ["add", "mint"]] + good["steps"], actual="-3.00", expected="-1.50")
v = ok(call("hunt_report", "kettle", 1, data, padded))["result"]
assert v["verdict"] == "found" and [m["got"] for m in v["marks"] if m["id"] == "steps"] == [13] and v["score"] == 93, v   # 4 of 6 steps: 20 * 4/6
v = ok(call("hunt_report", "kettle", 1, data, dict(good, steps=good["steps"][:3])))["result"]
assert v["verdict"] == "norepro", v
v = ok(call("hunt_report", "kettle", 1, data, dict(good, steps=good["steps"][:3], actual="-0.60")))["result"]
assert v["verdict"] == "fine", v
v = ok(call("hunt_report", "kettle", 1, data, dict(good, steps=[["place"]])))["result"]
assert v["verdict"] == "blocked", v
data["reports"] = [good]
assert ok(call("hunt_report", "kettle", 1, data, good))["result"]["verdict"] == "duplicate"
bad(call("hunt_report", "kettle", 1, data, dict(good, title="")))
bad(call("hunt_report", "kettle", 1, data, dict(good, rule="ZZ")))
bad(call("hunt_finish", "kettle", 1, {"sessions": data["sessions"], "reports": []}), "answers only for people who reported something")
f = ok(call("hunt_finish", "kettle", 1, data))
de = f["debrief"]
# by hand: k1 2, k3 3, k6 2, k9 3, k11 2, k12 1 = 13; caught k3 = 3; 60 * 3/13 + 0.4 * 100 = 53.8
assert de["score"] == 54 and de["found"] == 1 and de["past"] == 1 and de["missed"] == 4 and not f["saved"], de
assert [x["title"] for x in de["items"] if x["state"] == "past"] == [A.ANSWERS["k12"]["title"]], "two mint teas showed '1 item'"
as_user(bob)
bad(call("hunt_result", "nope"))
ok(call("hunt_save", "kettle", 1, data))
assert ok(call("get_hunt", "kettle", 1))["data"]["reports"]
f = ok(call("hunt_finish", "kettle", 1, data, today))
assert f["saved"] and f["xp_gained"] == 15 and len(T.hunts.search(user=bob)) == 1
mine_id = ok(call("get_hunt", "kettle", 1))["done"]["id"]
assert ok(call("hunt_result", mine_id))["debrief"]["score"] == 54
as_user(ana)
bad(call("hunt_result", mine_id), "someone else's hunt")
anvil.secrets.SECRETS["stripe_secret_key"] = "sk_test_x"   # payments on: accounts made after the sale starts
as_user(None)
bad(call("get_hunt", "copper", 1)); ok(call("get_hunt", "kettle", 2)); bad(call("get_hunt", "kettle", 3)); bad(call("hunt_report", "copper", 1, data, good)); bad(call("hunt_finish", "copper", 1, data))
wk = H.week_build()
ok(call("get_hunt", H.week_app(wk), wk))
del anvil.secrets.SECRETS["stripe_secret_key"]

PUBLIC = {"get_hunts", "get_bug_today", "answer_bug_today", "get_hunt", "hunt_report", "hunt_finish", "hunt_state", "log_client_error", "session_ping", "get_me", "submit_feedback", "legal_state", "legal_accept", "get_catalog", "get_track", "get_module", "get_cases",
          "get_case", "get_honour_roll", "get_credential", "get_library", "get_labs", "get_lab",
          "get_check", "reveal_check", "save_check", "get_check_result", "get_studio_briefs",
          "lifetime_status", "lifetime_confirm", "subscription_status", "subscription_confirm", "items_status", "items_checkout", "items_confirm"}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
