"""
Embedding service for generating and managing text embeddings
"""

import numpy as np
import faiss
import pickle
import os
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import logging

from sentence_transformers import SentenceTransformer

from ..models.document import DocumentChunk

logger = logging.getLogger(__name__)

class EmbeddingService:
    """Service for generating and managing embeddings"""
    
    def __init__(self, 
                 model_name: str = "all-MiniLM-L6-v2",
                 storage_dir: str = "storage"):
        self.model_name = model_name
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        
        # Initialize embedding model
        self.model = None
        self.index = None
        self.chunk_metadata = {}
        
        # File paths
        self.index_path = self.storage_dir / "faiss_index.faiss"
        self.metadata_path = self.storage_dir / "chunk_metadata.pkl"
        
        # Load existing index if available
        self._load_existing_index()
    
    def _load_existing_index(self):
        """Load existing FAISS index and metadata"""
        try:
            if self.index_path.exists() and self.metadata_path.exists():
                # Load FAISS index
                self.index = faiss.read_index(str(self.index_path))
                
                # Load metadata
                with open(self.metadata_path, 'rb') as f:
                    self.chunk_metadata = pickle.load(f)
                
                logger.info(f"Loaded existing index with {self.index.ntotal} vectors")
            else:
                # Initialize new index
                self._initialize_model()
                logger.info("Initialized new embedding service")
                
        except Exception as e:
            logger.error(f"Error loading existing index: {str(e)}")
            self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the embedding model"""
        try:
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"Loaded embedding model: {self.model_name}")
        except Exception as e:
            logger.error(f"Error loading embedding model: {str(e)}")
            raise
    
    def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a list of texts
        
        Args:
            texts: List of text strings
            
        Returns:
            Numpy array of embeddings
        """
        if not self.model:
            self._initialize_model()
        
        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return embeddings.astype('float32')
        except Exception as e:
            logger.error(f"Error generating embeddings: {str(e)}")
            raise
    
    def add_document_chunks(self, chunks: List[DocumentChunk]) -> bool:
        """
        Add document chunks to the FAISS index
        
        Args:
            chunks: List of document chunks
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not chunks:
                return True
            
            # Extract text content
            texts = [chunk.content for chunk in chunks]
            
            # Generate embeddings
            embeddings = self.generate_embeddings(texts)
            
            # Initialize index if it doesn't exist
            if self.index is None:
                dimension = embeddings.shape[1]
                self.index = faiss.IndexFlatL2(dimension)
                logger.info(f"Created new FAISS index with dimension {dimension}")
            
            # Add embeddings to index
            self.index.add(embeddings)
            
            # Store metadata
            start_idx = self.index.ntotal - len(chunks)
            for i, chunk in enumerate(chunks):
                self.chunk_metadata[start_idx + i] = {
                    "chunk_id": chunk.id,
                    "document_id": chunk.document_id,
                    "content": chunk.content,
                    "chunk_index": chunk.chunk_index,
                    "metadata": chunk.metadata
                }
            
            # Save index and metadata
            self._save_index()
            
            logger.info(f"Added {len(chunks)} chunks to index. Total: {self.index.ntotal}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding chunks to index: {str(e)}")
            return False
    
    def search_similar(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar chunks using query
        
        Args:
            query: Search query text
            k: Number of results to return
            
        Returns:
            List of similar chunks with scores
        """
        try:
            if self.index is None or self.index.ntotal == 0:
                return []
            
            # Generate query embedding
            query_embedding = self.generate_embeddings([query])
            
            # Search index
            distances, indices = self.index.search(query_embedding, k)
            
            # Format results
            results = []
            for distance, idx in zip(distances[0], indices[0]):
                if idx in self.chunk_metadata:
                    metadata = self.chunk_metadata[idx]
                    results.append({
                        "chunk_id": metadata["chunk_id"],
                        "document_id": metadata["document_id"],
                        "content": metadata["content"],
                        "score": float(distance),
                        "chunk_index": metadata["chunk_index"],
                        "metadata": metadata["metadata"]
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching index: {str(e)}")
            return []
    
    def _save_index(self):
        """Save FAISS index and metadata to disk"""
        try:
            if self.index is not None:
                faiss.write_index(self.index, str(self.index_path))
            
            with open(self.metadata_path, 'wb') as f:
                pickle.dump(self.chunk_metadata, f)
                
            logger.info("Saved index and metadata to disk")
            
        except Exception as e:
            logger.error(f"Error saving index: {str(e)}")
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics about the current index"""
        if self.index is None:
            return {
                "total_vectors": 0,
                "dimension": 0,
                "model_name": self.model_name
            }
        
        return {
            "total_vectors": self.index.ntotal,
            "dimension": self.index.d,
            "model_name": self.model_name,
            "index_type": type(self.index).__name__
        }
    
    def remove_document(self, document_id: str) -> bool:
        """
        Remove all chunks for a specific document
        
        Args:
            document_id: Document ID to remove
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if self.index is None:
                return True
            
            # Find chunks to remove
            chunks_to_remove = []
            for idx, metadata in self.chunk_metadata.items():
                if metadata["document_id"] == document_id:
                    chunks_to_remove.append(idx)
            
            if not chunks_to_remove:
                return True
            
            # Note: FAISS doesn't support direct removal
            # We need to rebuild the index without the removed chunks
            self._rebuild_index_without_chunks(chunks_to_remove)
            
            logger.info(f"Removed {len(chunks_to_remove)} chunks for document {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error removing document: {str(e)}")
            return False
    
    def _rebuild_index_without_chunks(self, chunks_to_remove: List[int]):
        """Rebuild index without specified chunks"""
        try:
            # Get all remaining chunks
            remaining_metadata = {}
            remaining_texts = []
            
            for idx, metadata in self.chunk_metadata.items():
                if idx not in chunks_to_remove:
                    remaining_metadata[len(remaining_texts)] = metadata
                    remaining_texts.append(metadata["content"])
            
            if not remaining_texts:
                # No chunks left, create empty index
                self.index = None
                self.chunk_metadata = {}
            else:
                # Generate new embeddings
                embeddings = self.generate_embeddings(remaining_texts)
                
                # Create new index
                dimension = embeddings.shape[1]
                self.index = faiss.IndexFlatL2(dimension)
                self.index.add(embeddings)
                
                # Update metadata
                self.chunk_metadata = remaining_metadata
            
            # Save updated index
            self._save_index()
            
        except Exception as e:
            logger.error(f"Error rebuilding index: {str(e)}")
            raise
