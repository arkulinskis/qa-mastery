---
name: qamastery
description: Context, workflow and recipes for QA Mastery (folder qa-mastery), the user's Anvil app built as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels). QA Mastery is a free, deeply researched software-testing and QA training and certification site for the AI era (10 programs, worked examples, drills, green-or-red calls, labs, case files, the Bug Sense Check, the Bug Report Clinic, Interview Day, exams, verifiable certificates). Load this before any feature request, bug fix, restyle, content change or deploy for this app.
---

# QA Mastery: working on the app

**What it is:** free training + certification for software testers and quality engineers in the AI era. The user's
brief (2026-11-27): "Research everything there is to know about QA in the modern AI era, and create a course just like
we did with c-suite, caf learning, ai and so on. Theme is green bugs, be creative and assume things." Foundations module
1 (`core-toolkit`) holds every testing basic with the senior critique; the other 39 modules are advanced and current
(programs 9 Data and ML Model Quality and 10 Testing Specialist Systems added 2026-11-28).
Core loop per module: read a sourced briefing and its worked example -> drill (recall cards + "Green or red?" judgement calls, Leitner boxes)
-> challenge with a rubric -> module complete; a program's final exam issues a `QAM-...` certificate; Foundations + 4
specialist certificates = Quality Architect (track id "fellow", code QAR). Around it: 5 in-browser labs, the Library,
29 case files, the Bug Sense Check, the Bug Report Clinic, Interview Day, study plans. The engine was ported from
Product Expert (productexpert); content, look, hero, labs, clinic rules, cases and Library are new.

**Where it lives:**
- Folder `C:\Users\arkvi\Documents\CLAUDE\qa-mastery\` = the git clone of **github.com/arkulinskis/qa-mastery**,
  branch `master`. "git" layout: the folder *is* the Anvil app. Anvil pulls master; pushing is the deploy. Live:
  https://qamastery.yourupskill.com (Anvil editor https://anvil.works/build/apps/YBCIPAHCLH6YX6RK).
- Made from `C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\template-forms` (native Anvil Forms, Nov 2026).
- **README.md** lists every feature. Keep it up to date.

**What the user wants:** "Field Lab" with a green-bug soul (assumed 2026-11-27 from "theme is green bugs"): pale
leaf-grey paper #F1F6F1, forest ink #13201A, beetle green #14794A (actions, progress, a caught bug), bug red #D2452F
(a found bug, a failing check: the one accent; as text #A53220); dark #0C1510 with green #5FD38D and red #FF8A6E.
Bricolage Grotesque headings, Figtree body, JetBrains Mono only for test output, codes and numbers. 12px radius, soft
shadows, thin-line diagrams (PX.fig). The landing's one authored moment is the specimen tray (Components/BugBoard,
PX.bugboard): twelve bug species turning from red to green as a test run catches them. The app icon and the certificate
seal are a white beetle with a green check (PX.beetle, PX.seal). Loader preset "scan". Free for now. Facts must be
source-checked (same rule as Marguru and AI Expert). Claude assumes details and builds; Claude deploys. Mobile-first
(390 px). Light and dark.

## Workflow for any change

1. `git pull --ff-only` (Anvil commits "Edited ..." when the user changes something in the IDE; read those commits).
2. Edit: a page's template and Python side by side (`client_code/Pages/X/form_template.html` + `__init__.py`).
3. `python tools/check.py` (no -I) -> **ALL CHECKS PASSED**: Anvil's validator (`anvil validate`, type-checks every
   template and Python file against Anvil's API), JS syntax, asset hashes (`tools/assets.py`), server tests.
   Needs the Anvil CLI once: `npm install -g @anvil-works/anvil-cli`.
4. `python -I tools/ui_test.py` (Docker Desktop running) -> **ALL UI TESTS PASSED**: the folder runs as-is in the
   open-source Anvil App Server (container `qamastery-dev`) and headless Chrome walks tools/ui/flow.js, phone.js
   (true 390 px, no sideways scroll), admin.js and a11y.js (axe-core WCAG 2.2 AA on every page, light + dark, plus
   keyboard checks). Client edits show on reload; server edits need `--restart`. `--only a11y.js` runs one script.
   `--shots DIR` = screenshots of every page, desktop + phone, light + dark, guest + member: Read them.
5. Commit only your files as arkulinskis with the Co-Authored-By line; `git push origin master`.
   New tables/columns: tell the user to accept the **Schema Mismatch** alert ("The schema of the source code is correct").

## Architecture

```
anvil.yaml                 startup: module `startup`; db_schema; services; head_html (fonts, Prepsto, theme assets with ?v=)
client_code/
  startup.py               get_me, Privacy & Terms kit, router.start()
  router.py                PAGES (who may open each page), NAV (main menu), _form (page -> Form), go/href/replace
  state.py                 me(), call() (expected {"ok": False} -> toast + None), toast(), store, set_attr, dates
  auth.py                  sign in / up / reset / Continue with Google / sign out
  legal.py                 Privacy & Terms (installed from APP_MAKER/legal-kit; don't edit here)
  Layouts/Shell            header + account menu + footer + phone tab bar; slot "content"; refresh(page)
  Pages/                   Landing, Auth, Home (EXAMPLE), Profile, Admin (overview, feedback, users, demo data)
  Components/              custom components (Initials = the example); wrap any JS engine here
  Items/                   RepeatingPanel item templates: NavLink, ItemCard (EXAMPLE), FeedbackRow, UserRow
  Dialogs/                 dialog Forms for alert(): AddItem (EXAMPLE)
server_code/               common.py (C.*), Accounts, Admin, DemoData, Feedback, ExampleItems (EXAMPLE), SchemaCheck
theme/assets/              app.css (tokens + pages + the role layer), icons.css (generated), app-kit.js, theme.css
                           (loading spinner), icon.svg + PNGs (tools/make_icons.py)
tools/                     check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```

## How things are done here

- **Page** = `client_code/Pages/X/` with `<anvil-form layout="QA_Mastery.Layouts.Shell"><anvil-block slot="content">`
  and `class X(XTemplate)` taking `args=()` (the URL parts after `#x/`). Register it in router.py: `PAGES`, `_form`,
  and `NAV` if it belongs in the menu (max 4). Add its address to tools/ui/phone.js and its journey to flow.js.
- **The layout is reused between pages** (open_form keeps the Shell when the layout matches): anything in the Shell
  that depends on the user or the page goes in `Shell.refresh(page)`.
- **Navigation** = plain `<a href="#page">`; in code `router.go("page", arg)`; build links with `router.href`.
- **Static copy** = plain HTML in the template. **Text that changes** = a `Label` (role for the look).
- **Actions** = Anvil `Button` + `@handle("name", "click")`, roles `["btn", "btn-primary", "ic-plus"]`. Button roles
  are aliases of `.ui-btn` in app.css: `btn-primary`, `btn-ghost`, `btn-danger` + `btn-solid`, `btn-sm`, `btn-lg`,
  `btn-icon`, `btn-block`. Icons: role `ic-<name>` on Buttons/Links, `<i class="ic ic-<name>">` in HTML
  (names in app-kit.js `UI.ICONS`; add one there and run tools/build_icons.py).
- **Inputs** = TextBox / TextArea / DropDown / CheckBox (styled by app.css through `.ui input`, `.ui textarea`).
  Read `.text` / `.selected_value` / `.checked`; `pressed_enter` for Enter.
- **Plain HTML that changes** = `anvil:name="x"`, then `self.x.visible`, `self.x.classes["on"] = ...`,
  `self.x.style[...]`; attributes with `state.set_attr(self.x, "href", ...)`. Native clicks:
  `anvil:on-dom:click="self.x_click"` + `def x_click(self, event)`.
- **Lists** = `RepeatingPanel` + an `Items/` Form; never build repeated HTML strings. Bind fields in the item template
  (`bind:text="self.item['title']"`). Grid/flex CSS goes on the panel's items container: `.anvil-role-<role> > div`.
  Item -> page: `self.parent.raise_event("x-something", ...)` + `panel.add_event_handler("x-something", ...)`.
  Role `contents` lets a panel's items join the surrounding grid.
- **Dialogs** = a Form in `Dialogs/`, `alert(Form(...), buttons=[], role="app-dialog")`; it closes itself with
  `self.raise_event("x-close-alert", value=...)`. Yes/no: `confirm(text, title=..., buttons=[("Cancel", False), ("Delete", True)])`.
- **Toasts** = `state.toast(msg, "ok" | "error")` (Anvil Notification with roles).
- **Server calls** = `state.call("fn", ...)` for normal flows (expected `{"ok": False, "error"}` -> toast, returns None);
  a page that shows a friendly state instead (not found, private) calls `anvil.server.call` and checks `ok` itself.
  Server functions: `@anvil.server.callable(require_user=True)`, `C.require_user()` / `C.require_admin()`, ownership
  checks, return plain dicts (`C.ok(...)` / `C.fail("...")`), never other people's emails. Tables are `client: none`.
- **JavaScript** only for engines Python is too slow for (canvas, SVG drawing, WebGL, audio, maps, PDF): put it in
  `theme/assets/<name>.js`, load it in head_html (then `python tools/assets.py`), wrap it in one Python module
  (`from anvil.js import window`) and/or a `Components/` custom component. Little Hero Books is the worked example.

- **Accessibility (WCAG 2.2 AA, the legal bar; 2026-11-04)**: tools/ui/a11y.js runs axe-core on every page (light +
  dark, guest + member) and fails on serious problems; add new pages to its PUBLIC/MEMBER lists. The rules:
  - Text colours reach 4.5:1 on every surface: check new tokens (`--c-faint`, `--c-accent` used as text, status
    colours on their `-soft` fills). Text on good/bad/warn fills is `var(--c-on-status)` (white light, ink dark).
  - Every field has a name: wrap it in `<label class="ui-field"><span>Caption</span>...</label>`, or
    `state.set_control_attr(box, "aria-label", "...")` when the caption isn't a label (set it AFTER `.items` on a
    DropDown: Anvil rebuilds the select). Name/email/phone/password get `autocomplete` (set_control_attr).
  - The page's title Label is a heading: `state.heading(label, 1)` (one per page; Labels render as divs).
  - Toggle buttons say they're on: `.ui-seg` buttons get aria-pressed from the "on" class automatically (app-kit.js);
    elsewhere `state.set_control_attr(btn, "aria-pressed", ...)`. Never `role="tablist"` without real tabs.
  - Messages that appear are read out: roles msg-error/msg-note get role alert/status automatically; other changing
    Labels: `state.live(label)`. Hidden text just for screen readers: Label role `sr`.
  - When a click redraws a RepeatingPanel, keep the keyboard's place: give the item's button a `data-key` and call
    `state.refocus(panel, key)` after the event (PlanPlate's Items/Chip). Buttons have no `.focus()`: `state.focus(btn)`.
  - Images: content images get real alt text (photos: their caption); decorative ones `alt=""`; a Button icon image
    is set to alt="" automatically. Hidden anti-spam fields: `tabindex=-1`, `autocomplete=off`.

- **Design kit (2026-11-05)**: `APP_MAKER/design/README.md` is the bar for every visual change (craft floor, the
  "AI-made" tells, motion rules, worst-case data). app.css carries its CSS between `design-kit:start/end` (easing and
  duration tokens, browser surfaces, text wrapping, press feedback, gentle reduced motion): every transition uses
  `--ease-*` / `--dur-*`, no `ease-in`, no `transition: all`, no eyebrow labels, no gradient text. Checks:
  `python -I APP_MAKER/tools/design_check.py qamastery` (source; check.py prints its summary) and tools/ui/design.js
  (rendered, desktop + phone, inside ui_test.py; add new pages to its PUBLIC/MEMBER). Deliberate exceptions:
  `design-ok: <rule>` comment on the line.

## App recipes

- **Content** lives in server_code/content_<program>.py: `PACK = {"track", "modules" (4), "capstone"}` and `FIGS`
  (one diagram per module id and per track id). Module shape: id, title, minutes, fig (= module id), lab (optional),
  summary, briefing[], do[4], dont[4], example{title, setup, steps[4 to 6], result} (the worked example, rendered by
  Pages/Module + Items/ExStep), cases[], cards[(q, a, note)] (6), calls[(statement, is_green, why)] (exactly 4,
  at least one of each; True = a strong quality engineer would do this), challenge{id, title, fig, situation, ask, model,
  rubric[5]}, sources[]. Program ids: core, aut, aia, llm, ops, nfr, lead, reg, dat (content_data.py), sys (content_systems.py).
  Totals (2026-11-28): 10 programs, 40 modules, 40 worked examples, 400 drill items, 50 challenges, 29 cases, 120
  Library resources. Changing a count: also the landing facts (Pages/Landing), seo/apps/qamastery.json (then
  `python seo/seo.py build qamastery` in APP_MAKER and copy head + seo_routes), README and test_server.py. The brief for writers is
  tools/CONTENT_BRIEF.md; `python -I tools/content_check.py` checks every file (counts, word ranges, ids, case ids, labs,
  figure geometry, no em/en dashes or curly quotes, no buzzwords). After a FIGS change: `python -I tools/build_figs.py`
  (writes theme/assets/qa-figs.js, which px-kit.js merges into its FIGS) and `python tools/assets.py`.
- **Senior bar**: basics belong only in `core-toolkit`. Challenges use concrete numbers and a model answer a Head of
  Quality would sign. Regulatory content (EU AI Act, Digital Omnibus, IEC 62304 edition 2, FDA CSA) is "as of
  November 2026": re-check before reusing.
- **Case files**: content_cases.py (role = quality area tag; tone exemplary/cautionary/mixed). Keep claims modest and
  sourced; say "reported" where sources differ.
- **Library**: content_library.py tuples (id, title, by, kind, cost, url, tracks incl. "start", why) + `RES_BY_ID`.
  Plan.WARMUP points at library ids. Link originals only.
- **Labs**: Labs.LABS (server list) + theme/assets/px-labs.js (`PX.lab(el, id, onDone)`); pure maths in `PX.labTest`
  (test in Node: `global.window={}; require('./theme/assets/px-labs.js')`). pyramid: the start (200/50/150) fails,
  1500/300/60 passes (36 of 40, 8 min, 0.9 flaky runs/day). flaky: 400 tests at 0.5% = 13% green; quarantine + fix
  waits, no retries = 97% green with the real bug visible (30%); any retry hides it. mutant: tests (50 home express),
  (49.5 home), (60 abroad express) kill all 8. evals: 86 vs 81% needs about 870 cases for 80% power at 5%.
  census: hard-coded releases (48, 31, 120 bugs). A new lab: add both, a module `lab` field, the name in
  Pages/Module (lab_text), the flow/a11y/design/phone entries and the --shots list.
- **Diagrams**: `PX.fig(name)`: content FIGS (module and program ids) + generic ones in px-kit.js (director, judgement,
  strategy, influence, metrics, casefile, library, studio, riskplan and the five lab names). TRACK_FIG in
  client_code/px.py maps programs to their own ids.
- **Plans**: Plan.py (BACKGROUNDS new/tester/sdet/dev/lead, GOALS ai/automation/lead/interview, ORDER per goal, WARMUP
  per background); stored on users.plan.
- **Quality Architect rule**: Curriculum.FELLOW_NEED (4) + Exams.maybe_fellow. Ranks: Learning.RANKS (Bug Spotter ->
  Head of Quality).
- **Bug Sense Check** (#check): server_code/Check.py (ITEM_IDS = 16 call items, one green and one red per core program (the first eight; the radar shows only those);
  BANDS), Pages/Check, Components/Radar, table `checks`. Answers are recorded server-side before the verdict shows;
  changing ITEM_IDS changes what old codes mean: append, don't reorder.
- **Bug Report Clinic** (#studio): rules in client_code/redpen.py (pure Python, no re: Skulpt-safe; the server imports it
  too, and test_server.py copies it into the mock app). Kinds: "bug" (DOC_FIELDS title, steps, expected, actual,
  environment, impact, evidence) and "plan" (PLAN_COLS deep / light / accept with Items/RiskCard: risk, test, why,
  signal). Studio.BRIEFS = practice briefs with their own title + situation + module (checkout, agent, payday): the
  `start` drafts must grade D and the models A or B (tested). "My own" never calls the server.
- **Bug Hunt** (#hunt): client_code/bench.py = the four apps as pure Python (Skulpt-safe: no f-strings, no re), run by the browser
  AND the server: `run(app, bugs, steps)`, `seen(app, state)`. A bug is a code (k1, r1, w1, h1) that bench.py checks; its title,
  proof steps, severity, rule and module are in server_code/hunt_answers.py (server only). server_code/Hunt.py judges by replaying
  with and without each bug; `shortest` drops steps singly, then in pairs. A new bug needs: the branch in bench.py, an ANSWERS
  entry with proof steps, green team tests with the bug in, and `python tools/testing/test_hunt.py` (every bug of hundreds of builds must be
  provable). Never renumber codes or change `planted`: saved hunts are worked out again from build numbers. Fern's lines are
  scripted; say so. tools/ui/hunt.js plays one hunt through.
- **First ten tests** (#tests): client_code/testscript.py (grammar, runner, `judge`, `playwright`) is shared by browser and server like bench.py;
  LESSONS with one model answer each are in server_code/FirstTests.py. No lesson bug may be in build 1 of a hunt. A bench.py label is part of
  the language: renaming a button or a value breaks saved tests.
- **Classroom** (#class): server_code/Classroom.py. A round is a build number from Hunt.CLASS_BASE (100000) up; only the class, or somebody who
  already has a hunt on it, may open it (`may_play`). `line()` and `findings()` are all an instructor sees, and the learner's own page is
  made by the same two: anything new that is shared goes there and into SEES in Pages/Classroom. Never delete a hunt in a reset.
- **Tester profile** (#tester): server_code/Tester.py `card()` makes both the preview and the public page. Off, deleted and unknown give the
  same answer. Class builds are left out.
- **On the device only**: client_code/flakydoctor.py (#flaky; server_code/FlakyPage.py prints the same rules at /flaky-test-doctor and adds the
  address to the sitemap) and client_code/careerwords.py (#translate). Never send what people paste there. No f-strings, no re.
- **Release planner** (#release): server_code/Release.py; the worked minutes of a scenario must add up to 120 (tested).
- **Saving at the same moment**: `C.lock(me)` first in an `@tables.in_transaction` function; Hunt.py merges two copies of a hunt (`merge`).
- **The sieve** (Components/Sieve, theme/assets/qx-nd.js): 3D nets for the landing budget, the Suite shape lab, Home and the debrief. It
  only draws numbers it is given; every use has the same numbers in text beside it.
- **Model answers stay on the server** until something is written: `reveal_challenge` / `reveal_exam`; public data carries only the
  number of criteria. Holder and member names come from a typed name (`common.typed_name`), never from the email address.
- **Interview Day** (#loop): server_code/Loops.py (ROUNDS strategy / technical / release / exec; LOOPS scaleup,
  aistartup, enterprise with fictional personas and pools of module challenges).
- **Feedback**: Prepsto link `74jgzfe` (made 2026-11-27; kinds listed Bug first), in anvil.yaml, state.py, Shell and
  Library; listed in APP_MAKER/prepsto-links.json.

## Recipes

- **Lifetime ($39) paid feature:** client handler starts with `if not lifetime.gate("<feature>"): return` (`from ... import lifetime`); the server function checks `if not Lifetime.unlocked(me): return C.fail(Lifetime.LOCKED_MESSAGE)` (`from . import Lifetime`); add it to `PAID` in `server_code/lifetime_config.py`. Gate off (no `stripe_secret_key`) = everything free, so show prices or locks only when `lifetime.gate_on()`.
- **New table or column:** `db_schema` in anvil.yaml (same shape as the existing tables, `client: none`), then add it
  to server tests. Deploy, then the Schema Mismatch step. Personal data -> the legal kit (below).
- **New server function:** in a server module + tests in tools/testing/test_server.py (happy path, bad input,
  someone not allowed; public ones in `PUBLIC`).
- **Demo content:** DemoData.py (`is_demo=True`, `DEMO_TABLES`, children first).
- **Restyle:** tokens at the top of app.css (light and dark blocks), fonts in head_html, the spinner in theme.css
  (`python -I APP_MAKER/tools/loaders.py apply qamastery <preset>`), `LEGAL_THEME` in startup.py.
- **Icon:** edit theme/assets/icon.svg, `python -I tools/make_icons.py`, then `python tools/assets.py`.

## Gotchas

- The local App Server (1.18) lags hosted Anvil: no `HtmlComponent.attrs` (use state.set_attr), `Notification(role=)`
  raises (state.toast falls back), notifications are `.anvil-alert[data-notify]`, components are wrapped in
  `<anvil-dropzone>` (app.css: `display: contents`). app.css styles both. Test on hosted Anvil too for big changes.
- Anvil's alert() without `large=True` is a 300 px modal: our role `app-dialog` widens it.
- Headless Chrome: Anvil's service worker breaks reused profiles (drive.mjs bypasses it); phone width needs device
  emulation (`MOBILE=390,844`), windows can't go below ~500 px.
- `require_secure_passwords` rejects leaked passwords: tests use random ones.
- Heredocs in the Bash tool mangle quotes: write files with the Write tool.
- A script's `el.focus()` doesn't always match `:focus-visible`, so tests check focus rings through the CSS rules,
  not computed styles. Never put `outline: none` on `input:focus` without `:not([type=checkbox]):not([type=radio])`.
- Never write Anvil's theme-colour token pattern (percent, `color:`, name, percent) in theme.css.

## Privacy & Terms (legal kit)

From `C:/Users/arkvi/Documents/CLAUDE/APP_MAKER/legal-kit`: change `apps/qamastery.json`, then there
`python -I build.py qamastery && python -I install.py qamastery` (writes theme/assets/legal-kit.js,
client_code/legal.py, server_code/legal_server.py and the head_html tag), then `python tools/assets.py` and deploy.
Sign-up keeps the tick box (`legal.consent_field()` in Pages/Auth). Feedback = Prepsto only ("Submit feedback").
- Client and server modules share ONE Python package: a server module can't have the same name as a client
  package or module (server `Items.py` + client `Items/` = "Cannot resolve imported module"). The template's example
  server module is `ExampleItems.py` for that reason.

## Recorded lessons
`#audio` (Pages/Audio) and the bar on lesson pages (Components/RecordingBar) play the course read aloud, from the private Cloudflare bucket `yourupskill-voice`.
The paywall (server_code/Recordings.py) is ALWAYS up, also before a Stripe key exists: only the free sample plays without a purchase. App Secret `voice_key`.
Shared files: edit them in APP_MAKER/new-dawn/kit/voice and run `voice_rollout.py apply`, not here. `recordings_data.py` is generated. After changing course text: course-voice/run.py, media/voice/voice_r2.py upload, `voice_rollout.py data`.
Test: `python tools/testing/test_recordings.py`.

## First principles
`#principles` (Pages/Principles) and the strip on lesson pages (Components/PrincipleStrip): the few principles of this field, the rule sold in place of each, a sorting drill, and which principle every lesson trains.
Texts: APP_MAKER/principles/content/qamastery.json, never `content_principles.py` (generated). Shared files: APP_MAKER/principles/kit. Every text there is also recorded, so after a change follow the steps at the top of APP_MAKER/principles/rollout.py.
A new lesson needs a line under `pages`. Test: `python tools/testing/test_principles.py`.
