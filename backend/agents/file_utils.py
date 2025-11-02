


# agents/file_utils.py
import logging

import docx
from PyPDF2 import PdfReader
logger = logging.getLogger(__name__)

def extract_text_from_pdf(file_path):
    """Extracts all text from a given PDF file."""
    text = ""
    try:
        with open(file_path, 'rb') as f:
            reader = PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        logger.error(f"Error reading PDF file {file_path}: {e}")
    return text

def extract_text_from_docx(file_path):
    """Extracts all text from a given DOCX file."""
    try:
        doc = docx.Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])
    except Exception as e:
        logger.error(f"Error reading DOCX file {file_path}: {e}")
        return ""

def extract_text(file_path):
    """A wrapper function to handle both PDF and DOCX files."""
    if file_path.lower().endswith('.pdf'):
        return extract_text_from_pdf(file_path)
    elif file_path.lower().endswith('.docx'):
        return extract_text_from_docx(file_path)
    else:
        logger.error(f"Unsupported file format for: {file_path}")
        return ""
        