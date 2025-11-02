

    # agents/rag_services.py

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.document_loaders import PyMuPDFLoader, Docx2txtLoader
from langchain_core.documents import Document
import logging

logger = logging.getLogger(__name__)

def chunk_documents(documents: list[Document]):
    """Splits LangChain documents into smaller chunks."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=512,
        chunk_overlap=64,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    chunks = splitter.split_documents(documents)
    return chunks

def extract_text_from_file(file_path: str):
    """Extracts text from a file path using LangChain loaders."""
    if file_path.lower().endswith(".pdf"):
        loader = PyMuPDFLoader(file_path)
    elif file_path.lower().endswith(".docx"):
        loader = Docx2txtLoader(file_path)
    else:
        # Fallback for other text-based files if needed
        raise ValueError(f"Unsupported file type for RAG processing: {file_path}")
    return loader.load()
    
    
    
    