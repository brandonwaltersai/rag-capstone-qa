"""Real Chromium smoke tests with a local Uvicorn server and a model-response double."""

import json
import os
import socket
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

import uvicorn
from playwright.sync_api import expect, sync_playwright

from document_intelligence.api import create_app
from document_intelligence.generation import quote_units
from document_intelligence.retrieval import HashingEncoder
from document_intelligence.settings import Settings

ALICE, BOB, CAROL = "a" * 40, "b" * 40, "c" * 40


class ModelDouble:
    def propose(self, question, evidence):
        text = (
            "Fabricated statement." if "reject" in question else quote_units(evidence[0]["text"])[0]
        )
        return json.dumps(
            {
                "status": "answer",
                "claims": [{"citation_id": evidence[0]["citation_id"], "text": text}],
            }
        )


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        settings = Settings(Path(cls.tmp.name), {"alice": ALICE, "bob": BOB, "carol": CAROL})
        cls.sock = socket.socket()
        cls.sock.bind(("127.0.0.1", 0))
        cls.sock.listen(128)
        cls.url = "http://127.0.0.1:" + str(cls.sock.getsockname()[1])
        config = uvicorn.Config(
            create_app(settings, provider=HashingEncoder(), generator=ModelDouble()),
            log_level="error",
            access_log=False,
        )
        cls.server = uvicorn.Server(config)
        cls.thread = Thread(target=cls.server.run, kwargs={"sockets": [cls.sock]}, daemon=True)
        cls.thread.start()
        deadline = monotonic() + 10
        while not cls.server.started and monotonic() < deadline:
            sleep(0.05)
        if not cls.server.started:
            raise RuntimeError("Local application did not start")
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH"):
            launch["executable_path"] = os.environ["PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH"]
        cls.browser = cls.pw.chromium.launch(**launch)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.should_exit = True
        cls.thread.join(timeout=10)
        cls.sock.close()
        cls.tmp.cleanup()

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 1440, "height": 960})
        self.page = self.context.new_page()
        self.requests, self.errors = [], []
        self.page.on("request", lambda req: self.requests.append(req.url))
        self.page.on("pageerror", lambda err: self.errors.append(str(err)))
        self.page.goto(self.url)

    def tearDown(self):
        self.assertFalse(self.errors, self.errors)
        self.assertTrue(all(url.startswith(self.url + "/") for url in self.requests), self.requests)
        self.context.close()

    def screenshot(self, name):
        directory = os.environ.get("DOCINT_BROWSER_SCREENSHOTS")
        if directory:
            target = Path(directory)
            target.mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=str(target / (name + ".png")), full_page=True)

    def connect(self, token=ALICE):
        self.page.locator("#api-token").fill(token)
        self.page.locator("#connect-button").click()
        expect(self.page.locator("#connection-status")).to_have_text("Connected")

    def select_view(self, name):
        self.page.locator('[data-view="' + name + '"]').click()

    def ask(self, question, mode="query", retrieval="lexical"):
        self.page.locator("#answer-mode").select_option(mode)
        self.page.locator("#retrieval").select_option(retrieval)
        self.page.locator("#question").fill(question)
        self.page.locator("#ask").click()
        expect(self.page.locator("#ask")).to_be_enabled()

    def test_full_workspace(self):
        p = self.page
        expect(p.locator("#connect-panel")).to_be_visible()
        p.locator("#api-token").fill("invalid")
        p.locator("#connect-button").click()
        expect(p.locator("#notice")).to_contain_text("Authentication failed")
        self.connect()
        self.select_view("documents")
        malicious_title = "<img src=x onerror=alert(1)> Test document"
        p.locator("#doc-title").fill(malicious_title)
        p.locator("#doc-text").fill("Sentinel content for text-safe rendering.")
        p.locator("#text-button").click()
        expect(p.locator("#document-rows")).to_contain_text(malicious_title)
        expect(p.locator("#document-rows img")).to_have_count(0)
        self.select_view("query")
        self.ask("sentinel")
        expect(p.locator("#evidence-list")).to_contain_text(malicious_title)
        expect(p.locator("#evidence-list img")).to_have_count(0)
        self.select_view("documents")
        p.on("dialog", lambda dialog: dialog.accept())
        p.get_by_role("button", name="Delete " + malicious_title, exact=True).click()
        expect(p.locator("#document-rows")).not_to_contain_text(malicious_title)
        title = "Bicycle workshop manual"
        p.locator("#doc-title").fill(title)
        p.locator("#doc-text").fill(
            "The bicycle workshop closes at six. Please return borrowed tools."
        )
        p.locator("#text-button").click()
        expect(p.locator("#document-rows")).to_contain_text(title)
        p.locator("#file-input").set_input_files(
            {
                "name": "sample.md",
                "mimeType": "text/markdown",
                "buffer": b"The observatory telescope closes at ten.",
            }
        )
        p.locator("#upload-button").click()
        expect(p.locator("#document-rows")).to_contain_text("sample.md")
        self.screenshot("desktop-documents")
        self.select_view("query")
        self.ask("bicycle", retrieval="hybrid")
        expect(p.locator("#evidence-list")).to_contain_text("The bicycle workshop closes at six.")
        expect(p.locator("#evidence-list")).to_contain_text(title)
        expect(p.locator("#evidence-list img")).to_have_count(0)
        self.ask("bicycle workshop", mode="answer")
        expect(p.locator(".message.response").last).to_contain_text("Exact source units verified")
        expect(p.locator(".message.response").last).to_contain_text(
            "The bicycle workshop closes at six."
        )
        self.screenshot("desktop-research")
        self.ask("bicycle reject", mode="answer")
        expect(p.locator(".message.response").last).to_contain_text("Proposal rejected")
        expect(p.locator("#evidence-list")).not_to_contain_text("Fabricated")
        self.ask("submarine")
        expect(p.locator(".message.response").last).to_contain_text("Insufficient evidence")
        p.locator(".message.response").first.get_by_role("button").click()
        expect(p.locator("#evidence-list")).to_contain_text("The bicycle workshop closes at six.")
        self.select_view("evaluation")
        expect(p.locator("#eval-content")).to_contain_text("78.57%")
        expect(p.locator("#answer-eval-status")).to_contain_text("No measured answer accuracy")
        self.screenshot("desktop-evaluation")
        self.select_view("documents")
        p.get_by_role("button", name="Delete " + title, exact=True).click()
        expect(p.locator("#document-rows")).not_to_contain_text(title)
        self.select_view("query")
        expect(p.locator("#empty-research")).to_be_visible()
        p.locator("#disconnect").click()
        expect(p.locator("#connect-panel")).to_be_visible()
        expect(p.locator("#workspace")).not_to_be_visible()
        self.assertEqual(
            p.evaluate("Object.keys(localStorage).length + Object.keys(sessionStorage).length"), 0
        )
        self.connect(BOB)
        self.select_view("documents")
        expect(p.locator("#document-empty")).to_be_visible()
        expect(p.locator("#document-rows")).not_to_contain_text("sample.md")
        self.select_view("query")
        self.ask("telescope")
        expect(p.locator(".message.response").last).to_contain_text("Insufficient evidence")
        p.reload()
        expect(p.locator("#connect-panel")).to_be_visible()
        expect(p.locator("#api-token")).to_have_value("")

    def add_text(self, title, text):
        self.select_view("documents")
        self.page.locator("#doc-title").fill(title)
        self.page.locator("#doc-text").fill(text)
        self.page.locator("#text-button").click()
        expect(self.page.locator("#document-rows")).to_contain_text(title)

    def test_results_and_upload_messages(self):
        p = self.page
        self.connect(CAROL)
        text = "The <b>rotor</b> service interval is six months. ROTÓR checks are logged."
        self.add_text("Manual", text)
        expect(p.locator("#notice")).to_have_text("Text added and indexed.")
        self.add_text("Manual copy", text)
        expect(p.locator("#notice")).to_contain_text("same text as “Manual”")
        self.screenshot("duplicate-warning")
        p.locator("#file-input").set_input_files(
            {"name": "table.xlsx", "mimeType": "application/octet-stream", "buffer": b"data"}
        )
        p.locator("#upload-button").click()
        expect(p.locator("#notice")).to_contain_text("use a TXT, MD, PDF or DOCX file")
        self.select_view("query")
        self.ask("What is the rotor interval?")
        result = p.locator(".message.response").last
        expect(result).to_contain_text("Possible matches")
        quote = p.locator("#evidence-list blockquote").first
        expect(quote).to_have_text(text)
        expect(quote.locator("mark")).to_have_text(["rotor", "interval", "ROTÓR"])
        expect(quote.locator("b")).to_have_count(0)
        self.screenshot("highlighted-result")
        self.ask("What is the capital of France?")
        expect(p.locator(".message.response").last).to_contain_text("share only common words")
        expect(p.locator("#evidence-list mark")).to_have_count(0)
        self.screenshot("common-words-only")

    def assert_mobile_width(self):
        widths = self.page.evaluate("""() => ({
          width: document.documentElement.scrollWidth,
          overflow: [...document.querySelectorAll("body *")].filter(el => {
            const r = el.getBoundingClientRect();
            return r.width > 0 && r.right > innerWidth + 1;
          }).map(el => [el.tagName, el.id, String(el.className), Math.round(el.getBoundingClientRect().right)]).slice(0,30)
        })""")
        self.assertLessEqual(widths["width"], 390, widths)

    def test_responsive_layout(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.connect(BOB)
        expect(self.page.locator("#query-form")).to_be_visible()
        self.screenshot("mobile-research")
        self.assert_mobile_width()
        self.select_view("documents")
        expect(self.page.locator("#document-empty")).to_be_visible()
        self.screenshot("mobile-documents")
        self.assert_mobile_width()
        self.select_view("evaluation")
        expect(self.page.locator("#eval-content")).to_contain_text("78.57%")
        self.screenshot("mobile-evaluation")
        self.assert_mobile_width()

    def test_disconnect_during_delayed_request_does_not_render_stale_data(self):
        self.connect(ALICE)
        self.select_view("query")
        pending = []
        self.page.route("**/v1/query", lambda route: pending.append(route))
        self.page.locator("#question").fill("telescope")
        self.page.locator("#ask").click()
        self.page.wait_for_timeout(250)
        self.assertEqual(len(pending), 1)
        self.page.locator("#disconnect").click()
        expect(self.page.locator("#connect-panel")).to_be_visible()
        self.connect(BOB)
        for route in pending:
            try:
                route.fulfill(
                    json={
                        "status": "evidence_found",
                        "evidence": [
                            {
                                "title": "STALE SECRET",
                                "text": "STALE SECRET",
                                "location": "text",
                                "citation_id": "x",
                            }
                        ],
                    }
                )
            except Exception:
                pass  # Browser may already have canceled the aborted request.
        expect(self.page.locator("#empty-research")).to_be_visible()
        expect(self.page.locator("#conversation")).not_to_contain_text("STALE SECRET")


if __name__ == "__main__":
    unittest.main()
