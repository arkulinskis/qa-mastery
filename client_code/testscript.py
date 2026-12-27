"""The practice language of "Your first ten automated tests" (#tests): reads a small test and really runs it on a practice app.

Pure Python without re or f-strings: the browser uses it for the live preview, the server for the verdict (server_code/FirstTests.py).
It is a fixed grammar, not Python or JavaScript: a line is looked up among the controls that are on the screen (bench.py). Nothing a
learner types is ever run as code.

    test "one order on a double-click"          the name
    # a comment                                 notes for people
    press "Add" on "Mint tea"                   a button (on = whose, when several share a name)
    double-click "Place order"
    type "leaf10" in "Discount code"            a box
    choose "Express" in "Delivery"              a list
    ask "Where is my order?"                    Fern's questions
    reload                                      reload the page
    expect "Total" to be "10.00"                a check. Also: not to be, to contain
    for each amount, fee                        data: the test runs once for every row, {amount} is filled in
    | 10 | 0.50

    parse(code)             {"name", "lines", "cols", "rows", "errors": [[line number, message]]}
    run(app, bugs, test)    {"ok", "stuck", "runs": [{"row", "ok", "lines": [{n, state, note, got, want}], "s"}]}
    judge(app, bugs, code)  the verdict: green on a correct build, red on the build with the bug
    line_for(app, s, act)   the line that does this action on this screen (clicking the app writes a line)
    playwright(app, test)   the same test in Playwright's syntax. Shown, never run
"""
from . import bench as B

MAX_CODE, MAX_LINES, MAX_ROWS, MAX_COLS, MAX_STEPS = 4000, 60, 8, 4, 160
VERBS = "test, press, double-click, type, choose, ask, reload, expect, for each"
CHECKS = {"to be": "is", "not to be": "isnt", "to contain": "has"}


def _norm(t):
    return " ".join(str(t).lower().split())


def _same(typed, name):
    """'movement 1' also finds 'movement 1 (to Ana)', 'Oak' finds 'Oak, up to 4'."""
    a, b = _norm(typed), _norm(name)
    return a == b or (bool(a) and (b.startswith(a + " (") or b.startswith(a + ",")))


# ------------------------------------------------------------------------------------------- reading
def _tokens(line):
    """'press "Add" on "Mint tea"' -> [("w", "press"), ("q", "Add"), ...], or None when a quote isn't closed."""
    for ch in u"\u201c\u201d\u201e\u00ab\u00bb":
        line = line.replace(ch, '"')
    out, word, i = [], "", 0
    while i < len(line):
        ch = line[i]
        if ch == '"':
            j = line.find('"', i + 1)
            if j < 0:
                return None
            if word:
                out.append(("w", word.lower()))
                word = ""
            out.append(("q", line[i + 1:j]))
            i = j
        elif ch in " \t":
            if word:
                out.append(("w", word.lower()))
                word = ""
        else:
            word += ch
        i += 1
    if word:
        out.append(("w", word.lower()))
    return out


def _shape(toks):
    return " ".join(t[1] if t[0] == "w" else "Q" for t in toks), [t[1] for t in toks if t[0] == "q"]


def _read(line):
    """(kind, parts) or (None, what is wrong with it)"""
    toks = _tokens(line)
    if toks is None:
        return None, "A quote is opened and not closed."
    if not toks:
        return None, "Nothing to read here."
    shape, q = _shape(toks)
    if shape == "reload":
        return "reload", []
    if shape == "test Q":
        return "test", q
    for verb in ("press", "double-click", "ask"):
        if shape == verb + " Q":
            return verb, [q[0], ""]
        if shape == verb + " Q on Q":
            return verb, q
    if shape == "type Q in Q":
        return "type", q
    if shape == "choose Q in Q":
        return "choose", q
    for words in CHECKS:
        if shape == "expect Q " + words + " Q":
            return "expect", [q[0], CHECKS[words], q[1]]
    first = toks[0][1] if toks[0][0] == "w" else ""
    how = {"press": 'press "Add" on "Mint tea"', "double-click": 'double-click "Place order"', "type": 'type "LEAF10" in "Discount code"', "choose": 'choose "Express" in "Delivery"',
           "ask": 'ask "Where is my order?"', "expect": 'expect "Total" to be "10.00"', "test": 'test "what this test protects"', "reload": "reload"}.get(first)
    if how:
        return None, "A %s line looks like this: %s" % (first, how)
    return None, "A line starts with one of these words: %s. Notes start with #." % VERBS


def _identifier(name):
    return bool(name) and len(name) <= 20 and name[0].isalpha() and all(ch.isalnum() or ch == "_" for ch in name) and all(ord(ch) < 128 for ch in name)


def _cells(text):
    return [c.strip() for c in text.strip().strip("|").split("|")]


def parse(code):
    out = {"name": "", "lines": [], "cols": [], "rows": [], "errors": []}
    raw = str(code or "").replace("\r", "")
    if len(raw) > MAX_CODE or len(raw.split("\n")) > MAX_LINES:
        out["errors"].append([1, "That is too long for one test: %d lines at most." % MAX_LINES])
        return out
    in_table = False
    for i, line in enumerate(raw.split("\n")):
        n, t = i + 1, line.strip()
        if not t:
            continue
        if t.startswith("#"):
            out["lines"].append({"n": n, "kind": "note", "parts": [t[1:].strip()]})
            continue
        if t.lower().startswith("for each "):
            cols = [c.strip().rstrip(":") for c in t[9:].split(",")]
            if out["cols"]:
                out["errors"].append([n, "One table per test is enough."])
            elif len(cols) > MAX_COLS or not all(_identifier(c) for c in cols) or len(set(cols)) != len(cols):
                out["errors"].append([n, "Name the columns with single words, %d at most: for each amount, fee" % MAX_COLS])
            else:
                out["cols"], in_table = cols, True
            continue
        if t.startswith("|"):
            row = _cells(t)
            if not in_table:
                out["errors"].append([n, "A row needs a line above it that names the columns: for each amount, fee"])
            elif len(row) != len(out["cols"]):
                out["errors"].append([n, "This row has %d value%s, the table has %d column%s." % (len(row), "" if len(row) == 1 else "s", len(out["cols"]), "" if len(out["cols"]) == 1 else "s")])
            elif len(out["rows"]) >= MAX_ROWS:
                out["errors"].append([n, "%d rows are the most." % MAX_ROWS])
            else:
                out["rows"].append(row)
            continue
        in_table = False
        kind, parts = _read(t)
        if kind is None:
            out["errors"].append([n, parts])
        elif kind == "test":
            out["name"] = parts[0][:120]
        else:
            if kind == "expect" and not parts[2].strip():
                out["errors"].append([n, "Fill in the value yourself: what does the rule say it should be?"])
                continue
            for p in parts:
                for name in _holes(p):
                    if name not in out["cols"]:
                        out["errors"].append([n, "{%s} is not a column. Add a table: for each %s" % (name, name)])
            out["lines"].append({"n": n, "kind": kind, "parts": parts})
    if out["cols"] and not out["rows"]:
        out["errors"].append([1, "The table has no rows yet. A row looks like this: | 10 | 0.50"])
    if len(steps(out)) * max(1, len(out["rows"])) > MAX_STEPS:
        out["errors"].append([1, "All rows together make more than %d steps. Use fewer rows or fewer steps." % MAX_STEPS])
    return out


def _holes(text):
    found, i = [], text.find("{")
    while i >= 0:
        j = text.find("}", i)
        if j < 0:
            break
        found.append(text[i + 1:j])
        i = text.find("{", j)
    return found


def steps(test):
    return [x for x in test["lines"] if x["kind"] != "note"]


def checks(test):
    return [x for x in test["lines"] if x["kind"] == "expect"]


# ------------------------------------------------------------------------------------------- finding things on the screen
def _words(b):
    """How a button is written in a test: (verb, name, whose)."""
    say = b["say"]
    if say.startswith("Reload"):
        return "reload", "", ""
    if say.startswith("Double-click "):
        return "double-click", say[13:], ""
    if say.startswith("Ask: "):
        return "ask", say[5:], ""
    if say.startswith("Press "):
        rest = say[6:]
        if " on " in rest:
            cut = rest.index(" on ")
            return "press", rest[:cut], rest[cut + 4:]
        return "press", "Place order" if rest == "Place order once" else rest, ""
    return "press", b["label"], ""


def _controls(app, s):
    return B._controls(B.view(app, s))


def _list(names):
    seen = []
    for x in names:
        if x and x not in seen:
            seen.append(x)
    return ", ".join('"%s"' % x for x in seen[:8]) or "nothing"


def _button(app, s, verb, name, whose):
    btns = [(_words(b), b) for b in _controls(app, s)[0].values()]
    mine = [(w, b) for w, b in btns if w[0] == verb]
    if verb == "reload":
        return (mine[0][1]["a"], None) if mine else (None, "This app can't be reloaded.")
    hit = [(w, b) for w, b in mine if _same(name, w[1])]
    if not hit:
        if [1 for w, b in btns if _same(name, w[1])]:
            w = [w for w, b in btns if _same(name, w[1])][0]
            return None, 'Write it as: %s "%s"' % (w[0], w[1])
        return None, 'There is no "%s" to %s at this point. There is: %s.' % (name, verb, _list([w[1] for w, b in mine]))
    if whose or len(hit) > 1:
        close = [(w, b) for w, b in hit if whose and _same(whose, w[2])]
        if not close:
            return None, '%s Say which one: %s "%s" on %s.' % ("Several things have that button." if not whose else '"%s" is not there with that button.' % whose, verb, name, _list([w[2] for w, b in hit]))
        hit = close
    b = hit[0][1]
    return (b["a"], None) if b["on"] else (None, '"%s" is greyed out at this point.' % name)


def _box(app, s, kind, value, name):
    boxes = list(_controls(app, s)[1].values())
    hit = [b for b in boxes if _same(name, b["label"]) and (b["options"] is None) == (kind == "type")]
    if not hit:
        other = [b for b in boxes if _same(name, b["label"])]
        if other:
            return None, '"%s" is a %s: use %s.' % (name, "list" if kind == "type" else "box", "choose" if kind == "type" else "type")
        return None, 'There is no "%s" to %s in. There is: %s.' % (name, kind, _list([b["label"] for b in boxes if (b["options"] is None) == (kind == "type")]))
    b = hit[0]
    if kind == "type":
        return ["set", b["k"], value], None
    opts = [o for o in b["options"] if _same(value, o[1])]
    if not opts:
        return None, '"%s" does not offer "%s". It offers: %s.' % (b["label"], value, _list([o[1] for o in b["options"]]))
    return ["set", b["k"], opts[0][0]], None


def find(app, s, kind, parts):
    """(the action for bench.do, None) or (None, why it can't be done here)"""
    if kind in ("type", "choose"):
        return _box(app, s, kind, parts[0], parts[1])
    return _button(app, s, kind, parts[0] if parts else "", parts[1] if len(parts) > 1 else "")


def line_for(app, s, act):
    """The line of code for an action on this screen: clicking the app writes it."""
    btns, boxes = _controls(app, s)
    if act[0] == "set" and len(act) == 3:
        b = boxes.get(act[1])
        if b is None:
            return ""
        if b["options"] is None:
            return 'type "%s" in "%s"' % (act[2].replace('"', ""), b["label"])
        return 'choose "%s" in "%s"' % (dict((o[0], o[1]) for o in b["options"]).get(act[2], act[2]), b["label"])
    b = btns.get("|".join(act))
    if b is None:
        return ""
    verb, name, whose = _words(b)
    if verb == "reload":
        return "reload"
    several = len([1 for x in btns.values() if _words(x)[:2] == (verb, name)]) > 1
    return '%s "%s"%s' % (verb, name, ' on "%s"' % whose if whose and (several or verb == "press") else "")


# ------------------------------------------------------------------------------------------- running
def _fill(text, row):
    for k in row:
        text = text.replace("{" + k + "}", row[k])
    return text


def _one(app, bugs, test, row):
    s, out, ok, stuck = B.fresh(app, bugs), [], True, False
    for x in test["lines"]:
        if x["kind"] == "note":
            continue
        if not ok:
            out.append({"n": x["n"], "state": "skip", "note": "not reached"})
            continue
        parts = [_fill(p, row) for p in x["parts"]]
        if x["kind"] == "expect":
            name, how, want = parts
            seen = [v for v in B.seen(app, s).values() if _same(name, v[0])]
            if not seen:
                ok, stuck = False, True
                out.append({"n": x["n"], "state": "stuck", "note": 'There is no value called "%s" on the screen at this point.' % name})
                continue
            got = seen[0][1]
            good = {"is": got == want.strip(), "isnt": got != want.strip(), "has": want.strip().lower() in got.lower()}[how]
            ok = good
            word = {"is": "expected", "isnt": "expected anything but", "has": "expected it to contain"}[how]
            out.append({"n": x["n"], "state": "pass" if good else "fail", "got": got, "want": want, "note": '%s "%s", got "%s"' % (word, want, got)})
            continue
        act, err = find(app, s, x["kind"], parts)
        if not err:
            _, err = B.do(app, s, act)
        if err:
            ok, stuck = False, True
            out.append({"n": x["n"], "state": "stuck", "note": err})
        else:
            out.append({"n": x["n"], "state": "done", "note": ""})
    return {"row": ", ".join(row[c] for c in test["cols"]) if row else "", "ok": ok, "stuck": stuck, "lines": out, "s": s}


def run(app, bugs, test):
    """Run a test that parse() found no fault with: once, or once for every row of its table."""
    rows = [dict(zip(test["cols"], r)) for r in test["rows"]] or [{}]
    runs = [_one(app, bugs, test, r) for r in rows]
    return {"ok": all(r["ok"] for r in runs), "stuck": any(r["stuck"] for r in runs), "runs": runs}


def why(result):
    """The first thing that went wrong, as (line number, text), or (0, "")."""
    for r in result["runs"]:
        for x in r["lines"]:
            if x["state"] in ("fail", "stuck"):
                return x["n"], (("Row %s: " % r["row"]) if r["row"] else "") + x["note"]
    return 0, ""


def notices(app, bug, test):
    """Does this test go red on a build with only this bug, because of a check and not because a step was impossible?"""
    r = run(app, [bug], test)
    return not r["ok"] and not r["stuck"]


def judge(app, bugs, code):
    """bugs = the bugs one of which the test has to notice. {verdict: read | nocheck | red | blind | passed, head, text, line, caught}"""
    t = parse(code)
    if t["errors"]:
        n, msg = t["errors"][0]
        return {"verdict": "read", "head": "Line %d can't be read yet" % n, "text": msg, "line": n, "caught": []}
    if not steps(t):
        return {"verdict": "nocheck", "head": "There is no code yet", "text": "Notes don't run. Write the first line under your first step.", "line": 0, "caught": []}
    if not checks(t):
        return {"verdict": "nocheck", "head": "Nothing is checked yet", "text": "The steps run, but a test without an expect line can never fail. Add the check.", "line": 0, "caught": []}
    good = run(app, [], t)
    if not good["ok"]:
        n, msg = why(good)
        return {"verdict": "red", "head": "Red on the correct build, at line %d" % n, "line": n, "caught": [],
                "text": msg + ((" A step before this one is probably missing." if "greyed out" in msg or "There is no" in msg else "") if good["stuck"] else " The app is right here, so the test is wrong. Work the value out from the rule again.")}
    caught = [b for b in bugs if notices(app, b, t)]
    if not caught:
        stuck = [b for b in bugs if run(app, [b], t)["stuck"]]
        return {"verdict": "blind", "head": "Green on both builds", "line": 0, "caught": [],
                "text": "On the build with the bug a step can't be done, so the test stops before its check. Check earlier." if stuck else
                "The bug is there and your test doesn't notice it. Is the check on the value the rule is about, and does the test reach the case where it matters?"}
    n, msg = why(run(app, [caught[0]], t))
    return {"verdict": "passed", "head": "It works: green on the correct build, red on the one with the bug", "text": "Line %d: %s" % (n, msg), "line": n, "caught": caught}


# ------------------------------------------------------------------------------------------- the same test in Playwright
def _js(text, cols=()):
    """A JavaScript string, a variable when the text is just {amount}, or a template literal when {amount} is inside it."""
    text = str(text).replace("\\", "\\\\").replace("\n", " ")
    holes = [h for h in _holes(text) if h in cols]
    if len(holes) == 1 and text == "{" + holes[0] + "}":
        return holes[0]
    if holes:
        text = text.replace("`", "\\`").replace("${", "\\${")
        for h in holes:
            text = text.replace("{" + h + "}", "${" + h + "}")
        return "`" + text + "`"
    return "'" + text.replace("'", "\\'") + "'"


def _slug(label):
    out = ""
    for ch in label.lower():
        out += ch if ch.isalnum() and ord(ch) < 128 else "-"
    return "-".join(x for x in out.split("-") if x)


def _pw(x, cols):
    k, p = x["kind"], x["parts"]
    if k == "note":
        return "// " + p[0]
    if k == "reload":
        return "await page.reload();"
    if k == "type":
        return "await page.getByLabel(%s).fill(%s);" % (_js(p[1], cols), _js(p[0], cols))
    if k == "choose":
        return "await page.getByLabel(%s).selectOption(%s);" % (_js(p[1], cols), _js(p[0], cols))
    if k == "expect":
        return "await expect(page.getByTestId(%s))%s(%s);" % (_js(_slug(p[0])), {"is": ".toHaveText", "isnt": ".not.toHaveText", "has": ".toContainText"}[p[1]], _js(p[2], cols))
    owner = ".getByRole('listitem').filter({ hasText: %s })" % _js(p[1], cols) if p[1] else ""
    return "await page%s.getByRole('button', { name: %s }).%s();" % (owner, _js(p[0], cols), "dblclick" if k == "double-click" else "click")


def playwright(app, tests):
    """One or more parsed tests as a Playwright file. Its syntax is Playwright's; it was never run (the practice apps have no address of their own)."""
    out = ["import { test, expect } from '@playwright/test';", ""]
    for t in tests:
        name, cols, pad = t["name"] or "untitled test", t["cols"], ""
        if cols:
            out.append("[")
            out += ["  { %s }," % ", ".join("%s: %s" % (c, _js(v)) for c, v in zip(cols, r)) for r in t["rows"]]
            out.append("].forEach(({ %s }) => {" % ", ".join(cols))
            pad = "  "
            name += " (" + ", ".join("{" + c + "}" for c in cols) + ")"
        out.append(pad + "test(%s, async ({ page }) => {" % _js(name, cols))
        out.append(pad + "  await page.goto('/');")
        out += [pad + "  " + _pw(x, cols) for x in t["lines"]]
        out.append(pad + "});")
        if cols:
            out.append("});")
        out.append("")
    return "\n".join(out)
