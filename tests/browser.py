import shutil
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page()
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def snap(name):
        page.wait_for_timeout(500)
        page.screenshot(path="docs/" + name + ".png", full_page=True)

    page.goto("http://127.0.0.1:8002")
    page.get_by_text("Source verified").wait_for()
    snap("research")
    click("1")
    assert "8 years" in page.locator(".highlight").inner_text()
    click("Preview original")
    assert page.locator(".drawer img").evaluate(
        "async img=>{await img.decode(); return img.naturalWidth>0}"
    )
    snap("source")
    click("Close")
    click("Compare versions")
    assert page.locator("mark").count() >= 4
    snap("comparison")
    click("Research")
    click("Save session")
    click("Saved research")
    page.locator(".source").first.click()
    page.locator("textarea").fill("What about 2024-06-01?")
    click("Send")
    page.locator("#last").get_by_text("7 years", exact=True).wait_for()
    click("Documents")
    page.get_by_placeholder("Search text, title or ID").fill("DFA-101-V2")
    assert page.locator(".source").count() == 1
    click("Knowledge graph")
    page.locator(".docnode").first.click()
    click("Close")
    click("Ingestion")
    click("Refresh fictional corpus")
    page.get_by_text("Remaining files unchanged", exact=False).wait_for()
    click("Evaluation")
    click("Regression set")
    page.get_by_text("Recall @1", exact=False).wait_for()
    phone = browser.new_page(viewport={"width": 390, "height": 844})
    phone.goto("http://127.0.0.1:8002")
    phone.get_by_text("Source verified").wait_for()
    assert phone.evaluate("document.body.scrollWidth") <= 390
    phone.wait_for_timeout(500)
    phone.screenshot(path="docs/mobile.png", full_page=True)
    assert not errors, errors
    browser.close()
