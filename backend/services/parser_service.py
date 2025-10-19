import PyPDF2
from docx import Document
from typing import Optional
import io


class ParserService:

    @staticmethod
    def parse_pdf(file_bytes: bytes) -> str:
        """Extract text from PDF file"""
        try:
            pdf_file = io.BytesIO(file_bytes)
            pdf_reader = PyPDF2.PdfReader(pdf_file)

            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"

            return text.strip()
        except Exception as e:
            raise ValueError(f"Error parsing PDF: {str(e)}")

    @staticmethod
    def parse_docx(file_bytes: bytes) -> str:
        """Extract text from DOCX file"""
        try:
            docx_file = io.BytesIO(file_bytes)
            doc = Document(docx_file)

            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"

            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + "\n"

            return text.strip()
        except Exception as e:
            raise ValueError(f"Error parsing DOCX: {str(e)}")

    @staticmethod
    def parse_resume(file_bytes: bytes, filename: str) -> str:
        """Parse resume based on file type"""
        if filename.lower().endswith('.pdf'):
            return ParserService.parse_pdf(file_bytes)
        elif filename.lower().endswith('.docx'):
            return ParserService.parse_docx(file_bytes)
        else:
            raise ValueError(f"Unsupported file format: {filename}")