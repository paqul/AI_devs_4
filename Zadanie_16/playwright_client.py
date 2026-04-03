import re
from playwright.sync_api import Playwright, sync_playwright, expect

def PlaywrightClient(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://oko.ag3nts.org/")
    return page
    # page.get_by_role("textbox", name="Login").click()
    # page.get_by_role("textbox", name="Login").click()
    # page.get_by_role("textbox", name="Hasło").click()
    # page.get_by_role("textbox", name="Hasło").fill("test")

    # # ---------------------
    # context.close()
    # browser.close()


with sync_playwright() as playwright:
    PlaywrightClient(playwright)