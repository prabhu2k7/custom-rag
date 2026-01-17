import PyPDF2
from docx import Document
from pathlib import Path
from typing import Dict, List
import re

class DocumentProcessor:
    def __init__(self, config):
        self.config = config
    
    async def process_document(self, file_path: Path, file_id: str, filename: str) -> Dict:
        """Process a document and extract text chunks"""
        file_extension = file_path.suffix.lower()
        
        if file_extension == '.pdf':
            text, pages = self._extract_pdf(file_path)
        elif file_extension in ['.docx', '.doc']:
            text, pages = self._extract_docx(file_path)
        elif file_extension == '.txt':
            text, pages = self._extract_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_extension}")
        
        # Clean text
        text = self._clean_text(text)
        chars = len(text)
        
        # Split into chunks
        chunks = self._split_text(text)
        
        return {
            "chunks": chunks,
            "pages": pages,
            "chars": chars,
            "text": text
        }
    
    def _extract_pdf(self, file_path: Path):
        """Extract text from PDF"""
        text_parts = []
        pages = 0
        
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            pages = len(pdf_reader.pages)
            
            for page_num in range(pages):
                page = pdf_reader.pages[page_num]
                page_text = page.extract_text()
                # Ensure we have a string (handle None case)
                if page_text is None:
                    page_text = ""
                elif not isinstance(page_text, str):
                    page_text = str(page_text)
                text_parts.append(page_text)
        
        # Filter out empty strings and join
        text_parts = [text for text in text_parts if text and isinstance(text, str)]
        return '\n\n'.join(text_parts), pages
    
    def _extract_docx(self, file_path: Path):
        """Extract text from DOCX"""
        doc = Document(file_path)
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        text = '\n\n'.join(paragraphs)
        
        # Estimate pages (rough estimate: ~500 words per page)
        words = len(text.split())
        pages = max(1, words // 500)
        
        return text, pages
    
    def _extract_txt(self, file_path: Path):
        """Extract text from TXT"""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            text = file.read()
        
        # Estimate pages
        words = len(text.split())
        pages = max(1, words // 500)
        
        return text, pages
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\[\]\"\']', ' ', text)
        return text.strip()
    
    def _split_text(self, text: str) -> List[Dict]:
        """Split text into chunks with metadata"""
        chunks = []
        chunk_size = self.config.CHUNK_SIZE
        overlap = self.config.CHUNK_OVERLAP
        
        words = text.split()
        current_chunk = []
        current_length = 0
        chunk_index = 0
        
        total_chars = 0
        for word in words:
            word_length = len(word) + 1  # +1 for space
            if current_length + word_length > chunk_size and current_chunk:
                # Save current chunk
                chunk_text = ' '.join(current_chunk)
                chunks.append({
                    "text": chunk_text,
                    "chunk_index": chunk_index,
                    "start_char": total_chars
                })
                total_chars += len(chunk_text) + 1  # +1 for potential separator
                chunk_index += 1
                
                # Start new chunk with overlap
                overlap_words = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                current_chunk = overlap_words + [word]
                current_length = sum(len(w) + 1 for w in current_chunk)
            else:
                current_chunk.append(word)
                current_length += word_length
        
        # Add remaining chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            chunks.append({
                "text": chunk_text,
                "chunk_index": chunk_index,
                "start_char": total_chars
            })
        
        return chunks
