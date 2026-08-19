
import os
import tempfile
import pdfplumber
from docx import Document


def extract_text_from_file(file_input) -> str:
    # 1. Extract file path/name string for extension checking
    if isinstance(file_input, str):
        file_path = file_input
    elif hasattr(file_input, "name"):
        file_path = file_input.name
    else:
        file_path = str(file_input)

    ext = os.path.splitext(file_path)[1].lower()
    text = ""

    # 2. Extract text based on file format
    if ext == ".txt":
        if hasattr(file_input, "read"):
            if hasattr(file_input, "seek"):
                file_input.seek(0)
            content = file_input.read()
            text = (
                content.decode("utf-8", errors="ignore")
                if isinstance(content, bytes)
                else content
            )
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()

    elif ext == ".pdf":
        if hasattr(file_input, "read"):
            if hasattr(file_input, "seek"):
                file_input.seek(0)
            with pdfplumber.open(file_input) as pdf:
                pages = [page.extract_text() or "" for page in pdf.pages]
                text = "\n".join(pages)
        else:
            with open(file_path, "rb") as f:
                with pdfplumber.open(f) as pdf:
                    pages = [page.extract_text() or "" for page in pdf.pages]
                    text = "\n".join(pages)

    elif ext in [".docx", ".doc"]:
        if hasattr(file_input, "read"):
            if hasattr(file_input, "seek"):
                file_input.seek(0)
            # docx requires a physical file path or a binary stream
            doc = Document(file_input)
        else:
            doc = Document(file_path)
        text = "\n".join([p.text for p in doc.paragraphs if p.text])

    else:
        raise ValueError(f"Unsupported file format: {ext}")

    return text.strip()