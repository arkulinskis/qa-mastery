"""Flaky test doctor (#flaky and the public page /flaky-test-doctor): likely causes of a flaky test, by stated rules.

Pure Python without re or f-strings: it runs in the browser, so nothing that is pasted leaves the device. The server uses the same
lists only to print the rules on the public page (server_code/FlakyPage.py). There is no AI here and no learning from anybody's code.

    diagnose(code, error, symptoms)   {"causes": [{id, title, points, why, first, confirm, fix}], "race": bool}
    Points: 3 for a symptom you ticked, 3 for the error text, 2 for a clue in the code (each kind of clue once). Most points first;
    a tie goes to the cause that comes first in CAUSES: the three that Luo et al. (FSE 2014) found most often come first, the rest is our order.
"""
MAX_CODE, MAX_ERROR, MAX_LINES = 20000, 3000, 600
SYMPTOM, ERROR, CODE = 3, 3, 2

CAUSES = [
    {"id": "wait", "title": "It doesn't wait for the right thing",
     "first": "Replace the fixed pause, or the one-time look, with a wait for the condition you really need: the text is there, the button is enabled, the response has arrived.",
     "confirm": "Slow the app down on purpose (throttle the network, or delay the response). If the test now fails every time, this is it.",
     "fix": "One wait on a condition per step. No fixed pauses: they are too short on a busy day and wasted time on all others."},
    {"id": "race", "title": "Two things run at once and the order matters",
     "first": "Find what runs side by side: threads, promises that are started together, parallel workers that share a file, a port or an account.",
     "confirm": "Run it many times with more workers, then with one. If it only fails with more, look at what they share.",
     "fix": "Give every worker its own data, or make the order explicit. If the race is in the product, that is a real bug: report it."},
    {"id": "order", "title": "It depends on what another test left behind",
     "first": "Run the test alone, then after its neighbours, then in random order.",
     "confirm": "If it passes alone and fails after one particular test, bisect the list until you have the pair.",
     "fix": "Each test makes its own data with a unique name and cleans up, also when it fails."},
    {"id": "resource", "title": "Something runs out or is not closed",
     "first": "Look for files, connections, browsers or servers that are opened and never closed.",
     "confirm": "Repeat only this test a few hundred times and watch open files and memory. A slow climb gives it away.",
     "fix": "Close it in the teardown, also after a failure. Ask the system for a free port instead of choosing one."},
    {"id": "network", "title": "It talks to a real service",
     "first": "List every address the test touches. Which of them are not yours?",
     "confirm": "Block the outside address. If the test fails with the same message, you found the dependency.",
     "fix": "Use a stub in this test, and check the real service in a few separate contract tests."},
    {"id": "time", "title": "It depends on the clock or the calendar",
     "first": "Find where the test, or the code under it, asks for the current time.",
     "confirm": "Set the clock to the minute it failed, to the end of a month and to another time zone.",
     "fix": "Freeze the time in the test and pass dates in."},
    {"id": "random", "title": "It uses random data that nobody writes down",
     "first": "Print the random values, or the seed, with every failure.",
     "confirm": "Run it again with the values of the failed run. If it fails every time, it is a real bug for that value.",
     "fix": "Fix the seed or log it. Turn every value that failed into a test of its own."},
    {"id": "sort", "title": "It expects an order nobody promised",
     "first": "Look for the first item of a list, sets, maps, and queries without a sort order.",
     "confirm": "Shuffle the list before the check. If the test fails, it relied on the order.",
     "fix": "Sort before comparing, or compare without order. If users need the order, make the product promise it."},
    {"id": "decimal", "title": "It compares decimal numbers exactly",
     "first": "Look at the last digits of both values.",
     "confirm": "Print the difference. Something like 0.00000001 settles it.",
     "fix": "Compare with a stated tolerance. For money, use whole cents or a decimal type."},
    {"id": "place", "title": "The build machine differs from yours",
     "first": "Compare screen size, browser version, language, time zone, fonts and number of processors.",
     "confirm": "Run it in the same container or image as the build machine.",
     "fix": "Pin the environment, and find elements by role or label instead of by position or pixels."},
]
BY_ID = dict((c["id"], c) for c in CAUSES)

SYMPTOMS = [
    ("retry", "wait", "A second try usually passes"),
    ("slow", "wait", "It passes in debug mode or when I slow it down"),
    ("alone", "order", "It passes alone and fails with the other tests"),
    ("parallel", "race", "It fails more when tests run in parallel"),
    ("ci", "place", "It fails only on the build machine"),
    ("clock", "time", "It fails at certain hours, dates or in another time zone"),
    ("swap", "sort", "The right items, in another order"),
    ("digit", "decimal", "The number is off by a tiny fraction"),
    ("long", "resource", "It fails more the longer the run takes"),
    ("outside", "network", "It fails when another service is slow or down"),
]

# what in the error text points where: (words, cause, how we say it)
ERRORS = [
    (["timeout", "timed out", "time out"], "wait", "The error is a timeout"),
    (["not visible", "not attached", "detached", "stale element", "nosuchelement", "no such element", "element not found", "not clickable", "intercepts pointer"], "wait", "The element wasn't ready, or the page had replaced it"),
    (["deadlock", "concurrentmodification", "race condition", "already locked", "database is locked"], "race", "The error is about things happening at the same time"),
    (["already exists", "duplicate key", "unique constraint", "duplicate entry"], "order", "Something with that name is still there"),
    (["too many open files", "out of memory", "heap space", "address already in use", "eaddrinuse", "too many connections", "no space left"], "resource", "The error says something ran out or is still in use"),
    (["econnreset", "econnrefused", "connection reset", "connection refused", "enotfound", "getaddrinfo", "502", "503", "504", "bad gateway", "service unavailable", "ssl"], "network", "The error comes from the connection"),
    (["snapshot", "pixel", "screenshot"], "place", "Pictures differ between machines"),
]

# what in the code points where: (id, words, cause, how we say it). "&" = all parts on the same line
CLUES = [
    ("pause", ["sleep(", "waitfortimeout(", "settimeout(", "cy.wait(1", "cy.wait(2", "cy.wait(3", "cy.wait(4", "cy.wait(5", "delay("], "wait", "a fixed pause"),
    ("look", ["expect(await &isvisible()", "expect(await &textcontent()", "expect(await &count()", "expect(await &innertext()", "assert &is_visible()", "assert &is_displayed()", "asserttrue(&isdisplayed()"], "wait", "a one-time look at the page instead of a check that waits"),
    ("threads", ["promise.all(", "thread(", "threadpool", "asyncio.gather", "executorservice", "goroutine", "completablefuture", "parallel(", ".parallel"], "race", "work that runs side by side"),
    ("fixed", ["/tmp/", "c:\\temp", "localhost:8080", "localhost:3000", "port=8080", "port: 8080"], "race", "a fixed file or port that parallel runs share"),
    ("shared", ["beforeall(", "beforeall ", "@beforeclass", "setupclass", "scope=\"session\"", "scope='session'", "scope=\"module\"", "scope='module'", "static ", "global "], "order", "something set up once and shared by several tests"),
    ("samename", ["test@", "user1@", "testuser", "\"admin\"", "'admin'"], "order", "a fixed account or name that other tests may use too"),
    ("open", ["= open(", "new fileinputstream(", "getconnection(", "webdriver.chrome(", "new chromedriver("], "resource", "something that is opened: is it closed after a failure too?"),
    ("web", ["http://", "https://"], "network", "a real web address"),
    ("now", ["date.now(", "new date()", "datetime.now(", "date.today(", "datetime.utcnow(", "localdate.now(", "localdatetime.now(", "instant.now(", "time.time(", "system.currenttimemillis(", "datetime.now;"], "time", "the current time"),
    ("dice", ["math.random(", "random.", "faker.", "new random(", "uuid4(", "randomuuid("], "random", "random data"),
    ("first", [".first()", ".nth(", "[0]", ".get(0)", "object.keys(", "hashmap", "hashset", "set("], "sort", "the place of an item in a list, or a collection without an order"),
    ("sql", ["select &from "], "sort", "a query. Does it say ORDER BY?"),
    ("float", ["tobe(0.", "toequal(0.", "== 0.", "assertequal(0.", "assertequals(0."], "decimal", "an exact comparison with a decimal number"),
    ("shot", ["tohavescreenshot", "matchimagesnapshot", "tomatchsnapshot", "xpath=", "by.xpath", "nth-child"], "place", "a picture or an element's position on the page"),
]

UNSEEN = ["Your product's code. If the race is in there, this page can't know, and a flaky test may be the only witness of a real bug.",
          "How often it fails, and since when. Your build history knows: look for the first red run and what changed before it.",
          "Setup files, fixtures and helpers you didn't paste.",
          "Whether a clue matters. A pause in the code is a suspect, not a verdict: use the confirm step before you change anything."]


def _hit(line, word):
    for part in word.split("&"):
        if part not in line:
            return False
    return True


def _code_lines(code):
    """[(number, text in small letters)] without empty lines and comment lines."""
    out = []
    for i, line in enumerate(str(code or "")[:MAX_CODE].replace("\r", "").split("\n")[:MAX_LINES]):
        t = line.strip()
        if t and not (t.startswith("//") or t.startswith("#") or t.startswith("*") or t.startswith("/*")):
            out.append((i + 1, t.lower()))
    return out


def _numbers(ns):
    return "line " + str(ns[0]) if len(ns) == 1 else "lines " + ", ".join(str(n) for n in ns[:6]) + (" and more" if len(ns) > 6 else "")


def _local(line):
    return "localhost" in line or "127.0.0.1" in line


def _no_await(lines):
    """Playwright-style steps without await, in code that uses await elsewhere."""
    if not any("await " in t for _, t in lines):
        return []
    acts = [".click(", ".fill(", ".goto(", ".press(", ".check(", ".tohavetext(", ".tobevisible(", ".tohaveurl(", ".tohavecount("]
    return [n for n, t in lines if (t.startswith("page.") or t.startswith("expect(page")) and any(a in t for a in acts) and "await " not in t]


def diagnose(code, error="", symptoms=()):
    lines, err = _code_lines(code), str(error or "")[:MAX_ERROR].lower()
    points = dict((c["id"], 0) for c in CAUSES)
    why = dict((c["id"], []) for c in CAUSES)

    def add(cause, n, text):
        points[cause] += n
        why[cause].append(text)
    for sid, cause, label in SYMPTOMS:
        if sid in symptoms:
            add(cause, SYMPTOM, "You said: " + label[0].lower() + label[1:] + ".")
    for words, cause, say in ERRORS:
        if err and any(w in err for w in words):
            add(cause, ERROR, say + ".")
    missing = _no_await(lines)
    if missing:
        add("wait", CODE, "Missing await in %s: the test goes on before the step is done." % _numbers(missing))
    for cid, words, cause, say in CLUES:
        at = [n for n, t in lines if any(_hit(t, w) for w in words) and not (cid == "web" and _local(t)) and not (cid == "sql" and "order by" in t)]
        if at:
            add(cause, CODE, _numbers(at)[0].upper() + _numbers(at)[1:] + ": " + say + ".")
    ranked = [c for c in CAUSES if points[c["id"]]]
    ranked = sorted(ranked, key=lambda c: -points[c["id"]])   # sorted keeps the order of CAUSES for a tie
    return {"causes": [dict(c, points=points[c["id"]], why=why[c["id"]]) for c in ranked]}


EXAMPLE = """test('order shows up in my account', async ({ page }) => {
  await page.goto('https://staging.shop.example/login');
  await page.getByLabel('Email').fill('test@shop.example');
  page.getByRole('button', { name: 'Sign in' }).click();
  await page.waitForTimeout(3000);
  await page.getByRole('link', { name: 'Orders' }).click();
  expect(await page.locator('.order').first().textContent()).toBe('Mint tea');
});"""
EXAMPLE_ERROR = "Error: locator.textContent: Test timeout of 30000ms exceeded."
EXAMPLE_SYMPTOMS = ["retry", "alone"]
