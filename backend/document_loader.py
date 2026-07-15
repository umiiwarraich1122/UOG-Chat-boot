import os
import re
import fitz  # PyMuPDF
import requests
from bs4 import BeautifulSoup
from fastapi import UploadFile

def parse_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes."""
    text = ""
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        for page in doc:
            text += page.get_text() + "\n"
    except Exception as e:
        print(f"Error parsing PDF: {e}")
    return text

def parse_markdown(file_bytes: bytes) -> str:
    """Extract text from markdown bytes."""
    return file_bytes.decode('utf-8', errors='ignore')

def parse_txt(file_bytes: bytes) -> str:
    """Extract text from plain text bytes."""
    return file_bytes.decode('utf-8', errors='ignore')

async def process_uploaded_file(upload_file: UploadFile) -> dict:
    """
    Process an uploaded file and return a document dictionary.
    """
    filename = upload_file.filename
    content = await upload_file.read()
    
    text = ""
    if filename.lower().endswith('.pdf'):
        text = parse_pdf(content)
    elif filename.lower().endswith('.md'):
        text = parse_markdown(content)
    else:
        text = parse_txt(content)
        
    return {"source": filename, "url": None, "text": text}

def load_local_docs(docs_path: str = "../assets/docs") -> list[dict]:
    """
    Load all local markdown documents from the specified directory.
    Returns a list of dicts.
    """
    docs = []
    if not os.path.exists(docs_path):
        return docs
        
    for root, _, files in os.walk(docs_path):
        for file in files:
            if file.lower().endswith(('.md', '.txt')):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        text = f.read()
                    docs.append({"source": file, "url": None, "text": text})
                except Exception as e:
                    print(f"Error reading local file {filepath}: {e}")
    return docs

def extract_and_crawl_urls(documents: list[dict], allowed_domain: str = "uog.edu.pk") -> list[dict]:
    """
    Crawls URLs found in the markdown text (depth=1).
    Returns the original documents + the new crawled documents.
    """
    crawled_docs = []
    visited_urls = set()
    
    # URL regex matching http or https
    url_pattern = re.compile(r'https?://[^\s)"]+')
    
    for doc in documents:
        text = doc.get("text", "")
        urls = url_pattern.findall(text)
        
        for url in urls:
            # Clean trailing punctuation from URL if regex caught it
            url = url.rstrip('.,!?;:')
            
            if allowed_domain in url and url not in visited_urls:
                visited_urls.add(url)
                print(f"Crawling: {url}")
                try:
                    res = requests.get(url, timeout=5)
                    if res.status_code == 200:
                        soup = BeautifulSoup(res.text, "html.parser")
                        # Extract readable text
                        page_text = soup.get_text(separator=' ', strip=True)
                        if page_text:
                            crawled_docs.append({
                                "source": f"Web: {url}",
                                "url": url,
                                "text": page_text
                            })
                except Exception as e:
                    print(f"Failed to crawl {url}: {e}")
                    
    return documents + crawled_docs
