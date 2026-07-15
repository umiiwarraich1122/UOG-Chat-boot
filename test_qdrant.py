from qdrant_client import QdrantClient
print("Has search:", hasattr(QdrantClient, "search"))
print("Has query_points:", hasattr(QdrantClient, "query_points"))
