"""Run inside the built worker with no network or database required."""

import base64
import sys
from io import BytesIO

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.documents import Problem, export, extract


def sample_pdf():
    writer = PdfWriter()
    page = writer.add_blank_page(600, 800)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page["/Resources"][NameObject("/Font")] = DictionaryObject(
        {NameObject("/F1"): font}
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 50 650 Td (Tender criteria) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def read(name, data):
    return extract(name, base64.b64encode(data))


if __name__ == "__main__":
    assert read("terms.TXT", "£150".encode("utf-8-sig")) == "£150"
    assert "Tender criteria" in read("brief.pdf", sample_pdf())
    assert "Example" in extract(
        "test.docx", export({"name": "Example", "questions": []})
    )
    for data in (b"Plain text", bytes.fromhex("d0cf11e0a1b11ae1") + bytes(512)):
        try:
            read("broken.doc", data)
        except Problem as err:
            assert "DOC" in str(err) and "rebuilding" not in str(err)
        else:
            raise AssertionError("Invalid Word file accepted")
    # A locally supplied Word 97–2003 test file can exercise positive extraction.
    if len(sys.argv) > 1:
        assert sys.argv[1] in read("test.DOC", sys.stdin.buffer.read())
    print("Document import checks passed.")
