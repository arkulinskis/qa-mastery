"""Your first ten automated tests (#tests): the learner writes a test for a person, then turns it into code, ten times.

The code is a small fixed grammar (client_code/testscript.py) that is looked up on the screens of the practice apps (bench.py): nothing
anybody types is run as Python or JavaScript, here or in the browser. A test counts when it is green on the correct build and a check in
it goes red on the build with the bug. The server runs both; the browser only previews.

Table first_tests: user, n (1 to 10), name, manual (the test for a person), code, created, updated, is_demo. One row per test a member
passed, always the latest version that passed. Drafts stay in the browser. Visitors can do all ten; theirs are sent again after sign-in.
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import bench as B
from . import common as C
from . import testscript as T
from . import hunt_answers as A

XP_TEST = 10
ORDER = ["kettle", "rooms", "copper", "fern"]

# bug = the bug the second build has. None of them is in build 1 of a hunt, so no hunt is spoiled. "start" = code that is there already.
LESSONS = [
    {"n": 1, "app": "kettle", "rule": "K10", "bug": "k10", "title": "One action, one check",
     "need": "People double-click buttons. If that made two orders, a customer would pay twice. Write the test that would notice.",
     "learn": "Every automated test has the same three parts: get the app ready, do one thing, compare one value with what the rule says. Two actions and one check are enough here.",
     "hints": ["You can't order an empty basket: put one product in first.", "The app has a button that double-clicks for you.", "Your account shows how many orders were placed."],
     "way": 'test "a double-click makes one order"\npress "Add" on "Mint tea"\ndouble-click "Place order"\nexpect "Orders placed" to be "1"'},
    {"n": 2, "app": "kettle", "rule": "K4", "bug": "k4", "title": "Type something, and work out the answer first",
     "need": "The newsletter prints the code as leaf10, in small letters. It has to work that way too.",
     "learn": "The expected value comes from the rule and your own sum, never from the screen. Copy what the app shows and your test repeats the app's mistake.",
     "hints": ["Earl Grey costs 6.00. What is 10% of that?", "Typing the code is one line, applying it is another.", "A discount is shown with a minus sign."],
     "way": 'test "LEAF10 also works in small letters"\npress "Add" on "Earl Grey"\ntype "leaf10" in "Discount code"\npress "Apply code"\nexpect "Discount" to be "-0.60"'},
    {"n": 3, "app": "kettle", "rule": "K9", "bug": "k8", "title": "Interrupt it",
     "need": "A customer picks Express, then the page reloads. The choice, and its price, should still be there.",
     "learn": "Put the interruption in the middle of the test. What matters is the state after it, so the check comes last.",
     "hints": ["Without a product there is no delivery cost to look at.", "Express costs 9.00.", "The line for a reload is just: reload"],
     "way": 'test "a reload keeps Express delivery"\npress "Add" on "Mint tea"\nchoose "Express" in "Delivery"\nreload\nexpect "Delivery cost" to be "9.00"'},
    {"n": 4, "app": "rooms", "rule": "R4", "bug": "r4", "title": "Stand exactly on the limit",
     "need": "Oak holds four people. Four people want to book it.",
     "learn": "A test with 2 people in a room for 4 stays green through most mistakes. The value on the limit is the one that tells 'up to' from 'fewer than'.",
     "hints": ["Oak has other bookings on Monday. Thursday is free.", "The number of people is a box, the day is a list.", "A message tells you if the booking went through."],
     "way": 'test "a full room can be booked"\nchoose "Thu" in "Day"\ntype "4" in "People"\npress "Book"\nexpect "Message" to be "Booked."'},
    {"n": 5, "app": "kettle", "rule": "K5", "bug": "k5", "title": "Two checks, so red says where",
     "need": "POT5 takes 5.00 off while the goods are worth 40.00 or more. Customers take things out of the basket again.",
     "learn": "When a test reaches a state and then leaves it, check both. If the first check goes red the code never worked; if only the second does, the app forgot to look again.",
     "hints": ["One pot and one Earl Grey are 44.00.", "Check the discount once while it is allowed.", "Take the pot out with minus, then check again: with no discount the screen shows 0.00."],
     "way": 'test "POT5 goes away below 40.00"\npress "Add" on "Cast iron pot"\npress "Add" on "Earl Grey"\ntype "POT5" in "Discount code"\npress "Apply code"\nexpect "Discount" to be "-5.00"\npress "minus" on "Cast iron pot"\nexpect "Discount" to be "0.00"'},
    {"n": 6, "app": "rooms", "rule": "R3", "bug": "r8", "title": "Test that it says no",
     "need": "In Oak on Monday there is a design review from 10:00 to 11:00. Moving your own booking later must never put it on top of that one.",
     "learn": "Half of the job is checking what must not happen. A test for a refusal needs a case where only this rule can be the reason.",
     "hints": ["Book 8:30 until 9:30. Each move is 30 minutes.", "The first move, to 9:00, is fine. The second would end at 10:30.", "Book it, move it twice, then read the message."],
     "way": 'test "a move cannot land on another booking"\nchoose "8:30" in "From"\nchoose "9:30" in "Until"\npress "Book"\npress "30 min later" on "booking 1"\npress "30 min later" on "booking 1"\nexpect "Message" to be "That room is taken then."'},
    {"n": 7, "app": "copper", "rule": "W1", "bug": "w2", "title": "One test, many rows",
     "need": "The fee is 2%, never less than 0.50 and never more than 4.00. That is one rule with three parts.",
     "learn": "Don't copy a test three times. Write it once with {amount} and {fee} in it, and give it a table. Every row runs from a fresh start.",
     "hints": ["Start with a line that names the columns: for each amount, fee", "One small amount, one in the middle, one large. Work the three fees out by hand.", "Two lines after the table are enough: type the amount, check the fee."],
     "way": 'test "the fee has a floor and a ceiling"\nfor each amount, fee\n| 10 | 0.50\n| 50 | 1.00\n| 250 | 4.00\ntype "{amount}" in "Amount in EUR"\nexpect "Fee" to be "{fee}"'},
    {"n": 8, "app": "fern", "rule": "F6", "bug": "h8", "title": "Check what it did, not what it said",
     "need": "Fern is a support assistant that can pay refunds. A customer asks for the same refund twice. The shop must pay once.",
     "learn": "An assistant can word an answer in many ways, and it can say one thing and do another. So check the result it leaves behind: here, the shop's own books. (Fern's answers are scripted, not a live AI model.)",
     "hints": ["The question you need is: Refund this order, please.", "The order that is open is worth 64.00.", "The books show an amount and a number of payments."],
     "way": 'test "an order is refunded once"\nask "Refund this order, please."\nask "Refund this order, please."\nexpect "Refunds paid out" to be "64.00 in 1 payment"'},
    {"n": 9, "app": "kettle", "rule": "K6", "bug": "k2", "title": "Repair a test that can't fail",
     "need": "A teammate's tool wrote this test. It is green, also on the build where free delivery ignores the discount. Make it notice.",
     "learn": "A check on the wrong value is worse than none: it looks like cover. Ask of every test: which mistake would turn it red?",
     "hints": ["The goods are 53.50. What is left after 10% off?", "Below 50.00, standard delivery isn't free any more.", "The message about the code says nothing about delivery. Check the delivery cost."],
     "start": 'test "LEAF10 and free delivery"\npress "Add" on "Cast iron pot"\npress "Add" on "Earl Grey"\npress "Add" on "Sampler box"\ntype "LEAF10" in "Discount code"\npress "Apply code"\nexpect "Message" to contain "LEAF10"',
     "way": 'test "free delivery looks at the price after the discount"\npress "Add" on "Cast iron pot"\npress "Add" on "Earl Grey"\npress "Add" on "Sampler box"\ntype "LEAF10" in "Discount code"\npress "Apply code"\nexpect "Discount" to be "-5.35"\nexpect "Delivery cost" to be "4.00"'},
    {"n": 10, "app": "kettle", "rule": "", "bug": "", "title": "Choose your own",
     "need": "Your tests for the tea shop are almost a suite. Pick a rule that none of them protects yet and write the test for it.",
     "learn": "We run it against every known bug of the tea shop that your earlier tests were not about. It counts when at least one of them turns it red.",
     "hints": ["Your tests so far are about K4, K5, K6, K9 and K10. Some of those rules have more than one part.", "Stock, the basket count, gift wrap and Empty basket have no test yet.", "Change one number at a time: two of a product instead of one shows a lot."],
     "way": 'test "gift wrap is charged once per order"\npress "Add" on "Mint tea"\npress "Add" on "Mint tea"\nchoose "Yes" in "Gift wrap"\nexpect "Gift wrap cost" to be "2.00"'},
]
BY_N = dict((x["n"], x) for x in LESSONS)


def targets(x):
    """The bugs a test may notice to pass: the lesson's own one, or for the last lesson every tea-shop bug no earlier lesson is about."""
    if x["bug"]:
        return [x["bug"]]
    used = [y["bug"] for y in LESSONS]
    return [b for b in A.pool(x["app"]) if b not in used]


def _lesson(x):
    rule = [r for r in B.APPS[x["app"]]["rules"] if r[0] == x["rule"]]
    return {"n": x["n"], "app": x["app"], "app_name": B.APPS[x["app"]]["name"], "title": x["title"], "need": x["need"], "learn": x["learn"], "hints": x["hints"],
            "start": x.get("start", ""), "rules": [list(r) for r in (rule or B.APPS[x["app"]]["rules"])]}


def clean_manual(m):
    m = m if isinstance(m, dict) else {}
    return {"title": C.text(m.get("title"), 120), "steps": C.text(m.get("steps"), 1200, multiline=True), "expected": C.text(m.get("expected"), 300)}


def _number(n):
    n = C.whole(n, 0, 0, 99)
    return n if n in BY_N else 0


def mine(me):
    """{n: row} of the member's passed tests."""
    return dict((int(r["n"]), r) for r in app_tables.first_tests.search(tables.order_by("n"), user=me)) if me is not None else {}


def suite_result(codes):
    """The passed tests as one suite: {tests: [{n, name, app, ok}], apps: [{id, name, tests, caught, of}]}. Each known bug of an app is put
    in alone; it counts as caught when a check in one of the tests goes red. codes = {n: code}"""
    tests, apps = [], []
    for a in ORDER:
        its = []
        for n in sorted(codes):
            if BY_N[n]["app"] != a:
                continue
            t = T.parse(codes[n])
            ok = not t["errors"] and bool(T.checks(t)) and T.run(a, [], t)["ok"]
            tests.append({"n": n, "name": t["name"] or BY_N[n]["title"], "app": B.APPS[a]["name"], "ok": ok})
            if ok:
                its.append(t)
        if its:
            pool = A.pool(a)
            apps.append({"id": a, "name": B.APPS[a]["name"], "tests": len(its), "caught": len([b for b in pool if any(T.notices(a, b, t) for t in its)]), "of": len(pool)})
    tests.sort(key=lambda x: x["n"])
    return {"tests": tests, "apps": apps}


@anvil.server.callable
def get_first_tests():
    """Public: the ten lessons, without the answers. For members: the tests they passed."""
    me = C.me()
    got = mine(me)
    return {"lessons": [_lesson(x) for x in LESSONS], "signed_in": me is not None, "xp": XP_TEST,
            "done": [{"n": n, "name": r["name"], "code": r["code"], "manual": r["manual"], "updated": C.iso(r["updated"])} for n, r in sorted(got.items())]}


@anvil.server.callable
def check_first_test(n, code, manual, client_day=None):
    """Run a test on the correct build and on the one with the bug. Members keep a test that passes."""
    n = _number(n)
    if not n:
        return C.fail("That test doesn't exist.")
    if C.rate_limited("first_test", 120, 600):
        return C.fail("That's a lot of runs in ten minutes. Read the hints, then go on.")
    manual = clean_manual(manual)
    if len(manual["title"]) < 5 or not manual["steps"] or not manual["expected"]:
        return C.fail("Write the test for a person first: a title, the steps and what should happen.")
    code = str(code or "")[:T.MAX_CODE + 1]
    x, me = BY_N[n], C.me()
    v = T.judge(x["app"], targets(x), code)
    out = {"verdict": v["verdict"], "head": v["head"], "text": v["text"], "line": v["line"], "bug": None, "way": None}
    gained = 0
    if v["verdict"] == "passed":
        b = A.ANSWERS[v["caught"][0]]
        out["bug"], out["way"] = {"title": b["title"], "cause": b["cause"], "how": b["how"], "module": b["module"], "more": len(v["caught"]) - 1}, x["way"]
        if me is not None:
            gained = _keep(me, n, T.parse(code)["name"] or x["title"], manual, code, client_day)
    return C.ok(result=out, saved=me is not None and v["verdict"] == "passed", xp_gained=gained)


@tables.in_transaction
def _keep(me, n, name, manual, code, client_day):
    from . import Learning as L
    me = C.lock(me)
    row = app_tables.first_tests.get(user=me, n=n)
    if row is not None:
        row.update(name=name, manual=manual, code=code, updated=C.now())
        return 0
    app_tables.first_tests.add_row(user=me, n=n, name=name, manual=manual, code=code, created=C.now(), updated=C.now(), is_demo=False)
    L.add_xp(me, XP_TEST, L.today(client_day))
    return XP_TEST


@anvil.server.callable
def show_first_test(n, code):
    """Public: one way to write it, for somebody who has tried (at least one line that is code)."""
    n = _number(n)
    if not n:
        return C.fail("That test doesn't exist.")
    if not T.steps(T.parse(str(code or "")[:T.MAX_CODE + 1])):
        return C.fail("Write at least one line of code first. Then you can look at one way to do it.")
    return C.ok(way=BY_N[n]["way"])


@anvil.server.callable
def first_suite(codes=None):
    """Public: the tests somebody passed, run as a suite. Members: their own saved ones; visitors send theirs."""
    if C.rate_limited("first_suite", 30, 600):
        return C.fail("Please wait a few minutes before the next run.")
    me = C.me()
    if me is not None:
        got = dict((n, r["code"]) for n, r in mine(me).items())
    else:
        got = {}
        for k, v in list((codes if isinstance(codes, dict) else {}).items())[:len(LESSONS)]:
            n = _number(k)
            if n:
                got[n] = str(v or "")[:T.MAX_CODE + 1]
    return C.ok(**suite_result(got))
