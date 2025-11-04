"""
RAG Assistant - FastAPI Backend
Main application file with API endpoints
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Optional
import uvicorn
import os

# Import our models and services
from .models.chat import ChatRequest, ChatResponse
from .models.document import DocumentResponse
from .services.rag_service import RAGService

app = FastAPI(
    title="RAG Assistant API",
    description="Personal RAG assistant for document search and chat",
    version="1.0.0"
)

# Initialize RAG service
rag_service = RAGService()

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "RAG Assistant API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "RAG Assistant is running"
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint for RAG queries
    """
    try:
        # Use RAG service to process the query
        result = rag_service.chat(request.message)
        
        response = ChatResponse(
            response=result["response"],
            sources=result["sources"],
            timestamp=result["timestamp"],
            conversation_id=request.conversation_id
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upload")
async def upload_documents(files: List[UploadFile] = File(...)):
    """
    Upload and process documents
    """
    try:
        uploaded_files = []
        processed_files = []
        
        for file in files:
            # Save file to data directory
            file_path = f"data/{file.filename}"
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            uploaded_files.append({
                "filename": file.filename,
                "size": len(content),
                "path": file_path
            })
            
            # Process and index the document
            result = rag_service.process_and_index_document(file_path)
            processed_files.append(result)
        
        return {
            "message": f"Successfully uploaded and processed {len(files)} files",
            "uploaded_files": uploaded_files,
            "processed_files": processed_files
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/documents", response_model=List[DocumentResponse])
async def list_documents():
    """
    List all processed documents
    """
    try:
        # TODO: Implement document listing
        # Read from storage/index
        
        # Placeholder response
        documents = [
            DocumentResponse(
                id="1",
                filename="sample.pdf",
                size=1024,
                processed=True,
                chunks=10
            )
        ]
        
        return documents
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/search")
async def search_documents(query: str, limit: int = 5):
    """
    Direct document search (without LLM)
    """
    try:
        # Use RAG service to search documents
        results = rag_service.search_documents(query, limit)
        
        return {
            "query": query,
            "results": results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/documents/{document_id}")
async def delete_document(document_id: str):
    """
    Delete a document and its embeddings
    """
    try:
        # Use RAG service to remove document
        success = rag_service.remove_document(document_id)
        
        if success:
            return {
                "message": f"Document {document_id} deleted successfully"
            }
        else:
            raise HTTPException(status_code=404, detail="Document not found or could not be deleted")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status")
async def get_system_status():
    """
    Get system status and statistics
    """
    try:
        status = rag_service.get_system_status()
        return status
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/reindex")
async def reindex_all_documents():
    """
    Reindex all documents in the system
    """
    try:
        result = rag_service.reindex_all_documents()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Create data directory if it doesn't exist
    os.makedirs("data", exist_ok=True)
    os.makedirs("storage", exist_ok=True)
    
    # Run the server
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
