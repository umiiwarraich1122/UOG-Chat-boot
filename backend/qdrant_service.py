import uuid
from qdrant_client import QdrantClient
from qdrant_client.http import models as rest
from backend.config import QDRANT_URL, QDRANT_API_KEY

COLLECTION_NAME = "uog_rag_docs"
VECTOR_SIZE = 1024  # voyage-3 dimension

def get_qdrant_client() -> QdrantClient:
    if not QDRANT_URL or not QDRANT_API_KEY:
        raise ValueError("Qdrant server is unreachable or API keys are missing.")
    try:
        return QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY, timeout=10)
    except Exception as e:
        raise ValueError(f"Qdrant server is unreachable: {e}")

def recreate_collection():
    """
    Recreates the collection to start fresh for indexing.
    Throws Exception if it fails.
    """
    client = get_qdrant_client()
    try:
        client.delete_collection(collection_name=COLLECTION_NAME)
    except Exception:
        pass
        
    try:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=rest.VectorParams(
                size=VECTOR_SIZE,
                distance=rest.Distance.COSINE
            )
        )
    except Exception as e:
        raise ValueError(f"Collection creation failed: {e}")

def ensure_collection_exists():
    try:
        client = get_qdrant_client()
        collections = client.get_collections().collections
        if not any(c.name == COLLECTION_NAME for c in collections):
            client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=rest.VectorParams(
                    size=VECTOR_SIZE,
                    distance=rest.Distance.COSINE
                )
            )
    except Exception as e:
        print(f"Error checking collection: {e}")

def store_chunks(chunks: list[dict], embeddings: list[list[float]]):
    """
    Store chunks with their embeddings in Qdrant.
    """
    if not chunks or not embeddings or len(chunks) != len(embeddings):
        raise ValueError("Failed to upload vectors: Mismatched chunks and embeddings length")
        
    client = get_qdrant_client()
    points = []
    
    for chunk, embedding in zip(chunks, embeddings):
        point_id = str(uuid.uuid4())
        points.append(
            rest.PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "filename": chunk["filename"],
                    "source": chunk["source"],
                    "url": chunk.get("url"),
                    "chunk_number": chunk["chunk_number"],
                    "text": chunk["text"]
                }
            )
        )
    
    try:
        batch_size = 100
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            client.upsert(
                collection_name=COLLECTION_NAME,
                points=batch
            )
    except Exception as e:
        raise ValueError(f"Failed to upload vectors to Qdrant: {e}")

def search_chunks(query_embedding: list[float], top_k: int = 3) -> list[dict]:
    """
    Search Qdrant for top-k similar chunks.
    """
    client = get_qdrant_client()
    try:
        search_result = client.query_points(
            collection_name=COLLECTION_NAME,
            query=query_embedding,
            limit=top_k,
            with_payload=True,
            with_vectors=False
        ).points
        
        results = []
        for hit in search_result:
            results.append({
                "score": hit.score,
                "filename": hit.payload.get("filename"),
                "url": hit.payload.get("url"),
                "chunk_number": hit.payload.get("chunk_number"),
                "text": hit.payload.get("text")
            })
        return results
    except Exception as e:
        print(f"Error searching Qdrant: {e}")
        return []
        
def get_collection_status() -> dict:
    """
    Get statistics about the Qdrant collection and test connection.
    """
    try:
        client = get_qdrant_client()
        # Ping the server by getting collections
        client.get_collections()
        try:
            info = client.get_collection(collection_name=COLLECTION_NAME)
            return {
                "status": "connected",
                "total_chunks": info.points_count,
                "collection": COLLECTION_NAME
            }
        except Exception:
            return {
                "status": "connected",
                "total_chunks": 0,
                "collection": COLLECTION_NAME
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "total_chunks": 0
        }
