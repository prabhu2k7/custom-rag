from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import aiofiles
from pathlib import Path
import uuid
from datetime import datetime

from config import Config
from services.document_processor import DocumentProcessor
from services.vector_store import VectorStore
from services.rag_service import RAGService

app = FastAPI(title="Prabhu's Custom RAG API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
config = Config()
document_processor = DocumentProcessor(config)
vector_store = VectorStore(config)
rag_service = RAGService(config, vector_store)

# Request/Response models
class ChatMessage(BaseModel):
    message: str
    api_key: str

class UploadResponse(BaseModel):
    file_id: str
    filename: str
    status: str
    message: str

class FileInfo(BaseModel):
    file_id: str
    filename: str
    upload_date: str
    size_mb: float
    pages: int
    chars: int

class StatsResponse(BaseModel):
    total_files: int
    total_size_mb: float
    total_pages: int
    total_chars: int

# Ensure upload directory exists
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

@app.get("/")
async def root():
    return {"message": "Prabhu's Custom RAG API", "version": "1.0.0"}

@app.post("/api/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...), api_key: str = Form(None)):
    """Upload and process a document"""
    try:
        # Validate file size
        file_content = await file.read()
        file_size_mb = len(file_content) / (1024 * 1024)
        
        if file_size_mb > config.MAX_FILE_MB:
            raise HTTPException(
                status_code=400,
                detail=f"File size ({file_size_mb:.2f} MB) exceeds maximum allowed size ({config.MAX_FILE_MB} MB)"
            )
        
        # Check total storage
        stats = vector_store.get_stats()
        if stats["total_size_mb"] + file_size_mb > config.MAX_TOTAL_MB:
            raise HTTPException(
                status_code=400,
                detail=f"Total storage would exceed maximum allowed ({config.MAX_TOTAL_MB} MB)"
            )
        
        # Generate unique file ID
        file_id = str(uuid.uuid4())
        file_extension = Path(file.filename).suffix.lower()
        
        # Save file temporarily
        temp_path = UPLOAD_DIR / f"{file_id}{file_extension}"
        async with aiofiles.open(temp_path, 'wb') as f:
            await f.write(file_content)
        
        # Process document
        try:
            result = await document_processor.process_document(
                file_path=temp_path,
                file_id=file_id,
                filename=file.filename
            )
            
            # Check limits
            if result["pages"] > config.MAX_PAGES:
                temp_path.unlink()
                raise HTTPException(
                    status_code=400,
                    detail=f"Document has {result['pages']} pages, exceeds maximum ({config.MAX_PAGES} pages)"
                )
            
            if result["chars"] > config.MAX_CHARS:
                temp_path.unlink()
                raise HTTPException(
                    status_code=400,
                    detail=f"Document has {result['chars']} characters, exceeds maximum ({config.MAX_CHARS} characters)"
                )
            
            # Prepare metadata
            file_metadata = {
                "size_mb": file_size_mb,
                "pages": result["pages"],
                "chars": result["chars"],
                "upload_date": datetime.now().isoformat(),
                "filename": file.filename
            }
            
            # Generate embeddings if API key is provided, and store directly with embeddings
            if api_key and api_key.strip():
                api_key_clean = api_key.strip()
                print(f"\n{'='*60}")
                print(f"📤 Processing file: {file.filename}")
                print(f"   File ID: {file_id}")
                print(f"   API Key: {api_key_clean[:10]}...{api_key_clean[-4:]} (length: {len(api_key_clean)})")
                print(f"{'='*60}")
                try:
                    # Generate embeddings and store in one step (fixes dimension mismatch)
                    await rag_service.generate_embeddings_for_file(
                        file_id, 
                        api_key_clean,
                        result["chunks"],
                        file_metadata
                    )
                    print(f"✅ Successfully processed file: {file.filename}\n")
                except Exception as e:
                    print(f"❌ ERROR: Failed to process {file.filename}: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    print(f"{'='*60}\n")
                    raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")
            else:
                print(f"\n⚠️  No API key provided for file: {file.filename}")
                print(f"   Received api_key: {repr(api_key)}\n")
                print(f"⚠️  Cannot process document without API key. Upload rejected.\n")
                raise HTTPException(status_code=400, detail="OpenAI API key is required for document processing")
            
            # Clean up temp file
            temp_path.unlink()
            
            return UploadResponse(
                file_id=file_id,
                filename=file.filename,
                status="success",
                message=f"File uploaded and processed successfully. {result['pages']} pages, {result['chars']} characters."
            )
            
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.post("/api/chat")
async def chat(message: ChatMessage):
    """Chat with documents using RAG"""
    try:
        if not message.api_key:
            raise HTTPException(status_code=400, detail="OpenAI API key is required")
        
        response = await rag_service.chat(
            query=message.message,
            api_key=message.api_key
        )
        
        return {
            "response": response["answer"],
            "sources": response.get("sources", [])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in chat: {str(e)}")

@app.get("/api/files", response_model=List[FileInfo])
async def get_files():
    """Get list of uploaded files"""
    try:
        files = vector_store.get_all_files()
        return files
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting files: {str(e)}")

@app.delete("/api/files/{file_id}")
async def delete_file(file_id: str):
    """Delete a file and its embeddings"""
    try:
        success = await vector_store.delete_file(file_id)
        if not success:
            raise HTTPException(status_code=404, detail="File not found")
        return {"message": "File deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting file: {str(e)}")

@app.get("/api/stats", response_model=StatsResponse)
async def get_stats():
    """Get storage statistics"""
    try:
        stats = vector_store.get_stats()
        return StatsResponse(**stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting stats: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
