import io
from typing import Optional
from pathlib import Path

try:
    import PyPDF2
    HAS_PDF = True
except ImportError:
    HAS_PDF = False

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


class DocumentParser:
    """Parse various document formats into text."""
    
    @staticmethod
    def parse(content: bytes, filename: str) -> str:
        """Parse document content based on file extension."""
        extension = Path(filename).suffix.lower()
        
        if extension == '.pdf':
            return DocumentParser._parse_pdf(content)
        elif extension == '.docx':
            return DocumentParser._parse_docx(content)
        elif extension in ['.txt', '.md', '.csv']:
            return content.decode('utf-8', errors='ignore')
        else:
            # Try to decode as text for unknown formats
            try:
                return content.decode('utf-8', errors='ignore')
            except:
                raise ValueError(f"Unsupported file format: {extension}")
    
    @staticmethod
    def _parse_pdf(content: bytes) -> str:
        """Extract text from PDF."""
        if not HAS_PDF:
            raise ImportError("PyPDF2 is required for PDF parsing. Install with: pip install PyPDF2")
        
        text = ""
        pdf_file = io.BytesIO(content)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        
        return text.strip()
    
    @staticmethod
    def _parse_docx(content: bytes) -> str:
        """Extract text from DOCX."""
        if not HAS_DOCX:
            raise ImportError("python-docx is required for DOCX parsing. Install with: pip install python-docx")
        
        text = ""
        doc_file = io.BytesIO(content)
        doc = Document(doc_file)
        
        for para in doc.paragraphs:
            text += para.text + "\n"
        
        # Also extract from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
        
        return text.strip()
    
    @staticmethod
    def get_supported_formats() -> list:
        """Return list of supported file formats."""
        formats = ['.txt', '.md', '.csv']
        if HAS_PDF:
            formats.append('.pdf')
        if HAS_DOCX:
            formats.append('.docx')
        return formats
