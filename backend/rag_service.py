import json
from groq import AsyncGroq
from backend.config import GROQ_API_KEY
from backend.retriever import retrieve_top_k

def get_groq_client() -> AsyncGroq:
    if not GROQ_API_KEY:
        return None
    return AsyncGroq(api_key=GROQ_API_KEY)

# Using Llama3 or Mixtral through Groq. The user requested Gemini 3.1 Pro via model selection,
# but the prompt specifically mentioned Groq API for generation. We will use a reliable Groq model like llama-3.1-70b-versatile or llama-3.3-70b-versatile.
GROQ_MODEL = "llama-3.3-70b-versatile"

def format_context(chunks: list[dict]) -> str:
    context = ""
    for i, chunk in enumerate(chunks):
        context += f"--- Source {i+1}: {chunk['filename']} (Chunk {chunk['chunk_number']}) ---\n"
        context += f"{chunk['text']}\n\n"
    return context

async def generate_rag_answer(question: str, k: int = 3) -> dict:
    """
    Retrieves chunks, builds context, and generates an answer via Groq.
    Enforces strict guardrails.
    """
    chunks = retrieve_top_k(question, k)
    
    if not chunks:
        return {
            "answer": "I don't know.",
            "sources": []
        }
        
    context = format_context(chunks)
    
    system_prompt = (
        "You are a University of Gujrat Documentation Assistant.\n"
        "Use ONLY the provided context.\n"
        "If the answer is not present in the context,\n"
        "reply exactly:\n"
        "\"I don't know.\"\n"
        "Never use outside knowledge.\n"
        "Never make assumptions.\n"
        "Always cite the source documents you used.\n"
        "If multiple sources were used, list all of them.\n"
        "Return the answer in Markdown."
    )
    
    user_prompt = f"Context:\n{context}\n\nQuestion:\n{question}"
    
    client = get_groq_client()
    if not client:
        return {
            "answer": "Error: GROQ_API_KEY is missing in .env",
            "sources": []
        }
        
    try:
        response = await client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1, # Low temperature for strict factual answers
        )
        answer = response.choices[0].message.content
    except Exception as e:
        print(f"Error calling Groq: {e}")
        answer = f"Sorry, there was an error generating the answer: {e}"
        
    # Format sources for return
    sources = [
        {"filename": c["filename"], "chunk_number": c["chunk_number"], "score": c["score"], "url": c.get("url")} 
        for c in chunks
    ]
    
    return {
        "answer": answer,
        "sources": sources
    }

async def generate_rag_answer_stream(question: str, k: int = 3):
    """
    Same as generate_rag_answer, but yields the streamed response from Groq.
    Yields JSON string chunks to be consumed by the frontend.
    """
    chunks = retrieve_top_k(question, k)
    sources = [
        {"filename": c["filename"], "chunk_number": c["chunk_number"], "score": c["score"], "url": c.get("url")} 
        for c in chunks
    ]
    
    if not chunks:
        yield json.dumps({"type": "sources", "sources": sources}) + "\n"
        yield json.dumps({"type": "token", "content": "I don't know."}) + "\n"
        return
        
    context = format_context(chunks)
    
    system_prompt = (
        "You are a University of Gujrat Documentation Assistant.\n"
        "Use ONLY the provided context.\n"
        "If the answer is not present in the context,\n"
        "reply exactly:\n"
        "\"I don't know.\"\n"
        "Never use outside knowledge.\n"
        "Never make assumptions.\n"
        "Always cite the source documents you used inline or at the end.\n"
        "If multiple sources were used, list all of them.\n"
        "Return the answer in Markdown."
    )
    
    user_prompt = f"Context:\n{context}\n\nQuestion:\n{question}"
    
    client = get_groq_client()
    
    # Send sources immediately so UI can display them
    yield json.dumps({"type": "sources", "sources": sources}) + "\n"
    
    if not client:
        yield json.dumps({"type": "token", "content": "\n\n(Error: GROQ_API_KEY is missing in .env)"}) + "\n"
        return

    try:
        stream = await client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            stream=True
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield json.dumps({"type": "token", "content": chunk.choices[0].delta.content}) + "\n"
    except Exception as e:
        print(f"Error calling Groq stream: {e}")
        yield json.dumps({"type": "token", "content": f"\n\n(Error generating answer: {e})"}) + "\n"
