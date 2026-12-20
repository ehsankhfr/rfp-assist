"""Online preparation only. No database, Ollama, project inputs or link traversal."""

import concurrent.futures
import hashlib
import json
import os
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
OUT = Path.home() / ".rfp-assist" / "public"
LIMIT = 5 * 1024**2


class Text(HTMLParser):
    skip = {
        "script",
        "style",
        "nav",
        "aside",
        "footer",
        "form",
        "noscript",
        "svg",
        "template",
    }
    blocks = {
        "p",
        "li",
        "div",
        "tr",
        "td",
        "th",
        "section",
        "br",
        "h1",
        "h2",
        "h3",
        "h4",
        "pre",
        "dt",
        "dd",
    }

    def __init__(self):
        super().__init__()
        self.hidden = []
        self.title = []
        self.all = []
        self.main = []
        self.in_title = False
        self.inside = None

    def handle_starttag(self, tag, attrs):
        if tag in self.skip:
            self.hidden.append(tag)
        if self.hidden:
            return
        if tag == "icon-navigation":
            # ICO embeds resource headings and descriptions in its component attributes.
            for key in ("x-title", "x-description"):
                self.handle_data("\n" + (dict(attrs).get(key) or "") + "\n")
        if tag == "title":
            self.in_title = True
        if tag == "main":
            self.inside = tag
        if tag in self.blocks:
            self.handle_data("\n")

    def handle_endtag(self, tag):
        if self.hidden:
            if self.hidden[-1] == tag:
                self.hidden.pop()
            return
        if tag == "title":
            self.in_title = False
        if tag in self.blocks:
            self.handle_data("\n")
        if self.inside == tag:
            self.inside = None

    def handle_data(self, data):
        if self.hidden:
            return
        if self.in_title:
            self.title.append(data)
        else:
            self.all.append(data)
            if self.inside:
                self.main.append(data)

    def result(self):
        title = " ".join("".join(self.title).split())[:180]
        text = "".join(self.main)
        if len(" ".join(text.split())) < 300:
            text = "".join(self.all)
        lines = [" ".join(x.split()) for x in text.splitlines()]
        body = "\n".join(x.lstrip("# ") for x in lines if x)
        if (
            not title
            or len(body) < 300
            or "\x00" in body
            or re.search(
                "access denied|just a moment|page not found|captcha", title, re.I
            )
        ):
            raise ValueError("empty or blocked page")
        return title, body


class Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urlsplit(req.full_url), urlsplit(newurl)
        if new.scheme != "https" or (
            old.netloc != new.netloc
            and (old.netloc, new.netloc) != ("owasp.org", "asvs.owasp.org")
        ):
            raise ValueError("unapproved redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(entry):
    kind, url = entry
    try:
        if urlsplit(url).scheme != "https":
            raise ValueError("expected HTTPS")
        req = Request(
            url, headers={"User-Agent": "RFP-Assist/1.0 offline reference importer"}
        )
        with build_opener(Redirects()).open(req, timeout=25) as response:
            if response.headers.get_content_type() not in (
                "text/html",
                "application/xhtml+xml",
            ):
                raise ValueError("expected HTML")
            data = response.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise ValueError("page too large")
            parser = Text()
            parser.feed(
                data.decode(
                    response.headers.get_content_charset() or "utf-8", errors="replace"
                )
            )
            parser.close()
            title, body = parser.result()
        print("Read", len(body), title, flush=True)
        return dict(
            kind=kind,
            url=url,
            title=title,
            body=body,
            sha256=hashlib.sha256(data).hexdigest(),
        )
    except Exception as exc:
        print("FAILED", url, str(exc), flush=True)
        return None


def collect():
    entries = [
        line.split("\t")
        for line in Path(__file__).with_name("sources.tsv").read_text().splitlines()
    ]
    with concurrent.futures.ThreadPoolExecutor(4) as executor:
        pages = list(executor.map(fetch, entries))
    if not all(pages):
        raise SystemExit(
            "Incomplete download. Previous library unchanged. Check failed URLs before retrying."
        )
    return pages


def encode(pages):
    notes = [
        p.read_text(encoding="utf-8") for p in sorted((ROOT / "knowledge").glob("*.md"))
    ]
    day = datetime.now(timezone.utc).date()
    for page in pages:
        notes.append(
            f"# {page['kind']} | {day}\n## Source · {page['title']}\n{page['url']}\n{page['body']}"
        )
    content = json.dumps(notes, ensure_ascii=False).encode()
    if len(content) > LIMIT:
        raise ValueError("Pack exceeds 5 MiB")
    return content


def save(pages, folder):
    content = encode(pages)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        tmp = Path(tmp)
        key = folder / "local-signing-key"
        if not key.exists():
            subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", key], check=True
            )
        signer = "rfp-library " + key.with_suffix(".pub").read_text()
        trust = folder / "allowed_signers"
        if not trust.exists():
            trust.write_text(signer)
        pack = tmp / "library.json"
        pack.write_bytes(content)
        subprocess.run(
            ["ssh-keygen", "-Y", "sign", "-f", key, "-n", "rfp-assist", pack],
            check=True,
        )
        subprocess.run(
            [
                "ssh-keygen",
                "-Y",
                "verify",
                "-f",
                trust,
                "-I",
                "rfp-library",
                "-n",
                "rfp-assist",
                "-s",
                tmp / "library.json.sig",
            ],
            input=content,
            check=True,
        )
        (tmp / "manifest.json").write_text(
            json.dumps(
                [{k: v for k, v in p.items() if k != "body"} for p in pages], indent=2
            )
        )
        for name in ("manifest.json", "library.json.sig", "library.json"):
            (tmp / name).replace(folder / name)
    print(
        f"Saved {len(pages)} pages plus bundled notes in {folder}. Disconnect and run make start."
    )


if __name__ == "__main__":
    os.umask(0o077)
    if (OUT.parent / "library.json").exists():
        raise SystemExit(
            "A provisioned signed library is active. See UPDATES.md before changing it."
        )
    save(collect(), OUT)
