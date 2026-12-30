"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    PRICE      what it costs, once, in dollars
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what it unlocks (shown on the offer); keep each line short
    CAPS       fair-use limits for lifetime buyers per month (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users
"""
APP_NAME = "QA Mastery"
PRICE = 39
FREE = ["All ten programs, drills, challenges, examinations and certificates", "Every lab, the Bug Report Clinic, Interview Day, cases and the Library",
        "Bug Hunt: two builds of Corner Kettle and Roomlight, and the build of the week",
        "The first ten automated tests, the flaky test doctor, the release planner, the career translator and small classes"]
PAID = ["169 recordings: the course read aloud, 11 hours",
        "Bug Hunt: Copper, an app that sends money, and Fern, a support assistant in three languages",
        "Every further build of all four apps: the same app with six other bugs"]
CAPS = {}
FREE_CAPS = {}
