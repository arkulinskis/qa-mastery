# QA Mastery: content brief (for the writers)

QA Mastery is a free, deeply researched training + certification site for software testers and quality engineers in
the AI era (Nov 2026). Audience: from a junior tester to a Head of Quality. The basics all fit in ONE module
(`core-toolkit`); everything else is as advanced and current as you can make it. Tone: plain, confident, practical,
British-or-American English consistently American. The theme is "green bugs" (a caught bug turns green), but the
content itself is serious and sourced.

**Facts must be source-checked.** Use WebSearch / web-fetch to confirm every number, date, name and quote you use.
Prefer primary sources (standards bodies, vendor docs, papers, the original blog post, court/regulator documents).
Where sources disagree say "about" or "reported", or leave the detail out. Never invent a statistic or a quote.
If a page can't be read (Reddit, Medium are blocked), don't cite it.

**House style:** NO em dashes or en dashes anywhere (use commas, colons, parentheses, or "to" for ranges:
"20 to 30"). No buzzwords (streamline, empower, supercharge, unlock, elevate, seamless, cutting-edge, game-changer).
No emoji. No HTML or markdown inside strings. ASCII quotes (') are fine; avoid curly quotes.

## Program files (one per program): `server_code/content_<name>.py`

Each file is plain Python data, no imports, exporting `PACK` and `FIGS`:

```python
"""Program N, <Title> (track id "xxx"). Facts checked Nov 2026 against the linked sources."""

PACK = {
    "track": {
        "id": "aut", "code": "AUT", "order": 2, "title": "Test Automation Engineering", "role": "Automation engineers and SDETs",
        "credential": "Certificate in Test Automation Engineering", "fig": "aut",
        "blurb": "One or two sentences (<= 40 words): what this program makes you able to do, with a point of view.",
        "outcomes": ["4 outcomes, each <= 16 words, starting with a verb"],
    },
    "modules": [ ...exactly 4 modules, ids as assigned below, in order... ],
    "capstone": {challenge dict, id "cap-<track id>", fig "<track id>"},
}

FIGS = { "<name>": {"cap": "caption <= 70 chars", "n": [[id, x, y, w, "label", kind], ...], "e": [[from, to, dashed], ...]}, ... }
```

### Module dict (exactly these keys)

- `id`: as assigned. `title`: <= 48 chars. `minutes`: 14 to 25. `fig`: the module id (a FIGS key you define).
- `lab`: only where assigned below (a lab id), otherwise leave the key out.
- `summary`: 1 to 2 sentences, <= 45 words.
- `briefing`: 4 to 6 paragraphs, together 450 to 800 words. Dense, specific, current (2024 to 2026 developments where they
  matter), names frameworks, people, standards, numbers with their source. Last paragraph = the senior take / where
  practitioners disagree / what changes with AI.
- `do`: 4 strings, `dont`: 4 strings (each <= 22 words, a habit; `dont` phrased as the mistake: "Treating ... as ...").
- `cases`: 1 to 3 case ids from the CASE LIST below that illustrate the module (may be empty list).
- `cards`: exactly 6 tuples `(question, answer, note)`: recall flashcards. Answer <= 35 words, note "" or a short source
  hint (<= 12 words). Mix definitions, numbers, "what would you do first", and named-framework recall.
- `calls`: exactly 3 tuples `(statement, is_green, why)`: "Green or red?" judgement calls. `statement` is a realistic
  thing a tester/lead says or does (first person or "The team ..."), <= 35 words. `is_green` True = a strong quality
  engineer would do this, False = a red flag. `why` <= 30 words. Each module needs at least one True and one False.
  Make them non-obvious (plausible red flags, counter-intuitive greens).
- `challenge`: `{"id": "ch-<module id>", "title": <= 32 chars, catchy, "fig": "<module id>", "situation": 60 to 120 words
  with concrete numbers and a fictional company, "ask": one sentence, "model": 110 to 220 words, the answer a Head of
  Quality would sign, "rubric": exactly 5 criteria (<= 14 words each, each checkable)}`.
- `sources`: 2 to 4 tuples `(label, url)`, real https URLs you opened, label says who/what/year.

The capstone has the same shape as a challenge but spans the whole program (situation 90 to 150 words, model 160 to 260).

### FIGS (line diagrams drawn in the page headers)

One per module (key = module id) and one per track (key = track id). Nodes on a 400 x 225 grid: `[id, x, y, w, label, kind]`,
every box is 26 px high, x >= 6, x + w <= 394, y between 10 and 190. Label fits: `len(label) * 6.3 + 12 <= w`
(so a 110-wide box holds about 15 characters). kind: `""` plain, `"b"` brand (the good move), `"a"` accent
(the bug, risk, gate), `"g"` ghost (context/data). 4 to 7 nodes, 3 to 7 edges `[from, to, 0|1]` (1 = dashed). Boxes
must not overlap (leave >= 10 px between them). Left-to-right or top-down flow reads best.

## Program and module ids (fixed; titles are suggestions you may sharpen)

| file | track id | code | order | title | modules (id: topic) |
|---|---|---|---|---|---|
| content_core.py | core | FND | 1 | Quality Foundations | core-toolkit: the whole testing toolkit in one sitting (levels, types, techniques: equivalence partitioning, boundary values, decision tables, state transition, pairwise; ISTQB vocabulary; the oracle problem; the senior critique) · core-risk: risk-based testing and choosing what to test first · core-explore: exploratory testing (charters, session-based test management, heuristics like SFDIPOT, tours, Rapid Software Testing) · core-bugs: bug advocacy (reports that get fixed, severity vs priority, triage, root cause, defect clustering) |
| content_automation.py | aut | AUT | 2 | Test Automation Engineering | aut-shape: pyramid, trophy, honeycomb and what to automate (ROI, maintenance cost) [lab: pyramid] · aut-ui: modern browser and API automation (Playwright, Cypress, Selenium 4/WebDriver BiDi, locators, auto-waiting, network mocking, visual tests) · aut-flaky: flaky tests (causes, Google's research, quarantine, retries that hide bugs, flake budgets) [lab: flaky] · aut-data: test data, environments and contracts (Testcontainers, ephemeral environments, contract testing with Pact, service virtualization, synthetic data and privacy) |
| content_aitesting.py | aia | AIA | 3 | AI-Assisted Testing | aia-gen: LLMs writing tests (Copilot/Cursor/Claude-style test generation, Meta's TestGen-LLM and mutation-guided generation, why coverage is a weak judge, mutation testing as the judge) [lab: mutant] · aia-agents: agentic testing (Playwright MCP, browser/computer-use agents, autonomous exploratory agents; where they help and fail; cost and determinism) · aia-heal: self-healing locators and AI visual testing (how they work, the risk of healing over real bugs, review queues) · aia-review: verifying AI-written code (the verification bottleneck, DORA 2024/2025 AI findings, METR 2025 developer study, security of AI-generated code, slopsquatting / package hallucination) |
| content_llm.py | llm | LLM | 4 | Testing LLM and AI Products | llm-evals: evals for LLM products (error analysis first, golden sets, code vs model vs human graders, regression evals in CI; Hamel Husain, Anthropic/OpenAI eval guidance) [lab: evals] · llm-judge: LLM-as-a-judge (calibration against human labels, position/verbosity/self-preference bias, pairwise vs pointwise, agreement statistics) · llm-rag: testing RAG and agents (retrieval metrics, faithfulness/groundedness, tool-call and trajectory checks, pass@k vs pass^k, tau-bench, sandboxing agents) · llm-redteam: red teaming and prompt injection (OWASP Top 10 for LLM Applications 2025, direct and indirect injection, data exfiltration, jailbreaks, tools like garak, PyRIT, promptfoo) |
| content_delivery.py | ops | OPS | 5 | Quality in Delivery and Production | ops-ci: CI that tests fast (test impact analysis, sharding, merge queues, quality gates, keeping the pipeline under 10 minutes) · ops-release: progressive delivery (feature flags, canaries, staged rollouts, dark launches, automatic rollback; the CrowdStrike lesson) · ops-observe: testing in production (observability, SLOs and error budgets, synthetic monitoring, real-user monitoring) · ops-chaos: chaos and resilience engineering (principles of chaos, game days, fault injection, steady-state hypotheses) |
| content_nfr.py | nfr | NFR | 6 | Performance, Security and Accessibility | nfr-perf: performance testing (load, stress, soak, spike; percentiles not averages; coordinated omission; k6, Gatling, JMeter, Locust) · nfr-sec: security testing (OWASP Top 10, ASVS, SAST/DAST/SCA, SBOMs, supply-chain attacks like xz utils, threat modeling for testers) · nfr-a11y: accessibility testing (WCAG 2.2, European Accessibility Act from June 2025, what automated tools catch vs miss, screen reader and keyboard testing) · nfr-mobile: mobile, compatibility and localization testing (device clouds, OS fragmentation, network conditions, i18n/l10n, pseudo-localization) |
| content_leadership.py | lead | LED | 7 | Quality Leadership | lead-strategy: test strategy and whole-team quality (holistic testing, quality attributes ISO/IEC 25010, shift-left and shift-right, writing a one-page test strategy) · lead-metrics: metrics that matter (DORA metrics incl. rework rate, defect escape rate, MTTR, why test counts and coverage targets mislead, Goodhart) [lab: census] · lead-org: building the quality org (embedded vs central QA, quality engineering and quality coaching, SDET roles, hiring, career ladders, the "no QA team" debate) · lead-ai: leading quality through the AI shift (business cases, tool evaluation, AI usage policy for testers, skills to grow, what not to automate) |
| content_regulated.py | reg | REG | 8 | High-Stakes and Regulated Quality | reg-safety: safety-critical software (DO-178C, IEC 62304, ISO 26262, MC/DC coverage, independence of verification) · reg-aiact: testing AI under regulation (EU AI Act obligations and dates as of Nov 2026 incl. the Digital Omnibus delay, NIST AI RMF, ISO/IEC 42001, ISO/IEC 29119 incl. the AI testing part) · reg-validation: computer system validation (GAMP 5 second edition, FDA Computer Software Assurance guidance, 21 CFR Part 11, audit trails, critical thinking over paperwork) · reg-incident: learning from failure (blameless postmortems, the limits of 5 whys, STAMP/CAST, incident reviews that change systems) |

Labs exist (do not write them, just reference by id): `pyramid` (suite shape vs runtime, cost and bugs caught),
`flaky` (flake rate vs suite pass rate, retries hiding real bugs), `mutant` (pick test inputs to kill mutants of a small
function), `evals` (how many eval cases you need to detect a regression), `census` (capture-recapture estimate of bugs
still hidden from two testers' overlapping finds).

## CASE LIST (ids for `cases`; written separately in content_cases.py)

crowdstrike (2024 Falcon channel file), knight (Knight Capital 2012), therac (Therac-25), ariane5 (Ariane 5 flight 501),
horizon (UK Post Office Horizon), mco (Mars Climate Orbiter units), aircanada (Air Canada chatbot ruling 2024),
chevy (Chevrolet dealer chatbot 2023), overviews (Google AI Overviews 2024), cloudflare19 (Cloudflare regex outage 2019),
s3 (AWS S3 us-east-1 2017), facebook21 (Facebook BGP outage 2021), tsb (TSB migration 2018), healthcaregov (2013 launch),
sonos (Sonos app 2024), xz (xz utils backdoor 2024), replit (Replit AI agent deleted a production database, 2025),
cursorbot (Cursor support bot invented a policy, 2025), tay (Microsoft Tay 2016), netflix (Chaos Monkey and the Simian
Army, exemplary), googleflaky (Google's flaky-test research and testing culture, exemplary), dpd (DPD chatbot 2024),
mycity (NYC MyCity chatbot 2024), rogers (Rogers outage 2022).

## Check your work

`python -I tools/content_check.py content_<name>` (from the app folder) must print `OK`. Fix everything it reports.

## Case files: `server_code/content_cases.py`

```python
CASES = [
    {"id": "crowdstrike", "company": "CrowdStrike", "year": "2024", "role": "Release safety", "tone": "cautionary",
     "title": "<= 40 chars", "summary": "<= 40 words",
     "story": ["2 to 4 paragraphs, 60 to 120 words each: what happened, the testing/quality gap, the consequences, with dates and numbers from sources"],
     "lesson": "<= 40 words: the quality lesson for testers and leads",
     "sources": [("label", "https://...")]},   # 1 to 3 real sources
]
CASE_BY_ID = {c["id"]: c for c in CASES}
```
`role` is the quality area the case teaches (a short tag: "Release safety", "AI evals", "Prompt injection",
"Integration testing", "Data migration", "Requirements", "Resilience", "Supply chain", ...). tone: exemplary | cautionary | mixed.
All 24 ids of the CASE LIST, in any order.

## The Library: `server_code/content_library.py`

```python
KINDS = {"guide": "Article", "paper": "Paper", "course": "Course", "book": "Book", "video": "Talk / podcast",
         "tool": "Tool", "standard": "Standard / law"}
RESOURCES = [
    # (id, title, by, kind, cost, url, tracks, why)
    ("lessons", "Lessons Learned in Software Testing", "Cem Kaner, James Bach, Bret Pettichord (Wiley, 2001)", "book", "paid",
     "https://...", ["start", "core"], "<= 25 words: why it is worth the time"),
]
def public(r):
    return {"id": r[0], "title": r[1], "by": r[2], "kind": r[3], "kind_label": KINDS[r[3]], "cost": r[4], "url": r[5],
            "tracks": [t for t in r[6] if t != "start"], "start": "start" in r[6], "why": r[7]}
```
80 to 100 resources; every program id (core aut aia llm ops nfr lead reg) in at least 8; about 12 marked "start".
Link only official pages (publisher, author, journal, official docs, GitHub repo of a tool). Open every URL to confirm it works.

## Expansion round (2026-11-28): worked examples, a 4th call, two new programs

Every module (old and new) now also has:

- `calls`: exactly **4** tuples (was 3), still at least one True and one False.
- `example`: the worked example, shown under the briefing as numbered steps:
  `{"title": "8 to 60 chars", "setup": "30 to 80 words: a concrete situation with real-looking numbers (fictional
  company)", "steps": ["4 to 6 strings, 12 to 50 words each, no '1.' or 'Step' prefix: what you do and the numbers
  you get at that step"], "result": "20 to 55 words: the outcome and the one lesson to keep"}`. Do the actual work in
  the steps (compute the boundaries, size the sample, write the assertion, rank the risks); don't just describe it.
  Different from the module's challenge: the example shows the move, the challenge asks the learner to make it.

New programs (same rules as the others):

| file | track id | code | order | title | modules (id: topic) |
|---|---|---|---|---|---|
| content_data.py | dat | DAT | 9 | Data and ML Model Quality | dat-pipeline: testing data pipelines and ETL (data quality dimensions, dbt tests, Great Expectations, Soda, data contracts, schema drift, reconciliation, freshness and volume checks) · dat-model: testing ML models, not only LLMs (offline metrics vs product metrics, slice-based evaluation, data leakage, Google's ML Test Score, CheckList behavioral tests, metamorphic tests for ML) · dat-drift: ML in production (data and concept drift, training-serving skew, shadow and canary model releases, monitoring, hidden technical debt in ML systems) · dat-fair: fairness and robustness testing (bias metrics and their trade-offs, Gender Shades, NIST FRVT demographic effects, adversarial robustness, model cards and datasheets) |
| content_systems.py | sys | SYS | 10 | Testing Specialist Systems | sys-api: API testing in depth (REST, GraphQL, gRPC, OpenAPI schema checks, idempotency, pagination, auth, OWASP API Security Top 10 2023, schema-driven tools like Schemathesis) · sys-fuzz: property-based testing, fuzzing and metamorphic testing (QuickCheck, Hypothesis, coverage-guided fuzzing with libFuzzer and AFL++, OSS-Fuzz, shrinking, invariants) · sys-embedded: embedded and IoT testing (MIL, SIL, HIL, simulators, timing and concurrency, static analysis and MISRA, OTA updates) · sys-games: game testing (functional QA vs playtesting, platform certification, soak and compatibility, automation in Unity and Unreal, live-service and economy testing) |

New case ids: zillow (Zillow Offers 2021), phe (Public Health England Excel row limit 2020), toyota (Toyota unintended
acceleration and the 2013 Bookout trial), cyberpunk (Cyberpunk 2077 launch 2020), heartbleed (OpenSSL Heartbleed 2014).
