"""Red Pen: rule-based margin notes on a bug report or a risk-based test plan (Bug Report Clinic, #studio).

Pure Python with no imports, so the SAME rules run in the browser (instant notes; "My own" mode never calls the
server) and on the server (Studio.save_studio_doc rescores what it stores). No AI: every note is a rule with a
source. Keep it Skulpt-safe: no re, no comprehension variables named like module-level names.

    blank(kind)                 an empty doc: "bug" = {field: text}, "plan" = {"deep"|"light"|"accept": [card]}
    clean(kind, doc)            the doc trimmed to the known fields and lengths (server and client both use it)
    grade(kind, doc)            {"score": 0-100, "grade": "A".."D", "notes": [note], "majors", "minors"}
                                note = {"id", "level": "major"|"minor"|"good", "field", "field_label", "title", "text",
                                        "source": {"label", "url"}, "module": module id or None}
    to_markdown(kind, title, doc, result, brief=None)   the doc + its notes as Markdown (download, print)
"""

DOC_FIELDS = [
    ("title", "Title", "One line: where it happens and what goes wrong. Someone should understand it from the list view."),
    ("steps", "Steps to reproduce", "One step per line, from a known starting point. Include the exact data you used."),
    ("expected", "Expected result", "What should happen, and how you know (spec, ticket, docs, the previous version)."),
    ("actual", "Actual result", "What happened instead: exact messages, numbers, what you saw. Facts, not guesses."),
    ("environment", "Environment", "Build or version, browser or device, OS, account type, feature flags, model version."),
    ("impact", "Impact and severity", "Who is hit, how often, what it costs. Suggest a severity and say why."),
    ("evidence", "Evidence", "One per line: screenshot, video, log lines, request or trace ids, HAR file."),
]
PLAN_COLS = [("deep", "Test deep"), ("light", "Test light"), ("accept", "Accept and watch")]
CARD_FIELDS = [("risk", "What could go wrong"), ("test", "How we test it"), ("why", "Why this level"),
               ("signal", "How we'd know")]
MAX_CARDS = 4
FIELD_MAX = 1500
CARD_MAX = 300

SRC = {
    "mozilla": {"label": "Mozilla: Bug writing guidelines", "url": "https://bugzilla.mozilla.org/page.cgi?id=bug-writing.html"},
    "tatham": {"label": "Simon Tatham: How to report bugs effectively", "url": "https://www.chiark.greenend.org.uk/~sgtatham/bugs.html"},
    "kaner": {"label": "Cem Kaner: Bug advocacy (BBST)", "url": "https://kaner.com/pdfs/BugAdvocacy.pdf"},
    "oracles": {"label": "Michael Bolton: FEW HICCUPPS, consistency oracles", "url": "https://developsense.com/blog/2012/07/few-hiccupps"},
    "bachrisk": {"label": "James Bach: Heuristic risk-based software testing",
                 "url": "https://www.satisfice.com/download/heuristic-risk-based-software-testing"},
    "htsm": {"label": "James Bach: Heuristic Test Strategy Model", "url": "https://www.satisfice.com/download/heuristic-test-strategy-model"},
    "istqb": {"label": "ISTQB Certified Tester Foundation Level v4.0 (seven testing principles)",
              "url": "https://www.istqb.org/certifications/certified-tester-foundation-level-ctfl-v4-0/"},
    "slo": {"label": "Google SRE Workbook: Alerting on SLOs", "url": "https://sre.google/workbook/alerting-on-slos/"},
}

BUZZWORDS = ["synergy", "world class", "best in class", "leverage", "holistic", "seamless", "seamlessly", "empower",
             "next generation", "cutting edge", "innovative", "game changing", "game changer", "robust",
             "frictionless", "best of breed", "move the needle", "bulletproof", "rock solid"]
VAGUE_TITLE = ["doesnt work", "doesn t work", "does not work", "not working", "broken", "is wrong", "bug", "issue",
               "problem", "error", "fails", "failing", "crash", "weird", "strange", "help", "urgent", "asap", "fix"]
VAGUE_EXPECTED = ["should work", "work properly", "work correctly", "works correctly", "works properly", "as expected",
                  "normally", "be fixed", "not be broken", "no bug", "no bugs", "it to work", "should be right",
                  "should be correct", "correct behaviour", "correct behavior"]
ORACLE_WORDS = ["spec", "specification", "acceptance", "according", "per", "previous", "version", "docs", "documentation",
                "requirement", "requirements", "ticket", "story", "policy", "contract", "design", "figma", "rfc", "wcag",
                "terms", "pricing", "v1", "v2", "v3", "release", "notes", "agreed", "standard"]
FLAKY_WORDS = ["sometimes", "intermittent", "intermittently", "randomly", "occasionally", "now and then",
               "sporadic", "sporadically", "flaky", "every so often"]
RATE_WORDS = ["out of", "times", "per", "%", "of 10", "of 20", "of 5", "in 10", "in 5", "in 20", "every"]
BLAME_WORDS = ["obviously", "yet again", "stupid", "lazy", "careless", "terrible", "awful", "useless", "ridiculous",
               "who wrote", "you broke", "nobody tested", "no one tested", "idiot", "incompetent", "how hard",
               "come on", "wtf", "unacceptable"]
GUESS_WORDS = ["probably", "i think", "must be", "maybe", "i guess", "the backend is", "the developer"]
MULTI_WORDS = ["also", "another issue", "another bug", "second bug", "second issue", "and another", "separately"]
STEP_HANDWAVE = ["etc", "somehow", "and so on", "whatever", "stuff", "things", "some items", "something", "the usual"]
ENV_WORDS = ["chrome", "firefox", "safari", "edge", "ios", "android", "windows", "macos", "linux", "iphone", "ipad",
             "pixel", "samsung", "build", "version", "release", "staging", "production", "prod", "uat", "api", "model",
             "browser", "device", "flag", "flags", "account", "tenant", "region", "app"]
EVIDENCE_WORDS = ["screenshot", "screenshots", "video", "recording", "log", "logs", "trace", "har", "id", "ids", "request",
                  "console", "stack", "stacktrace", "attached", "attachment", "png", "jpg", "mp4", "gif", "link", "dump",
                  "transcript", "conversation", "run"]
SEVERITY_WORDS = ["critical", "blocker", "high", "major", "medium", "minor", "low", "trivial", "sev", "sev1", "sev2",
                  "sev3", "sev4", "s1", "s2", "s3", "s4", "p0", "p1", "p2", "p3", "p4", "severity", "priority", "urgent"]
IMPACT_WORDS = ["users", "user", "customers", "customer", "orders", "order", "revenue", "money", "paid", "pay", "charged",
                "refund", "refunds", "data", "legal", "compliance", "safety", "security", "conversion", "every", "all",
                "per", "day", "week", "hour", "accounts", "sessions", "because", "since", "blocks", "blocked", "lose",
                "lost", "cost", "costs", "tickets", "support", "privacy", "regulator", "audit", "payroll", "employees"]
FAILURE_WORDS = ["fail", "fails", "failed", "failure", "wrong", "lost", "lose", "loses", "double", "twice", "duplicate",
                 "crash", "crashes", "slow", "slower", "leak", "leaks", "leaked", "break", "breaks", "broken", "incorrect",
                 "missing", "corrupt", "corrupted", "timeout", "times", "charged", "unable", "cant", "cannot",
                 "exposed", "exposes", "error", "errors", "drop", "drops", "dropped", "stuck", "hangs", "hang", "freeze",
                 "overcharge", "overcharged", "undercharge", "rounding", "injection", "bypass", "denied", "invisible",
                 "unreadable", "hallucinate", "hallucinates", "invents", "outage", "down", "race", "stale", "late",
                 "never", "blank", "mismatch", "unauthorised", "unauthorized", "without", "fraud", "abuse", "bias",
                 "pays", "paid", "sent", "shown", "sees", "see"]
TECHNIQUE_WORDS = ["boundary", "boundaries", "exploratory", "charter", "charters", "session", "contract", "pact", "load",
                   "stress", "soak", "unit", "api", "e2e", "end", "property", "mutation", "pairwise", "canary", "monitor",
                   "eval", "evals", "fuzz", "fuzzing", "partition", "partitions", "decision", "table", "state", "model",
                   "integration", "component", "visual", "accessibility", "axe", "screen", "reader", "keyboard", "chaos",
                   "fault", "injection", "red", "team", "pen", "dast", "sast", "replay", "shadow", "golden", "snapshot",
                   "manual", "review", "idempotency", "retry", "retries", "concurrency", "parallel", "devices", "flag",
                   "rollback", "synthetic"]
VAGUE_TEST = ["test it", "test this", "regression", "full regression", "qa it", "check it", "verify", "verify it",
              "make sure it works", "smoke", "sanity", "tests", "testing", "qa", "ui tests"]
IMPOSSIBLE = ["test everything", "100% coverage", "100 coverage", "full coverage", "zero bugs", "no bugs", "every scenario",
              "all scenarios", "all combinations", "every combination", "exhaustive", "bug free", "100% tested"]
SIGNAL_WORDS = ["alert", "alerts", "alarm", "monitor", "monitoring", "dashboard", "slo", "sli", "error", "rate", "canary",
                "metric", "metrics", "page", "pager", "oncall", "log", "logs", "trace", "tracing", "synthetic", "report",
                "tickets", "complaints", "rollback", "threshold", "budget", "p95", "p99", "latency", "exit", "pass",
                "passes", "green", "criteria", "criterion", "sampled", "sample", "audit", "review", "reconciliation",
                "reconcile", "count", "weekly", "daily"]
LEVEL_COST = {"major": 16, "minor": 7, "good": 0}


# ------------------------------------------------------------------------------------------- text helpers
def _s(v, limit):
    s = "" if v is None else str(v)
    s = s.replace("\r\n", "\n").strip()
    return s[:limit]


def _norm(text):
    """Lower case, punctuation (incl. hyphens and apostrophes) to spaces, padded: ' doesn t work '."""
    out = []
    for ch in (text or "").lower():
        if ch.isalnum() or ch in "%$#":
            out.append(ch)
        else:
            out.append(" ")
    return " " + " ".join("".join(out).split()) + " "


def _words(text):
    return _norm(text).split()


def _has_phrase(norm, phrases):
    found = []
    for ph in phrases:
        if (" " + _norm(ph).strip() + " ") in norm and ph not in found:
            found.append(ph)
    return found


def _has_word(words, vocab):
    for w in words:
        if w in vocab:
            return True
    return False


def _has_digit(text):
    for ch in text or "":
        if ch.isdigit():
            return True
    return False


def _lines(text):
    out = []
    for line in (text or "").split("\n"):
        line = line.strip().lstrip("-*0123456789.) ").strip()
        if line:
            out.append(line)
    return out


def _has_quote(text):
    t = text or ""
    return t.count('"') >= 2 or t.count("'") >= 2


# ------------------------------------------------------------------------------------------- docs
def blank(kind):
    if kind == "plan":
        return {"deep": [blank_card()], "light": [blank_card()], "accept": [blank_card()]}
    out = {}
    for key, _label, _hint in DOC_FIELDS:
        out[key] = ""
    return out


def blank_card():
    return {"risk": "", "test": "", "why": "", "signal": ""}


def _card_empty(card):
    for key, _label in CARD_FIELDS:
        if card.get(key):
            return False
    return True


def clean(kind, doc):
    doc = doc if isinstance(doc, dict) else {}
    if kind == "plan":
        out = {}
        for col, _label in PLAN_COLS:
            raw = doc.get(col)
            cards = list(raw) if isinstance(raw, (list, tuple)) else []
            kept = []
            for card in cards[:MAX_CARDS]:
                card = card if isinstance(card, dict) else {}
                c = {}
                for key, _l in CARD_FIELDS:
                    c[key] = _s(card.get(key), CARD_MAX)
                kept.append(c)
            out[col] = kept
        return out
    out = {}
    for key, _label, _hint in DOC_FIELDS:
        out[key] = _s(doc.get(key), FIELD_MAX)
    return out


def _label(kind, field):
    if kind == "plan":
        for col, label in PLAN_COLS:
            if col == field:
                return label
        return "Whole plan"
    for key, label, _hint in DOC_FIELDS:
        if key == field:
            return label
    return "Whole report"


def _note(kind, nid, level, field, title, text, src, module=None):
    return {"id": nid, "level": level, "field": field, "field_label": _label(kind, field), "title": title,
            "text": text, "source": dict(SRC[src]) if src else None, "module": module}


def _join(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _plural(n, word, many=None):
    return "%d %s" % (n, word if n == 1 else (many or word + "s"))


# ------------------------------------------------------------------------------------------- rules: bug report
def _bug_notes(doc):
    k = "bug"
    notes = []
    filled = 0
    for key, _label, _hint in DOC_FIELDS:
        if _words(doc.get(key)):
            filled += 1
    if filled == 0:
        notes.append(_note(k, "bug-empty", "major", "", "Nothing to mark yet",
                           "Start with the title and the steps: where it happens, what you did, what went wrong.", "mozilla"))
        return notes

    title = doc.get("title") or ""
    tw = _words(title)
    tnorm = _norm(title)
    if not tw:
        notes.append(_note(k, "title-empty", "major", "title", "No title",
                           "The title is what a busy triager reads in a list of 200 bugs. Name where it happens and "
                           "what goes wrong.", "mozilla", "core-bugs"))
    elif len(tw) < 6 and _has_phrase(tnorm, VAGUE_TITLE):
        notes.append(_note(k, "title-vague", "major", "title", "A title nobody can triage",
                           "'%s' could describe a thousand bugs. Say where and what: 'Checkout: SPRING20 discount applied "
                           "twice after going back from payment'." % title.strip()[:60], "mozilla", "core-bugs"))
    elif len(title) > 120:
        notes.append(_note(k, "title-long", "minor", "title", "Title is a paragraph",
                           "Keep the title under about 100 characters; the detail belongs in the steps and results.",
                           "mozilla", "core-bugs"))
    elif len(tw) >= 5:
        notes.append(_note(k, "title-ok", "good", "title", "A specific title",
                           "Someone scanning the backlog can tell what and where.", "mozilla"))

    steps = _lines(doc.get("steps"))
    snorm = _norm(doc.get("steps"))
    if len(steps) < 3:
        notes.append(_note(k, "steps-few", "major", "steps", "Steps nobody can follow",
                           "%s. Write numbered steps from a known starting point (signed out, empty cart, fresh account), "
                           "one action per line, so anyone can reproduce it on the first try." %
                           ("No steps" if not steps else "Only " + _plural(len(steps), "step")), "tatham", "core-bugs"))
    else:
        hand = _has_phrase(snorm, STEP_HANDWAVE)
        has_data = _has_digit(doc.get("steps")) or _has_quote(doc.get("steps"))
        if hand:
            notes.append(_note(k, "steps-handwave", "minor", "steps", "Hand-waving in the steps",
                               "%s hide%s the detail that makes a bug reproduce. Name the exact items, values and clicks." %
                               (_join(["'" + h + "'" for h in hand[:3]]), "s" if len(hand) == 1 else ""), "tatham", "core-bugs"))
        if not has_data:
            notes.append(_note(k, "steps-data", "minor", "steps", "No test data",
                               "Which account, amount, code or file? Without the exact data, 'works on my machine' is the "
                               "likely reply.", "mozilla", "core-toolkit"))
        if not hand and has_data:
            notes.append(_note(k, "steps-ok", "good", "steps", "Reproducible steps",
                               "Numbered, specific, with the data you used.", "tatham"))

    expected = doc.get("expected") or ""
    enorm = _norm(expected)
    if not _words(expected):
        notes.append(_note(k, "exp-empty", "major", "expected", "No expected result",
                           "Without an expected result there is no oracle: the developer has to guess why you think this "
                           "is wrong. Say what should happen and how you know.", "oracles", "core-toolkit"))
    elif _has_phrase(enorm, VAGUE_EXPECTED) and len(_words(expected)) < 12:
        notes.append(_note(k, "exp-vague", "major", "expected", "'It should work' is not an oracle",
                           "Say exactly what should happen (the total, the message, the state) and where that comes from: "
                           "the spec, the ticket, the docs, the previous version.", "oracles", "core-toolkit"))
    elif _has_word(_words(expected), ORACLE_WORDS):
        notes.append(_note(k, "exp-oracle", "good", "expected", "The expected result cites its oracle",
                           "It says what should happen and why you believe it.", "oracles"))

    actual = doc.get("actual") or ""
    anorm = _norm(actual)
    aw = _words(actual)
    if not aw:
        notes.append(_note(k, "act-empty", "major", "actual", "No actual result",
                           "What did you see? The exact message, number or screen is the fastest clue a developer gets.",
                           "tatham", "core-bugs"))
    elif len(aw) < 6 and _has_phrase(anorm, VAGUE_TITLE):
        notes.append(_note(k, "act-vague", "major", "actual", "The actual result says nothing",
                           "'%s' gives nothing to search the logs for. Quote the error, give the numbers, describe the "
                           "screen." % actual.strip()[:50], "tatham", "core-bugs"))
    else:
        if _has_phrase(anorm, GUESS_WORDS):
            notes.append(_note(k, "act-guess", "minor", "actual", "Guessing the cause",
                               "Keep the actual result to what you observed. A theory about the cause is welcome, labelled "
                               "as a theory, after the facts.", "kaner", "core-bugs"))
        if _has_digit(actual) or _has_quote(actual):
            notes.append(_note(k, "act-ok", "good", "actual", "Concrete actual result",
                               "Exact values or messages make it searchable and checkable.", "tatham"))
    if _words(expected) and aw and _norm(expected) == anorm:
        notes.append(_note(k, "act-same", "major", "actual", "Expected and actual are the same",
                           "If they match, there is no bug in this report. Check which one you meant.", "oracles"))

    env = doc.get("environment") or ""
    ew = _words(env)
    if not ew:
        notes.append(_note(k, "env-empty", "major", "environment", "No environment",
                           "Version or build, browser or device, OS, account type and any feature flags. Many "
                           "'cannot reproduce' replies start here.", "mozilla", "core-bugs"))
    elif not _has_digit(env):
        notes.append(_note(k, "env-build", "minor", "environment", "Which build?",
                           "Add the version, build number or date of the build you tested. Bugs move between builds.",
                           "mozilla", "core-bugs"))
    elif _has_word(ew, ENV_WORDS):
        notes.append(_note(k, "env-ok", "good", "environment", "Environment pinned down",
                           "Build and platform are named.", "mozilla"))

    impact = doc.get("impact") or ""
    iw = _words(impact)
    if not iw:
        notes.append(_note(k, "imp-empty", "minor", "impact", "No impact",
                           "Who is hit, how often and what it costs. That is what decides whether it is fixed this week.",
                           "kaner", "core-bugs"))
    elif _has_word(iw, SEVERITY_WORDS) and not _has_word(iw, IMPACT_WORDS) and not _has_digit(impact):
        notes.append(_note(k, "imp-bare", "minor", "impact", "Severity without a reason",
                           "A bare 'critical' gets argued down. Say who is affected, how often, and the cost: money, data, "
                           "support tickets, legal exposure.", "kaner", "core-bugs"))
    elif _has_word(iw, IMPACT_WORDS) or _has_digit(impact):
        notes.append(_note(k, "imp-ok", "good", "impact", "Impact in business terms",
                           "It says who is hurt and how much. That is bug advocacy.", "kaner"))

    evid = doc.get("evidence") or ""
    vw = _words(evid)
    if not vw:
        notes.append(_note(k, "ev-empty", "minor", "evidence", "No evidence",
                           "Attach a screenshot or short video, the log lines, and a request or trace id. Evidence turns "
                           "a claim into a fact.", "mozilla", "core-bugs"))
    elif _has_word(vw, EVIDENCE_WORDS):
        notes.append(_note(k, "ev-ok", "good", "evidence", "Evidence attached",
                           "Screenshots, logs or ids let a developer start without asking you.", "mozilla"))

    allnorm = ""
    raw = ""
    for key, _label, _hint in DOC_FIELDS:
        allnorm += _norm(doc.get(key) or "")
        raw += (doc.get(key) or "") + " "
    blame = _has_phrase(allnorm, BLAME_WORDS)
    shouting = "!!" in raw
    if blame or shouting:
        what = _join(["'" + b + "'" for b in blame[:3]]) if blame else "'!!'"
        notes.append(_note(k, "tone", "major", "", "Tone that slows the fix",
                           "%s reads as blame. Reports that stay neutral and factual get fixed faster; the bug is the "
                           "problem, not the developer." % what, "kaner", "core-bugs"))
    multi = _has_phrase(_norm(title) + _norm(actual), MULTI_WORDS)
    if multi:
        notes.append(_note(k, "multi", "minor", "actual", "More than one bug",
                           "One report per bug. Two problems in one ticket means one gets closed with the other still open.",
                           "mozilla", "core-bugs"))
    flaky = _has_phrase(allnorm, FLAKY_WORDS)
    if flaky and not _has_phrase(allnorm, RATE_WORDS):
        notes.append(_note(k, "flaky", "minor", "actual", "Intermittent, with no rate",
                           "Say how often: '3 of 10 tries', 'about 1 in 5 sessions'. A rate tells the developer how hard "
                           "to look and lets them prove the fix.", "tatham", "aut-flaky"))
    buzz = _has_phrase(allnorm, BUZZWORDS)
    if buzz:
        notes.append(_note(k, "fluff", "minor", "", "Fluff", "Words with no content: %s." %
                           _join(["'" + b + "'" for b in buzz[:4]]), "kaner"))
    return notes


# ------------------------------------------------------------------------------------------- rules: test plan
def _plan_notes(doc):
    k = "plan"
    notes = []
    cols = {}
    for col, _label in PLAN_COLS:
        kept = []
        for card in doc.get(col) or []:
            if not _card_empty(card):
                kept.append(card)
        cols[col] = kept
    total = len(cols["deep"]) + len(cols["light"]) + len(cols["accept"])
    if total == 0:
        notes.append(_note(k, "plan-empty", "major", "", "An empty plan",
                           "Add the riskiest thing first: what could go wrong, how you will test it, why it matters, how "
                           "you'd know.", "bachrisk", "core-risk"))
        return notes
    if not cols["deep"]:
        notes.append(_note(k, "deep-empty", "major", "deep", "Nothing tested deep",
                           "A plan that treats every risk the same tests nothing well. Put the two or three failures that "
                           "would hurt most in Test deep.", "bachrisk", "core-risk"))
    if not cols["accept"]:
        notes.append(_note(k, "accept-empty", "minor", "accept", "No risk accepted",
                           "Every plan leaves risk untested; good ones say which, and how you'll watch for it in "
                           "production. Testing can't show bugs are absent.", "istqb", "core-risk"))

    allnorm = ""
    for col, _label in PLAN_COLS:
        for card in cols[col]:
            for key, _l in CARD_FIELDS:
                allnorm += _norm(card.get(key) or "")
    impossible = _has_phrase(allnorm, IMPOSSIBLE)
    if impossible:
        notes.append(_note(k, "impossible", "major", "", "A promise nobody can keep",
                           "%s: exhaustive testing is impossible (ISTQB principle 2). Say what you will test, how deep, "
                           "and what you are choosing to leave." % _join(["'" + p + "'" for p in impossible[:3]]),
                           "istqb", "core-toolkit"))

    no_risk, features, no_why, vague_test, no_signal_deep, tripwire_missing = 0, 0, 0, 0, 0, 0
    cards_n, why_ok, test_ok = 0, 0, 0
    for col, _label in PLAN_COLS:
        for card in cols[col]:
            cards_n += 1
            rw = _words(card.get("risk"))
            if len(rw) < 3:
                no_risk += 1
            elif not _has_word(rw, FAILURE_WORDS):
                features += 1
            ww = _words(card.get("why"))
            if len(ww) < 3:
                no_why += 1
            elif _has_word(ww, IMPACT_WORDS) or _has_digit(card.get("why")):
                why_ok += 1
            tw = _words(card.get("test"))
            tnorm = _norm(card.get("test"))
            if col != "accept":
                if len(tw) < 2 or (len(tw) < 6 and _has_phrase(tnorm, VAGUE_TEST) and not _has_word(tw, TECHNIQUE_WORDS)):
                    vague_test += 1
                elif _has_word(tw, TECHNIQUE_WORDS):
                    test_ok += 1
            sw = _words(card.get("signal"))
            if col == "deep" and len(sw) < 2:
                no_signal_deep += 1
            if col == "accept" and not (len(sw) >= 2 and (_has_word(sw, SIGNAL_WORDS) or _has_digit(card.get("signal")))):
                tripwire_missing += 1
    if no_risk:
        notes.append(_note(k, "risk-missing", "minor", "", "Rows with no risk",
                           "%s say%s how to test but not what could go wrong. Start every row from a failure." %
                           (_plural(no_risk, "row"), "s" if no_risk == 1 else ""), "bachrisk", "core-risk"))
    if features:
        notes.append(_note(k, "risk-feature", "major" if features >= 2 else "minor", "", "Features, not failures",
                           "%s name%s a feature ('the payout screen') instead of a failure ('a retry pays twice'). Risks "
                           "are things that go wrong for someone." % (_plural(features, "row"), "s" if features == 1 else ""),
                           "bachrisk", "core-risk"))
    if no_why:
        notes.append(_note(k, "why-missing", "major" if no_why >= 2 else "minor", "", "No reason for the level",
                           "%s give%s no likelihood or impact. Say why this risk is deep, light or accepted: who is hurt, "
                           "how often, what it costs." % (_plural(no_why, "row"), "s" if no_why == 1 else ""),
                           "bachrisk", "core-risk"))
    elif cards_n and why_ok == cards_n:
        notes.append(_note(k, "why-ok", "good", "", "Every level is argued",
                           "Each row says who is hurt and how much.", "bachrisk"))
    if vague_test:
        notes.append(_note(k, "test-vague", "major", "", "Vague test approach",
                           "%s say%s 'test it' or 'regression'. Name the technique and the level: boundary values at the "
                           "API, an exploratory charter, a contract test, a load test at 3x peak." %
                           (_plural(vague_test, "row"), "s" if vague_test == 1 else ""), "htsm", "core-toolkit"))
    elif test_ok:
        notes.append(_note(k, "test-ok", "good", "", "Named techniques",
                           "The plan says how each risk will be tested, not just that it will be.", "htsm"))
    if no_signal_deep:
        notes.append(_note(k, "signal-deep", "minor", "deep", "No exit criterion",
                           "%s in Test deep %s no way to say 'done'. What result would make you confident?" %
                           (_plural(no_signal_deep, "row"), "has" if no_signal_deep == 1 else "have"), "htsm", "lead-strategy"))
    if tripwire_missing:
        notes.append(_note(k, "tripwire", "major", "accept", "Accepted risk with no tripwire",
                           "%s you chose not to test %s no signal. An accepted risk needs a tripwire in production: an "
                           "alert, an SLO, a reconciliation, a canary." % (_plural(tripwire_missing, "risk"),
                                                                         "has" if tripwire_missing == 1 else "have"),
                           "slo", "ops-observe"))
    elif cols["accept"]:
        notes.append(_note(k, "tripwire-ok", "good", "accept", "Accepted risks have tripwires",
                           "You left them untested on purpose, and you will know if they bite.", "slo"))
    buzz = _has_phrase(allnorm, BUZZWORDS)
    if buzz:
        notes.append(_note(k, "plan-fluff", "minor", "", "Fluff",
                           "Words with no content: %s." % _join(["'" + b + "'" for b in buzz[:4]]), "htsm"))
    return notes


# ------------------------------------------------------------------------------------------- grade
def grade(kind, doc):
    doc = clean(kind, doc)
    notes = _plan_notes(doc) if kind == "plan" else _bug_notes(doc)
    score = 100
    majors, minors = 0, 0
    for n in notes:
        score -= LEVEL_COST[n["level"]]
        if n["level"] == "major":
            majors += 1
        elif n["level"] == "minor":
            minors += 1
    score = max(0, min(100, score))
    letter = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 50 else "D"
    order = {"major": 0, "minor": 1, "good": 2}
    notes = sorted(notes, key=lambda n: order[n["level"]])
    return {"score": score, "grade": letter, "notes": notes, "majors": majors, "minors": minors}


def passing(result):
    return result.get("grade") in ("A", "B")


# ------------------------------------------------------------------------------------------- markdown
def to_markdown(kind, title, doc, result, brief=None):
    doc = clean(kind, doc)
    out = ["# " + (title or ("Bug report" if kind == "bug" else "Risk-based test plan")), ""]
    if brief:
        out += ["> " + brief, ""]
    if kind == "plan":
        for col, label in PLAN_COLS:
            out += ["## " + label, ""]
            cards = []
            for card in doc.get(col) or []:
                if not _card_empty(card):
                    cards.append(card)
            if not cards:
                out += ["(nothing yet)", ""]
            for card in cards:
                out.append("- **" + (card.get("risk") or card.get("test") or "Untitled") + "**")
                for key, label2 in CARD_FIELDS[1:]:
                    if card.get(key):
                        out.append("  - " + label2 + ": " + card[key].replace("\n", " "))
            out.append("")
    else:
        for key, label, _hint in DOC_FIELDS:
            out += ["## " + label, "", doc.get(key) or "(empty)", ""]
    if result:
        out += ["---", "", "## Red pen: %s (%d/100)" % (result["grade"], result["score"]), ""]
        for n in result["notes"]:
            tag = {"major": "MAJOR", "minor": "minor", "good": "good"}[n["level"]]
            line = "- [%s] **%s** (%s): %s" % (tag, n["title"], n["field_label"], n["text"])
            if n.get("source"):
                line += " Source: [%s](%s)" % (n["source"]["label"], n["source"]["url"])
            out.append(line)
        out += ["", "Marked by QA Mastery's Bug Report Clinic (rule-based, no AI): https://qamastery.yourupskill.com/#studio"]
    return "\n".join(out) + "\n"
