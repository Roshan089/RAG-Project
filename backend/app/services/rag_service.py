"""
Main RAG service that orchestrates document processing, embedding, and LLM generation
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from .document_processor import DocumentProcessor
from .embedding_service import EmbeddingService
from .llm_service import LLMService
from ..models.document import DocumentChunk

logger = logging.getLogger(__name__)

class RAGService:
    """Main RAG service orchestrating all components"""
    
    def __init__(self, 
                 data_dir: str = "data",
                 storage_dir: str = "storage",
                 ollama_url: str = "http://localhost:11434",
                 llm_model: str = "gemma3"):
        
        # Initialize services
        self.document_processor = DocumentProcessor(data_dir)
        self.embedding_service = EmbeddingService(storage_dir=storage_dir)
        self.llm_service = LLMService(base_url=ollama_url, model=llm_model)
        
        logger.info("RAG Service initialized")
    
    def process_and_index_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process a document and add it to the search index
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Processing result with document info
        """
        try:
            logger.info(f"Processing document: {file_path}")
            
            # Process document
            result = self.document_processor.process_document(file_path)
            
            if result["status"] == "failed":
                return result
            
            # Add chunks to embedding index
            chunks = result["chunks"]
            if chunks:
                success = self.embedding_service.add_document_chunks(chunks)
                if not success:
                    result["status"] = "failed"
                    result["error"] = "Failed to add chunks to embedding index"
            
            logger.info(f"Successfully processed document: {result['filename']}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing document {file_path}: {str(e)}")
            return {
                "document_id": None,
                "filename": file_path,
                "status": "failed",
                "error": str(e)
            }
    
    def search_documents(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for relevant documents using semantic similarity
        
        Args:
            query: Search query
            k: Number of results to return
            
        Returns:
            List of relevant document chunks
        """
        try:
            logger.info(f"Searching for: {query}")
            
            # Search embedding index
            results = self.embedding_service.search_similar(query, k)
                
            logger.info(f"Found {len(results)} relevant chunks")
            return results
            
        except Exception as e:
            logger.error(f"Error searching documents: {str(e)}")
            return []
    
    def chat(self, 
             message: str, 
             conversation_history: Optional[List[Dict[str, str]]] = None,
             k: int = 5) -> Dict[str, Any]:
        """
        Main chat function that performs RAG
        
        Args:
            message: User message
            conversation_history: Previous conversation
            k: Number of relevant chunks to retrieve
            
        Returns:
            Chat response with sources
        """
        try:
            logger.info(f"Processing chat message: {message}")
            
            # Search for relevant documents
            relevant_chunks = self.search_documents(message, k)
            
            # Generate response using LLM
            response_text = self.llm_service.generate_response(
                message, 
                relevant_chunks, 
                conversation_history
            )
            
            # Format sources
            sources = []
            for chunk in relevant_chunks:
                sources.append({
                    "document_id": chunk["document_id"],
                    "chunk_id": chunk["chunk_id"],
                    "content": chunk["content"][:200] + "..." if len(chunk["content"]) > 200 else chunk["content"],
                    "score": chunk["score"],
                    "metadata": chunk.get("metadata", {})
                })
            
            result = {
                "response": response_text,
                "sources": sources,
                "timestamp": datetime.now().isoformat(),
                "query": message,
                "chunks_retrieved": len(relevant_chunks)
            }
            
            logger.info(f"Generated response with {len(sources)} sources")
            return result
            
        except Exception as e:
            logger.error(f"Error in chat: {str(e)}")
            return {
                "response": "I apologize, but I encountered an error processing your request. Please try again.",
                "sources": [],
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get status of all RAG components"""
        try:
            # Check embedding service
            embedding_stats = self.embedding_service.get_index_stats()
            
            # Check LLM service
            llm_status = self.llm_service.check_ollama_status()
            
            # List documents
            documents = self.document_processor.list_documents()
            
            return {
                "embedding_service": embedding_stats,
                "llm_service": llm_status,
                "documents": {
                    "count": len(documents),
                    "list": documents
                },
                "status": "healthy" if llm_status["status"] == "running" else "degraded"
            }
            
        except Exception as e:
            logger.error(f"Error getting system status: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def remove_document(self, document_id: str) -> bool:
        """
        Remove a document from the system
        
        Args:
            document_id: Document ID to remove
            
        Returns:
            True if successful
        """
        try:
            logger.info(f"Removing document: {document_id}")
            
            # Remove from embedding index
            success = self.embedding_service.remove_document(document_id)
            
            if success:
                logger.info(f"Successfully removed document: {document_id}")
            else:
                logger.error(f"Failed to remove document: {document_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error removing document: {str(e)}")
            return False
    
    def reindex_all_documents(self) -> Dict[str, Any]:
        """
        Reindex all documents in the data directory
        
        Returns:
            Reindexing results
        """
        try:
            logger.info("Starting full reindexing")
            
            # Clear existing index
            self.embedding_service.index = None
            self.embedding_service.chunk_metadata = {}
            
            # Process all documents
            documents = self.document_processor.list_documents()
            results = []
            
            for doc in documents:
                result = self.process_and_index_document(doc["path"])
                results.append(result)
            
            successful = sum(1 for r in results if r["status"] == "completed")
            failed = len(results) - successful
            
            logger.info(f"Reindexing complete: {successful} successful, {failed} failed")
            
            return {
                "status": "completed",
                "total_documents": len(documents),
                "successful": successful,
                "failed": failed,
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Error during reindexing: {str(e)}")
            return {
                "status": "failed",
                "error": str(e)
            }
