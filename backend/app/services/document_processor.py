"""
Document processing service
Handles PDF, TXT, DOCX file processing and text extraction
"""

import os
import hashlib
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

# Document processing libraries
import pypdf
from docx import Document
import pandas as pd

from ..models.document import DocumentChunk, DocumentType

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Main document processing class"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process a document and extract text content
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            file_path = Path(file_path)
            file_type = self._get_file_type(file_path)
            
            # Extract text based on file type
            if file_type == DocumentType.PDF:
                content = self._extract_pdf_text(file_path)
            elif file_type == DocumentType.DOCX:
                content = self._extract_docx_text(file_path)
            elif file_type == DocumentType.TXT:
                content = self._extract_txt_text(file_path)
            elif file_type == DocumentType.MD:
                content = self._extract_txt_text(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
            
            # Generate document ID
            doc_id = self._generate_document_id(file_path)
            
            # Create chunks
            chunks = self._create_chunks(content, doc_id)
            
            return {
                "document_id": doc_id,
                "filename": file_path.name,
                "file_type": file_type,
                "content": content,
                "chunks": chunks,
                "size": file_path.stat().st_size,
                "status": "completed"
            }
            
        except Exception as e:
            logger.error(f"Error processing document {file_path}: {str(e)}")
            return {
                "document_id": None,
                "filename": file_path.name,
                "file_type": file_type,
                "content": "",
                "chunks": [],
                "size": 0,
                "status": "failed",
                "error": str(e)
            }
    
    def _get_file_type(self, file_path: Path) -> DocumentType:
        """Determine file type from extension"""
        extension = file_path.suffix.lower()
        
        if extension == ".pdf":
            return DocumentType.PDF
        elif extension == ".docx":
            return DocumentType.DOCX
        elif extension == ".txt":
            return DocumentType.TXT
        elif extension == ".md":
            return DocumentType.MD
        else:
            raise ValueError(f"Unsupported file extension: {extension}")
    
    def _extract_pdf_text(self, file_path: Path) -> str:
        """Extract text from PDF file"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                text = ""
                
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
                
                return text.strip()
        except Exception as e:
            logger.error(f"Error extracting PDF text: {str(e)}")
            return ""
    
    def _extract_docx_text(self, file_path: Path) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting DOCX text: {str(e)}")
            return ""
    
    def _extract_txt_text(self, file_path: Path) -> str:
        """Extract text from TXT/MD file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read().strip()
        except Exception as e:
            logger.error(f"Error extracting text: {str(e)}")
            return ""
    
    def _generate_document_id(self, file_path: Path) -> str:
        """Generate unique document ID"""
        # Use file path and modification time for ID
        file_info = f"{file_path}_{file_path.stat().st_mtime}"
        return hashlib.md5(file_info.encode()).hexdigest()
    
    def _create_chunks(self, content: str, document_id: str, chunk_size: int = 1000, overlap: int = 200) -> List[DocumentChunk]:
        """
        Split content into semantic chunks based on sections and events
        
        Args:
            content: Full text content
            document_id: Document identifier
            chunk_size: Maximum characters per chunk (fallback)
            overlap: Overlap between chunks (not used in semantic chunking)
            
        Returns:
            List of document chunks
        """
        if not content:
            return []
        
        # Use semantic chunking for better event separation
        return self._create_semantic_chunks(content, document_id)
    
    def _create_semantic_chunks(self, content: str, document_id: str) -> List[DocumentChunk]:
        """
        Create chunks based on semantic boundaries (sections and events)
        
        Args:
            content: Full text content
            document_id: Document identifier
            
        Returns:
            List of document chunks
        """
        import re
        
        chunks = []
        chunk_index = 0
        
        # First, extract the primary person's name from the entire document
        primary_person = self._extract_primary_person(content)
        
        # Define section and event patterns
        section_patterns = [
            r'^[A-Z][A-Z\s&]+$',  # Section headers like "EVENTS & CELEBRATIONS"
            r'^[A-Z][a-z\s]+:$',  # Subsection headers like "PROFILE INFORMATION:"
        ]
        
        event_patterns = [
            r'Wedding Anniversary - \d{4}',
            r"Aarav's \d+ Birthday Party - \d{4}",
            r'Housewarming Party - \d{4}',
            r'Goa Family Trip',
            r'Delhi Visit \(Family Function\)',
            r'Mumbai Business Trip',
        ]
        
        # Split content into lines for better processing
        lines = content.split('\n')
        current_chunk = []
        current_section = "General"
        current_event = None
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Check if this is a section header
            is_section = any(re.match(pattern, line) for pattern in section_patterns)
            is_event = any(re.search(pattern, line) for pattern in event_patterns)
            
            if is_section:
                # Save current chunk if it has content
                if current_chunk:
                    chunk_content = '\n'.join(current_chunk).strip()
                    if chunk_content:
                        chunk = self._create_chunk_from_content(
                            chunk_content, document_id, chunk_index, 
                            current_section, current_event, primary_person
                        )
                        chunks.append(chunk)
                        chunk_index += 1
                
                # Start new section
                current_chunk = [line]
                current_section = line
                current_event = None
                
            elif is_event:
                # Save current chunk if it has content
                if current_chunk:
                    chunk_content = '\n'.join(current_chunk).strip()
                    if chunk_content:
                        chunk = self._create_chunk_from_content(
                            chunk_content, document_id, chunk_index,
                            current_section, current_event, primary_person
                        )
                        chunks.append(chunk)
                        chunk_index += 1
                
                # Start new event
                current_chunk = [line]
                current_event = line
                
            else:
                # Add line to current chunk
                current_chunk.append(line)
            
            i += 1
        
        # Save the last chunk
        if current_chunk:
            chunk_content = '\n'.join(current_chunk).strip()
            if chunk_content:
                chunk = self._create_chunk_from_content(
                    chunk_content, document_id, chunk_index,
                    current_section, current_event, primary_person
                )
                chunks.append(chunk)
        
        return chunks
    
    def _create_chunk_from_content(self, content: str, document_id: str, chunk_index: int, 
                                 section: str, event: str = None, primary_person: str = None) -> DocumentChunk:
        """
        Create a DocumentChunk with semantic metadata
        
        Args:
            content: Chunk content
            document_id: Document identifier
            chunk_index: Index of the chunk
            section: Section name
            event: Event name (if applicable)
            primary_person: Primary person's name for this document
            
        Returns:
            DocumentChunk object
        """
        # Extract event metadata
        event_metadata = self._extract_event_metadata(content, event)
        
        # Use provided primary person or extract from content
        if primary_person:
            person_name = primary_person
        else:
            person_name = self._extract_primary_person(content)
        
        return DocumentChunk(
            id=f"{document_id}_chunk_{chunk_index}",
            document_id=document_id,
            content=content,
            chunk_index=chunk_index,
            start_char=0,  # Will be calculated properly in real implementation
            end_char=len(content),
            metadata={
                "chunk_size": len(content),
                "section": section,
                "event": event,
                "event_type": event_metadata.get("event_type"),
                "event_year": event_metadata.get("event_year"),
                "event_date": event_metadata.get("event_date"),
                "is_event_chunk": event is not None,
                "primary_person": person_name
            }
        )
    
    def _extract_primary_person(self, content: str) -> str:
        """
        Extract the primary person's name from content
        
        Args:
            content: Chunk content
            
        Returns:
            Primary person's name or "Unknown"
        """
        import re
        
        # Look for "Name:" pattern in profile information
        name_match = re.search(r'Name:\s*([^\\n]+)', content)
        if name_match:
            return name_match.group(1).strip()
        
        # Look for other name patterns
        name_patterns = [
            r'^Name:\s*([^\\n]+)',
            r'^([A-Z][a-z]+\s+[A-Z][a-z]+)\s*$',  # Full name on its own line
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, content, re.MULTILINE)
            if match:
                return match.group(1).strip()
        
        return "Unknown"
    
    def _extract_event_metadata(self, content: str, event: str) -> dict:
        """
        Extract metadata from event content
        
        Args:
            content: Event content
            event: Event name
            
        Returns:
            Dictionary with event metadata
        """
        import re
        
        metadata = {}
        
        if event:
            # Extract event type
            if "Wedding Anniversary" in event:
                metadata["event_type"] = "Wedding Anniversary"
            elif "Birthday Party" in event:
                metadata["event_type"] = "Birthday Party"
            elif "Housewarming Party" in event:
                metadata["event_type"] = "Housewarming Party"
            elif "Family Trip" in event:
                metadata["event_type"] = "Family Trip"
            elif "Business Trip" in event:
                metadata["event_type"] = "Business Trip"
            else:
                metadata["event_type"] = "Other Event"
            
            # Extract year
            year_match = re.search(r'(\d{4})', event)
            if year_match:
                metadata["event_year"] = year_match.group(1)
        
        # Extract date from content
        date_match = re.search(r'Date:\s*([^\\n]+)', content)
        if date_match:
            metadata["event_date"] = date_match.group(1).strip()
        
        return metadata
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all documents in the data directory"""
        documents = []
        
        for file_path in self.data_dir.iterdir():
            if file_path.is_file():
                try:
                    file_type = self._get_file_type(file_path)
                    doc_id = self._generate_document_id(file_path)
                    
                    documents.append({
                        "id": doc_id,
                        "filename": file_path.name,
                        "file_type": file_type,
                        "size": file_path.stat().st_size,
                        "path": str(file_path)
                    })
                except ValueError:
                    # Skip unsupported file types
                    continue
        
        return documents
