def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """
    Split text into chunks of `chunk_size` characters with `overlap` characters.
    """
    if chunk_size <= 0:
        return [text]
    
    if overlap >= chunk_size:
        overlap = chunk_size - 1
        
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += (chunk_size - overlap)
        
    return chunks

def chunk_documents(documents: list[dict], chunk_size: int, overlap: int) -> list[dict]:
    """
    Takes a list of document dicts and returns a list of chunk dictionaries.
    Each chunk dict has: filename, source, url, chunk_number, text.
    """
    all_chunks = []
    for doc in documents:
        text = doc.get("text", "")
        source = doc.get("source", "Unknown")
        url = doc.get("url", None)
        
        text_chunks = split_text(text, chunk_size, overlap)
        for i, chunk_text in enumerate(text_chunks):
            stripped_text = chunk_text.strip()
            if not stripped_text:
                continue
            all_chunks.append({
                "filename": source,
                "source": source,
                "url": url,
                "chunk_number": i + 1,
                "text": stripped_text
            })
    return all_chunks
