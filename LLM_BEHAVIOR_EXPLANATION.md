# 🤖 LLM Behavior in RAG Pipeline - Explained

## 🎯 Why Your LLM Can't Answer Questions Outside Your Documents

Your RAG system is **intentionally designed** to only answer questions based on the documents you've uploaded. This is called **"grounding"** and it's a key feature of RAG systems.

---

## 🔍 Current Behavior (Document-Grounded RAG)

### **What Happens When You Ask a Question:**

```
┌─────────────────────────────────────────────────────────────────────┐
│  USER ASKS: "What is my Aadhar number?"                             │
└────────────────┬────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 1: Search Your Documents                                      │
│  ──────────────────────────────                                     │
│  • Query embedded as vector                                         │
│  • FAISS searches for similar chunks in YOUR documents              │
│  • Returns top 5 most relevant chunks                               │
│  • Result: "Aadhar: 1234-5678-9012" (from your documents)           │
└────────────────┬────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 2: Create Restricted Prompt                                   │
│  ────────────────────────────                                       │
│  System Prompt (Line 78-87 in llm_service.py):                      │
│                                                                      │
│  "You are a helpful personal assistant that answers questions       │
│   based on the PROVIDED DOCUMENTS.                                  │
│                                                                      │
│   Use the context below to answer the user's question.              │
│   If the information is NOT AVAILABLE in the context,               │
│   say so clearly."                                                  │
│                                                                      │
│  Context from documents:                                            │
│  [Your retrieved chunks about Aadhar number]                        │
│                                                                      │
│  User Question: What is my Aadhar number?                           │
└────────────────┬────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 3: LLM (Ollama/Gemma3) Responds                               │
│  ───────────────────────────────────                                │
│  ✅ SUCCESS: "Your Aadhar number is 1234-5678-9012"                 │
│     (Found in your documents)                                       │
└─────────────────────────────────────────────────────────────────────┘
```

---

### **What Happens with Questions OUTSIDE Your Documents:**

```
┌─────────────────────────────────────────────────────────────────────┐
│  USER ASKS: "What is the capital of France?"                        │
└────────────────┬────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 1: Search Your Documents                                      │
│  ──────────────────────────────                                     │
│  • FAISS searches for "capital of France"                           │
│  • Your documents: adhar_card.txt, INTERNSHIP REPORT.txt            │
│  • No relevant information found!                                   │
│  • Returns: Empty or low-relevance chunks                           │
└────────────────┬────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 2: Create Restricted Prompt                                   │
│  ────────────────────────────                                       │
│  System Prompt:                                                     │
│                                                                      │
│  "You are a helpful assistant that answers questions based on       │
│   the PROVIDED DOCUMENTS.                                           │
│                                                                      │
│   If the information is NOT AVAILABLE in the context,               │
│   say so clearly."                                                  │
│                                                                      │
│  Context from documents:                                            │
│  [Irrelevant chunks or empty context]                               │
│                                                                      │
│  User Question: What is the capital of France?                      │
└────────────────┬────────────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STEP 3: LLM Responds with Restriction                              │
│  ──────────────────────────────────                                 │
│  ❌ BLOCKED: "I don't have information about the capital of         │
│              France in the provided documents."                     │
│                                                                      │
│  (Even though Gemma3 KNOWS the answer is Paris!)                    │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🎯 Key Point: The LLM is INSTRUCTED to Ignore Its General Knowledge

```python
# Current Prompt (lines 78-87 in backend/app/services/llm_service.py)

system_prompt = """You are a helpful personal assistant that answers 
questions based on the provided documents. 

Use the context below to answer the user's question. 
If the information is not available in the context, 
say so clearly. Be concise but informative in your responses.

Context from documents:
{context}

User Question: {query}

Please provide a helpful response based on the context above."""
```

**This prompt explicitly tells the LLM:**
- ✅ Only use the provided document context
- ❌ Don't use your general knowledge
- ❌ If info is not in documents, say so

---

## 💡 Why Is This Useful?

### **Advantages of Document-Grounded RAG:**

1. **🎯 Accurate & Verifiable**
   - All answers are traceable to your documents
   - No hallucinations or made-up information
   - Source citations available

2. **🔒 Privacy & Security**
   - Keeps answers within your private data
   - Won't leak information from other sources
   - Perfect for personal/confidential documents

3. **📊 Domain-Specific**
   - Answers are specific to YOUR data
   - Useful for: personal info, company docs, research papers
   - No generic/irrelevant responses

### **Example Use Cases:**
- ✅ "What is my Aadhar number?" → From your personal documents
- ✅ "What did I write in my internship report?" → From your reports
- ✅ "Find my address" → From your personal database
- ❌ "What is 2+2?" → Outside your documents (blocked)
- ❌ "Who is the president?" → Outside your documents (blocked)

---

## 🔧 How to Allow General Knowledge Questions

If you want your LLM to answer BOTH document questions AND general knowledge questions, you need to modify the prompt. Here are two approaches:

### **Option 1: Hybrid Mode (Recommended)**

Modify `backend/app/services/llm_service.py` line 78-87:

```python
# NEW Hybrid Prompt
system_prompt = """You are a helpful personal assistant with access to the user's documents.

INSTRUCTIONS:
1. First, check if the question can be answered using the provided documents.
2. If the documents contain relevant information, answer based on the documents and cite sources.
3. If the documents don't contain relevant information:
   - For general knowledge questions, use your knowledge to provide a helpful answer.
   - Clearly indicate: "This information is not in your documents, but I can tell you..."
4. If you don't know the answer at all, say so honestly.

Context from user's documents:
{context}

User Question: {query}

Please provide a helpful response."""
```

**Result:**
- ✅ "What is my Aadhar number?" → Uses YOUR documents
- ✅ "What is the capital of France?" → Uses LLM's general knowledge
- ✅ LLM clearly distinguishes between both sources

---

### **Option 2: Fallback Mode**

Only use general knowledge when documents have NO relevant information:

```python
# Fallback Prompt
system_prompt = """You are a helpful assistant with access to the user's documents.

Context from documents:
{context}

User Question: {query}

INSTRUCTIONS:
- If the context above contains relevant information, answer based on it.
- If the context is empty or irrelevant, use your general knowledge to answer.
- Always indicate whether your answer is from the documents or your knowledge.

Please provide a helpful response."""
```

---

## 🛠️ How to Implement the Change

### **Step 1: Open the LLM Service File**
```bash
backend/app/services/llm_service.py
```

### **Step 2: Find the `_create_rag_prompt` Method (Line 71)**
```python
def _create_rag_prompt(self, 
                      query: str, 
                      context: str, 
                      conversation_history: Optional[List[Dict[str, str]]] = None) -> str:
```

### **Step 3: Replace the `system_prompt` (Lines 78-87)**

Replace:
```python
system_prompt = """You are a helpful personal assistant that answers questions based on the provided documents. 
Use the context below to answer the user's question. If the information is not available in the context, 
say so clearly. Be concise but informative in your responses.

Context from documents:
{context}

User Question: {query}

Please provide a helpful response based on the context above."""
```

With (Hybrid Mode):
```python
system_prompt = """You are a helpful personal assistant with access to the user's documents.

INSTRUCTIONS:
1. First, check if the question can be answered using the provided documents.
2. If the documents contain relevant information, answer based on the documents and cite sources.
3. If the documents don't contain relevant information:
   - For general knowledge questions, use your knowledge to provide a helpful answer.
   - Clearly indicate: "This information is not in your documents, but I can tell you..."
4. If you don't know the answer at all, say so honestly.

Context from user's documents:
{context}

User Question: {query}

Please provide a helpful response."""
```

### **Step 4: Save and Restart the Backend**
```bash
# Stop the backend (Ctrl+C)
# Restart it
python -m uvicorn backend.app.main:app --reload
```

---

## 📊 Comparison: Before vs After

| Question | Current Behavior (Grounded) | After Change (Hybrid) |
|----------|----------------------------|----------------------|
| "What is my Aadhar number?" | ✅ Answers from documents | ✅ Answers from documents |
| "What's in my internship report?" | ✅ Answers from documents | ✅ Answers from documents |
| "What is 2+2?" | ❌ "Not in documents" | ✅ "4 (general knowledge)" |
| "What is the capital of France?" | ❌ "Not in documents" | ✅ "Paris (general knowledge)" |
| "Who won the World Cup?" | ❌ "Not in documents" | ✅ Uses LLM knowledge |

---

## 🎯 Recommended Approach

**For Personal Document Assistant:** Keep current behavior (grounded)
- You want accurate, verifiable answers from YOUR data
- Prevents confusion between your documents and general knowledge

**For General Assistant with Document Access:** Use hybrid mode
- Can answer both personal questions and general questions
- Clearly distinguishes between sources

---

## 🔍 Technical Details: How LLM is Involved

```
┌──────────────────────────────────────────────────────────────┐
│  LLM INVOLVEMENT IN RAG PIPELINE                             │
└──────────────────────────────────────────────────────────────┘

1. EMBEDDING GENERATION (Indirect LLM Role)
   ├─ Model: SentenceTransformer (all-MiniLM-L6-v2)
   ├─ Not your main LLM (Gemma3)
   └─ Converts text to vectors for similarity search

2. RETRIEVAL (No LLM Involved)
   ├─ FAISS vector search
   ├─ Pure mathematical similarity (L2 distance)
   └─ Returns relevant document chunks

3. RESPONSE GENERATION (Main LLM Role - Gemma3)
   ├─ Takes: Query + Retrieved Context + Instructions
   ├─ LLM reads the context and generates answer
   ├─ Follows the system prompt instructions
   └─ Current prompt: "ONLY use provided documents"
       ↓
       This is WHY it can't answer outside questions!

4. RESPONSE FORMATTING (No LLM)
   └─ Backend formats response with   sources
```

---

## 🚀 Quick Fix Code

If you want to enable hybrid mode right now, here's the exact code change:

**File:** `backend/app/services/llm_service.py`  
**Lines:** 78-87

**Replace this:**
```python
system_prompt = """You are a helpful personal assistant that answers questions based on the provided documents. 
Use the context below to answer the user's question. If the information is not available in the context, 
say so clearly. Be concise but informative in your responses.

Context from documents:
{context}

User Question: {query}

Please provide a helpful response based on the context above."""
```

**With this:**
```python
system_prompt = """You are a helpful assistant with access to the user's personal documents.

When answering questions:
- If the answer is in the documents below, use that information and cite it.
- If the answer is NOT in the documents but you know it from general knowledge, provide the answer and mention it's from your knowledge, not the documents.
- Be clear about the source of your information.

Context from user's documents:
{context}

User Question: {query}

Provide a helpful response:"""
```

---

## ✅ Summary

**Current State:**
- Your LLM (Gemma3) **CAN** answer questions, but it's **RESTRICTED** by the system prompt
- The prompt says: "Only answer from documents, refuse if not found"
- This is a **feature**, not a bug!

**To Enable General Knowledge:**
- Modify the system prompt in `llm_service.py` (lines 78-87)
- Change instructions to allow general knowledge when documents don't have the answer
- Restart backend

**Trade-offs:**
- **Grounded (Current):** Accurate, verifiable, document-only
- **Hybrid (Modified):** Flexible, can answer anything, but may confuse sources

Choose based on your use case! 🎯

---

*Generated for: RAG Sample Project*  
*Issue: LLM can't answer questions outside provided documents*  
*Solution: This is by design - modify prompt to enable general knowledge*





