"""Career translator (#translate): somebody's own experience in the words of job ads for testers and test automation.

Pure Python without re or f-strings. It runs in the browser and nothing is sent. Fixed word rules, no AI:
  - a sentence stays exactly as it was written; the ad's term is only put in front of it
  - a term is used only when the words for it are in the sentence, a tool only when its name is
  - a sentence that says never, no experience, want to learn ... adds nothing
  - what the ads ask for and nobody said is listed as still to learn

    translate(text, ad)   {"lines": [{n, text, terms, out, skipped}], "asks": [{term, tool, said: [line numbers], module, learn}], "from_ad": bool}
    as_text(result)       the lines to copy
"""
MAX_TEXT, MAX_AD, MAX_LINES = 6000, 12000, 40


def _x(verbs, things):
    return [v + "+" + t for v in verbs for t in things]


_TEST, _MADE = ["test*", "check*", "verif*"], ["wrote", "write*", "written", "design*", "creat*", "made", "make*", "prepar*", "built"]
# (term, words that show it, more words an ad may use for it, module to learn it, what learning it means).
# "+" = all of them in one sentence; "*" = any ending. The words must show the thing was done, not only that it exists.
TERMS = [
    ("Test automation", ["automat*+test*", "test script*", "selenium", "playwright", "cypress", "webdriver", "appium", "robot framework"], ["automation"], "aut-ui", "Write a few tests that really run. Your first ten are in this app."),
    ("Regression testing", ["regression*"] + _x(_TEST, ["still work*", "old feature*", "existing feature*", "before every release", "before each release", "after every change", "after every update"]), [], "aut-shape", "Learn what to repeat at every change, and at which level."),
    ("Test planning", _x(_MADE, ["test plan*", "test strateg*"]) + ["decid*+test first", "decid*+what to test", "prioriti*+test*"], ["test plan*", "test strateg*"], "core-risk", "Decide what to test first when there isn't time for everything."),
    ("Test case design", _x(_MADE, ["test case*", "checklist*", "check list*", "test scenario*", "test script*"]), ["test case*", "test scenario*"], "core-toolkit", "Boundaries, partitions, decision tables: few cases that find much."),
    ("Test execution", ["manual test*", "manually+test*"] + _x(["ran", "run", "execut*", "follow*"], ["test case*", "tests", "test script*"]), [], "core-toolkit", "Run the cases, compare with what should happen, write down what did."),
    ("Exploratory testing", ["explor*+test*", "explor*+app*", "tried to break", "try to break", "trying to break"], ["exploratory"], "core-explore", "Test with a charter and notes, without a script."),
    ("Defect reporting and tracking", _x(["report*", "log*", "wrote", "track*", "filed", "record*"], ["bug*", "defect*", "error*", "fault*"]), ["bug*", "defect*"], "core-bugs", "Write a report a developer can follow on the first try."),
    ("Confirmation testing", ["retest*", "re test*"] + _x(_TEST, ["fix*", "repair*"]), [], "core-bugs", "Test again after the repair, and around it."),
    ("Negative testing", ["negative test*", "test*+edge case*"] + _x(["enter*", "typed", "tried", "test*"], ["wrong input*", "wrong data", "invalid*"]), ["edge case*", "negative"], "core-toolkit", "Check what the product must refuse."),
    ("API testing", _x(_TEST, ["api", "apis", "endpoint*"]) + ["postman", "rest assured", "soapui"], ["api", "apis"], "sys-api", "Send requests without a screen and check the answers."),
    ("Continuous integration", ["jenkins", "gitlab ci", "github actions", "azure devops", "ci pipeline*", "build pipeline*", "ci cd", "continuous integration"], ["ci", "pipelines"], "ops-ci", "Have the tests run by themselves at every change."),
    ("Test data preparation", _x(_MADE, ["test data", "sample data", "demo data"]), ["test data"], "aut-data", "Make data that tests can rely on."),
    ("Performance testing", ["load test*", "performance test*", "stress test*", "jmeter", "k6", "gatling"], ["performance"], "nfr-perf", "Measure how it behaves with many users."),
    ("Accessibility testing", _x(_TEST, ["accessibility", "accessible", "screen reader*", "wcag", "keyboard only"]), ["accessibility", "wcag"], "nfr-a11y", "Check that everybody can use it."),
    ("Usability testing", ["usability test*", "watch*+use*", "observ*+user*"], ["usability"], "core-explore", "Watch people use it and write down where they stop."),
    ("Cross-browser and mobile testing", _x(_TEST, ["browsers", "different phones", "several phones", "different devices", "several devices", "iphone*+android*", "ios+android"]), ["cross browser", "mobile"], "nfr-mobile", "Choose the few devices that tell you most."),
    ("Requirements analysis", _x(["review*", "wrote", "analys*", "analyz*", "clarif*", "question*"], ["requirement*", "specification*", "specs", "user stor*", "acceptance criteria"]), ["requirements", "user stories", "acceptance criteria"], "lead-strategy", "Find the missing rule before anybody builds it."),
    ("Troubleshooting", ["troubleshoot*", "found out why"] + _x(["help*", "solv*", "answer*", "fixed"], ["customer*+problem*", "customer*+issue*", "customer*+complain*", "user*+problem*"]), [], "ops-observe", "Go from what a user says to what the system did."),
    ("Technical documentation", ["documentation", "documented"] + _x(_MADE, ["instructions", "manual", "manuals", "guide", "guides"]), ["document*"], "core-bugs", "Write it so that a stranger can repeat it."),
    ("Quality control", ["quality control", "quality check*", "inspected", "inspect", "inspecting", "audited"], [], "reg-validation", "Check against a written rule and keep the proof."),
    ("Agile teamwork", ["agile", "scrum", "sprint*", "kanban", "stand up*", "standup*"], [], "lead-strategy", "Testing inside a team that ships every week or two."),
    ("Testing AI features", ["test*+chatbot*", "test*+ai", "test*+llm*", "test*+prompt*", "evals"], ["llm*", "ai features"], "llm-evals", "Test answers that differ every time."),
]
TOOLS = [("Selenium", ["selenium"], "aut-ui"), ("Playwright", ["playwright"], "aut-ui"), ("Cypress", ["cypress"], "aut-ui"), ("Appium", ["appium"], "nfr-mobile"),
         ("Postman", ["postman"], "sys-api"), ("Python", ["python"], "aut-ui"), ("Java", ["java"], "aut-ui"), ("JavaScript", ["javascript", "typescript"], "aut-ui"), ("C#", ["c#"], "aut-ui"),
         ("SQL", ["sql"], "dat-pipeline"), ("Git", ["git", "github", "gitlab", "bitbucket"], "ops-ci"), ("Jenkins", ["jenkins"], "ops-ci"), ("Docker", ["docker"], "ops-ci"),
         ("Jira", ["jira"], "core-bugs"), ("Confluence", ["confluence"], "core-bugs"), ("JUnit", ["junit"], "aut-shape"), ("pytest", ["pytest"], "aut-shape"), ("JMeter", ["jmeter"], "nfr-perf"),
         ("Excel", ["excel"], "core-toolkit")]
# without an ad: what automation job ads usually name (our choice; tools and tasks compared with O*NET 15-1253.00)
USUAL = ["Test automation", "Regression testing", "Test case design", "Defect reporting and tracking", "API testing", "Continuous integration", "Test planning",
         "SQL", "Git", "Selenium", "Python", "Jira"]
NOT_YET = ["never", "no experience", "not yet", "havent", "have not", "dont know", "do not know", "dont have", "do not have", "didnt", "did not", "cant", "cannot", "want to learn", "wants to learn",
           "would like to", "interested in", "hope to", "plan to learn", "planning to learn", "learning to", "heard of", "read about", "no idea", "not familiar", "unfamiliar", "without any experience", "isnt", "is not", "wasnt", "was not", "didn t"]


def _words(text):
    out = ""
    for ch in str(text).lower():
        if ch in u"'\u2019`":
            continue
        out += ch if ch.isalnum() or ch == "#" else " "
    return " " + " ".join(out.split()) + " "


def _one(words, pat):
    return " " + pat[:-1] in words if pat.endswith("*") else " " + pat + " " in words


def _has(words, pats):
    return any(all(_one(words, p) for p in pat.split("+")) for pat in pats)


def _clauses(line):
    """A sentence in parts, so "I know SQL but never used Java" still counts SQL."""
    parts = [line]
    for cut in (". ", "; ", ", but ", " but ", " although "):
        parts = [x for p in parts for x in p.split(cut)]
    return [p for p in parts if p.strip()]


def _sure(line):
    """(words that count, True when a part was left out because it says no)"""
    good, dropped = " ", False
    for p in _clauses(line):
        w = _words(p)
        if any(" " + x + " " in w for x in NOT_YET):
            dropped = True
        else:
            good += w + " . "
    return good, dropped


def translate(text, ad=""):
    lines, said = [], {}
    rows = [x.strip().lstrip(u"-*\u2022 ").strip() for x in str(text or "")[:MAX_TEXT].replace("\r", "").split("\n")]
    for t in [x for x in rows if x][:MAX_LINES]:
        words, dropped = _sure(t)
        n = len(lines) + 1
        parts = words.split(" . ")
        terms = [x[0] for x in TERMS if any(_has(p, x[1]) for p in parts)]
        for name, pats, _ in TOOLS:
            if any(_has(p, pats) for p in parts):
                said.setdefault(name, []).append(n)
        for x in terms:
            said.setdefault(x, []).append(n)
        lines.append({"n": n, "text": t, "terms": terms, "out": (", ".join(terms[:2]) + ": " + t) if terms else t, "skipped": dropped})
    aw = _words(str(ad or "")[:MAX_AD])
    from_ad = len(aw.split()) > 12
    asks = []
    for term, pats, more, module, learn in TERMS:
        if _has(aw, pats + more) if from_ad else term in USUAL:
            asks.append({"term": term, "tool": False, "said": said.get(term, []), "module": module, "learn": learn})
    for name, pats, module in TOOLS:
        if _has(aw, pats) if from_ad else name in USUAL:
            asks.append({"term": name, "tool": True, "said": said.get(name, []), "module": module, "learn": "Try it on something small, then you can say so."})
    return {"lines": lines, "asks": asks, "from_ad": from_ad}


def as_text(result):
    return "\n".join("- " + x["out"] for x in result["lines"])


EXAMPLE = """I checked the web shop before every release with a checklist I wrote
I reported bugs in Jira with screenshots
I helped customers with problems on the phone and found out why orders got stuck
I know a little SQL but I never used Selenium"""
