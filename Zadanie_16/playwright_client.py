import re
from playwright.sync_api import Playwright, sync_playwright, expect

def PlaywrightClient(playwright: Playwright):
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://oko.ag3nts.org/")
    return page, browser, context


class BrowserSession:
    def __init__(self):
        self._pw = sync_playwright().start()
        self.page, self._browser, self._context = PlaywrightClient(self._pw)

    def execute_browser_action(self, action: str) -> str:
        try:
            result = eval(action, {"page": self.page, "expect": expect})
            if result is None:
                self.page.wait_for_load_state("domcontentloaded", timeout=5000)
                return self.page.content()
            return str(result)
        except Exception as e:
            return f"ERROR: {e}"

    def scrap(self) -> str:
        return self.page.content()

    def close(self):
        self._context.close()
        self._browser.close()
        self._pw.stop()

    # context.close()
    # browser.close()


with sync_playwright() as playwright:
    PlaywrightClient(playwright)