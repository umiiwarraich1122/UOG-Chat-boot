from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routes import router
from backend.qdrant_service import ensure_collection_exists

app = FastAPI(title="UOG RAG Backend API")

# Configure CORS for local development (though Vite proxy is better)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

@app.on_event("startup")
async def startup_event():
    # Ensure Qdrant collection is ready
    ensure_collection_exists()

if __name__ == "__main__":
    import uvicorn
    # Typically run with: uvicorn backend.main:app --reload
    uvicorn.run("backend.main:app", host="0.0.0", port=8000, reload=True)
