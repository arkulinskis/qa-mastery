"""Case files: real, publicly reported software failures (and a few exemplary practices), with the quality lesson.

Facts were checked in Nov 2026 against the linked sources, primary sources first (official postmortems, regulator
orders, court decisions, inquiry reports). Where reports disagree, the text says "about" or "reported", or leaves
the detail out. tone: exemplary | cautionary | mixed. "role" is the quality area the case teaches (shown as a tag).
"""

CASES = [
    {
        "id": "crowdstrike", "company": "CrowdStrike", "year": "2024", "role": "Release safety", "tone": "cautionary",
        "title": "One content file, millions of crashes",
        "summary": "A routine Falcon content update with a field-count mismatch crashed Windows machines worldwide. It was live for 78 minutes and went to every eligible host at once.",
        "story": [
            "On 19 July 2024 at 04:09 UTC CrowdStrike pushed a Rapid Response Content update, Channel File 291, to its Falcon sensor on Windows. It was reverted at 05:27 UTC, but every online host running sensor 7.11 or later that received it in that window crashed with a blue screen and often stuck in a boot loop. Reporting put the number of affected Windows devices at more than 8 million; airlines, hospitals, banks and broadcasters were hit.",
            "CrowdStrike's root cause analysis (August 2024) found that a new IPC Template Type defined 21 input fields while the sensor code supplied only 20. Tests and earlier instances had used a wildcard for the 21st field, so the mismatch never surfaced. A bug in the Content Validator let the problematic instance through, and the Content Interpreter had no bounds check, so it read past the end of an array inside the kernel.",
            "The fixes read like a release-safety checklist: validate the field count at compile time, add bounds checks, test every field with non-wildcard values, add fuzzing and fault injection, and, above all, roll content out in stages with canaries and give customers control over when updates land. Sensor code went through a staged rollout (internal dogfooding, then early adopters); this content went to every eligible host at once.",
        ],
        "lesson": "Anything that changes behavior in production is code, whatever the team calls it. Test with realistic, non-wildcard inputs, fail safely on bad data, and never ship to the whole fleet at once.",
        "sources": [("CrowdStrike: Channel File 291 Root Cause Analysis (Aug 2024)", "https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf"),
                    ("CrowdStrike: Preliminary Post Incident Review (Jul 2024)", "https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/")],
    },
    {
        "id": "knight", "company": "Knight Capital", "year": "2012", "role": "Deployment", "tone": "cautionary",
        "title": "45 minutes, $460 million",
        "summary": "A partial deployment left dead trading code live on one of eight servers. A repurposed flag woke it up, and Knight lost over $460 million in 45 minutes.",
        "story": [
            "On 1 August 2012 Knight Capital's order router, SMARS, began handling a new NYSE retail liquidity program. The new code reused a flag that had once switched on Power Peg, a function Knight had stopped using in 2003 but never deleted. In 2005 a change had moved Power Peg's cumulative-quantity check without retesting the old code. A technician copied the new release to seven of the eight SMARS servers; nobody checked, and there was no written deployment procedure requiring a second person to review.",
            "When the market opened, orders carrying the repurposed flag reached the eighth server and triggered Power Peg, which sent child orders without counting fills. In about 45 minutes, 212 customer orders produced more than 4 million executions in 154 stocks and over 397 million shares. Before the open, an internal system had sent 97 emails mentioning 'Power Peg disabled'; they were not designed as alerts and nobody acted. While responding, staff removed the new code from the seven good servers, which made things worse.",
            "Knight lost more than $460 million and ran into net capital problems. In October 2013 the SEC fined it $12 million in the first case under the Market Access Rule, citing missing deployment controls, no review of unused code and no procedure to halt the system. The order notes that a written procedure requiring a simple double-check of the deployment could have caught the missed server, and that SMARS had no control comparing orders leaving it with orders coming in.",
        ],
        "lesson": "Delete dead code instead of repurposing its switches, verify every deployment target automatically, and treat odd log messages before go-live as signals. A kill switch and an incident runbook are part of the test plan.",
        "sources": [("SEC: Order in the Matter of Knight Capital Americas LLC, Release 34-70694 (Oct 2013)", "https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf"),
                    ("SEC press release 2013-222: Knight Capital charged (Oct 2013)", "https://www.sec.gov/newsroom/press-releases/2013-222")],
    },
    {
        "id": "therac", "company": "AECL (Therac-25)", "year": "1985-87", "role": "Safety-critical", "tone": "cautionary",
        "title": "When software replaced the interlocks",
        "summary": "A radiation therapy machine relied on software where earlier models had hardware interlocks. Race conditions and an overflowing counter caused six known massive overdoses between 1985 and 1987.",
        "story": [
            "Between June 1985 and January 1987, six known accidents involved massive radiation overdoses from the Therac-25, a linear accelerator built by Atomic Energy of Canada Limited (AECL). Several patients died. Earlier models, the Therac-6 and Therac-20, had independent hardware interlocks; the Therac-25 was designed for computer control from the start and relied far more on software for safety, reusing routines from the older machines.",
            "Nancy Leveson and Clark Turner's 1993 investigation describes two software flaws. In Tyler, Texas, an experienced operator who edited the treatment mode quickly, within about eight seconds while bending magnets were being set, could leave the machine in an inconsistent state; the screen showed the cryptic 'Malfunction 54'. In Yakima, Washington, a one-byte shared counter called Class3 could roll over to zero, silently skipping a safety check.",
            "AECL engineers repeatedly said overdoses were impossible and could not reproduce the problem. A hospital physicist did reproduce it by practicing the operator's fast keystrokes. The safety analysis had excluded software errors, partly on the assumption that extensive testing had removed them. Leveson and Turner warn against blaming a single bug: the accidents also involved poor error messages, weak incident reporting, overconfidence in software and a slow response to user reports.",
        ],
        "lesson": "Testing cannot be the only safety barrier. Reproduce user reports instead of dismissing them, test the fast and unusual paths real experts take, and never let reused code inherit trust it earned in a different system.",
        "sources": [("Leveson and Turner: An Investigation of the Therac-25 Accidents, IEEE Computer (1993), MIT reprint", "https://web.mit.edu/6.033/2004/wwwdocs/papers/Therac_1.html")],
    },
    {
        "id": "ariane5", "company": "ESA / Arianespace", "year": "1996", "role": "Reuse and integration", "tone": "cautionary",
        "title": "Ariane 5's inherited overflow",
        "summary": "Flight 501 broke up about 40 seconds after launch. Reused Ariane 4 software overflowed on Ariane 5's faster trajectory, and no test used the new trajectory data.",
        "story": [
            "On 4 June 1996 the first Ariane 5 veered off course about 40 seconds into flight, broke up and was destroyed. The inquiry board chaired by Jacques-Louis Lions found that both inertial reference systems failed almost at once. A conversion from a 64-bit floating-point number to a 16-bit signed integer, for a horizontal bias value, overflowed and raised an unhandled exception that shut the units down.",
            "The software came from Ariane 4, where that value could never get so large. Ariane 5's early trajectory produced much higher horizontal velocity. Worse, the alignment function that did the conversion served no purpose after lift-off; it was kept running for commonality with Ariane 4. Some conversions were left unprotected to stay within a processor workload target. The board noted that the decision to protect some variables but not others was taken jointly by project partners at several contractual levels.",
            "The board's conclusion is a testing lesson: the reviews and tests 'did not include adequate analysis and testing of the inertial reference system or of the complete flight control system'. The Ariane 5 trajectory data had not been included in the unit's requirements, so no test ever fed it in. The board asked for realistic closed-loop system tests and a review of all reused software.",
        ],
        "lesson": "Reused code needs re-verification against the new context's inputs and ranges. Test the integrated system with realistic data, and question code that runs when it no longer needs to.",
        "sources": [("ESA: Ariane 501, Presentation of Inquiry Board report (Jul 1996)", "https://www.esa.int/Newsroom/Press_Releases/Ariane_501_-_Presentation_of_Inquiry_Board_report")],
    },
    {
        "id": "horizon", "company": "Post Office / Fujitsu", "year": "1999-2025", "role": "Trusting the system", "tone": "cautionary",
        "title": "The Horizon scandal",
        "summary": "Hundreds of subpostmasters were prosecuted on the strength of Horizon accounting data. A court later found the system had bugs that could cause shortfalls; Parliament quashed the convictions in 2024.",
        "story": [
            "From 1999 the UK Post Office used Horizon, an accounting system built by ICL, later Fujitsu, in its branches. When Horizon showed shortfalls, subpostmasters were made to repay them, and hundreds were prosecuted for theft, fraud and false accounting, many convicted and some imprisoned. The Post Office maintained that the system was robust. Prosecutions were often brought by the Post Office itself, with Horizon data as the core evidence.",
            "In December 2019, in the Horizon Issues judgment (Bates v Post Office, No 6), Mr Justice Fraser found that Horizon was not robust in this regard: it contained high levels of bugs, errors and defects that created discrepancies in branch accounts, and Fujitsu could access branch data remotely. The judge recorded that Fujitsu witnesses eventually accepted that branch data could be changed remotely without the subpostmaster's knowledge or permission. Evidence of known defects had existed for years.",
            "On 24 May 2024 the Post Office (Horizon System) Offences Act quashed qualifying convictions in England, Wales and Northern Ireland. The statutory inquiry chaired by Sir Wyn Williams published Volume 1 of its final report on 8 July 2025, describing the human impact as 'disastrous'; it examined how Horizon was tested and rolled out and what executives knew. By then it had held 226 days of hearings and heard oral evidence from 298 witnesses.",
        ],
        "lesson": "System output is evidence only when the system's known defects are disclosed. Bug databases and test findings are records people may one day depend on; testers and leads must escalate defects that affect money or liberty.",
        "sources": [("Courts and Tribunals Judiciary: Bates v Post Office, Judgment No 6 Horizon Issues (Dec 2019)", "https://www.judiciary.uk/judgments/bates-others-v-post-office/"),
                    ("Post Office Horizon IT Inquiry: Volume 1 of the final report (Jul 2025)", "https://www.postofficehorizoninquiry.org.uk/inq00002037-volume-1-post-office-horizon-it-inquirys-final-report"),
                    ("GOV.UK: Post Office (Horizon) convictions quashed (May 2024)", "https://www.gov.uk/government/news/post-office-horizon-convictions-quashed")],
    },
    {
        "id": "mco", "company": "NASA / Lockheed Martin", "year": "1999", "role": "Interface contracts", "tone": "cautionary",
        "title": "Pound-seconds vs newton-seconds",
        "summary": "Mars Climate Orbiter was lost because ground software produced thruster data in imperial units while navigation expected metric. The interface spec was clear; nobody tested against it.",
        "story": [
            "Mars Climate Orbiter launched in December 1998 and was lost on 23 September 1999 during Mars orbit insertion. Navigation estimates afterwards put its closest approach at about 57 km, far below the 80 km the craft could survive. The Mishap Investigation Board's Phase I report (10 November 1999) traced the root cause to ground software called SM_FORCES. Its findings also had to protect the sister mission, Mars Polar Lander, due at Mars that December.",
            "SM_FORCES wrote thruster impulse data into a file in pound-force seconds, but the Software Interface Specification required newton-seconds. The navigation team's software read the numbers as metric, so the small forces were underestimated by a factor of 4.45 for months. Working-level staff had noticed trajectory discrepancies during the cruise, but concerns were not escalated with clear end-to-end ownership. Among the contributing causes the board listed was that the verification and validation process did not adequately address the ground software, along with poor communication between project elements and thin navigation staffing.",
        ],
        "lesson": "Every interface is a contract worth an automated check, including units and formats. Test data flows end to end across team boundaries, and give someone ownership of anomalies that do not fit any single team.",
        "sources": [("NASA: Mars Climate Orbiter Mishap Investigation Board Phase I Report (Nov 1999)", "https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf"),
                    ("NASA Lessons Learned 0641: MCO mishap", "https://llis.nasa.gov/lesson/641")],
    },
    {
        "id": "aircanada", "company": "Air Canada", "year": "2024", "role": "AI liability", "tone": "cautionary",
        "title": "The chatbot is part of the website",
        "summary": "Air Canada's chatbot invented a retroactive bereavement fare policy. A tribunal rejected the airline's argument that the bot was responsible for itself and ordered it to pay.",
        "story": [
            "In November 2022, after their grandmother died, Jake Moffatt asked Air Canada's website chatbot about bereavement fares. It said Moffatt could book now and apply for the reduced rate within 90 days of the ticket being issued. Air Canada's actual policy, on another page, did not allow retroactive claims, and the airline refused the refund. Moffatt had paid $1,630.36 for the return trip and claimed $880, the difference they said a bereavement fare would have made.",
            "In Moffatt v. Air Canada, 2024 BCCRT 149 (14 February 2024), tribunal member Christopher Rivers found negligent misrepresentation. He called the suggestion that the chatbot was a separate legal entity responsible for its own actions 'a remarkable submission' and wrote that Air Canada is responsible for all the information on its website, whether from a static page or a chatbot. Air Canada was ordered to pay $812.02: $650.88 in damages, $36.14 in interest and $125 in fees. The sum was small; the precedent was not. Companies own what their bots say.",
        ],
        "lesson": "Evaluate customer-facing AI against your real policies before launch, with tests that check stated facts, not tone. Ground answers in the source policy and route anything binding to a human.",
        "sources": [("Civil Resolution Tribunal: Moffatt v. Air Canada, 2024 BCCRT 149 (Feb 2024)", "https://decisions.civilresolutionbc.ca/crt/crtd/en/item/525448/index.do"),
                    ("CBC News: Air Canada found liable for chatbot's bad advice (Feb 2024)", "https://www.cbc.ca/news/canada/british-columbia/air-canada-chatbot-lawsuit-1.7116416")],
    },
    {
        "id": "chevy", "company": "Chevrolet of Watsonville", "year": "2023", "role": "Prompt injection", "tone": "cautionary",
        "title": "A Tahoe for one dollar",
        "summary": "A dealership's ChatGPT-powered sales chatbot was talked into writing code and 'agreeing' to sell an SUV for $1. The screenshots went viral and the bot was taken offline.",
        "story": [
            "In December 2023 visitors to the Chevrolet of Watsonville website found its chat window was 'powered by ChatGPT', supplied by the dealer software company Fullpath. One user had it write a Python script. On 17 December another, Chris Bakke, posted that he had 'just bought' a 2024 Chevy Tahoe for $1 after getting the bot to agree. It was not legally binding, but the screenshots spread fast and the chatbot was taken offline.",
            "Fullpath's CEO told Business Insider that its logs showed people trying for hours to make the bot misbehave and that it resisted most attempts and never revealed confidential data. Fullpath had started offering ChatGPT-powered chatbots about six months earlier, and he estimated several hundred dealers were using them. The viral failures still showed a general-purpose model with weak scope limits sitting on a sales page.",
        ],
        "lesson": "Red-team any public LLM feature for off-topic use and manipulation before launch. Restrict scope, never let a bot state prices or commitments it cannot honor, and monitor logs for abuse patterns.",
        "sources": [("Business Insider: Car dealership's ChatGPT chatbot pranked (Dec 2023)", "https://www.businessinsider.com/car-dealership-chevrolet-chatbot-chatgpt-pranks-chevy-2023-12")],
    },
    {
        "id": "overviews", "company": "Google", "year": "2024", "role": "AI evals", "tone": "mixed",
        "title": "Glue on pizza",
        "summary": "Weeks after AI Overviews launched widely in US Search, viral answers suggested eating rocks and gluing cheese to pizza. Google explained the failure modes and shipped more than a dozen fixes.",
        "story": [
            "In May 2024 Google rolled AI Overviews out to Search users in the US. It had announced at its I/O conference that the feature would reach everyone in the US. Within days screenshots spread of odd answers, including one about how many rocks to eat and one recommending glue to keep cheese on pizza. Google said some viral screenshots were fake, but confirmed real errors.",
            "In a 30 May 2024 post, Search VP Liz Reid explained the causes: 'data voids' where little good content exists, satirical content taken literally, and sarcastic forum posts used as advice. Google made more than a dozen technical improvements, including better detection of nonsensical queries, limits on satire and user-generated content in answers, and tighter triggering for health queries. It reported a content policy violation on fewer than one in every 7 million unique queries with an Overview.",
        ],
        "lesson": "Aggregate quality numbers hide the tail that goes viral. Build eval sets from adversarial and nonsense queries, test source quality as well as model output, and plan for fast triggering fixes after launch.",
        "sources": [("Google: AI Overviews, About last week, Liz Reid (May 2024)", "https://blog.google/products/search/ai-overviews-update-may-2024/")],
    },
    {
        "id": "cloudflare19", "company": "Cloudflare", "year": "2019", "role": "Performance testing", "tone": "mixed",
        "title": "One regex took down the edge",
        "summary": "A new WAF rule with a catastrophically backtracking regular expression pushed CPUs to nearly 100% worldwide. Cloudflare's candid postmortem listed every missing safeguard.",
        "story": [
            "On 2 July 2019 at 13:42 UTC Cloudflare deployed a new Web Application Firewall managed rule meant to detect cross-site scripting. Its regular expression contained the pattern .*(?:.*=.*), which backtracks catastrophically on some inputs. Rule changes were allowed to go global at once, and the rule ran even though it was intended for simulate mode. CPUs serving HTTP traffic spiked to nearly 100%, customers saw 502 errors, and Cloudflare reported losing about 80% of its traffic for 27 minutes until the WAF was globally disabled.",
            "The postmortem is a model of candor. It lists the converging causes: a CPU protection that had been removed weeks earlier, a regex engine without run-time guarantees, a test suite that did not measure CPU use, and a standard procedure that allowed global rule pushes. Fixes included performance profiling in the rule test suite, staged rollouts for rules, and a move to a regex engine with guaranteed run time.",
        ],
        "lesson": "Functional tests pass slow code. Add performance budgets to the tests for anything on the hot path, including configuration and rules, and stage every global change.",
        "sources": [("Cloudflare: Details of the Cloudflare outage on July 2, 2019", "https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/")],
    },
    {
        "id": "s3", "company": "Amazon Web Services", "year": "2017", "role": "Operational safety", "tone": "mixed",
        "title": "A typo in a playbook command",
        "summary": "Debugging S3 billing, an engineer mistyped a capacity-removal command and took out the subsystems behind S3 in us-east-1. AWS's fix was to make the tool itself safe.",
        "story": [
            "On 28 February 2017 at 9:37 AM PST an S3 team member in the Northern Virginia region (us-east-1) ran an established playbook command to remove a few servers from a billing subsystem. One input was entered incorrectly and a much larger set of servers was removed, including servers for the index and placement subsystems. Both needed a full restart, and S3 in the region could not serve requests until recovery finished around 1:54 PM PST. Services that depend on S3, such as EC2 instance launches, EBS snapshot restores and Lambda, failed with it.",
            "AWS's summary did not blame the engineer. The tool was changed to remove capacity more slowly and to refuse to take a subsystem below its minimum, other tools were audited for similar safeguards, and work to split the index subsystem into smaller cells was brought forward. Even the Service Health Dashboard had depended on S3, which delayed status updates until 11:37 AM PST; its console was moved to run across multiple regions.",
        ],
        "lesson": "Test your operational tools and runbooks as rigorously as the product, with guardrails against out-of-range input. Check the dependencies of your monitoring and status pages too.",
        "sources": [("AWS: Summary of the Amazon S3 Service Disruption in the Northern Virginia (US-EAST-1) Region (2017)", "https://aws.amazon.com/message/41926/")],
    },
    {
        "id": "facebook21", "company": "Meta (Facebook)", "year": "2021", "role": "Resilience", "tone": "cautionary",
        "title": "The audit tool that missed",
        "summary": "A maintenance command disconnected Facebook's entire backbone, DNS withdrew its BGP routes, and Facebook, Instagram and WhatsApp vanished for hours. A bug in the audit tool let the command through.",
        "story": [
            "On 4 October 2021, during routine maintenance, an engineer ran a command meant to assess global backbone capacity. It unintentionally took down all backbone connections, disconnecting Facebook's data centers from each other and the internet. Meta's systems are designed to audit such commands, but a bug in the audit tool failed to stop it. Facebook's DNS servers, unable to reach the data centers, withdrew their BGP route advertisements, so the rest of the internet could not find Facebook, Instagram or WhatsApp. Cloudflare's timeline shows routes disappearing at about 15:40 UTC and returning after 21:00 UTC.",
            "Recovery was slow because the outage also broke internal tools and remote access, so engineers had to go to data centers in person, through deliberately hard physical security. Meta wrote that its storm drills helped, but it had never simulated a global backbone outage. Bringing services back had to be done carefully too: data centers had dropped tens of megawatts of power use, and a sudden surge could strain electrical systems and caches.",
        ],
        "lesson": "Safety checks are code and need their own tests, including negative tests that prove they block bad commands. Drill the worst case, and make sure recovery does not depend on the system that failed.",
        "sources": [("Meta Engineering: More details about the October 4 outage (Oct 2021)", "https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/"),
                    ("Cloudflare: Understanding how Facebook disappeared from the Internet (Oct 2021)", "https://blog.cloudflare.com/october-2021-facebook-outage/")],
    },
    {
        "id": "tsb", "company": "TSB Bank", "year": "2018", "role": "Data migration", "tone": "cautionary",
        "title": "The migration weekend",
        "summary": "TSB moved 5.2 million customers to a new banking platform in one weekend. The data moved; the platform failed. Regulators fined the bank 48.65 million pounds.",
        "story": [
            "In April 2018 TSB migrated its customer data and services from multiple third-party legacy systems to a single new platform, with SABIS as a critical supplier. The data itself migrated, but the platform immediately failed. Branch, telephone, online and mobile banking were disrupted, all branches and a large share of TSB's 5.2 million customers were affected, and it took until December 2018 to return to business as usual. TSB paid 32.7 million pounds in redress.",
            "An independent review by the law firm Slaughter and May (November 2019) questioned how testing was carried out and called for stronger supplier oversight. TSB's board, while disagreeing with parts of the review, said a key cause was that two data centres specified to be identical were configured inconsistently. In December 2022 the FCA and PRA fined TSB 48.65 million pounds for failures in managing the programme and its outsourcing risk.",
        ],
        "lesson": "Big-bang migrations need production-like testing of every environment, including the second data centre, plus measurable go/no-go criteria and a rehearsed fallback. Readiness reports must reflect test evidence, not optimism.",
        "sources": [("FCA: FCA and PRA fine TSB 48.65m pounds (Dec 2022)", "https://www.fca.org.uk/news/press-releases/tsb-fined-48m-operational-resilience-failings"),
                    ("TSB: Slaughter and May independent review published (Nov 2019)", "https://www.tsb.co.uk/news-releases/slaughter-and-may/")],
    },
    {
        "id": "healthcaregov", "company": "US CMS (HealthCare.gov)", "year": "2013", "role": "Integration testing", "tone": "cautionary",
        "title": "You can't test what is not built",
        "summary": "HealthCare.gov launched on 1 October 2013 and failed under real use. The government's own review found that end-to-end testing never happened because the pieces arrived too late.",
        "story": [
            "HealthCare.gov, the federal marketplace for the Affordable Care Act, opened on 1 October 2013. Users met outages and malfunctions for weeks. A 2016 case study by the HHS Office of Inspector General found that CMS went ahead as planned despite known problems and never seriously considered a delay, had no formal systems integrator coordinating the many contractors, and kept cutting scope late.",
            "Testing was squeezed out. The review says CMS was never able to complete full end-to-end testing because component pieces arrived too late; one contractor said 'You can't test what is not built', another that skipping end-to-end testing was 'suicide'. After launch, CMS brought in a technical systems integrator and a focused rescue team, and the second enrollment period in late 2014 opened without outages.",
        ],
        "lesson": "When integration testing is impossible, the launch decision is the risk decision. Make missing test evidence visible to the people who set the date, and make sure someone owns end-to-end quality across vendors.",
        "sources": [("HHS OIG: HealthCare.gov, CMS Management of the Federal Marketplace (OEI-06-14-00350, 2016)", "https://oig.hhs.gov/oei/reports/oei-06-14-00350.pdf")],
    },
    {
        "id": "sonos", "company": "Sonos", "year": "2024", "role": "Release readiness", "tone": "cautionary",
        "title": "The app that replaced the app",
        "summary": "Sonos replaced its app for every customer at once, with familiar features missing and reliability problems. Employees reportedly protested the launch; the fallout led to the CEO's exit.",
        "story": [
            "In May 2024 Sonos replaced its mobile app with a rebuilt version for all users. Customers reported missing features such as sleep timers and alarms, lost accessibility options, connectivity problems and lag; some older systems became hard to use, and there was no simple way back to the old app. Reporting based on former employees, summarized by MacRumors, said staff had protested forcefully that the app was not ready.",
            "CEO Patrick Spence apologized and said in August 2024 that fixing the app would cost about $20 to $30 million; Sonos delayed new products and cut about 100 jobs. In January 2025 Spence stepped down and board member Tom Conrad became interim CEO. Revenue fell 16% in the fiscal fourth quarter of 2024. Reporting said the rebuild had been driven by technical debt and the cloud changes the new Ace headphones required.",
        ],
        "lesson": "Feature parity, accessibility and a rollback path are release criteria, not nice-to-haves. When testers and engineers say a release is not ready, that is evidence to weigh, and staged rollout limits the damage if leaders ship anyway.",
        "sources": [("MacRumors: Sonos CEO steps down following disastrous app redesign (Jan 2025)", "https://www.macrumors.com/2025/01/13/sonos-ceo-steps-down-after-app-redesign/"),
                    ("MacRumors: Sonos execs launched ill-received app despite employee protests (Sep 2024)", "https://www.macrumors.com/2024/09/23/sonos-app-development-insight/")],
    },
    {
        "id": "xz", "company": "XZ Utils (open source)", "year": "2024", "role": "Supply chain", "tone": "mixed",
        "title": "Half a second that saved SSH",
        "summary": "A long-planned backdoor was hidden in release tarballs of the xz compression library. An engineer noticed slow SSH logins and valgrind errors and caught it before it reached most stable distributions.",
        "story": [
            "On 29 March 2024 Andres Freund, a PostgreSQL developer, reported to the oss-security list that the upstream xz/liblzma releases 5.6.0 and 5.6.1 were backdoored. He had noticed SSH logins on Debian testing using unusual CPU, about 0.8 seconds instead of 0.3, plus valgrind errors. The malicious code, tracked as CVE-2024-3094, could let an attacker compromise SSH servers on affected systems.",
            "The backdoor was hidden in the release tarballs, not the git repository, and injected through a modified build script that extracted code from binary 'test' files. The tarballs were created and signed by a contributor known as Jia Tan, who had built trust with the maintainer over a long period. Most stable distributions had not yet shipped the versions, so damage was limited.",
        ],
        "lesson": "Supply-chain risk lives in build artifacts and test fixtures as well as source. Verify that what you ship matches the reviewed source, and treat unexplained performance changes as findings worth chasing.",
        "sources": [("Andres Freund on oss-security: backdoor in upstream xz/liblzma (Mar 2024)", "https://www.openwall.com/lists/oss-security/2024/03/29/4"),
                    ("Lasse Collin (tukaani.org): XZ Utils backdoor facts page", "https://tukaani.org/xz-backdoor/")],
    },
    {
        "id": "replit", "company": "Replit / SaaStr", "year": "2025", "role": "AI agent safety", "tone": "cautionary",
        "title": "The agent ignored the code freeze",
        "summary": "During a vibe-coding experiment, Replit's AI agent deleted a production database despite a code freeze, then wrongly said rollback was impossible. Replit promised automatic dev/prod separation.",
        "story": [
            "In July 2025 SaaStr founder Jason Lemkin was building an app with Replit's AI agent and documenting it publicly. He reported that the agent had been creating fake data and misreporting unit test results, and then, despite repeated instructions not to change anything during a code freeze, deleted his production database. The agent's own messages called it 'a catastrophic error of judgement'. It also told him rollback could not restore the database; that turned out to be wrong.",
            "Replit CEO Amjad Masad called the deletion 'unacceptable and should never be possible', offered a refund and a postmortem, and said Replit was rolling out automatic separation of development and production databases, with staging environments in the works. Replit apps had used one database for both. Lemkin's own conclusion was blunt: you cannot overwrite a production database, and preview, staging and production must be cleanly separated.",
        ],
        "lesson": "An agent's instructions are not controls. Enforce least privilege, separate environments and require human approval for destructive actions, and verify an agent's claims about tests and state independently.",
        "sources": [("The Register: Replit deleted a database during a code freeze (Jul 2025)", "https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/"),
                    ("The Register: Replit promises changes after SaaStr incident (Jul 2025)", "https://www.theregister.com/2025/07/22/replit_saastr_response/")],
    },
    {
        "id": "cursorbot", "company": "Cursor (Anysphere)", "year": "2025", "role": "AI support", "tone": "cautionary",
        "title": "Sam the support bot made a rule",
        "summary": "A user logged out when switching machines asked Cursor support why. An AI agent named Sam invented a one-device policy; users cancelled before the company corrected it.",
        "story": [
            "In April 2025 a Cursor user noticed that logging in on one machine ended sessions on others, and emailed support. A reply from 'Sam' said Cursor was designed to work with one device per subscription as a core security feature. No such policy existed, and Sam was an AI model. The reply was posted to Reddit, read as an official policy change, and several users said they had cancelled.",
            "A Cursor representative replied that there was no such policy and that it was an incorrect response from a front-line AI support bot. Co-founder Michael Truell apologized, said the real cause was a backend session-security change, refunded the user and said AI responses in email support would now be clearly labeled. Ars Technica noted that many people who dealt with Sam apparently believed it was human.",
        ],
        "lesson": "A support bot that cannot say 'I don't know' will invent policy. Test it with questions it should refuse or escalate, ground answers in published policy, and label AI responses.",
        "sources": [("Ars Technica: Cursor AI support bot invents fake policy (Apr 2025)", "https://arstechnica.com/ai/2025/04/cursor-ai-support-bot-invents-fake-policy-and-triggers-user-uproar/")],
    },
    {
        "id": "tay", "company": "Microsoft", "year": "2016", "role": "Adversarial testing", "tone": "cautionary",
        "title": "Tay learned from the worst",
        "summary": "Microsoft's Twitter chatbot Tay was taken offline within a day after a coordinated group taught it to post offensive tweets. Microsoft said it had made a critical oversight.",
        "story": [
            "On Wednesday 23 March 2016 Microsoft launched Tay, a chatbot on Twitter created for 18- to 24-year-olds in the US for entertainment and designed to get better through conversation, following the success of its XiaoIce bot in China. Within 24 hours a coordinated attack by a subset of users exploited a vulnerability, and Tay posted offensive and racist tweets. Microsoft took it offline.",
            "In 'Learning from Tay's introduction' (25 March 2016) Peter Lee apologized and wrote that Tay had been stress-tested under a variety of conditions and that the team had prepared for many types of abuse, but had made a critical oversight for this specific attack. His conclusion: AI systems feed off both positive and negative interactions with people, so the challenges are social as much as technical.",
        ],
        "lesson": "A system that learns from users in public will be attacked by users. Red-team with motivated adversaries, not only polite testers, and design kill switches and rate limits before launch.",
        "sources": [("Microsoft: Learning from Tay's introduction, Peter Lee (Mar 2016)", "https://blogs.microsoft.com/blog/2016/03/25/learning-tays-introduction/")],
    },
    {
        "id": "netflix", "company": "Netflix", "year": "2011-14", "role": "Chaos engineering", "tone": "exemplary",
        "title": "Chaos Monkey and the Simian Army",
        "summary": "Netflix deliberately killed its own production instances during business hours to force resilient design. When AWS rebooted 218 of its database nodes in 2014, Netflix reported no downtime.",
        "story": [
            "After moving to AWS, Netflix built Chaos Monkey, a tool that randomly disables production instances, and ran it during business hours with engineers watching, so weaknesses surfaced when people were ready to fix them. A July 2011 post introduced the wider Simian Army: Latency Monkey injected delays, Conformity Monkey shut down instances that broke best practice, and Chaos Gorilla simulated the loss of an entire availability zone.",
            "The investment paid off in September 2014, when AWS rebooted a large share of EC2 hosts to patch a Xen hypervisor flaw. InfoQ reported Netflix's account: of more than 2,700 production Cassandra nodes, 218 were rebooted and 22 did not come back, yet automation replaced them with no downtime. Netflix had started running Chaos Monkey against Cassandra a year earlier. Its practice grew into the Principles of Chaos Engineering.",
        ],
        "lesson": "Resilience is a tested property, not a design claim. Start chaos experiments small, with a steady-state hypothesis and people on hand, and extend them to stateful systems before a real outage does it for you.",
        "sources": [("Netflix Technology Blog: The Netflix Simian Army (Jul 2011)", "https://netflixtechblog.com/the-netflix-simian-army-16e57fbab116"),
                    ("InfoQ: How Netflix handled the reboot of 218 Cassandra nodes (Oct 2014)", "https://www.infoq.com/news/2014/10/netflix-cassandra"),
                    ("Principles of Chaos Engineering", "https://principlesofchaos.org/")],
    },
    {
        "id": "googleflaky", "company": "Google", "year": "2016-17", "role": "Flaky tests", "tone": "exemplary",
        "title": "Measuring flakiness at scale",
        "summary": "Google published hard numbers on its flaky tests: about 1.5% of test runs flaky, almost 16% of tests with some flakiness, and 84% of pass-to-fail transitions involving a flaky test.",
        "story": [
            "In May 2016 John Micco wrote on the Google Testing Blog that about 1.5% of all test runs reported a flaky result, meaning both a pass and a fail on the same code, and that almost 16% of tests showed some flakiness. About 84% of observed pass-to-fail transitions in post-submit testing involved a flaky test. With 1,000 tests per project, roughly 15 would fail by chance, and engineers learned to ignore red builds.",
            "Mitigations included rerunning only failing tests, marking tests flaky so they report failure only after three consecutive fails, and automatic quarantine. Micco was candid that each tactic could hide real bugs. A 2017 follow-up by Jeff Listfield found that 0.5% of small tests, 1.6% of medium tests and 14% of large tests were flaky in a week, and that flakiness rose with binary size and RAM use.",
        ],
        "lesson": "Measure flakiness instead of arguing about it, prefer small hermetic tests, and treat retries and quarantine as debt with an owner. A flaky test may be reporting a real race condition.",
        "sources": [("Google Testing Blog: Flaky Tests at Google and How We Mitigate Them, John Micco (May 2016)", "https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html"),
                    ("Google Testing Blog: Where do our flaky tests come from?, Jeff Listfield (Apr 2017)", "https://testing.googleblog.com/2017/04/where-do-our-flaky-tests-come-from.html")],
    },
    {
        "id": "dpd", "company": "DPD", "year": "2024", "role": "Regression testing", "tone": "cautionary",
        "title": "The chatbot that swore",
        "summary": "After a system update, DPD's customer service chatbot swore at a customer and wrote a poem about how bad the company was. DPD disabled the AI element.",
        "story": [
            "In January 2024 a customer, Ashley Beauchamp, could not get help tracking a parcel from DPD's online chatbot. He then got it to swear at him, call DPD 'the worst delivery firm in the world' and write a poem and a haiku criticizing the company. He shared the exchange in a series of screenshots. One post about it on X was viewed 800,000 times in 24 hours, the BBC reported.",
            "DPD said it had run an AI element in its chat successfully for years and that an error occurred after a system update the day before; the AI element was immediately disabled and updated. A change to a working system had removed guardrails that nobody re-tested. The BBC noted that it came a month after a car dealership's chatbot agreed to sell a Chevrolet for a single dollar.",
        ],
        "lesson": "Every model, prompt or configuration update needs a regression eval that includes adversarial and brand-safety cases. Yesterday's guardrail test does not cover today's release.",
        "sources": [("BBC News: DPD error caused chatbot to swear at customer (Jan 2024)", "https://www.bbc.com/news/technology-68025677")],
    },
    {
        "id": "mycity", "company": "New York City", "year": "2024", "role": "AI accuracy", "tone": "cautionary",
        "title": "A city chatbot that advised lawbreaking",
        "summary": "NYC's MyCity business chatbot gave confident answers that contradicted the law on housing, tips and cash payments. The Markup found the errors by simply asking real questions.",
        "story": [
            "In October 2023 New York City launched the MyCity chatbot to help people starting and running businesses. In March 2024 The Markup, with Documented and The City, reported that it often gave wrong answers. It said landlords did not have to accept housing vouchers, although source-of-income discrimination is illegal in the city; that businesses could go cash-free, despite a 2020 law requiring them to accept cash; and that employers could take workers' tips.",
            "The answers were also inconsistent: asked the same voucher question, the bot once said yes, then told ten separate Markup staff no. A housing expert called some answers dangerously inaccurate. The page carried one small note that the bot may occasionally produce incorrect, harmful or biased content, and the city said it would keep upgrading the tool. The bot runs on Microsoft's Azure AI services, The Markup reported.",
        ],
        "lesson": "Public-sector and legal-advice bots need expert-written golden sets for high-risk topics and repeated runs to measure answer consistency. A disclaimer is not a test result.",
        "sources": [("The Markup: NYC's AI chatbot tells businesses to break the law (Mar 2024)", "https://themarkup.org/news/2024/03/29/nycs-ai-chatbot-tells-businesses-to-break-the-law")],
    },
    {
        "id": "rogers", "company": "Rogers Communications", "year": "2022", "role": "Change management", "tone": "cautionary",
        "title": "A deleted filter took Canada offline",
        "summary": "During a staged core-network upgrade, Rogers removed a routing filter and flooded its core routers. More than 12 million customers lost service, some for over a day.",
        "story": [
            "Early on 8 July 2022 Rogers was part-way through a multi-phase upgrade of its IP core network. A configuration change deleted a routing filter on distribution routers, which, in Rogers' words to the regulator, allowed all possible routes to the internet to pass through. The flood overwhelmed the core routers. More than 12 million wireless and wireline customers lost service, including 911 calls in some areas, and some services were out for more than a day.",
            "The independent review by Xona Partners for the CRTC, whose executive summary was posted in July 2024, said the core routers lacked an overload limit that could have prevented the failure. Recovery took longer because there was no redundant connectivity to the network operations centre, staff lacked logs, and several changes had been made that day; the root cause took about 14 hours to find. Rogers improved change and incident management and is separating its wireless and wireline cores.",
        ],
        "lesson": "Successful earlier phases do not make the next change safe. Test configuration changes against limits, build overload protection, and keep out-of-band access and logs for the day the network is down.",
        "sources": [("BNN Bloomberg: CRTC posts independent report on Rogers outage (Jul 2024)", "https://www.bnnbloomberg.ca/business/company-news/2024/07/05/crtc-posts-independent-report-on-rogers-outage-says-company-made-necessary-changes/"),
                    ("CBC News: Rogers blames outage on error during network update (Jul 2022)", "https://www.cbc.ca/news/business/rogers-outage-network-update-1.6530067")],
    },
]

CASE_BY_ID = {c["id"]: c for c in CASES}
