"""Optional UI test. Run python3 tests/folder_browser.py with Playwright and Chromium."""

import base64
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

web = Path(__file__).resolve().parents[1] / "web"
project = dict(id=7, name="Demo", questions=[dict(id=9, title="Plan?", rubric="", draft="", version=1, cap=0)], documents=[
    dict(id=1, kind="Example", title="existing.doc", size=12)
])
uploads = []


def respond(route):
    path = route.request.url.removeprefix("http://localhost/")
    if path != "api":
        return route.fulfill(path=web / (path or "index.html"))
    data = route.request.post_data_json
    if data["op"] == "home":
        return route.fulfill(json={"value": {"projects": [project]}})
    if data["op"] == "open":
        return route.fulfill(json={"value": project})
    uploads.append(data)
    if data["filename"] == "broken.pdf":
        return route.fulfill(json={"error": "Unreadable PDF"})
    project["documents"].append(dict(id=len(project["documents"])+1, question=data.get("question"), kind=data["kind"], title=data["name"], size=5))
    route.fulfill(json={"value": True})


with TemporaryDirectory() as folder, sync_playwright() as pw:
    root = Path(folder)
    (root / "nested").mkdir()
    for name in ["existing.doc", "nested/sample.TXT", "broken.pdf", "omit.docx",
                 "other.jpg", "~$temp.doc", "sample.TXT"]:
        (root / name).write_bytes(b"hello")
    (root / "empty.txt").touch()
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page()
    page.set_default_timeout(5000)
    page.route("**/*", respond)
    page.goto("http://localhost/#test")
    page.get_by_text("Documents · 1").click()
    page.get_by_text("Import examples folder").click()
    page.locator("#folder").set_input_files(root)
    expect(page.locator("#selection")).to_have_text("4 selected · 3 skipped")
    page.get_by_label("omit.docx").uncheck()
    assert not uploads
    page.get_by_text("Import selected examples").click()
    expect(page.get_by_text("2 imported · 1 failed")).to_be_visible()
    expect(page.get_by_text("broken.pdf · Unreadable PDF")).to_be_visible()
    assert sorted(x["name"] for x in uploads) == ["broken.pdf", "nested/sample.TXT", "sample.TXT"]
    for item in uploads:
        assert item["op"] == "upload" and item["project"] == 7 and item["kind"] == "Example"
        assert item["filename"] == Path(item["name"]).name
        assert base64.b64decode(item["file"]) == b"hello"
    page.get_by_text("Done").click()
    expect(page.get_by_text("Documents · 3")).to_be_visible()
    with TemporaryDirectory() as docs:
        (Path(docs) / "terms.txt").write_bytes(b"hello")
        for scope in [None, 9]:
            if scope:
                page.get_by_role("button", name="Response", exact=True).click()
            for button, kind in [("Client folder", "Tender"), ("Supporting folder", "Evidence")]:
                page.get_by_text(button, exact=True).click()
                page.locator("#folder").set_input_files(docs)
                expect(page.locator("#selection")).to_have_text("1 selected · 0 skipped")
                page.get_by_text("Import selected files").click()
                expect(page.get_by_text("1 imported · 0 failed")).to_be_visible()
                page.get_by_text("Done").click()
                assert uploads[-1]["kind"] == kind and uploads[-1].get("question") == scope
                assert uploads[-1]["op"] == ("uploadQuestion" if scope else "upload")
        page.get_by_text("View question files").click()
        expect(page.locator("#content .listitem")).to_have_count(2)
    browser.close()
