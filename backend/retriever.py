from backend.embeddings import generate_embedding
from backend.qdrant_service import search_chunks

def retrieve_top_k(query: str, k: int = 3) -> list[dict]:
    """
    Given a query string, return the top-k relevant chunks.
    """
    query_embedding = generate_embedding(query, input_type="query")
    return search_chunks(query_embedding, top_k=k)
