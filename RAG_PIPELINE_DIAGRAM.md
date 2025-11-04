# RAG System Pipeline Diagram

## 🏗️ System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          RAG ASSISTANT SYSTEM                                │
│                         (Retrieval-Augmented Generation)                     │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Complete Data Flow Pipeline

```
                    ┌──────────────────────────────────┐
                    │       FRONTEND (Next.js)         │
                    │  ┌───────────────────────────┐   │
                    │  │  Components:              │   │
                    │  │  • ChatInterface.tsx      │   │
                    │  │  • DocumentUpload.tsx     │   │
                    │  │  • Sidebar.tsx            │   │
                    │  └───────────────────────────┘   │
                    └──────────────┬───────────────────┘
                                   │ HTTP API Calls
                                   │ (REST API)
                    ┌──────────────▼───────────────────┐
                    │    BACKEND (FastAPI Server)      │
                    │         Port: 8000               │
                    │  ┌───────────────────────────┐   │
                    │  │  API Endpoints:           │   │
                    │  │  • POST /api/upload       │   │
                    │  │  • POST /api/chat         │   │
                    │  │  • POST /api/search       │   │
                    │  │  • GET  /api/documents    │   │
                    │  │  • GET  /api/status       │   │
                    │  └───────────────────────────┘   │
                    └──────────────┬───────────────────┘
                                   │
                    ┌──────────────▼───────────────────┐
                    │       RAG SERVICE                │
                    │   (Orchestration Layer)          │
                    └─────────┬──────────┬─────────────┘
                              │          │
                ┌─────────────▼──┐     ┌▼────────────────┐
                │   Document     │     │   Embedding     │
                │   Processor    │────▶│   Service       │
                └─────────────┬──┘     └┬────────────────┘
                              │         │
                              │         │
                              │         └───────────────┐
                              │                         │
                              │                         ▼
                              │              ┌──────────────────┐
                              │              │  FAISS Vector DB │
                              │              │  (faiss_index)   │
                              │              └──────────────────┘
                              │              ┌──────────────────┐
                              │              │ Chunk Metadata   │
                              │              │  (pickle file)   │
                              │              └──────────────────┘
                              │
                    ┌─────────▼───────────┐
                    │    LLM Service      │
                    │   (Ollama Client)   │
                    └─────────┬───────────┘
                              │
                    ┌─────────▼───────────┐
                    │  OLLAMA  LLM Server  │
                    │  Port: 11434        │
                    │  Model: gemma3      │
                    └─────────────────────┘
```

---

## 📤 Document Upload & Indexing Pipeline

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. DOCUMENT UPLOAD FLOW                                                 │
└─────────────────────────────────────────────────────────────────────────┘

User Upload
    │
    ├─ PDF (.pdf)
    ├─ Word Doc (.docx)
    ├─ Text File (.txt)
    └─ Markdown (.md)
          │
          ▼
┌──────────────────────────┐
│  Frontend Upload         │
│  (DocumentUpload.tsx)    │
└───────────┬──────────────┘
            │ FormData
            ▼
┌──────────────────────────┐
│  POST /api/upload        │
│  (FastAPI Endpoint)      │
└───────────┬──────────────┘
            │ Save to data/
            ▼
┌──────────────────────────────────────────────────────┐
│  DocumentProcessor.process_document()                │
│  ───────────────────────────────────────             │
│  Step 1: Detect file type                            │
│  Step 2: Extract text content:                       │
│          • PDF  → pypdf.PdfReader                    │
│          • DOCX → python-docx                        │
│          • TXT  → read file                          │
│  Step 3: Generate document ID (MD5 hash)             │
│  Step 4: Create chunks (size: 1000, overlap: 200)    │
│          • Split by sentence boundaries              │
│          • Each chunk gets unique ID                 │
└───────────┬──────────────────────────────────────────┘
            │ List[DocumentChunk]
            ▼
┌──────────────────────────────────────────────────────┐
│  EmbeddingService.add_document_chunks()              │
│  ───────────────────────────────────────             │
│  Step 1: Generate embeddings                         │
│          Model: all-MiniLM-L6-v2                     │
│          (SentenceTransformer)                       │
│  Step 2: Create/Update FAISS index                   │
│          Type: IndexFlatL2 (L2 distance)             │
│  Step 3: Store chunk metadata                        │
│  Step 4: Save to disk                                │
│          • storage/faiss_index.faiss                 │
│          • storage/chunk_metadata.pkl                │
└───────────┬──────────────────────────────────────────┘
            │
            ▼
┌──────────────────────────┐
│  Storage Layer           │
│  ─────────────           │
│  ✓ FAISS Index           │
│  ✓ Chunk Metadata        │
│  ✓ Original Files        │
└──────────────────────────┘
```

---

## 💬 Query/Chat Pipeline (RAG Flow)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 2. QUERY & RETRIEVAL FLOW                                               │
└─────────────────────────────────────────────────────────────────────────┘

User Query: "What is my Aadhar number?"
    │
    ▼
┌──────────────────────────┐
│  ChatInterface.tsx       │
│  (Frontend Component)    │
└───────────┬──────────────┘
            │ ChatRequest JSON
            ▼
┌──────────────────────────┐
│  POST /api/chat          │
│  (FastAPI Endpoint)      │
└───────────┬──────────────┘
            │
            ▼
┌──────────────────────────────────────────────────────┐
│  RAGService.chat()                                   │
│  ──────────────────                                  │
│  Orchestrates the complete RAG pipeline              │
└───────────┬──────────────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────────────────────┐
│  RETRIEVAL PHASE                                     │
│  ───────────────                                     │
│  EmbeddingService.search_similar(query, k=5)         │
│                                                      │
│  Step 1: Generate query embedding                    │
│          query → [384-dim vector]                    │
│                                                      │
│  Step 2: Search FAISS index                          │
│          • Find k nearest neighbors (L2 distance)    │
│          • Returns indices + distances               │
│                                                      │
│  Step 3: Retrieve chunk metadata                     │
│          • Chunk content                             │
│          • Document ID                               │
│          • Relevance score                           │
└───────────┬──────────────────────────────────────────┘
            │ Top-K relevant chunks
            │ (e.g., 5 most similar)
            ▼
┌──────────────────────────────────────────────────────┐
│  GENERATION PHASE                                    │
│  ────────────────                                    │
│  LLMService.generate_response()                      │
│                                                      │
│  Step 1: Build context from retrieved chunks         │
│          Document 1 (score: 0.85): [chunk text]      │
│          Document 2 (score: 0.78): [chunk text]      │
│          ...                                         │
│                                                      │
│  Step 2: Create RAG prompt                           │
│          System: "You are a helpful assistant..."    │
│          Context: [Retrieved documents]              │
│          Question: [User query]                      │
│                                                      │
│  Step 3: Call Ollama API                             │
│          POST http://localhost:11434/api/generate    │
│          Model: gemma3                               │
│          Temperature: 0.7                            │
│                                                      │
│  Step 4: Stream/Get response                         │
└───────────┬──────────────────────────────────────────┘
            │ Generated answer
            ▼
┌──────────────────────────────────────────────────────┐
│  Format Response                                     │
│  ───────────────                                     │
│  {                                                   │
│    "response": "Your Aadhar number is...",           │
│    "sources": [chunk1, chunk2, ...],                 │
│    "timestamp": "2025-10-17T...",                    │
│    "chunks_retrieved": 5                             │
│  }                                                   │
└───────────┬──────────────────────────────────────────┘
            │ ChatResponse JSON
            ▼
┌──────────────────────────┐
│  Frontend Display        │
│  • Show answer           │
│  • Display sources       │
│  • Show confidence       │
└──────────────────────────┘
```

---

## 🔧 System Components Details

### **Frontend Stack** (Port 3000)
```
┌─────────────────────────────────────────┐
│  Next.js + React + TypeScript           │
│  ─────────────────────────────          │
│  • ChatInterface.tsx                    │
│    - Message display                    │
│    - Input handling                     │
│    - Source citations                   │
│                                         │
│  • DocumentUpload.tsx                   │
│    - File drag & drop                   │
│    - Upload progress                    │
│    - Document list                      │
│                                         │
│  • Sidebar.tsx                          │
│    - Navigation                         │
│    - System status                      │
│                                         │
│  • utils/api.ts                         │
│    - API client functions               │
│    - Error handling                     │
└─────────────────────────────────────────┘
```

### **Backend Stack** (Port 8000)
```
┌─────────────────────────────────────────┐
│  FastAPI + Python                       │
│  ────────────────                       │
│  • main.py                              │
│    - API endpoints                      │
│    - CORS middleware                    │
│    - Request validation                 │
│                                         │
│  • Models                               │
│    - chat.py (ChatRequest/Response)     │
│    - document.py (DocumentChunk)        │
│                                         │
│  • Services                             │
│    - rag_service.py (orchestration)     │
│    - document_processor.py (parsing)    │
│    - embedding_service.py (vectors)     │
│    - llm_service.py (Ollama client)     │
└─────────────────────────────────────────┘
```

### **Storage Layer**
```
┌─────────────────────────────────────────┐
│  File System Storage                    │
│  ──────────────────                     │
│  data/                                  │
│  ├─ adhar_card.txt                      │
│  ├─ INTENSHIP REPORT.txt                │
│  └─ PERSONAL INFORMATION DATABASE.txt   │
│                                         │
│  storage/                               │
│  ├─ faiss_index.faiss (vector index)    │
│  └─ chunk_metadata.pkl (metadata)       │
└─────────────────────────────────────────┘
```

### **External Services**
```
┌─────────────────────────────────────────┐
│  Ollama LLM Server                      │
│  ────────────────                       │
│  • Port: 11434                          │
│  • Model: gemma3                        │
│  • API: /api/generate                   │
│  • API: /api/chat                       │
│  • API: /api/tags                       │
└─────────────────────────────────────────┘
```

---

## 🔄 Key Data Transformations

```
1. Document → Text
   ├─ PDF     → pypdf.PdfReader.extract_text()
   ├─ DOCX    → python-docx.Document.paragraphs
   └─ TXT/MD  → file.read()

2. Text → Chunks
   ├─ Chunk Size: 1000 characters
   ├─ Overlap: 200 characters
   └─ Boundary: Sentence-aware splitting

3. Chunks → Embeddings
   ├─ Model: all-MiniLM-L6-v2 (SentenceTransformer)
   ├─ Dimension: 384
   └─ Format: float32 numpy array

4. Embeddings → FAISS Index
   ├─ Index Type: IndexFlatL2 (exact L2 distance)
   ├─ Search: k-nearest neighbors
   └─ Distance Metric: L2 (Euclidean)

5. Query → Embedding → Similar Chunks
   ├─ Query embedding (384-dim vector)
   ├─ FAISS search (returns indices + distances)
   └─ Metadata lookup (get chunk content)

6. Chunks + Query → Prompt
   ├─ System prompt (instructions)
   ├─ Context (retrieved chunks)
   ├─ Conversation history (optional)
   └─ User question

7. Prompt → LLM → Response
   ├─ Ollama API call
   ├─ Temperature: 0.7
   ├─ Max tokens: 1000
   └─ Stream: false
```

---

## 📈 Data Flow Summary

### **Indexing Pipeline (Write Path)**
```
User Upload → Save File → Extract Text → Create Chunks → 
Generate Embeddings → Store in FAISS → Save Metadata → Done
```

### **Query Pipeline (Read Path)**
```
User Query → Generate Query Embedding → Search FAISS → 
Retrieve Top-K Chunks → Build Context → Call LLM → 
Generate Response → Format Results → Return to User
```

---

## 🎯 Key Technologies

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Frontend** | Next.js, React, TypeScript, Tailwind CSS | User interface |
| **Backend** | FastAPI, Python | API server |
| **Document Processing** | pypdf, python-docx | Text extraction |
| **Embeddings** | SentenceTransformers (all-MiniLM-L6-v2) | Vector generation |
| **Vector DB** | FAISS (IndexFlatL2) | Similarity search |
| **LLM** | Ollama (gemma3 model) | Text generation |
| **Storage** | File system (pickle, binary) | Persistence |

---

## 🔐 API Endpoints Reference

```
GET  /                        → Root info
GET  /api/health              → Health check
POST /api/chat                → Main RAG chat
POST /api/upload              → Upload documents
GET  /api/documents           → List documents
POST /api/search              → Direct search (no LLM)
DELETE /api/documents/{id}    → Delete document
GET  /api/status              → System status
POST /api/reindex             → Reindex all documents
```

---

## 🚀 System Characteristics

- **Embedding Model Dimension**: 384
- **Default Chunk Size**: 1000 characters
- **Chunk Overlap**: 200 characters
- **Default Retrieval Count (k)**: 5 chunks
- **FAISS Index Type**: IndexFlatL2 (exact search)
- **LLM Temperature**: 0.7
- **LLM Max Tokens**: 1000
- **Frontend Port**: 3000
- **Backend Port**: 8000
- **Ollama Port**: 11434

---

## 📝 Notes

1. **Semantic Search**: Uses cosine similarity via L2 distance in FAISS
2. **Context Window**: Top-5 most relevant chunks used as context
3. **Conversation History**: Optional, last 5 messages included
4. **Document Types**: PDF, DOCX, TXT, MD supported
5. **Storage**: FAISS index and metadata persisted to disk
6. **LLM**: Requires Ollama server running locally with gemma3 model

---

*Generated for: RAG Sample Project*  
*Date: October 17, 2025*





