"""Extract plain text from an uploaded CV (PDF, DOCX or TXT) and validate the upload."""
import io, zipfile
from xml.etree import ElementTree

from app.config import MAX_BYTES
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

class UserError(Exception):
    """A problem the user can fix (shown in the UI as-is). Maps to HTTP 400."""

def extract_text(name: str, data: bytes) -> str:
    n = (name or "").lower()
    if not data: raise UserError("This file is empty. Choose a different file.")
    if len(data) > MAX_BYTES: raise UserError(f"This file is larger than {MAX_BYTES // 1048576} MB. Compress it or remove images.")
    try:
        if n.endswith(".pdf"):
            from pypdf import PdfReader
            return " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)
        if n.endswith(".docx"):
            with zipfile.ZipFile(io.BytesIO(data)) as z: root = ElementTree.fromstring(z.read("word/document.xml"))
            return "\n".join("".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p"))
        if n.endswith(".txt"): return data.decode("utf-8", "ignore")
    except Exception:
        raise UserError("We could not open this file. Re-export it as PDF or DOCX and try again.")
    raise UserError("This file is not a PDF, DOCX or TXT. Save your CV in one of these formats.")
