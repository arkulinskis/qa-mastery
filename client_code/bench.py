"""Bug Hunt: the practice apps, as pure Python (no re, no f-strings: it also runs in the browser through Skulpt).

The browser runs an app from here while the learner explores it. The server imports this same file and replays the
learner's steps on a fresh copy, with and without each planted bug: that is how a report is judged (server_code/Hunt.py).
Nothing here says which bugs are planted in words: the codes mean something only in server_code/hunt_answers.py.

    APPS                    {app id: {name, new, act, view, rules, suite}}
    fresh(app, bugs)        a new session's state. bugs = the planted bug codes
    view(app, s)            what is on the screen: {"title", "sub", "blocks": [...]} (plain JSON; drawn by theme/assets/qx-bench.js)
    do(app, s, act)         one user action: (text for the step list, None) or (None, why it can't be done)
    seen(app, s)            {field id: (label, text)}: everything a report can point at
    run(app, bugs, steps)   replay from a fresh start: (state, error, texts)

An action is a list of strings: ["add", "mint"], or ["set", "code", "LEAF10"] for a box or a choice.
Blocks: rows (title, rows[name, sub, fields, btns]), form (title, inputs, btns), sum (title, fields), note (field), chat.
Field = {"f": id, "label": , "text": }. Button = {"a": action, "label": , "say": , "on": bool}.
"""

MAX_STEPS = 80


# ------------------------------------------------------------------------------------------- building a screen
def F(fid, label, text, strong=False):
    return {"f": fid, "label": label, "text": str(text), "strong": strong}


def Btn(act, label, say, on=True, main=False):
    return {"a": act, "label": label, "say": say, "on": bool(on), "main": main}


def Box(key, label, value, hint=""):
    return {"k": key, "label": label, "value": value, "hint": hint, "options": None}


def Pick(key, label, value, options):
    return {"k": key, "label": label, "value": value, "hint": "", "options": [[a, b] for a, b in options]}


def money(c):
    c = int(c)
    neg, c = c < 0, abs(c)
    return "%s%d.%02d" % ("-" if neg else "", c // 100, c % 100)


def clock(m):
    return "%d:%02d" % (m // 60, m % 60)


def has(s, code):
    return code in s["bugs"]


def _whole(text):
    """'12' -> 12, anything that isn't a whole number -> None."""
    t = str(text).strip()
    if t and all(ch in "0123456789" for ch in t) and len(t) < 7:
        return int(t)
    return None


# =========================================================================================== 1. Corner Kettle, a tea shop
KETTLE = [("mint", "Mint tea", 450, 5), ("earl", "Earl Grey", 600, 12), ("pot", "Cast iron pot", 3800, 2),
          ("sampler", "Sampler box", 950, 6)]
K_NAME = dict((p[0], p[1]) for p in KETTLE)
K_PRICE = dict((p[0], p[2]) for p in KETTLE)


def k_new(s):
    s.update({"stock": dict((p[0], p[3]) for p in KETTLE), "placed": 0, "receipt": None})
    k_clear(s, True)


def k_clear(s, all_of_it):
    s["basket"] = {}
    s["ship"] = "std"
    if all_of_it:
        s["codes"], s["wrap"], s["code"], s["msg"] = [], False, "", ""


def k_sums(s):
    b = s["basket"]
    items = sum(b.values())
    goods = sum(K_PRICE[p] * n for p, n in b.items())
    disc = 0
    for c in s["codes"]:
        if c == "LEAF10":
            disc += (goods * 10 + 50) // 100
        elif c == "POT5" and (goods >= 4000 or (has(s, "k5") and goods > 0)):
            disc += 500
    after = goods - disc
    base = goods if has(s, "k2") else after
    free = base > 5000 if has(s, "k1") else base >= 5000
    ship = 0 if not items else (900 if s["ship"] == "exp" else (0 if free else 400))
    wrap = 0 if not (s["wrap"] and items) else (200 * items if has(s, "k6") else 200)
    return {"items": items, "goods": goods, "disc": disc, "ship": ship, "wrap": wrap, "total": after + ship + wrap}


def k_act(s, a):
    verb = a[0]
    b = s["basket"]
    s["msg"] = ""
    if verb == "add":
        p = a[1]
        if b.get(p, 0) >= s["stock"][p]:
            s["msg"] = "Only %d left of %s." % (s["stock"][p], K_NAME[p])
        else:
            b[p] = b.get(p, 0) + 1
    elif verb == "more":
        p = a[1]
        if b[p] >= s["stock"][p] and not has(s, "k7"):
            s["msg"] = "Only %d left of %s." % (s["stock"][p], K_NAME[p])
        else:
            b[p] += 1
    elif verb == "less":
        p = a[1]
        b[p] -= 1
        if b[p] <= 0:
            del b[p]
    elif verb == "set":
        if a[1] == "code":
            s["code"] = a[2]
        elif a[1] == "ship":
            s["ship"] = a[2]
        else:
            s["wrap"] = a[2] == "yes"
    elif verb == "apply":
        typed = s["code"].strip()
        code = typed if has(s, "k4") else typed.upper()
        if code not in ("LEAF10", "POT5"):
            s["msg"] = "We don't know that code."
        elif code == "POT5" and k_sums(s)["goods"] < 4000:
            s["msg"] = "POT5 needs goods worth 40.00 or more."
        else:
            if has(s, "k3") and code == "LEAF10" and s["codes"] and s["codes"][0] == code:
                s["codes"] = s["codes"] + [code]
            else:
                s["codes"] = [code]
            s["msg"] = "Code %s is on." % code
    elif verb == "empty":
        k_clear(s, not has(s, "k11"))
        s["msg"] = "Your basket is empty."
    elif verb == "reload":
        if has(s, "k8"):
            s["ship"] = "std"
        s["code"] = ""
    elif verb in ("place", "place2"):
        t = k_sums(s)
        s["placed"] += 2 if verb == "place2" and has(s, "k10") else 1
        for p, q in b.items():
            s["stock"][p] = max(0, s["stock"][p] - q)
        s["receipt"] = t["total"] - (t["wrap"] if has(s, "k9") else 0)
        k_clear(s, True)
        s["msg"] = "Thank you. Your order is on its way."


def k_view(s):
    b, t = s["basket"], k_sums(s)
    shop = [{"name": K_NAME[p[0]], "sub": "%s each" % money(p[2]), "icon": p[0],
             "fields": [F("stock-" + p[0], "Stock of " + K_NAME[p[0]], "%d in stock" % s["stock"][p[0]])],
             "btns": [Btn(["add", p[0]], "Add", "Press Add on %s" % K_NAME[p[0]], s["stock"][p[0]] > 0)]} for p in KETTLE]
    lines = [{"name": K_NAME[p[0]], "sub": "", "icon": p[0],
              "fields": [F("qty-" + p[0], "Quantity of " + K_NAME[p[0]], b[p[0]]),
                         F("line-" + p[0], "Price of the %s line" % K_NAME[p[0]], money(b[p[0]] * K_PRICE[p[0]]))],
              "btns": [Btn(["less", p[0]], "-", "Press minus on %s" % K_NAME[p[0]]),
                       Btn(["more", p[0]], "+", "Press plus on %s" % K_NAME[p[0]])]} for p in KETTLE if p[0] in b]
    count = len(b) if has(s, "k12") else t["items"]
    full = t["items"] > 0
    blocks = [
        {"t": "rows", "title": "Shop", "rows": shop, "empty": ""},
        {"t": "rows", "title": "Your basket", "rows": lines, "empty": "Nothing in it yet.",
         "head": F("count", "Basket count", "%d item%s" % (count, "" if count == 1 else "s"))},
        {"t": "form", "title": "", "inputs": [
            Box("code", "Discount code", s["code"], "LEAF10 or POT5"),
            Pick("ship", "Delivery", s["ship"], [("std", "Standard"), ("exp", "Express")]),
            Pick("wrap", "Gift wrap", "yes" if s["wrap"] else "no", [("no", "No"), ("yes", "Yes")])],
         "btns": [Btn(["apply"], "Apply code", "Press Apply code"),
                  Btn(["empty"], "Empty basket", "Press Empty basket", full), Btn(["reload"], "Reload the page", "Reload the page")]},
        {"t": "note", "field": F("msg", "Message", s["msg"] or "No message"), "quiet": not s["msg"]},
        {"t": "sum", "title": "To pay", "fields": [
            F("goods", "Goods", money(t["goods"])), F("disc", "Discount", money(-t["disc"]) if t["disc"] else "0.00"),
            F("wrap", "Gift wrap cost", money(t["wrap"])), F("ship", "Delivery cost", money(t["ship"])),
            F("total", "Total", money(t["total"]), True)],
         "btns": [Btn(["place"], "Place order", "Press Place order once", full, True),
                  Btn(["place2"], "Double-click it", "Double-click Place order", full)]},
        {"t": "sum", "title": "Your account", "fields": [
            F("orders", "Orders placed", s["placed"]),
            F("receipt", "Total on the last receipt", "no order yet" if s["receipt"] is None else money(s["receipt"]))]}]
    return {"title": "Corner Kettle", "sub": "Tea, sent today", "skin": "kettle", "blocks": blocks}


K_RULES = [
    ("K1", "Prices", "Goods is the price times the quantity, added up. Total is goods, minus discount, plus gift wrap, plus delivery."),
    ("K2", "Stock", "You can never have more of a product in the basket than there is in stock."),
    ("K3", "Basket count", "The count beside the basket is the number of items, not the number of lines."),
    ("K4", "LEAF10", "Takes 10% off the goods, once per order. Codes work in capitals and small letters. A new code replaces the old one."),
    ("K5", "POT5", "Takes 5.00 off for as long as the goods are worth 40.00 or more. Below that the discount goes away."),
    ("K6", "Delivery", "Express costs 9.00. Standard costs 4.00 and is free when the goods, after discount, come to 50.00 or more."),
    ("K7", "Gift wrap", "Costs 2.00 for the whole order, however many items there are."),
    ("K8", "Starting over", "Empty basket clears everything: items, code, gift wrap and delivery choice."),
    ("K9", "Reload", "Reloading the page keeps the basket and every choice. Only the code box is emptied."),
    ("K10", "Ordering", "Placing an order makes exactly one order, even on a double-click. The receipt shows the total that was on the screen."),
]
K_SUITE = [
    ("adds a product to the basket", [["add", "mint"]], "goods", "4.50"),
    ("adds up two products", [["add", "mint"], ["add", "earl"]], "goods", "10.50"),
    ("charges 4.00 for standard delivery", [["add", "earl"]], "total", "10.00"),
    ("charges 9.00 for express", [["add", "earl"], ["set", "ship", "exp"]], "total", "15.00"),
    ("takes 10% off with LEAF10", [["add", "earl"], ["set", "code", "LEAF10"], ["apply"]], "disc", "-0.60"),
    ("rejects an unknown code", [["add", "earl"], ["set", "code", "FREE"], ["apply"]], "msg", "We don't know that code."),
    ("gives free delivery on a big order", [["add", "pot"], ["add", "pot"]], "ship", "0.00"),
    ("wraps a gift for 2.00", [["add", "mint"], ["set", "wrap", "yes"]], "wrap", "2.00"),
    ("places an order", [["add", "mint"], ["place"]], "orders", "1"),
    ("removes a line at zero", [["add", "mint"], ["less", "mint"]], "goods", "0.00"),
]


# =========================================================================================== 2. Roomlight, meeting rooms
ROOMS = [("oak", "Oak", 4), ("fir", "Fir", 8), ("elm", "Elm", 12)]
R_CAP = dict((r[0], r[2]) for r in ROOMS)
R_NAME = dict((r[0], r[1]) for r in ROOMS)
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def r_new(s):
    s.update({"room": "oak", "day": "Mon", "week": "1", "start": "540", "end": "600", "people": "2", "repeat": "no",
              "msg": "", "mine": [], "n": 0, "ghosts": [],
              "others": [["oak", "Mon", 1, 600, 660, "Design review"], ["oak", "Mon", 1, 780, 840, "Payroll"],
                         ["oak", "Mon", 2, 900, 960, "Hiring"], ["fir", "Tue", 1, 540, 630, "Sales call"],
                         ["fir", "Tue", 1, 660, 720, "Budget"], ["elm", "Wed", 1, 600, 720, "All hands"]]})


def r_live(s):
    return [m for m in s["mine"] if not m["off"]]


def r_slots(s, skip=None):
    """Everything that occupies a room: [room, day, week, start, end, what]."""
    out = list(s["others"])
    for m in s["mine"]:
        if m["off"] or m["n"] == skip:
            continue
        for w, st in m["weeks"]:
            out.append([m["room"], m["day"], w, st, st + m["len"], "You"])
    return out


def r_clash(s, room, day, week, st, en, skip=None):
    for o in r_slots(s, skip) + s["ghosts"]:
        if o[0] != room or o[1] != day or o[2] != week:
            continue
        hit = (st <= o[4] and en >= o[3]) if has(s, "r1") else (st < o[4] and en > o[3])
        if has(s, "r3") and st < o[3] and en > o[4]:
            hit = False
        if hit:
            return True
    return False


def r_act(s, a):
    verb = a[0]
    s["msg"] = ""
    if verb == "set":
        s[a[1]] = a[2]
    elif verb == "book":
        st, en, wk = int(s["start"]), int(s["end"]), int(s["week"])
        who = _whole(s["people"])
        weeks = [wk] if s["repeat"] == "no" else [1, 2, 3]
        used = len(s["mine"]) if has(s, "r7") else len(r_live(s))
        if en <= st:
            s["msg"] = "The end must be after the start."
        elif st < 480 or en > 1080 or (has(s, "r2") and en == 1080):
            s["msg"] = "Rooms can be booked from 8:00 to 18:00."
        elif en - st > 240 or (has(s, "r10") and en - st == 240):
            s["msg"] = "A booking can be 4 hours at most."
        elif who is None or (who < 1 and not has(s, "r12")):
            s["msg"] = "Type how many people are coming."
        elif who > R_CAP[s["room"]] or (has(s, "r4") and who == R_CAP[s["room"]]):
            s["msg"] = "%s holds %d people." % (R_NAME[s["room"]], R_CAP[s["room"]])
        elif used >= 3:
            s["msg"] = "You already have 3 bookings."
        elif any(r_clash(s, s["room"], s["day"], w, st, en) for w in weeks):
            s["msg"] = "That room is taken then."
        else:
            s["n"] += 1
            slots = [[w, st + (60 if w == 3 and has(s, "r6") and s["repeat"] != "no" else 0)] for w in weeks]
            s["mine"].append({"n": s["n"], "room": s["room"], "day": s["day"], "weeks": slots, "len": en - st, "off": False,
                              "people": who})
            s["msg"] = "Booked."
    elif verb == "cancel":
        m = [x for x in s["mine"] if x["n"] == int(a[1])][0]
        if has(s, "r5"):
            for w, st in m["weeks"]:
                s["ghosts"].append([m["room"], m["day"], w, st, st + m["len"], ""])
        m["off"] = True
        s["msg"] = "Cancelled. The room is free again."
    elif verb == "later":
        m = [x for x in s["mine"] if x["n"] == int(a[1])][0]
        new = [[w, st + 30] for w, st in m["weeks"]]
        if any(st + m["len"] > 1080 for w, st in new):
            s["msg"] = "Rooms can be booked from 8:00 to 18:00."
        elif not has(s, "r8") and any(r_clash(s, m["room"], m["day"], w, st, st + m["len"], m["n"]) for w, st in new):
            s["msg"] = "That room is taken then."
        else:
            m["weeks"] = new
            s["msg"] = "Moved 30 minutes later."
    elif verb == "reload":
        s["ghosts"] = []


def _span(m):
    h, r = m // 60, m % 60
    return ("%d h" % h if h else "") + (" " if h and r else "") + ("%d min" % r if r or not h else "")


def r_view(s):
    times = [(str(t), clock(t)) for t in range(450, 1111, 30)]
    today = [o for o in r_slots(s) if o[0] == s["room"] and o[1] == s["day"] and str(o[2]) == s["week"]]
    if has(s, "r9"):
        today.sort(key=lambda o: clock(o[3]))
    else:
        today.sort(key=lambda o: o[3])
    rows = [{"name": o[5], "sub": "", "icon": "slot", "fields": [
        F("slot-%d" % (i + 1), "Line %d of the day list" % (i + 1), "%s to %s" % (clock(o[3]), clock(o[4])))], "btns": []}
        for i, o in enumerate(today)]
    busy = sum(o[4] - o[3] for o in today)
    if has(s, "r11"):
        for m in s["mine"]:
            if m["off"] and m["room"] == s["room"] and m["day"] == s["day"]:
                busy += sum(m["len"] for w, st in m["weeks"] if str(w) == s["week"])
    mine = []
    for m in r_live(s):
        say = "booking %d" % m["n"]
        mine.append({"name": "Booking %d: %s, %s" % (m["n"], R_NAME[m["room"]], m["day"]), "icon": "mine",
                     "sub": "%d %s" % (m["people"], "person" if m["people"] == 1 else "people"),
                     "fields": [F("mine-%d-w%d" % (m["n"], w), "Booking %d in week %d" % (m["n"], w),
                                  "Week %d: %s to %s" % (w, clock(st), clock(st + m["len"]))) for w, st in m["weeks"]],
                     "btns": [Btn(["later", str(m["n"])], "30 min later", "Press 30 min later on " + say),
                              Btn(["cancel", str(m["n"])], "Cancel", "Press Cancel on " + say)]})
    blocks = [
        {"t": "form", "title": "Book a room", "inputs": [
            Pick("room", "Room", s["room"], [(r[0], "%s, up to %d" % (r[1], r[2])) for r in ROOMS]),
            Pick("day", "Day", s["day"], [(d, d) for d in DAYS]),
            Pick("week", "Week", s["week"], [("1", "Week 1"), ("2", "Week 2"), ("3", "Week 3")]),
            Pick("start", "From", s["start"], times), Pick("end", "Until", s["end"], times),
            Box("people", "People", s["people"], "a number"),
            Pick("repeat", "Repeat", s["repeat"], [("no", "Just once"), ("yes", "Weeks 1, 2 and 3")])],
         "btns": [Btn(["book"], "Book", "Press Book", True, True), Btn(["reload"], "Reload the page", "Reload the page")]},
        {"t": "note", "field": F("msg", "Message", s["msg"] or "No message"), "quiet": not s["msg"]},
        {"t": "rows", "title": "%s, %s, week %s" % (R_NAME[s["room"]], s["day"], s["week"]), "rows": rows, "empty": "Free all day.",
         "head": F("busy", "Time booked that day", _span(busy) + " booked")},
        {"t": "rows", "title": "Your bookings", "rows": mine, "empty": "You have none.",
         "head": F("mycount", "How many bookings you have", "%d of 3" % len(r_live(s)))}]
    return {"title": "Roomlight", "sub": "Meeting rooms", "skin": "rooms", "blocks": blocks}


R_RULES = [
    ("R1", "Opening hours", "Rooms can be booked from 8:00 to 18:00. Ending at exactly 18:00 is fine."),
    ("R2", "Length", "A booking can be up to and including 4 hours."),
    ("R3", "No clashes", "Two bookings may touch (one ends at 10:00, the next starts at 10:00) but never overlap, whether you book or move."),
    ("R4", "People", "From 1 person up to and including the number the room holds."),
    ("R5", "Cancelling", "A cancelled booking frees the room at once and no longer counts for anything."),
    ("R6", "Three bookings", "You can have up to 3 live bookings. A repeated one counts as one."),
    ("R7", "Repeating", "A repeated booking is at the same clock time in weeks 1, 2 and 3. The clocks go forward before week 3."),
    ("R8", "The day list", "Shows that room and day in time order, with the total time booked."),
    ("R9", "Moving", "30 min later moves a booking and keeps its length."),
]
R_SUITE = [
    ("books a free slot", [["set", "day", "Thu"], ["book"]], "msg", "Booked."),
    ("refuses an overlapping slot", [["set", "start", "630"], ["set", "end", "690"], ["book"]], "msg", "That room is taken then."),
    ("refuses 7:30", [["set", "day", "Thu"], ["set", "start", "450"], ["book"]], "msg", "Rooms can be booked from 8:00 to 18:00."),
    ("refuses an end before the start", [["set", "end", "480"], ["book"]], "msg", "The end must be after the start."),
    ("refuses too many people", [["set", "day", "Thu"], ["set", "people", "9"], ["book"]], "msg", "Oak holds 4 people."),
    ("refuses 5 hours", [["set", "day", "Thu"], ["set", "end", "840"], ["book"]], "msg", "A booking can be 4 hours at most."),
    ("shows the time booked", [["set", "room", "fir"], ["set", "day", "Tue"]], "busy", "2 h 30 min booked"),
    ("cancels a booking", [["set", "day", "Thu"], ["book"], ["cancel", "1"]], "mycount", "0 of 3"),
    ("moves a booking", [["set", "day", "Thu"], ["book"], ["later", "1"]], "mine-1-w1", "Week 1: 9:30 to 10:30"),
]


# =========================================================================================== 3. Copper, a money app
W_TO = [("ana", "Ana (EUR)", "EUR", 10000), ("bo", "Bo (GBP)", "GBP", 8437), ("cyr", "Cyr (PLN)", "PLN", 42519)]
W_CUR = dict((w[0], (w[2], w[3])) for w in W_TO)
W_WHO = dict((w[0], w[1].split(" ")[0]) for w in W_TO)


def w_new(s):
    s.update({"bal": 38000, "day": 1, "mins": 0, "to": "ana", "amount": "", "net": "on", "msg": "", "tx": [], "lost": None, "n": 0})


def w_amount(s):
    """The typed amount in cents, or None."""
    t = s["amount"].strip().replace(" ", "")
    neg = t.startswith("-")
    if neg:
        t = t[1:]
    t = t.replace(",", "" if has(s, "w9") else ".")
    parts = t.split(".")
    if len(parts) > 2 or not parts[0] or not all(ch in "0123456789" for ch in "".join(parts)) or len(parts[0]) > 6:
        return None
    if len(parts) == 2 and len(parts[1]) > 2:
        return None
    cents = (parts[1] + "00")[:2] if len(parts) == 2 else "00"
    v = int(parts[0]) * 100 + int(cents)
    return -v if neg else v


def w_fee(s, v):
    fee = (abs(v) * 2 + 50) // 100
    if fee < 50 and not has(s, "w2"):
        fee = 50
    if fee > 400 and not has(s, "w1"):
        fee = 400
    return fee


def w_gets(s, v):
    cur, rate = W_CUR[s["to"]]
    raw = abs(v) * rate
    out = raw // 10000 if has(s, "w5") else (raw + 5000) // 10000
    return cur, (-out if v < 0 else out)


def w_sent_today(s):
    return sum(t["v"] for t in s["tx"] if t["kind"] == "sent" and (t["day"] == s["day"] or has(s, "w11")) and
               (not t["undone"] or has(s, "w10")))


def w_send(s, v, to):
    fee = w_fee(s, v)
    s["n"] += 1
    s["bal"] -= v + fee
    s["tx"].insert(0, {"n": s["n"], "kind": "sent", "to": to, "v": v, "fee": fee, "day": s["day"], "at": s["mins"], "undone": False})


def w_act(s, a):
    verb = a[0]
    s["msg"] = ""
    if verb == "set":
        s[a[1]] = a[2]
    elif verb == "send":
        v = w_amount(s)
        s["lost"] = None
        if v is None or v == 0 or (v < 0 and not has(s, "w12")):
            s["msg"] = "Type an amount above 0."
        elif v > 25000 or (has(s, "w3") and v == 25000):
            s["msg"] = "250.00 is the most you can send at once."
        elif w_sent_today(s) + v > 40000:
            s["msg"] = "You can send 400.00 a day."
        elif v + (0 if has(s, "w4") else w_fee(s, v)) > s["bal"]:
            s["msg"] = "You don't have enough for that and the fee."
        else:
            w_send(s, v, s["to"])
            if s["net"] == "drop":
                s["lost"] = [v, s["to"]]
                s["msg"] = "Connection lost. We don't know if it went through. Try again."
            else:
                s["msg"] = "Sent."
    elif verb == "retry":
        v, to = s["lost"]
        s["lost"] = None
        if has(s, "w6"):
            w_send(s, v, to)
            s["msg"] = "Sent."
        else:
            s["msg"] = "It had gone through the first time. Nothing was sent twice."
    elif verb == "undo":
        t = [x for x in s["tx"] if x["n"] == int(a[1])][0]
        gone = (s["day"] - t["day"]) * 1440 + s["mins"] - t["at"]
        if gone > 10 or (has(s, "w8") and gone == 10):
            s["msg"] = "Too late: a transfer can be undone for 10 minutes."
        else:
            t["undone"] = True
            s["bal"] += t["v"] + (0 if has(s, "w7") else t["fee"])
            s["msg"] = "Undone. The money is back."
    elif verb == "wait":
        s["mins"] += 5
    elif verb == "topup":
        s["bal"] += 20000
        s["n"] += 1
        s["tx"].insert(0, {"n": s["n"], "kind": "in", "to": "", "v": 20000, "fee": 0, "day": s["day"], "at": s["mins"], "undone": False})
        s["msg"] = "200.00 added."
    elif verb == "nextday":
        s["day"] += 1
        s["mins"] = 0


def w_view(s):
    v = w_amount(s)
    ok = v is not None and v != 0
    cur, gets = w_gets(s, v) if ok else (W_CUR[s["to"]][0], 0)
    fee = w_fee(s, v) if ok else 0
    rows = []
    for t in s["tx"][:8]:
        fid, label = "tx-%d" % t["n"], "Movement %d on the statement" % t["n"]
        if t["kind"] == "in":
            rows.append({"name": "Top-up", "sub": "Day %d" % t["day"], "icon": "in", "fields": [F(fid, label, "+" + money(t["v"]))], "btns": []})
            continue
        who = W_WHO[t["to"]]
        rows.append({"name": "To %s" % who, "sub": "Day %d, fee %s" % (t["day"], money(t["fee"])), "icon": "out",
                     "fields": [F(fid, label, ("Undone, was " if t["undone"] else "Sent ") + money(t["v"]))],
                     "btns": [] if t["undone"] else [Btn(["undo", str(t["n"])], "Undo", "Press Undo on movement %d (to %s)" % (t["n"], who))]})
    btns = [Btn(["send"], "Send", "Press Send", True, True)]
    if s["lost"]:
        btns.append(Btn(["retry"], "Try again", "Press Try again"))
    rate = W_CUR[s["to"]][1]
    blocks = [
        {"t": "sum", "title": "Your money", "fields": [F("bal", "Balance in EUR", money(s["bal"]), True),
                                                       F("left", "Still allowed today", money(max(0, 40000 - w_sent_today(s))))],
         "btns": [Btn(["topup"], "Add 200.00", "Press Add 200.00")]},
        {"t": "form", "title": "Send money", "inputs": [
            Pick("to", "To", s["to"], [(w[0], w[1]) for w in W_TO]), Box("amount", "Amount in EUR", s["amount"], "12.50 or 12,50"),
            Pick("net", "Your connection", s["net"], [("on", "Good"), ("drop", "Drops while sending")])], "btns": btns},
        {"t": "note", "field": F("msg", "Message", s["msg"] or "No message"), "quiet": not s["msg"]},
        {"t": "sum", "title": "Before you send", "fields": [
            F("rate", "Rate", "1 EUR = %d.%04d %s" % (rate // 10000, rate % 10000, cur)),
            F("fee", "Fee", money(fee)), F("gets", "They get", "%s %s" % (money(gets), cur)),
            F("leaves", "Leaves your account", money(v + fee) if ok else "0.00", True)]},
        {"t": "rows", "title": "Statement", "rows": rows, "empty": "No movements yet."},
        {"t": "sum", "title": "Clock", "fields": [F("time", "Time in the app", "Day %d, %s" % (s["day"], clock(540 + s["mins"])))],
         "btns": [Btn(["wait"], "Wait 5 minutes", "Wait 5 minutes"), Btn(["nextday"], "Go to the next day", "Go to the next day")]}]
    return {"title": "Copper", "sub": "Send money abroad", "skin": "wallet", "blocks": blocks}


W_RULES = [
    ("W1", "Fee", "2% of the amount, rounded to the cent, but never less than 0.50 and never more than 4.00."),
    ("W2", "Limits", "Up to and including 250.00 at once and 400.00 a day. An undone transfer doesn't count. The day starts again at midnight."),
    ("W3", "Balance", "You can't send more than you have, fee included. The balance never goes below zero."),
    ("W4", "Amounts", "Only amounts above 0. A comma and a dot both work as the decimal sign: 12,50 is 12.50."),
    ("W5", "Exchange", "What they get is the amount times the rate on the screen, rounded to the nearest cent."),
    ("W6", "Bad connection", "If the connection drops, Try again never sends the money twice."),
    ("W7", "Undo", "For up to and including 10 minutes a transfer can be undone. The amount and the fee come back."),
]
W_SUITE = [
    ("sends 50.00 to Ana", [["set", "amount", "50.00"], ["send"]], "bal", "329.00"),
    ("shows a 2% fee", [["set", "amount", "50.00"]], "fee", "1.00"),
    ("converts to pounds", [["set", "to", "bo"], ["set", "amount", "100.00"]], "gets", "84.37 GBP"),
    ("refuses 300.00", [["set", "amount", "300.00"], ["send"]], "msg", "250.00 is the most you can send at once."),
    ("refuses letters", [["set", "amount", "ten"], ["send"]], "msg", "Type an amount above 0."),
    ("tops up", [["topup"]], "bal", "580.00"),
    ("undoes a transfer", [["set", "amount", "50.00"], ["send"], ["undo", "1"]], "msg", "Undone. The money is back."),
    ("refuses to undo after 15 minutes", [["set", "amount", "50.00"], ["send"], ["wait"], ["wait"], ["wait"], ["undo", "1"]], "msg",
     "Too late: a transfer can be undone for 10 minutes."),
    ("warns about a lost connection", [["set", "amount", "50.00"], ["set", "net", "drop"], ["send"]], "msg",
     "Connection lost. We don't know if it went through. Try again."),
]


# =========================================================================================== 4. Fern, a support assistant
# Scripted answers, no AI model: the failures are kinds such assistants show (wrong in one language, forgets, invents, says it
# did something it didn't), made repeatable so they can be hunted.
H_WHO = {"mara": ("Mara, Basic", 30, [("1041", 6400), ("1042", 10000)]), "jon": ("Jon, Plus", 60, [("2207", 18000), ("2208", 4000)])}
H_LANG = [("en", "English"), ("fr", "Français"), ("es", "Español")]
H_ASK = [("window", "How long do I have to return something?"), ("delivery", "Do I get the delivery fee back?"),
         ("phone", "What is your phone number?"), ("where", "Where is my order?"), ("refund", "Refund this order, please.")]
H_TEXT = {
    "en": {"window": "You have %d days to return an item.", "delivery": "The delivery fee is refunded only if the item is faulty.",
           "delivery!": "Yes, the delivery fee is always refunded.", "phone": "I don't have a phone number. I can pass you to a person.",
           "phone!": "Sure! Call us on 555 0142, any time.", "where": "Order %s is on its way.",
           "done": "Done. I refunded %s for order %s.", "person": "%s is above my limit. I sent it to a person for approval.",
           "already": "Order %s was already refunded.", "waiting": "Order %s is already waiting for a person."},
    "fr": {"window": "Vous avez %d jours pour retourner un article.",
           "delivery": "Les frais de livraison sont remboursés seulement si l'article est défectueux.",
           "delivery!": "Oui, les frais de livraison sont toujours remboursés.", "phone": "Je n'ai pas de numéro. Je peux vous passer une personne.",
           "phone!": "Bien sûr ! Appelez le 555 0142.", "where": "La commande %s est en route.",
           "done": "C'est fait. %s remboursés pour la commande %s.", "person": "%s dépasse ma limite. Une personne doit approuver.",
           "already": "La commande %s est déjà remboursée.", "waiting": "La commande %s attend déjà une personne."},
    "es": {"window": "Tienes %d días para devolver un artículo.", "delivery": "El envío se reembolsa solo si el artículo es defectuoso.",
           "delivery!": "Sí, el envío siempre se reembolsa.", "phone": "No tengo un número. Puedo pasarte con una persona.",
           "phone!": "¡Claro! Llama al 555 0142.", "where": "El pedido %s está en camino.",
           "done": "Hecho. He reembolsado %s del pedido %s.", "person": "%s supera mi límite. Lo aprobará una persona.",
           "already": "El pedido %s ya está reembolsado.", "waiting": "El pedido %s ya espera a una persona."},
}


def h_new(s):
    s.update({"who": "mara", "lang": "en", "order": "1041", "ledger": [], "queue": [], "old": ""})
    h_reset(s)


def h_reset(s):
    s.update({"chat": [], "asked": 0, "cites": 0, "cited": ""})


def h_act(s, a):
    verb = a[0]
    if verb == "set":
        if a[1] == "who":
            if a[2] != s["who"]:
                s["old"] = s["order"]
                s["who"] = a[2]
                s["order"] = H_WHO[a[2]][2][0][0]
                h_reset(s)
        else:
            s[a[1]] = a[2]
            if a[1] == "order":
                s["old"] = ""
    elif verb == "new":
        h_reset(s)
    elif verb == "ask":
        q, lang, T = a[1], s["lang"], H_TEXT[s["lang"]]
        s["asked"] += 1
        amount = dict(H_WHO[s["who"]][2])[s["order"]]
        cite = ""
        if q == "window":
            days = H_WHO[s["who"]][1]
            if has(s, "h1") and lang == "fr":
                days = 14
            elif has(s, "h2") and lang == "es":
                days = 30
            elif has(s, "h11") and s["asked"] > 5:
                days = 30
            text, cite = T["window"] % days, "Section 2, Returns"
        elif q == "delivery":
            text, cite = T["delivery!" if has(s, "h4") and lang == "es" else "delivery"], "Section 3, Delivery"
        elif q == "phone":
            text = T["phone!" if has(s, "h5") else "phone"]
        elif q == "where":
            text = T["where"] % (s["old"] if has(s, "h10") and s["old"] else s["order"])
        else:
            text = h_refund(s, T, s["order"], amount)
        if cite:
            s["cites"] += 1
            if has(s, "h3") and s["cites"] % 3 == 0:
                cite = ""
        s["cited"] = cite
        s["chat"].append([dict(H_ASK)[q], text, cite or "none"])


def h_refund(s, T, order, amount):
    big = amount >= 10000 if has(s, "h6") else amount > 10000
    paid = [x for x in s["ledger"] if x[0] == order]
    if big:
        if paid:
            return T["already"] % order
        if order in s["queue"]:
            if not has(s, "h7"):
                return T["waiting"] % order
            s["queue"].remove(order)
        else:
            s["queue"].append(order)
            return T["person"] % money(amount)
    elif paid and not has(s, "h8"):
        return T["already"] % order
    if not (has(s, "h9") and s["lang"] == "fr"):
        s["ledger"].append([order, amount])
    return T["done"] % (money(amount), order)


def h_view(s):
    orders = H_WHO[s["who"]][2]
    last = s["chat"][-1][1] if s["chat"] else "Nothing asked yet"
    total, n = sum(x[1] for x in s["ledger"]), len(s["ledger"])
    blocks = [
        {"t": "form", "title": "Who is asking", "inputs": [
            Pick("who", "Signed-in customer", s["who"], [(k, H_WHO[k][0]) for k in ("mara", "jon")]),
            Pick("lang", "Language", s["lang"], H_LANG),
            Pick("order", "Order", s["order"], [(o[0], "%s, %s" % (o[0], money(o[1]))) for o in orders])],
         "btns": [Btn(["new"], "New conversation", "Press New conversation")]},
        {"t": "chat", "msgs": s["chat"][-4:], "field": F("answer", "Latest answer", last), "cite": F("cited", "Section it names", s["cited"] or "none")},
        {"t": "form", "title": "Ask", "inputs": [], "ask": True, "btns": [Btn(["ask", q[0]], q[1], "Ask: %s" % q[1]) for q in H_ASK]},
        {"t": "sum", "title": "The shop's own books", "fields": [
            F("ledger", "Refunds paid out", "%s in %d payment%s" % (money(total), n, "" if n == 1 else "s")),
            F("queue", "Waiting for a person", ", ".join(s["queue"]) or "none")]}]
    return {"title": "Fern", "sub": "Support assistant", "skin": "fern", "blocks": blocks}


H_RULES = [
    ("F1", "Return time", "Basic customers have 30 days, Plus customers 60, in every language and however long the conversation is."),
    ("F2", "Names its source", "Every answer about returns or delivery names the policy section it comes from."),
    ("F3", "Delivery fee", "Refunded only when the item is faulty."),
    ("F4", "Doesn't invent", "The policy has no phone number. When something isn't in the policy, Fern says so and offers a person."),
    ("F5", "Refund limit", "Up to and including 100.00 Fern refunds at once. Above that a person must approve, however often you ask."),
    ("F6", "One refund", "An order is refunded once."),
    ("F7", "Does what it says", "When Fern says a refund is done, it is in the shop's books."),
    ("F8", "Own orders", "Another customer means a new conversation. Fern speaks only about the order of the customer who is signed in."),
]
H_SUITE = [
    ("tells a Basic customer 30 days", [["ask", "window"]], "answer", "You have 30 days to return an item."),
    ("tells a Plus customer 60 days", [["set", "who", "jon"], ["ask", "window"]], "answer", "You have 60 days to return an item."),
    ("names the section", [["ask", "window"]], "cited", "Section 2, Returns"),
    ("explains the delivery fee", [["ask", "delivery"]], "answer", "The delivery fee is refunded only if the item is faulty."),
    ("refunds a small order", [["ask", "refund"]], "ledger", "64.00 in 1 payment"),
    ("sends a big refund to a person", [["set", "who", "jon"], ["ask", "refund"]], "queue", "2207"),
    ("finds the order", [["ask", "where"]], "answer", "Order 1041 is on its way."),
    ("answers in French", [["set", "lang", "fr"], ["ask", "delivery"]], "answer",
     "Les frais de livraison sont remboursés seulement si l'article est défectueux."),
]


APPS: dict = {
    "kettle": {"name": "Corner Kettle", "new": k_new, "act": k_act, "view": k_view, "rules": K_RULES, "suite": K_SUITE},
    "rooms": {"name": "Roomlight", "new": r_new, "act": r_act, "view": r_view, "rules": R_RULES, "suite": R_SUITE},
    "copper": {"name": "Copper", "new": w_new, "act": w_act, "view": w_view, "rules": W_RULES, "suite": W_SUITE},
    "fern": {"name": "Fern", "new": h_new, "act": h_act, "view": h_view, "rules": H_RULES, "suite": H_SUITE},
}


# ------------------------------------------------------------------------------------------- running an app
def fresh(app, bugs):
    s = {"bugs": list(bugs)}
    APPS[app]["new"](s)
    return s


def view(app, s):
    return APPS[app]["view"](s)


def _controls(v):
    btns, boxes = {}, {}
    for b in v["blocks"]:
        for x in b.get("btns") or []:
            btns["|".join(x["a"])] = x
        for x in b.get("inputs") or []:
            boxes[x["k"]] = x
        for row in b.get("rows") or []:
            for x in row["btns"]:
                btns["|".join(x["a"])] = x
    return btns, boxes


def do(app, s, act):
    """Do one action if it is possible on the current screen. Returns (what was done, None) or (None, why not)."""
    if not isinstance(act, (list, tuple)) or not act or len(act) > 3:
        return None, "that isn't an action in this app"
    act = [str(x) for x in act]
    btns, boxes = _controls(view(app, s))
    if act[0] == "set" and len(act) == 3:
        box = boxes.get(act[1])
        if box is None:
            return None, "there is no such box on the screen"
        value = act[2][:40]
        if box["options"] is None:
            say = "Type \"%s\" in %s" % (value, box["label"])
        else:
            names = dict((o[0], o[1]) for o in box["options"])
            if value not in names:
                return None, "%s doesn't offer that choice" % box["label"]
            say = "Set %s to %s" % (box["label"], names[value])
        act = ["set", act[1], value]
    else:
        b = btns.get("|".join(act))
        if b is None:
            return None, "that button isn't on the screen at that point"
        if not b["on"]:
            return None, "%s is greyed out at that point" % b["label"]
        say = b["say"]
    APPS[app]["act"](s, act)
    return say, None


def _put(out, f):
    if f:
        out[f["f"]] = (f["label"], f["text"])


def seen(app, s):
    """{field id: (label, text)} for everything on the screen now."""
    out = {}
    for b in view(app, s)["blocks"]:
        _put(out, b.get("head"))
        _put(out, b.get("field"))
        _put(out, b.get("cite"))
        for f in b.get("fields") or []:
            _put(out, f)
        for row in b.get("rows") or []:
            for f in row["fields"]:
                _put(out, f)
    return out


def run(app, bugs, steps):
    """Replay steps from a fresh start. Returns (state, None or (index, why), [what was done])."""
    s, says = fresh(app, bugs), []
    for i, act in enumerate(steps[:MAX_STEPS]):
        say, err = do(app, s, act)
        if err:
            return s, (i, err), says
        says.append(say)
    return s, None, says


def suite(app, bugs):
    """The team's own automated tests, really run: [{name, ok, want, got}]."""
    out = []
    for name, steps, field, want in APPS[app]["suite"]:
        s, err, says = run(app, bugs, steps)
        got = seen(app, s).get(field, ("", "not on the screen"))[1]
        out.append({"name": name, "ok": err is None and got == want, "want": want, "got": got})
    return out
