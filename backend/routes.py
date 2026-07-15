from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from typing import List, Optional
from pydantic import BaseModel
import asyncio
import time

from backend.document_loader import process_uploaded_file, load_local_docs, extract_and_crawl_urls
from backend.chunker import chunk_documents
from backend.embeddings import generate_embeddings, get_voyage_client
from backend.qdrant_service import store_chunks, recreate_collection, get_collection_status
from backend.rag_service import generate_rag_answer_stream, generate_rag_answer

router = APIRouter()

class ChatRequest(BaseModel):
    question: str
    k: int = 3

@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    try:
        result = await generate_rag_answer(request.question, request.k)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/chat/stream")
async def chat_stream_endpoint(request: ChatRequest):
    try:
        return StreamingResponse(
            generate_rag_answer_stream(request.question, request.k),
            media_type="application/x-ndjson"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/index")
async def index_documents(
    chunk_size: int = Form(1000),
    overlap: int = Form(200),
    files: Optional[List[UploadFile]] = File(None)
):
    try:
        start_time = time.time()
        documents = []
        
        if files:
            for file in files:
                doc = await process_uploaded_file(file)
                documents.append(doc)
                
        local_docs = load_local_docs("../assets/docs")
        documents.extend(local_docs)
        
        if not documents:
            return {"message": "No documents found to index.", "status": "warning"}
            
        # Crawl URLs
        documents = extract_and_crawl_urls(documents)
            
        recreate_collection()
        
        chunks = chunk_documents(documents, chunk_size, overlap)
        if not chunks:
            return {"message": "Documents produced no chunks.", "status": "warning"}
            
        texts = [c["text"] for c in chunks]
        embeddings = generate_embeddings(texts, input_type="document")
        
        store_chunks(chunks, embeddings)
        
        indexing_time = round(time.time() - start_time, 2)
        
        return {
            "message": "Successfully indexed documents.",
            "status": "success",
            "total_documents": len(documents),
            "total_chunks": len(chunks),
            "indexing_time": indexing_time,
            "chunk_size": chunk_size,
            "overlap": overlap,
            "model": "voyage-3"
        }
    except ValueError as ve:
        return {"message": str(ve), "status": "error"}
    except Exception as e:
        return {"message": f"Unexpected error: {e}", "status": "error"}

@router.post("/clear")
async def clear_knowledge_base():
    try:
        recreate_collection()
        return {"message": "Knowledge base cleared.", "status": "success"}
    except Exception as e:
        return {"message": str(e), "status": "error"}

@router.get("/status")
async def status_endpoint():
    # Check FastAPI
    status_data = {
        "backend": "connected",
        "voyage": "error",
        "qdrant": "error",
        "total_chunks": 0,
        "collection": None
    }
    
    # Check Voyage
    try:
        get_voyage_client()
        status_data["voyage"] = "connected"
    except Exception:
        status_data["voyage"] = "error"
        
    # Check Qdrant
    q_status = get_collection_status()
    if q_status["status"] == "connected":
        status_data["qdrant"] = "connected"
        status_data["total_chunks"] = q_status.get("total_chunks", 0)
        status_data["collection"] = q_status.get("collection")
        
    return status_data
