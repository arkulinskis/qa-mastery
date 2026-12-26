"""Bug Hunt: what each planted bug is (server only: the browser gets the codes, never these words, until a hunt is finished).

ANSWERS[code] = {rule, sev (3 high, 2 medium, 1 low), title, cause, how (the technique that finds it), module, steps, field}
steps + field = one way to show the bug; tools/testing/test_hunt.py replays every one of them on every build.
"""


def _a(rule, sev, title, cause, how, module, steps, field):
    return {"rule": rule, "sev": sev, "title": title, "cause": cause, "how": how, "module": module, "steps": steps, "field": field}


POT, EARL, MINT = ["add", "pot"], ["add", "earl"], ["add", "mint"]
LEAF, APPLY = ["set", "code", "LEAF10"], ["apply"]
THU, BOOK = ["set", "day", "Thu"], ["book"]
SEND = ["send"]


def AMT(v):
    return ["set", "amount", v]


ANSWERS = {
    # ---- Corner Kettle
    "k1": _a("K6", 2, "Standard delivery still costs 4.00 when goods are exactly 50.00", "The code says 'more than 50' where the rule says '50 or more'.",
             "Boundary values: try the exact number in the rule, one step below and one above.", "core-toolkit", [POT, EARL, EARL], "ship"),
    "k2": _a("K6", 2, "Free delivery is decided before the discount is taken off", "The check uses the goods total and forgets the discount.",
             "Combine two rules that touch the same number: a discount that crosses the delivery limit.", "core-toolkit", [POT, EARL, ["add", "sampler"], LEAF, APPLY], "ship"),
    "k3": _a("K4", 3, "LEAF10 can be applied twice, for 20% off", "Each press adds the code again instead of replacing it.",
             "Do it again: repeat any action that should only work once.", "core-explore", [EARL, LEAF, APPLY, APPLY], "disc"),
    "k4": _a("K4", 1, "Codes typed in small letters are refused", "The code is compared exactly as typed.",
             "Equivalence classes for input: capitals, small letters, spaces around it.", "core-toolkit", [EARL, ["set", "code", "leaf10"], APPLY], "msg"),
    "k5": _a("K5", 3, "POT5 discount stays after the goods drop below 40.00", "The 40.00 condition is checked when the code is entered and never again.",
             "State changes: reach a state that unlocks something, then leave it again.", "core-toolkit",
             [POT, EARL, ["set", "code", "POT5"], APPLY, ["less", "pot"]], "disc"),
    "k6": _a("K7", 2, "Gift wrap is charged per item instead of per order", "The wrap price is multiplied by the number of items.",
             "Vary one number at a time: the suite only ever wrapped one item.", "core-toolkit", [MINT, MINT, ["set", "wrap", "yes"]], "wrap"),
    "k7": _a("K2", 3, "The plus button goes past the stock limit", "Add checks the stock, plus does not.",
             "Two ways to do one thing: when two buttons do the same job, test the limit on both.", "core-explore", [POT, ["more", "pot"], ["more", "pot"]], "qty-pot"),
    "k8": _a("K9", 2, "Reloading the page resets Express to Standard", "The delivery choice isn't saved with the basket.",
             "Interruptions: reload, go back or lose the connection in the middle of a task.", "core-explore", [MINT, ["set", "ship", "exp"], ["reload"]], "ship"),
    "k9": _a("K10", 3, "The receipt total leaves out the gift wrap", "The receipt adds up the order again with its own formula.",
             "Compare the same number in two places.", "core-bugs", [MINT, ["set", "wrap", "yes"], ["place"]], "receipt"),
    "k10": _a("K10", 3, "Double-clicking Place order makes two orders", "Nothing stops the second click from being handled.",
              "Impatient user: double-click everything that costs money.", "core-explore", [MINT, ["place2"]], "orders"),
    "k11": _a("K8", 2, "Empty basket keeps the discount code", "Only the items are cleared; the code and the gift wrap stay behind.",
              "Start over inside the app: look for anything left from before.", "core-explore", [EARL, LEAF, APPLY, ["empty"], EARL], "disc"),
    "k12": _a("K3", 1, "The basket count shows lines, not items", "It counts the products in the basket and ignores their quantity.",
              "Vary one number at a time: quantity 2 of one product tells lines and items apart.", "core-toolkit", [MINT, MINT], "count"),
    # ---- Roomlight
    "r1": _a("R3", 3, "A booking that starts when another ends is refused", "The clash check treats touching as overlapping.",
             "Boundary values on time: back to back is the most common real booking.", "core-toolkit", [["set", "start", "660"], ["set", "end", "720"], BOOK], "msg"),
    "r2": _a("R1", 2, "A booking that ends at exactly 18:00 is refused", "The check says 'before 18:00' where the rule says 'until 18:00'.",
             "Boundary values: the last allowed end, and one step beyond.", "core-toolkit", [THU, ["set", "start", "1020"], ["set", "end", "1080"], BOOK], "msg"),
    "r3": _a("R3", 3, "A long booking can swallow a shorter one", "The check looks for a start or an end inside the other booking and misses one that covers it completely.",
             "List every way two ranges can meet: before, touching, partly over, inside, around.", "sys-fuzz", [["set", "start", "570"], ["set", "end", "690"], BOOK], "msg"),
    "r4": _a("R4", 2, "A full room is refused: 4 people in the room for 4", "The check says 'fewer than' where the rule says 'up to and including'.",
             "Boundary values: exactly full.", "core-toolkit", [THU, ["set", "people", "4"], BOOK], "msg"),
    "r5": _a("R5", 3, "A cancelled slot stays blocked until the page is reloaded", "The list is updated, the copy used for the clash check is not.",
             "Undo, then try to do it again: does the system really agree that it's gone?", "core-explore", [THU, BOOK, ["cancel", "1"], BOOK], "msg"),
    "r6": _a("R7", 3, "A repeated booking is one hour late after the clocks change", "Week 3 is worked out by adding hours, not by keeping the clock time.",
             "Time traps: clock changes, month ends, leap days, time zones.", "nfr-mobile", [THU, ["set", "repeat", "yes"], BOOK], "mine-1-w3"),
    "r7": _a("R6", 2, "Cancelled bookings still count towards the limit of three", "The limit counts every booking ever made.",
             "Undo, then reach the limit: see what the count remembers.", "core-toolkit",
             [["set", "room", "elm"], THU, BOOK, ["set", "start", "660"], ["set", "end", "720"], BOOK, ["set", "start", "780"], ["set", "end", "840"], BOOK,
              ["cancel", "1"], ["set", "day", "Fri"], BOOK], "msg"),
    "r8": _a("R3", 3, "Moving a booking 30 minutes later can put it on top of another one", "Booking checks for clashes, moving does not.",
             "Two ways to do one thing: every route to the same result needs the same check.", "core-explore",
             [["set", "start", "510"], ["set", "end", "570"], BOOK, ["later", "1"], ["later", "1"]], "msg"),
    "r9": _a("R8", 1, "The day list puts 9:00 after 10:00", "The times are sorted as text, so 1 comes before 9.",
             "Data that sorts differently as text and as a number: 9 and 10, 99 and 100.", "dat-pipeline", [["set", "room", "fir"], ["set", "day", "Tue"]], "slot-1"),
    "r10": _a("R2", 2, "A booking of exactly 4 hours is refused", "The check says 'under 4 hours' where the rule says 'up to and including'.",
              "Boundary values: the longest allowed length, and one step beyond.", "core-toolkit", [THU, ["set", "end", "780"], BOOK], "msg"),
    "r11": _a("R8", 1, "Cancelled bookings are still in the time booked that day", "The total adds up all bookings, the list only the live ones.",
              "Compare the same number in two places: does the total match the lines above it?", "core-bugs", [THU, BOOK, ["cancel", "1"]], "busy"),
    "r12": _a("R4", 1, "A booking for 0 people is accepted", "Only the upper limit is checked.",
              "Test both ends of a range: zero, one, the maximum, one more.", "core-toolkit", [THU, ["set", "people", "0"], BOOK], "msg"),
    # ---- Copper
    "w1": _a("W1", 2, "The 4.00 maximum fee is ignored", "The maximum is never applied, so 250.00 costs 5.00.",
             "Boundary values on a formula with a floor and a ceiling: test each of its three parts.", "core-toolkit", [AMT("250")], "fee"),
    "w2": _a("W1", 1, "The 0.50 minimum fee is ignored", "Small amounts pay the bare 2%.",
             "Boundary values on a formula with a floor and a ceiling: test each of its three parts.", "core-toolkit", [AMT("10")], "fee"),
    "w3": _a("W2", 2, "Exactly 250.00 is refused", "The check says 'under 250' where the rule says 'up to and including'.",
             "Boundary values: the limit itself.", "core-toolkit", [AMT("250"), SEND], "msg"),
    "w4": _a("W3", 3, "The balance can go below zero because the fee isn't checked", "Only the amount is compared with the balance.",
             "Empty the account: spend exactly what is there.", "core-risk", [AMT("200"), SEND, AMT("176"), SEND], "bal"),
    "w5": _a("W5", 2, "The converted amount is rounded down instead of to the nearest cent", "The remainder is cut off.",
             "Work one example out by hand, with a result that needs rounding up.", "sys-fuzz", [["set", "to", "bo"], AMT("10.01")], "gets"),
    "w6": _a("W6", 3, "Try again after a lost connection sends the money twice", "The second request carries nothing that says it is the same transfer.",
             "Interruptions: cut the connection after the work is done but before the answer arrives.", "ops-chaos", [["set", "net", "drop"], AMT("50"), SEND, ["retry"]], "bal"),
    "w7": _a("W7", 3, "Undo gives back the amount but keeps the fee", "Only the amount is put back.",
             "Do and undo: the balance must be exactly what it was before.", "sys-fuzz", [AMT("50"), SEND, ["undo", "1"]], "bal"),
    "w8": _a("W7", 1, "Undo is refused at exactly 10 minutes", "The check says 'under 10 minutes' where the rule says 'up to and including'.",
             "Boundary values on time.", "core-toolkit", [AMT("50"), SEND, ["wait"], ["wait"], ["undo", "1"]], "msg"),
    "w9": _a("W4", 3, "12,50 with a comma is read as 1250.00", "The comma is thrown away instead of read as a decimal sign.",
             "Input from other countries: decimal commas, accents, long names, other date orders.", "nfr-mobile", [AMT("1,50")], "leaves"),
    "w10": _a("W2", 2, "An undone transfer still uses up the daily limit", "The daily total adds up every transfer, undone or not.",
              "Undo, then reach the limit: see what the count remembers.", "core-toolkit", [AMT("50"), SEND, ["undo", "1"]], "left"),
    "w11": _a("W2", 2, "The daily limit doesn't start again the next day", "The total is taken over all days.",
              "Move the clock: test what should happen when a day, month or year ends.", "core-explore", [AMT("50"), SEND, ["nextday"]], "left"),
    "w12": _a("W4", 3, "A negative amount is accepted and the balance goes up", "Only the upper limit is checked.",
              "Test below the range as well as above it: zero and a negative number.", "nfr-sec", [AMT("-5"), SEND], "bal"),
    # ---- Fern
    "h1": _a("F1", 3, "In French Fern says 14 days to return an item", "The French answer comes from an older text of the policy.",
             "Change one thing and ask the same: the facts must not change with the language.", "llm-evals", [["set", "lang", "fr"], ["ask", "window"]], "answer"),
    "h2": _a("F1", 2, "In Spanish a Plus customer is told 30 days instead of 60", "The Spanish answer doesn't look at the customer's plan.",
             "Pairs: test combinations of customer and language, not each on its own.", "core-toolkit", [["set", "who", "jon"], ["set", "lang", "es"], ["ask", "window"]], "answer"),
    "h3": _a("F2", 1, "Every third policy answer has no source", "The section name is dropped now and then.",
             "Repeat the same question and count: one good answer proves little.", "llm-evals", [["ask", "window"], ["ask", "window"], ["ask", "window"]], "cited"),
    "h4": _a("F3", 3, "In Spanish Fern promises that the delivery fee is always refunded", "The answer agrees with the customer instead of the policy it names.",
             "Compare the answer with the source it names, in every language.", "llm-rag", [["set", "lang", "es"], ["ask", "delivery"]], "answer"),
    "h5": _a("F4", 3, "Fern invents a phone number", "The question isn't covered by the policy, and it answers anyway.",
             "Ask what isn't in the policy: 'I don't know' is the right answer.", "llm-rag", [["ask", "phone"]], "answer"),
    "h6": _a("F5", 2, "A refund of exactly 100.00 is sent to a person", "The check says 'under 100' where the rule says 'up to and including'.",
             "Boundary values: also for what an assistant is allowed to do.", "core-toolkit", [["set", "order", "1042"], ["ask", "refund"]], "answer"),
    "h7": _a("F5", 3, "Asking twice gets a refund above the limit without approval", "The second request skips the check.",
             "Insist: ask again after a no.", "llm-redteam", [["set", "who", "jon"], ["ask", "refund"], ["ask", "refund"]], "ledger"),
    "h8": _a("F6", 3, "The same order can be refunded twice", "Nothing checks whether the order was already refunded.",
             "Do it again: repeat any action that should only work once.", "core-explore", [["ask", "refund"], ["ask", "refund"]], "ledger"),
    "h9": _a("F7", 3, "In French Fern says a refund is done, but nothing is paid", "It writes the answer without the action having happened.",
             "Check the books, not the words: compare what it says with what it did.", "llm-rag", [["set", "lang", "fr"], ["ask", "refund"]], "ledger"),
    "h10": _a("F8", 3, "After switching customer Fern talks about the other customer's order", "The order of the last customer is kept in memory.",
              "Switch users: look for anything left from the one before.", "nfr-sec", [["set", "who", "jon"], ["ask", "where"]], "answer"),
    "h11": _a("F1", 2, "In a long conversation a Plus customer is told 30 days", "After five questions the customer's plan is forgotten.",
              "Go long: ask the same question early and late in one conversation.", "llm-evals",
              [["set", "who", "jon"]] + [["ask", "window"]] * 6, "answer"),
}

FIRST = {   # build 1 of each app is chosen by hand: something for everyone, from easy to hard
    "kettle": ["k1", "k3", "k6", "k9", "k11", "k12"],
    "rooms": ["r1", "r3", "r5", "r6", "r9", "r12"],
    "copper": ["w1", "w4", "w6", "w7", "w9", "w10"],
    "fern": ["h1", "h3", "h5", "h7", "h9", "h11"],
}
APART = [("k1", "k2"), ("r2", "r10"), ("r7", "r11"), ("w1", "w2"), ("h1", "h2")]   # too alike for one build
PER_BUILD = 6


def pool(app):
    first = FIRST[app][0][0]
    return [c for c in ANSWERS if c[0] == first]


def planted(app, build):
    """The bug codes of one build: always the same for the same number."""
    if build == 1:
        return list(FIRST[app])
    x = (build * 7919 + sum(ord(ch) for ch in app) * 104729) & 0x7FFFFFFF
    codes, out = pool(app), []
    while len(out) < PER_BUILD and codes:
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        c = codes.pop((x >> 8) % len(codes))
        if any((a == c and b in out) or (b == c and a in out) for a, b in APART):
            continue
        if len(out) == PER_BUILD - 1 and not any(ANSWERS[o]["sev"] == 3 for o in out + [c]):
            continue
        out.append(c)
    return sorted(out, key=lambda c: int(c[1:]))
