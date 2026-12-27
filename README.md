# QA Mastery

**QA Mastery** is a free, deeply researched training and certification site for software testers and quality
engineers in the AI era: from a first bug report to testing LLM agents and leading a quality organisation. Every testing
basic (levels, techniques, ISTQB vocabulary, the oracle problem) is packed into one module; the other 39 go deep on
risk, exploration, automation that stays green, AI-assisted testing, evals and red teaming for LLM products, delivery and
production, performance, security, accessibility, leadership, regulated software, data pipelines and ML models, APIs,
fuzzing, embedded devices and games. It teaches through short sourced briefings, a step-by-step worked example in every
module, spaced-repetition drills, "Green or red?" judgement calls, written scenarios with rubrics, in-browser labs,
29 real case files and self-assessed final exams with verifiable certificates. Theme: green bugs (a caught bug turns
green). Built on [Anvil](https://anvil.works) as native Anvil Forms (Python + HTML templates, a layout, custom
components, RepeatingPanels).

- **App repo:** github.com/arkulinskis/qa-mastery (branch `master`). Anvil pulls `master`.
- **Live:** https://qamastery.yourupskill.com (Anvil editor: https://anvil.works/build/apps/YBCIPAHCLH6YX6RK)
- **Siblings:** Product Expert (productexpert) and AI Expert (aiexpert). The learning engine (Learning/Exams/
  Credentials, Check, Studio, Loops, Plan, Drill/Rubric components, the labs frame) was ported from Product Expert;
  content, look, hero, labs, clinic rules, cases and Library are new.

## What it does

**For everyone (no account needed):**
- **Landing page** (`#landing`): the hero is a test budget (Components/Budget): a labelled example team with 40 bugs spends 15
  pipeline minutes on three layers of tests, and the bugs that get through fall out of the 3D sieve (the numbers come from the
  Suite shape lab's model). Then the Bug Hunt with a real practice app, the practice rooms, the specimen tray (twelve kinds of
  bug that turn green), running tests vs owning quality, how learning works, the 10 programs, the 5 labs, 3 case files, a sample
  certificate with a credential lookup, the Honour Roll, an honest FAQ and the two videos.
- **Bug Hunt** (`#hunt`, `#hunt/<app>/<build>`): four practice apps that really run (Corner Kettle, a tea shop; Roomlight, meeting
  rooms; Copper, sending money; Fern, a scripted support assistant in EN/FR/ES), each build with six planted bugs and a team suite
  that is all green. Every tap is a step; the learner points at what is wrong, names the rule, the expected value and the fewest
  steps. The server replays the steps on the build and on a correct one and says reproduced, not reproduced, works as specified or
  already filed, with five marks (40/20/10/20/10). The debrief shows all six bugs, which ones were on the screen and walked past,
  the shortest route, and the reports as failing tests; Markdown export. Visitors play too (kept in the browser, joins the account
  after sign-up). The build of the week is the same for everyone, and so is the bug of the day (`#hunt/today`): one screen, one wrong
  value to point at, with the rule and the cause behind it. No AI: the same steps always give the same verdict.
- **Your first ten automated tests** (`#tests`, `#tests/<n>`): write a test for a person, turn it into code, ten times. The code is a small
  practice language with a fixed grammar (client_code/testscript.py): lines are looked up on the screen of a practice app, nothing typed is
  run as code. A test counts when it is green on the correct build and a check goes red on the build with the bug (server_code/FirstTests.py).
  The ten make a suite that runs against every known bug. The same test is shown in Playwright's syntax, labelled as shown and not run.
- **Flaky test doctor** (`#flaky`, and `/flaky-test-doctor` as a plain page for search engines): likely causes in order by stated rules, on
  the device; nothing is sent or stored.
- **Two hours before release** (`#release`): split 120 minutes over the risks of three invented releases, then compare with this course's
  worked answer and its reasons. No score.
- **Career translator** (`#translate`): own experience with the job ads' term in front, by word rules on the device; what nobody said is
  listed as still to learn.
- **Public tester profile** (`#tester` own settings, `#tester/<code>` public): off by default; bugs, tests, labs and certificates the server
  recorded, each with its evidence. Typed name only.
- **Classroom** (`#class`, members): an instructor opens a class, learners join with a code after reading what will be shared, every round
  is a build of its own. Eight places are free; the class pack ($79 once per class, hidden without the Stripe key) gives 40 and all four apps.
- **Programs** (`#tracks`, `#tracks/<id>`): 10 programs x 4 modules + a capstone each (40 modules, 400 drills:
  6 recall cards + 4 "green or red?" calls per module, 50 challenges):
  1. *Quality Foundations* (core): the whole testing toolkit in one sitting; risk-based testing; exploratory testing
     with charters and sessions; bug advocacy.
  2. *Test Automation Engineering* (aut): suite shape (pyramid, trophy, honeycomb); modern browser and API automation;
     flaky tests; test data, environments and contracts.
  3. *AI-Assisted Testing* (aia): LLMs that write tests and who judges them; agentic testing; self-healing locators and AI
     visual checks; verifying AI-written code at volume.
  4. *Testing LLM and AI Products* (llm): evals; LLM-as-a-judge; testing RAG pipelines and agents; red teaming and prompt
     injection.
  5. *Quality in Delivery and Production* (ops): CI that tests fast; progressive delivery; testing in production with
     SLOs; chaos and resilience engineering.
  6. *Performance, Security and Accessibility* (nfr): performance testing; security testing and the supply chain;
     accessibility beyond the scanner; mobile, compatibility and localization.
  7. *Quality Leadership* (lead): test strategy and whole-team quality; metrics that matter; building the quality org;
     leading quality through the AI shift.
  8. *High-Stakes and Regulated Quality* (reg): safety-critical assurance; testing AI under regulation (EU AI Act as of
     Dec 2026); validation with critical thinking; learning from failure.
  9. *Data and ML Model Quality* (dat, added 2026-11-28): testing data pipelines and ETL; testing ML models beyond
     accuracy; ML in production (drift, skew, model releases); fairness and robustness testing.
  10. *Testing Specialist Systems* (sys, added 2026-11-28): API testing in depth (OWASP API Top 10 2023); properties,
     fuzzing and metamorphic tests; embedded and IoT (MIL, SIL, HIL, timing, OTA); game testing (certification, soak,
     frame-time gates, live ops).
  Foundations + any four specialist certificates earns the **Quality Architect** credential (code QAR).
- **Module briefings** (`#module/<id>`): briefing, a worked example (a concrete situation solved in 4 to 6 numbered
  steps, Items/ExStep), Do / Avoid, case files, sources, further reading, and the lab where
  there is one.
- **Labs** (`#labs`, `#labs/<id>`), all in the browser (theme/assets/px-labs.js):
  - *Suite shape lab* (pyramid): spend a budget across unit, API and end-to-end tests; goal 36 of 40 seeded bugs, a
    pipeline under 15 minutes, under one flaky red run a day. Starts as an ice-cream cone. The 3D sieve above it follows the sliders.
  - *Flaky suite simulator* (flaky): 400 tests at 0.5% flake give about 13% green runs; retries go green but hide a
    real race-condition bug; quarantine + fixing waits reaches 97% with the bug still visible.
  - *Mutant hunt* (mutant): a shipping-fee function and 8 mutants; kill them all with six tests or fewer (three boundary
    tests can); line coverage hits 100% long before.
  - *Eval set sizer* (evals): 86% vs 81% pass rate needs about 870 cases per version for 80% power at 5% false alarms.
  - *Bug census* (census): Lincoln-Petersen capture-recapture on three releases; estimate the hidden bugs within 20%.
- **Case files** (`#cases`): 29 sourced cases (CrowdStrike, Knight Capital, Therac-25, Ariane 5, Post Office Horizon,
  Mars Climate Orbiter, Air Canada's chatbot, Chevrolet dealer bot, Google AI Overviews, Cloudflare 2019, AWS S3 2017,
  Facebook 2021, TSB, HealthCare.gov, Sonos, xz utils, Replit's agent, Cursor's support bot, Tay, Netflix chaos, Google
  flaky tests, DPD, NYC MyCity, Rogers 2022, Zillow Offers, PHE's Excel row limit, Toyota's throttle software,
  Cyberpunk 2077's launch, Heartbleed).
- **The Library** (`#library`): 120 checked resources (books, standards, tools, papers, courses), filter and search.
- **Bug Sense Check** (`#check`): 16 "green or red?" statements, two per core program (the first eight); a score, a radar, the modules that
  close the gaps; results get a public code.
- **Bug Report Clinic** (`#studio`): rule-based margin notes (client_code/redpen.py, no AI) on a bug report (title,
  steps, expected, actual, environment, impact, evidence) or a risk-based test plan (Test deep / Test light / Accept and
  watch). Once the learner has really written theirs, it stands beside a strong report, part by part, with the reason. Three practice briefs (a stacked discount, an AI assistant inventing a refund policy, instant payouts); "My
  own" mode never leaves the browser.
- **Verify** (`#verify`, `#certificate/<code>`): anyone can check a credential code.

**For members:** dashboard (`#home`: streak, due drills, next module, plan week), drills (`#study`), challenges
(`#challenge`), final exams (`#exam`), credentials (`#credentials`), a study plan by background and goal (`#plan`),
**Interview Day** (`#loop`: three timed four-round mock senior QA interviews: scale-up, AI startup, regulated
enterprise), XP and ranks (Bug Spotter to Head of Quality), Honour Roll opt-in, profile.

**For admins** (`#admin`): overview, credentials register (revoke), old feedback, users, demo data. New feedback goes to
Prepsto (link `74jgzfe`). Payments (lifetime/subscription/items) come from the template and stay off until a Stripe
secret is set.

## Price
The course is free: programs, drills, challenges, exams, certificates, labs, clinic, Interview Day. One payment of $39 (no
subscription) opens Copper, Fern and every further build of the four Bug Hunt apps. Always free: builds 1 and 2 of Corner Kettle
and Roomlight, and the build of the week. Accounts made before the sale starts keep everything. Nothing about prices shows until
the Anvil secret `stripe_secret_key` is set (server_code/Lifetime.py, lifetime_config.py; admin page "Lifetime sales").

## Tables

users (+ xp, streak, last_study, job_title, honour_roll, plan), card_state, module_progress, attempts, exams,
credentials, bookmarks, lab_runs, hunts, first_tests, tester_profiles, classes, class_members, checks, studio_docs, loops, feedback, app_settings, error_log, plus the template's
payment tables (lifetime_purchases, subscriptions, item_purchases).

## Content

server_code/content_<program>.py (PACK + FIGS), content_cases.py, content_library.py. Brief: tools/CONTENT_BRIEF.md;
checker: `python -I tools/content_check.py`; diagrams: `python -I tools/build_figs.py` (writes theme/assets/qa-figs.js),
then `python tools/assets.py`. Facts were checked against the linked sources in Nov 2026; regulatory dates (EU AI Act
Digital Omnibus) are "as of November 2026".

## Checks

`python tools/check.py` -> ALL CHECKS PASSED; `python -I tools/ui_test.py` (Docker Desktop) -> ALL UI TESTS PASSED.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Stripe Payment Links](https://stripe.com/payments/payment-links) | Outside web service | A ready-made Stripe checkout page for one product or price, shared as a link. |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Bricolage Grotesque, Figtree, JetBrains Mono |

**Built into the browser:** localStorage, Clipboard.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Google service, Anvil HTTP, Anvil Media.

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML, Playwright.

<!-- libraries:end -->
