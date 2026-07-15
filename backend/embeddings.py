import voyageai
from backend.config import VOYAGE_API_KEY

EMBEDDING_MODEL = "voyage-3"

def get_voyage_client():
    if not VOYAGE_API_KEY:
        raise ValueError("Voyage API key is missing.")
    return voyageai.Client(api_key=VOYAGE_API_KEY)

def generate_embeddings(texts: list[str], input_type: str = "document") -> list[list[float]]:
    """
    Generate embeddings using Voyage AI. Throws Exception on failure.
    """
    if not texts:
        return []
        
    try:
        client = get_voyage_client()
        result = client.embed(texts, model=EMBEDDING_MODEL, input_type=input_type)
        return result.embeddings
    except ValueError as ve:
        raise ve
    except Exception as e:
        raise ValueError(f"Unable to connect to Voyage AI or Failed to generate embeddings: {e}")

def generate_embedding(text: str, input_type: str = "query") -> list[float]:
    """
    Generate an embedding for a single text.
    Fallback to mock if needed, but for indexing we want strict errors.
    """
    try:
        embeddings = generate_embeddings([text], input_type=input_type)
        return embeddings[0] if embeddings else [0.0] * 1024
    except Exception as e:
        print(f"Query embedding failed, falling back to mock: {e}")
        return [0.0] * 1024


