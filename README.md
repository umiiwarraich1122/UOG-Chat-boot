# UOG AI Chatbot (RAG Documentation Assistant)

A production-grade Retrieval-Augmented Generation (RAG) application built to serve as an intelligent Documentation Assistant for the University of Gujrat (UOG). This application reads local and uploaded documentation, crawls relevant embedded web links, indexes them into a vector database, and leverages a Large Language Model to answer user queries with precise source citations.

## 🌟 Features

- **End-to-End RAG Pipeline:** Complete flow from document chunking and embedding to retrieval and generation.
- **Multi-Format Support:** Ingests local and uploaded `.md`, `.txt`, and `.pdf` files.
- **Smart Web Crawling:** Automatically detects URLs inside Markdown documents, crawls them (restricted to `uog.edu.pk`), and indexes their content alongside local files to prevent knowledge gaps.
- **Advanced Embeddings & Storage:** Uses **Voyage AI** (voyage-3) for state-of-the-art text embeddings and **Qdrant Cloud** for lightning-fast vector similarity search.
- **Streaming LLM Responses:** Powered by **Groq**, delivering real-time answer generation directly to the chat interface.
- **Glassmorphism UI:** A sleek, premium, and responsive React frontend featuring dynamic indexing summaries and real-time backend connection status indicators (🟢 / 🔴).
- **Comprehensive Error Handling:** Intelligent wrappers gracefully catch API limits, missing keys, and network timeouts, surfacing human-readable errors directly in the UI.

---

## 🏗 Architecture

The system is separated into a modern React Frontend and a high-performance Python Backend.

### Frontend (React + Vite)
- Built with React, utilizing `lucide-react` for icons and `react-markdown` for rich text rendering.
- Provides a configuration panel to dynamically adjust Chunk Size, Overlap, and Top-K retrieval parameters.
- Uses Vite proxy to seamlessly communicate with the backend via REST and Server-Sent Events (SSE).

### Backend (FastAPI)
- `routes.py`: Exposes `/chat`, `/chat/stream`, `/index`, `/clear`, and `/status` endpoints.
- `document_loader.py`: Handles PDF/TXT/MD parsing and web link crawling via `BeautifulSoup`.
- `chunker.py`: Splits text recursively while retaining metadata (Source, Chunk Number, URL).
- `embeddings.py`: Interfaces with Voyage AI for high-dimensional vector representations.
- `qdrant_service.py`: Manages Qdrant Cloud collections and vector upsert/search operations.
- `rag_service.py`: Orchestrates context retrieval and LLM prompting via Groq.

---

## 🚀 Getting Started

### Prerequisites
- Node.js (v16+)
- Python (3.10+)
- Accounts and API keys for **Voyage AI**, **Qdrant Cloud**, and **Groq**.

### 1. Environment Setup

Create a `.env` file in the root of the project with your API credentials:

```env
VOYAGE_API_KEY=your_voyage_api_key
QDRANT_URL=your_qdrant_cluster_url
QDRANT_API_KEY=your_qdrant_api_key
GROQ_API_KEY=your_groq_api_key
COLLECTION_NAME=uog_docs
```

### 2. Backend Installation

Navigate to the `backend` folder, create a virtual environment, and install the dependencies:

```bash
cd backend
python -m venv venv
# Activate on Windows:
.\venv\Scripts\activate
# Activate on Mac/Linux:
source venv/bin/activate

pip install fastapi uvicorn qdrant-client voyageai groq pydantic python-multipart PyMuPDF beautifulsoup4 requests python-dotenv
```

### 3. Frontend Installation

From the project root directory, install the Node dependencies:

```bash
npm install
```

### 4. Running the Application

You can launch both the frontend and backend easily from the root directory.

**Start the Backend:**
*(This script automatically activates the Python virtual environment and starts FastAPI on port 8000)*
```bash
npm run start-backend
```

**Start the Frontend:**
*(Open a new terminal window)*
```bash
npm run dev
```

Open your browser and navigate to the localhost URL provided by Vite (usually `http://localhost:5173`).

---

## 📖 Usage Guide

1. **Check Connection**: Upon opening the UI, verify that the Backend, Voyage AI, and Qdrant all show **🟢 Connected** in the sidebar.
2. **Index Documents**: 
   - Place any `.md` or `.txt` files inside the `assets/docs/` folder, or use the "Upload Documents" button in the UI.
   - Adjust your chunking parameters and click **Index Docs**.
   - Watch the Indexing Summary panel to see how many chunks were generated.
3. **Chat**: Ask the Chatbot any question! It will retrieve the Top-K most relevant chunks from Qdrant, format a context payload, and stream a cited answer from Groq. Click on any URL citations appended to the bottom of the bot's messages to visit the source web pages.
