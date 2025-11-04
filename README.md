# Personal RAG Assistant

A privacy-first RAG (Retrieval-Augmented Generation) assistant for managing and querying your personal documents.

## 🎯 Features

- **Document Processing**: PDF, TXT, DOCX, Markdown support
- **Smart Search**: FAISS-powered similarity search
- **Local LLM**: Ollama integration for privacy
- **Modern UI**: React chat interface
- **Offline Capable**: Everything runs locally

## 🏗️ Architecture

```
Documents → Processing → Embeddings → FAISS → Retrieval → Ollama LLM → Chat UI
```

## 📁 Project Structure

```
rag-assistant/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── main.py         # FastAPI application
│   │   ├── models/         # Data models
│   │   ├── services/       # Core services
│   │   └── utils/          # Utilities
│   ├── data/               # Your documents go here
│   ├── storage/            # FAISS indexes & embeddings
│   └── requirements.txt    # Python dependencies
├── frontend/               # Next.js frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Next.js pages
│   │   ├── styles/         # CSS/SCSS files
│   │   └── utils/          # Frontend utilities
│   ├── public/             # Static assets
│   └── package.json        # Node dependencies
└── README.md
```

## 🚀 Quick Start

1. **Install Dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Add Your Documents**:
   - Place your documents in `backend/data/`

3. **Start Backend**:
   ```bash
   cd backend
   python -m app.main
   ```

4. **Start Frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## 📊 Supported Document Types

- **PDF**: Bank statements, certificates, reports
- **Text**: Notes, lists, personal records
- **Word**: Contracts, agreements, documents
- **Markdown**: Documentation, notes

## 🔒 Privacy

- All processing happens locally
- No data sent to external servers
- Your documents stay on your computer
- Complete data ownership

## 💾 Storage Requirements

- **3GB text data** → ~15-20GB embeddings
- **Recommended RAM**: 8-16GB
- **Storage**: ~25-30GB total
