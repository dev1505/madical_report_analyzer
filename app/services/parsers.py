from io import BytesIO
from typing import Union

from docx import Document
from pypdf import PdfReader


class Parsers:
    @staticmethod
    def parse_pdf(file_content: Union[bytes, BytesIO]) -> str:
        file_content = (
            BytesIO(file_content) if isinstance(file_content, bytes) else file_content
        )
        reader = PdfReader(file_content)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text.strip()

    @staticmethod
    def parse_docx(file_content: Union[bytes, BytesIO]) -> str:
        file_content = (
            BytesIO(file_content) if isinstance(file_content, bytes) else file_content
        )
        doc = Document(file_content)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text.strip()
