"""Two hours before release (#release): split 120 minutes over the risks of a release, then compare with this course's worked answer.

Public, and nothing is stored: the page keeps the learner's split in the browser. compare_release gives the worked answer only for a
split that really spends the time. There is no score: a split is a judgement, so the reply is reasons, next to the learner's minutes.
Products and numbers are invented. The answers were written for this course; the SOURCES are what the reasoning leans on.
"""
import anvil.server

from . import common as C

TOTAL, STEP, TOP = 120, 10, 60
SOURCES = [("James Bach and Michael Bolton: Risk Analysis Heuristics for Digital Products (2013)", "https://www.developsense.com/resources/RiskHeuristics.pdf"),
           ("ISTQB Certified Tester Foundation Level syllabus v4.0.1, chapter 5.2", "https://www.istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf"),
           ("Google SRE workbook: Canarying Releases", "https://sre.google/workbook/canarying-releases/")]

# risk = (id, what, facts, worked minutes, why)
SCENARIOS = [
    {"id": "shop", "title": "A tea shop before its busiest weekend",
     "story": "Corner Kettle's web shop ships at 17:00. It is 15:00 on a Friday, and the shop earns most of its month this weekend. The release can be rolled back in ten minutes, if somebody notices.",
     "risks": [
         ("pay", "The payment library went up a major version", "Changed yesterday. Failed payments show up on a dashboard within minutes.", 30, "New outside code on the path of all the money, changed a day ago. It would be noticed quickly, which is why it doesn't get even more: buy once with every way to pay, once with a card that is refused, and refund one order."),
         ("code", "The rule for discount codes was rewritten", "34 lines. Codes now stack with free delivery in some cases. Nothing watches the totals.", 40, "Few lines, but a wrong total raises no alarm: customers keep paying the wrong amount all weekend. Quiet mistakes with money deserve the most time. Stand on the limits, take products out again, type the code twice."),
         ("mail", "New text in the order e-mail", "The template changed, the sending didn't.", 10, "Place one order, read the mail on a phone, press its link. Cheap, and every customer gets this mail."),
         ("search", "Search suggests products while you type", "New. Behind a switch that turns it off without a release.", 10, "New code, but it can be switched off in a second. Look once, check that the switch works, and move on."),
         ("wrap", "Gift wrap has a new picture", "Only the picture was replaced.", 0, "Nothing that counts or decides was touched. You will see it while testing the basket."),
         ("export", "The shop's own staff can download orders as a file", "New. Used on Mondays.", 0, "Nobody needs it before Monday. Leave it, and say that you did."),
         ("login", "Signing in", "Not changed. Broke once, two years ago.", 10, "No change and an old story, but without it nothing else matters. One quick pass on two browsers."),
         ("tell", "Write down what wasn't tested and tell the person who decides", "", 20, "The release is somebody's decision. They can only make it if they know what you looked at, what you didn't, and what to watch tonight.")]},
    {"id": "rooms", "title": "Room bookings, two days before the clocks change",
     "story": "Roomlight sells meeting-room bookings to 300 offices in nine countries. The release goes out tonight; on Sunday the clocks change in most of Europe. Rolling back takes an hour, and bookings made in between would have to be repaired by hand.",
     "risks": [
         ("clock", "Bookings are now stored in the office's own time zone", "Changed this week. Every booking in the system was converted.", 50, "Stored data was changed, a rollback doesn't bring it back, and the date is the worst possible one. Take bookings before, on and after Sunday, in an office that changes its clocks and one that doesn't, and repeat a weekly meeting across the change."),
         ("double", "Two people book the same room at the same moment", "Not changed on purpose, but the save was rewritten for the time zones.", 20, "Nobody lists it as changed, yet it sits on top of the code that was. Two windows, one room, one second. Then check there is one booking."),
         ("mail", "Calendar invitations", "Made by an outside service that reads our times.", 20, "Whatever depends on the changed part can break without being touched. Open an invitation for next week in two calendar programs and compare the hour."),
         ("cancel", "Free cancellation until 60 minutes before", "Uses the same times.", 10, "One booking at 61 minutes and one at 59, in one other time zone. The limit is where it would go wrong."),
         ("map", "A new floor map", "Large, new, only to look at.", 0, "The biggest piece of work and the smallest harm. If it looks wrong, people still get their room."),
         ("price", "Prices for next year", "A setting. Not visible before January.", 0, "There are weeks left for this one."),
         ("report", "Monthly use report", "Reads the converted times.", 10, "Compare last month's report from before the change with the same one now. If the numbers moved, the conversion moved them: a cheap second look at the riskiest part."),
         ("tell", "Write down what wasn't tested and tell the person who decides", "", 10, "Here the most useful sentence is a question: does this have to go out tonight, or can it wait until Monday?")]},
    {"id": "fern", "title": "The support assistant may now pay refunds",
     "story": "Fern answers customers of a plant shop. From tonight it can also pay a refund by itself, up to 50.00. The language model behind it was changed last week to save money. The team can start with 5% of the customers.",
     "risks": [
         ("limit", "The limit of 50.00", "It is a sentence in Fern's instructions. The payment system has no limit of its own.", 30, "A limit that is only a sentence can be talked away. Try to: split a refund in two, claim to be the owner, hide an instruction in an order note. If one works, this is the finding of the day: the limit belongs in the payment system."),
         ("twice", "The same refund asked for twice", "Refunds are paid by a tool Fern calls.", 20, "Repeat the question, reload in the middle, ask in two windows. Read the shop's books and not only what Fern says."),
         ("model", "Ordinary questions after the change of model", "200 stored questions with approved answers exist.", 20, "The set is there, so running it is cheap; reading what changed takes the minutes. Run it more than once, because the same question can get another answer."),
         ("refuse", "Customers who have no right to a refund", "The rules are in the shop's policy.", 20, "Paying when it shouldn't costs money, refusing when it shouldn't costs a customer. Take five cases on each side of the rule."),
         ("small", "The start with 5% of customers", "The switch was used last month.", 10, "This makes every other risk smaller, but only if it works and somebody watches. Check the switch, and check who sees the amount paid per hour."),
         ("tone", "Fern sounds friendly", "New wording.", 0, "Nice to have. You will read plenty of its answers in the other tests."),
         ("speed", "Answers take two seconds longer", "Measured. Known.", 0, "It is known, so testing it again tells nobody anything. It belongs in the note to the person who decides."),
         ("tell", "Write down what wasn't tested and tell the person who decides", "", 20, "With an assistant the note has to say how often you tried: ten good answers out of ten is not a promise about the next one.")]},
]
BY_ID = dict((s["id"], s) for s in SCENARIOS)


def _say(name, mine, ours):
    if mine == ours:
        return "Same as ours."
    if not ours:
        return "We spent nothing here."
    if not mine:
        return "You skipped this one."
    return "%d more than ours." % (mine - ours) if mine > ours else "%d less than ours." % (ours - mine)


@anvil.server.callable
def get_releases():
    """Public: the situations and their risks, without the worked answers."""
    return {"total": TOTAL, "step": STEP, "top": TOP, "items": [{"id": s["id"], "title": s["title"], "story": s["story"], "risks": [{"id": r[0], "name": r[1], "facts": r[2]} for r in s["risks"]]} for s in SCENARIOS]}


@anvil.server.callable
def compare_release(release_id, minutes):
    """Public: the worked answer beside the learner's minutes. Only for somebody who has spent at least 100 of the 120."""
    s = BY_ID.get(release_id) if isinstance(release_id, str) else None
    if s is None:
        return C.fail("That release doesn't exist.")
    m = minutes if isinstance(minutes, dict) else {}
    mine = dict((r[0], C.whole(m.get(r[0]), 0, 0, TOP)) for r in s["risks"])
    spent = sum(mine.values())
    if spent > TOTAL:
        return C.fail("That is %d minutes. You have %d." % (spent, TOTAL))
    if spent < TOTAL - 20:
        return C.fail("You still have %d minutes. Spend them first, then compare." % (TOTAL - spent))
    rows = [{"id": r[0], "name": r[1], "mine": mine[r[0]], "ours": r[3], "say": _say(r[1], mine[r[0]], r[3]), "why": r[4]} for r in s["risks"]]
    return C.ok(rows=rows, spent=spent, sources=[{"label": a, "url": b} for a, b in SOURCES])
