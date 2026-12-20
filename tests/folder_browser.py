"""Optional UI test. Run python3 tests/folder_browser.py with Playwright and Chromium."""

import base64
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

web = Path(__file__).resolve().parents[1] / "web"
project = dict(id=7, name="Demo", questions=[], documents=[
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
    project["documents"].append(dict(id=2, kind=data["kind"], title=data["name"], size=5))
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
    browser.close()
