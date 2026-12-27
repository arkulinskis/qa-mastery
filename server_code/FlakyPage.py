"""/flaky-test-doctor: the flaky test doctor as a plain page that search engines and AI assistants can read.

The rules are printed from client_code/flakydoctor.py, so the page always says what the tool does. The tool itself is #flaky; it works in
the browser and sends nothing. The layout comes from the SEO kit (seo_routes.guide_html); this file is the app's own and is not
touched by the kit. Importing it puts the address in the sitemap.
"""
import html
import typing

from . import seo_routes as S
from . import flakydoctor as F

SEO = typing.cast(dict, S.SEO)
PATH = "/flaky-test-doctor"
SOURCES = [("Luo, Hariri, Eloussi and Marinov: An Empirical Analysis of Flaky Tests (FSE 2014)", "https://huang.isis.vanderbilt.edu/cs8395/paper/flakytest.pdf"),
           ("John Micco: Flaky Tests at Google and How We Mitigate Them (2016)", "https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html"),
           ("Playwright: Retries", "https://playwright.dev/docs/test-retries")]


def _low(t):
    return t[0].lower() + t[1:]


def _guide():
    signs = dict((c["id"], []) for c in F.CAUSES)
    for _, cause, label in F.SYMPTOMS:
        signs[cause].append(_low(label))
    for _, _, cause, say in F.CLUES:
        signs[cause].append("in the code: " + say.rstrip("."))
    return {"path": PATH, "title": "Flaky test doctor: find out why a test passes and fails on the same code",
            "h1": "Why is this test flaky?",
            "description": "Ten causes of flaky tests, the signs of each, how to confirm it and what to change. The free tool puts the likely ones in order, in your browser.",
            "intro": ["A flaky test passes and fails on the same code. Running it again hides the question; the cause is nearly always one of ten.",
                      "In a study of 161 repaired flaky tests in open source projects, 45% did not wait properly, 20% had things running at once and 12% depended on the order of the tests (Luo et al., 2014).",
                      "The flaky test doctor in QA Mastery reads the test you paste and the symptoms you tick, and puts these causes in order by fixed rules: 3 points for a symptom or a telling error, 2 for a clue in the code. It works on your device. Nothing you paste is sent or stored, and no AI reads it."],
            "sections": [{"h2": c["title"], "paras": ["Signs: %s." % "; ".join(signs[c["id"]]), "First: " + c["first"], "To confirm: " + c["confirm"], "Repair: " + c["fix"]]} for c in F.CAUSES]
            + [{"h2": "What no tool can see from the test alone", "paras": F.UNSEEN}],
            "faq": [("Should I just retry a flaky test?", "A retry keeps the build moving, but report the test as flaky and look for the cause. Some flaky tests are the only sign of a race in the product."),
                    ("Does the flaky test doctor send my code anywhere?", "No. The rules run in your browser. Nothing is uploaded or saved.")]}


def page_html(o):
    text = S.guide_html(o, _guide())
    text = text.replace('<a class="cta" href="%s/">Practise this in %s</a>' % (html.escape(o), html.escape(SEO["name"])), '<a class="cta" href="%s/#flaky">Open the flaky test doctor</a>' % html.escape(o))
    links = "<h2>Sources</h2><ul>%s</ul>" % "".join('<li><a href="%s">%s</a></li>' % (html.escape(u), html.escape(t)) for t, u in SOURCES)
    return text.replace("<h2>Questions</h2>", links + "<h2>Questions</h2>", 1)


if PATH not in SEO.setdefault("sitemap_extra", []):
    SEO["sitemap_extra"].append(PATH)

if S.ROUTE:
    @S.ROUTE(PATH)
    def flaky_page(**params):
        return S._file(page_html(S.origin()), "text/html; charset=utf-8")
