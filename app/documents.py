"""Parse a bounded amount of text, without executing macros or fetching links."""

import base64
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.table import Table
from openpyxl import load_workbook
from pypdf import PdfReader


class Problem(Exception):
    """Messages safe to display locally."""


def bounded(lines):
    total = 0
    result = []
    for line in lines:
        total += len(line) + 1
        if total > 300_000:
            raise Problem("Split the document into sections under 300,000 characters.")
        result.append(line)
    return "\n".join(result).strip()


def spreadsheet(stream):
    book = load_workbook(stream, read_only=True, data_only=True, keep_links=False)
    for sheet in book:
        if sheet.sheet_state != "visible":
            continue
        if (sheet.max_column or 0) > 300 or (sheet.max_row or 0) > 12000:
            raise Problem("Please select a smaller spreadsheet area.")
        for i, row in enumerate(sheet.values, 1):
            if any(x is not None for x in row):
                yield f"{sheet.title} row {i} | " + " | ".join(
                    "" if v is None else str(v) for v in row
                )


def word(stream):
    for item in Document(stream).iter_inner_content():
        if isinstance(item, Table):
            for row in item.rows:
                yield " | ".join(c.text for c in row.cells)
        else:
            yield item.text


def pdf(stream):
    for i, page in enumerate(PdfReader(stream).pages, 1):
        text = page.extract_text()
        if not text.strip():
            raise Problem(
                f"Page {i} has no searchable text. Check blank pages or use local OCR before importing."
            )
        yield f"[Page {i}]\n{text}"


def extract(name, encoded):
    try:
        suffix = Path(name).suffix.lower()
        data = base64.b64decode(encoded, validate=True)
        if len(data) > 12 * 1024**2:
            raise Problem("Each upload must be under 12 MiB.")
        stream = BytesIO(data)
        if suffix in {".xlsx", ".docx"}:
            with ZipFile(stream) as archive:
                files = archive.infolist()
                if len(files) > 2000 or sum(f.file_size for f in files) > 40 * 1024**2:
                    raise Problem("This Office archive is too large.")
                if any("vbaproject" in f.filename.lower() for f in files):
                    raise Problem("Remove macros before importing.")
            stream.seek(0)
            return bounded((word if suffix == ".docx" else spreadsheet)(stream))
        if suffix == ".pdf":
            return bounded(pdf(stream))
        if suffix in {".txt", ".md"}:
            return bounded(data.decode("utf-8-sig").splitlines())
        raise Problem("Choose a PDF, DOCX, XLSX, TXT or Markdown file.")
    except Problem:
        raise
    except Exception:
        raise Problem(
            "Could not read the file. Check its format or paste the extracted text."
        ) from None


def export(project):
    doc = Document()
    doc.add_heading(project["name"], 0)
    for q in project["questions"]:
        doc.add_heading(q["title"], 1)
        for paragraph in q["draft"].split("\n"):
            doc.add_paragraph(paragraph)
    buf = BytesIO()
    doc.save(buf)
    return base64.b64encode(buf.getvalue()).decode("ascii")
