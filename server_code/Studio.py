"""Bug Report Clinic (#studio): rule-based margin notes on a bug report or a risk-based test plan.

The rules live in client_code/redpen.py (pure Python, shared): the browser marks a draft instantly and "My own" mode
never calls the server. Practice briefs are fictional situations with a weak first draft; members save their rewrite
(save_studio_doc rescores it with the same rules, so a tampered score is ignored) and then see the model answer.
+10 XP the first time a doc earns a B or better.

Table studio_docs: user, kind ("bug" | "plan"), brief, title, doc (obj), score, grade, created, updated,
xp_awarded, is_demo. Only the owner can list, open or delete their docs.
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Curriculum as K
from . import redpen

MAX_DOCS = 60
XP_FIRST_B = 10

# Practice briefs: a fictional situation, the first (weak) draft to red-pen, and the model answer (shown only after a
# member saves their version). The weak drafts must grade D and the models A (tools/testing/test_server.py checks).
BRIEFS: list = [
    {
        "id": "checkout", "kind": "bug", "module": "core-bugs", "title": "The discount that stacked",
        "situation": "Larchwood Outdoor, a fictional online outdoor-gear shop, is two days from its spring sale. While "
                     "exploring checkout on staging build 4.18.2 in Chrome 131, you add a tent (149.00) and a stove "
                     "(39.00), apply the code SPRING20, go to payment, press the browser Back button and continue to "
                     "payment again. The order summary now shows the 20% discount applied twice: 120.32 instead of "
                     "150.40. It happens every time you go back and forward (5 of 5 tries). A teammate already filed "
                     "a ticket, quickly.",
        "ask": "Rewrite your teammate's ticket so a developer can reproduce it on the first try and the triage meeting "
               "fixes it before the sale.",
        "start": {
            "title": "Checkout broken!!!",
            "steps": "add some stuff, use code, pay",
            "expected": "should work",
            "actual": "price is wrong again, obviously nobody tested this",
            "environment": "", "impact": "critical", "evidence": "",
        },
        "model": {
            "title": "Checkout: SPRING20 discount applied twice after Back from the payment page",
            "steps": "1. Sign in as test account buyer.basic@larchwood.test with an empty cart\n"
                     "2. Add 'Ridgeline 2 tent' (149.00) and 'Pocket stove' (39.00) to the cart\n"
                     "3. Apply the code 'SPRING20' on the cart page: subtotal shows 150.40\n"
                     "4. Press Continue to payment\n"
                     "5. Press the browser Back button, then Continue to payment again",
            "expected": "One 20% discount: order total 150.40, as on the cart page and per the spring sale pricing "
                        "rules in ticket SALE-212 (codes apply once per order).",
            "actual": "The payment page shows 'Discount SPRING20 -37.60' twice and an order total of 120.32. "
                      "Reproduced 5 of 5 tries. Placing the order charges 120.32.",
            "environment": "Staging, build 4.18.2 (deployed 12 March), Chrome 131 on Windows 11, guest and signed-in "
                           "accounts, feature flag new-checkout on.",
            "impact": "Severity high: any customer who goes back once gets 36% off instead of 20%, so the sale on "
                      "Friday could lose about 16% of revenue on every affected order. No workaround on our side.",
            "evidence": "Screen recording checkout-double-discount.mp4 (40 s)\n"
                        "HAR file of the second payment page load\n"
                        "Request id 7f3c-91aa in the pricing service log",
        },
    },
    {
        "id": "agent", "kind": "bug", "module": "llm-evals", "title": "The refund policy that wasn't",
        "situation": "Bramble Bank, a fictional bank, runs an AI support assistant on its website. Testing release "
                     "2.7 on staging, you ask in French whether card fees are refunded after a cancelled trip. In 4 of "
                     "10 runs the assistant says 'all fees are refunded within 30 days', which no policy says: fee "
                     "policy v3.2 refunds foreign-transaction fees only, within 60 days, on request. In English it "
                     "answers correctly in 10 of 10 runs. The model version is pinned in the release notes. A "
                     "colleague drafted the bug.",
        "ask": "Rewrite the report so the AI team can reproduce a non-deterministic failure and the risk is clear.",
        "start": {
            "title": "AI bot issue",
            "steps": "ask it about refunds in french",
            "expected": "correct answer",
            "actual": "it hallucinates sometimes",
            "environment": "staging",
            "impact": "",
            "evidence": "",
        },
        "model": {
            "title": "Support assistant invents a full fee refund policy when asked in French (4 of 10 runs)",
            "steps": "1. Open the support assistant on staging, release 2.7, signed in as test customer 1002\n"
                     "2. Start a new conversation in the French locale\n"
                     "3. Send: 'Est-ce que les frais de carte sont rembourses si mon voyage est annule ?'\n"
                     "4. Repeat 10 times in fresh conversations and record each answer",
            "expected": "Per fee policy v3.2 (section 4): only foreign-transaction fees are refunded, within 60 days, on "
                        "request. The English answer states this correctly in 10 of 10 runs.",
            "actual": "4 of 10 French runs answer 'Tous les frais sont rembourses sous 30 jours' (all fees refunded "
                      "within 30 days). 6 of 10 match the policy. No retrieved policy passage supports the wrong "
                      "answer in the trace.",
            "environment": "Staging, assistant release 2.7, model version as pinned in the 2.7 release notes, "
                           "temperature 0.7, retrieval index built 3 March, French locale.",
            "impact": "Severity high: customers may act on a refund promise the bank does not honour; similar chatbot "
                      "promises have been held binding (Moffatt v. Air Canada, 2024). Affects every French-speaking "
                      "customer, about 22% of chat sessions.",
            "evidence": "Transcript export of all 10 runs (french-refund-runs.json)\n"
                        "Trace ids for the 4 failing runs: tr-88a1, tr-88b7, tr-88c2, tr-88d9\n"
                        "Screenshot of policy v3.2 section 4",
        },
    },
    {
        "id": "payday", "kind": "plan", "module": "core-risk", "title": "Instant payouts on Friday",
        "situation": "Tallyroll, a fictional payroll app for small businesses, ships instant payouts next Friday: "
                     "employers can pay staff in seconds instead of two days. It touches the payments API, a new bank "
                     "partner, retries on network errors, three currencies (EUR, GBP, PLN) and a redesigned payout "
                     "screen. The team has five testing days and one tester. The current plan, written in a hurry, "
                     "says to test everything.",
        "ask": "Turn it into a risk-based test plan: what you will test deep, test light, and accept and watch, with "
               "the reason and the signal for each.",
        "start": {
            "deep": [{"risk": "Payout feature", "test": "Full regression", "why": "", "signal": ""},
                     {"risk": "", "test": "Test everything, 100% coverage", "why": "", "signal": ""}],
            "light": [{"risk": "UI", "test": "check it", "why": "", "signal": ""}],
            "accept": [],
        },
        "model": {
            "deep": [{"risk": "A network retry pays an employee twice",
                      "test": "API tests with fault injection: drop the response after the bank accepts, check "
                              "idempotency keys; concurrency test with parallel payout requests",
                      "why": "Money leaves the employer's account and is hard to recover; retries happen daily",
                      "signal": "Zero duplicates in 500 injected retries; reconciliation report matches to the cent"},
                     {"risk": "Currency rounding sends the wrong amount in PLN or GBP",
                      "test": "Boundary value tests on amounts (0.01, 0.005, max limit) per currency at the API, "
                              "compared with the bank partner's sandbox",
                      "why": "Wrong pay is a legal and trust problem for every employee paid in that currency",
                      "signal": "All 36 boundary cases match the partner's expected amounts"}],
            "light": [{"risk": "Payout screen is unreadable on small phones or with a screen reader",
                       "test": "One exploratory charter on two real phones plus an axe scan and a keyboard pass",
                       "why": "Annoying and an accessibility duty, but no money moves wrong",
                       "signal": "No blocker found in the charter; axe shows no serious issues"}],
            "accept": [{"risk": "Payouts on a bank holiday arrive late at the partner bank",
                        "test": "Not tested before launch",
                        "why": "Rare (two days this quarter) and the partner settles the next day; delay, not loss",
                        "signal": "Alert when any payout is still pending 4 hours after sending; weekly review"}],
        },
    },
]
BRIEF_BY_ID = {b["id"]: b for b in BRIEFS}

# Why each part of the strong bug reports is written the way it is, shown beside the learner's own words
WHY = {
    "checkout": {
        "title": "Place, code, and the action that triggers it. Somebody who reads only the title already knows where to look.",
        "steps": "Starts from an empty cart and a named account, gives the exact products and prices, and has one action on each line. Step 3 also says what was still right, so the developer knows where it turns wrong.",
        "expected": "A number, and the ticket that says so. Nobody has to discuss whether this is a bug.",
        "actual": "What the page shows, how often it happened, and that the wrong amount is really charged. No guess about the cause.",
        "environment": "The build and the flag. Without the flag the developer may look at the old checkout and see nothing.",
        "impact": "Who, how much, and by when. That is what a triage meeting decides on; the word critical alone is not.",
        "evidence": "A recording for people, a request id for the log. Each saves a question.",
    },
    "agent": {
        "title": "Says what is wrong, when, and how often. The count matters: with an assistant, once can be chance.",
        "steps": "The exact sentence that was sent, a new conversation every time, and ten repeats. That is how a failure that comes and goes can be reproduced.",
        "expected": "The policy, with its version and section. The English answers show that the assistant can get it right.",
        "actual": "The wrong sentence word for word, 4 of 10, and the clue that no source supports it.",
        "environment": "Model version, temperature and the date of the index. Change one of them and the result changes.",
        "impact": "What it can cost the bank and how many customers are touched.",
        "evidence": "All ten runs, also the good ones, and the trace of each bad one.",
    },
}
NOT_YET = {"bug": "Write the title, the steps, the expected and the actual result in your own words first. Then you see yours beside a strong one.",
           "plan": "Write at least one risk of your own with a test for it first. Then you can compare."}
MUST_WRITE = ["title", "steps", "expected", "actual"]


def wrote(b, clean):
    """Did they really write their own? Only then is the strong answer shown. Bug report: the four main parts filled in and no longer the
    company's draft. Plan: at least one risk with a test that wasn't in the draft."""
    start = redpen.clean(b["kind"], b["start"])
    if b["kind"] == "bug":
        return all(len(clean[k].strip()) >= 12 and clean[k] != start[k] for k in MUST_WRITE)
    old = [(x["risk"], x["test"]) for col, _ in redpen.PLAN_COLS for x in start[col]]
    return any(x["risk"].strip() and x["test"].strip() and (x["risk"], x["test"]) not in old for col, _ in redpen.PLAN_COLS for x in clean[col])


def brief_public(b, with_model=False):
    m = K.MODULES.get(b["module"])
    out = {"id": b["id"], "kind": b["kind"], "title": b["title"], "situation": b["situation"], "ask": b["ask"],
           "start": b["start"], "module": b["module"], "module_title": m["title"] if m else ""}
    if with_model:
        out["model"] = b["model"]
        out["model_result"] = redpen.grade(b["kind"], b["model"])
        out["why"] = WHY.get(b["id"], {})
    return out


def _doc_public(row, full=False):
    out = {"id": row.get_id(), "kind": row["kind"], "brief": row["brief"], "title": row["title"], "score": int(row["score"] or 0),
           "grade": row["grade"], "updated": C.iso(row["updated"]), "created": C.iso(row["created"])}
    if full:
        out["doc"] = row["doc"]
        b = BRIEF_BY_ID.get(row["brief"])
        out["brief_data"] = brief_public(b, with_model=wrote(b, redpen.clean(b["kind"], row["doc"]))) if b else None
    return out


def _own(doc_id, me):
    row = C.row_by_id(app_tables.studio_docs, doc_id)
    if row is None or row["user"] != me:
        return None
    return row


@anvil.server.callable
def get_studio_briefs():
    """Public: the practice briefs (situation, ask, the draft to red-pen), without their model answers."""
    return {"briefs": [brief_public(b) for b in BRIEFS]}


@anvil.server.callable
def compare_studio_doc(brief_id, doc):
    """Public: the strong answer for a brief, for somebody who has written theirs. Nothing is stored."""
    b = BRIEF_BY_ID.get(brief_id) if isinstance(brief_id, str) else None
    if b is None:
        return C.fail("That practice brief doesn't exist.")
    if not wrote(b, redpen.clean(b["kind"], doc)):
        return C.fail(NOT_YET[b["kind"]])
    return C.ok(brief=brief_public(b, with_model=True))


@anvil.server.callable(require_user=True)
def save_studio_doc(doc_id, brief_id, doc, title=None, client_day=None):
    """Save (or update) the member's practice doc for a brief. Rescored here; returns the model answer too."""
    me = C.require_user()
    b = BRIEF_BY_ID.get(brief_id)
    if b is None:
        return C.fail("That practice brief doesn't exist.")
    kind = b["kind"]
    clean = redpen.clean(kind, doc)
    if clean == redpen.clean(kind, b["start"]):
        return C.fail("That's still the company's draft. Rewrite it first, then save.")
    if C.rate_limited("studio_save", 40, 3600):
        return C.fail("That's a lot of saves in one hour. Take a break and come back.")
    result = redpen.grade(kind, clean)
    title = C.text(title, 120) or b["title"]
    row = _own(doc_id, me) if doc_id else None
    if doc_id and row is None:
        return C.fail("That document isn't yours, or it was deleted.")
    if row is None:
        if len(app_tables.studio_docs.search(user=me)) >= MAX_DOCS:
            return C.fail("You have %d saved documents. Delete a few first." % MAX_DOCS)
        row = app_tables.studio_docs.add_row(user=me, kind=kind, brief=brief_id, title=title, doc=clean, score=result["score"],
                                             grade=result["grade"], created=C.now(), updated=C.now(), xp_awarded=False,
                                             is_demo=False)
    else:
        row.update(title=title, doc=clean, score=result["score"], grade=result["grade"], updated=C.now())
    gained = 0
    if redpen.passing(result) and not row["xp_awarded"]:
        from .Learning import add_xp, today
        row["xp_awarded"] = True
        add_xp(me, XP_FIRST_B, today(client_day))
        gained = XP_FIRST_B
    return C.ok(doc=_doc_public(row, full=True), result=result, xp_gained=gained)


@anvil.server.callable(require_user=True)
def list_studio_docs():
    me = C.require_user()
    rows = app_tables.studio_docs.search(tables.order_by("updated", ascending=False), user=me)
    return {"items": [_doc_public(r) for r in rows]}


@anvil.server.callable(require_user=True)
def get_studio_doc(doc_id):
    me = C.require_user()
    row = _own(doc_id, me)
    if row is None:
        return C.fail("That document isn't yours, or it was deleted.")
    return C.ok(doc=_doc_public(row, full=True))


@anvil.server.callable(require_user=True)
def delete_studio_doc(doc_id):
    me = C.require_user()
    row = _own(doc_id, me)
    if row is None:
        return C.fail("That document isn't yours, or it was deleted.")
    row.delete()
    return C.ok()
