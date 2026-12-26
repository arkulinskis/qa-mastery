"""Bug Hunt checks: every planted bug of every build can really be shown, and the team's own suite stays green over all of them.

    python tools/testing/test_hunt.py            -> HUNT OK
Loaded by test_server.py too (check(M) gets its modules), so it runs in tools/check.py.
"""


def check(M):
    B, A, H = M["bench"], M["hunt_answers"], M["Hunt"]
    rules = {a: [r[0] for r in B.APPS[a]["rules"]] for a in B.APPS}
    for app in B.APPS:
        assert all(t["ok"] for t in B.suite(app, [])), (app, "suite red on a correct build", [t for t in B.suite(app, []) if not t["ok"]])
        assert all(t["ok"] for t in B.suite(app, A.pool(app))), (app, "suite sees a bug", [t for t in B.suite(app, A.pool(app)) if not t["ok"]])
        for b in A.pool(app):
            x = A.ANSWERS[b]
            assert x["rule"] in rules[app] and x["module"] in M["Curriculum"].MODULES, b
    builds = list(range(1, 61)) + list(range(H.WEEK_BASE + 1, H.WEEK_BASE + 60))
    seen = {}
    for app in B.APPS:
        for n in builds:
            bugs = A.planted(app, n)
            assert len(bugs) == A.PER_BUILD and len(set(bugs)) == A.PER_BUILD, (app, n, bugs)
            assert any(A.ANSWERS[b]["sev"] == 3 for b in bugs), (app, n)
            key = (app, tuple(bugs))
            seen[key] = seen.get(key, 0) + 1
            if seen[key] > 1:
                continue
            for b in bugs:
                x = A.ANSWERS[b]
                rep = {"steps": x["steps"], "field": x["field"], "actual": "", "expected": "", "rule": x["rule"], "title": x["title"]}
                v = H.judge(app, bugs, rep, [o for o in bugs if o != b])
                assert v["verdict"] == "found" and v["bug"] == b, (app, n, bugs, b, v)
                past = H.walked_past(app, bugs, b, [x["steps"]])
                assert past, (app, n, b, "not seen on the way")
    # adding a thing and taking it away again is two wasted steps that can only go together
    acts = [["add", "pot"], ["add", "earl"], ["add", "earl"], ["add", "mint"], ["less", "mint"]]
    got = H.shortest("kettle", ["k1"], acts, "ship", "k1")
    assert got == acts[:3], got
    # the bug of the day: something is wrong on the screen on every day of a year, and it never comes from a first build
    import datetime as dt
    used = set()
    for i in range(120):
        day = dt.date(2026, 12, 26) + dt.timedelta(days=i)
        app, bug, _, _, shown, wrong = H._day_screen(day)
        assert H.A.ANSWERS[bug]["field"] in wrong and bug not in H.A.FIRST[app], (day, bug)
        assert 2 * len(wrong) <= len(shown), (day, bug, "everything is wrong")
        used.add(bug)
    assert len(used) >= 12, used
    return len(seen)


if __name__ == "__main__":
    import importlib, os, pathlib, shutil, sys, tempfile
    HERE = pathlib.Path(__file__).resolve().parent
    PROJECT = HERE.parents[1]
    tmp = pathlib.Path(tempfile.mkdtemp())
    shutil.copytree(PROJECT / "server_code", tmp / "app")
    for f in ("redpen.py", "bench.py"):
        shutil.copy(PROJECT / "client_code" / f, tmp / "app" / f)
    (tmp / "app" / "__init__.py").write_text("")
    os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")
    sys.path[:0] = [str(HERE / "mock"), str(tmp)]
    print("HUNT OK (%d different builds)" % check({m: importlib.import_module("app." + m) for m in ("bench", "hunt_answers", "Hunt", "Curriculum")}))
