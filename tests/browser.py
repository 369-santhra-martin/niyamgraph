import shutil
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 1440, "height": 960})
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def snap(name):
        page.wait_for_timeout(500)
        page.screenshot(path="docs/" + name + ".png", full_page=False)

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
    page.get_by_label("Direction", exact=True).select_option("DFA-PAY")
    before = page.get_by_label("Earlier", exact=True)
    after = page.get_by_label("Later", exact=True)
    before.select_option("DFA-PAY-1")
    after.select_option("DFA-PAY-7")
    assert page.locator("small.Deleted").count() == 2
    page.get_by_label("Changes only").check()
    snap("withdrawal")
    before.select_option("DFA-PAY-7")
    after.select_option("DFA-PAY-1")
    assert page.locator("small.Added").count() == 2
    before.select_option("DFA-PAY-1")
    after.select_option("DFA-PAY-3")
    assert page.locator("small.Renumbered").count() == 2
    click("Research")
    click("Save session")
    click("Saved research")
    snap("saved")
    search = page.get_by_label("Search sessions")
    search.fill("nothing here")
    page.get_by_text("No matches").wait_for()
    search.fill("")
    page.locator(".source").first.click()
    page.locator("textarea").fill("What about 2024-06-01?")
    click("Send")
    page.locator("#last").get_by_text("7 years", exact=True).wait_for()
    click("History")
    snap("history")
    click("Documents")
    snap("documents")
    page.get_by_placeholder("Search text, title or ID").fill("DFA-101-V2")
    assert page.locator(".source").count() == 1
    click("Knowledge graph")
    page.get_by_label("Direction", exact=True).select_option("DFA-PAY")
    snap("graph")
    page.locator(".choices button").first.focus()
    page.keyboard.press("ArrowDown")
    assert (
        page.locator(".choices button").nth(1).get_attribute("aria-pressed") == "true"
    )
    click("Zoom in")
    click("Zoom out")
    page.get_by_label("Relationship", exact=True).select_option("Conflicts with")
    edge = page.locator(".warning button").first
    edge.focus()
    page.keyboard.press("Enter")
    assert "within 1 hours" in page.locator(".highlight").inner_text()
    page.keyboard.press("Escape")
    assert edge.evaluate("e=>e===document.activeElement")
    page.get_by_label("Relationship", exact=True).select_option("Depends on")
    page.locator(".docnode").first.click()
    assert "5.4" in page.locator(".highlight").inner_text()
    click("Close")
    click("Ingestion")
    click("Refresh fictional corpus")
    page.get_by_text("Remaining files unchanged", exact=False).wait_for()
    snap("ingestion")
    click("Evaluation")
    page.get_by_text("Fresh adversarial cases").wait_for()
    snap("evaluation")
    click("30-case regression")
    page.get_by_text("30 / 30").wait_for()
    click("Regression set")
    page.get_by_text("Recall @1", exact=False).wait_for()
    phone = browser.new_page(viewport={"width": 390, "height": 844})
    phone.goto("http://127.0.0.1:8002")
    phone.get_by_text("Source verified").wait_for()
    assert phone.evaluate("document.body.scrollWidth") <= 390
    phone.wait_for_timeout(500)
    phone.screenshot(path="docs/mobile.png", full_page=True)
    for name in [
        "Documents",
        "Knowledge graph",
        "Compare",
        "History",
        "Saved research",
        "Evaluation",
        "Ingestion",
        "Research",
    ]:
        phone.get_by_label("Toggle navigation").click()
        phone.get_by_role("button", name=name, exact=True).first.click()
        phone.wait_for_timeout(180)
        assert phone.evaluate("document.body.scrollWidth") <= 390, name
        if name == "Knowledge graph":
            assert phone.locator(".viewport").evaluate(
                "el=>el.scrollWidth<=el.clientWidth && el.getBoundingClientRect().right<=390"
            )
            phone.screenshot(path="docs/mobile-graph.png", full_page=True)
    assert not errors, errors
    browser.close()
