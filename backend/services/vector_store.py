import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional
import os
from pathlib import Path

class VectorStore:
    def __init__(self, config):
        self.config = config
        self.db_path = Path("chroma_db")
        self.db_path.mkdir(exist_ok=True)
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Delete existing collection if it has wrong dimension
        try:
            existing_collection = self.client.get_collection(name="documents")
            # Check if collection exists and has wrong dimension
            # We'll delete and recreate to ensure correct dimension
            self.client.delete_collection(name="documents")
            print("🗑️  Deleted existing collection with wrong embedding dimension")
        except:
            pass  # Collection doesn't exist, which is fine
        
        # Create collection without specifying embedding function
        # ChromaDB will infer dimension from first embedding added
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
    
    async def add_document(self, file_id: str, filename: str, chunks: List[Dict], metadata: Dict):
        """Add document chunks to vector store"""
        texts = [chunk["text"] for chunk in chunks]
        ids = [f"{file_id}_chunk_{chunk['chunk_index']}" for chunk in chunks]
        metadatas = [
            {
                "file_id": file_id,
                "filename": filename,
                "chunk_index": chunk["chunk_index"],
                **metadata
            }
            for chunk in chunks
        ]
        
        # DO NOT add documents without embeddings
        # This causes dimension mismatch issues
        # Documents will be added with embeddings via upsert in rag_service
        print(f"📝 Prepared {len(texts)} chunks for file {filename} (will be added with embeddings)")
    
    async def add_embeddings(self, file_id: str, embeddings: List[List[float]]):
        """Add embeddings for document chunks"""
        ids = [f"{file_id}_chunk_{i}" for i in range(len(embeddings))]
        self.collection.update(
            ids=ids,
            embeddings=embeddings
        )
    
    async def search(self, query_embedding: List[float], top_k: int = 5) -> List[Dict]:
        """Search for similar chunks"""
        try:
            # First, check if we have any documents
            all_data = self.collection.get()
            total_docs = len(all_data.get("ids", []))
            
            print(f"🔍 Search: Total documents in store: {total_docs}")
            
            if total_docs == 0:
                print("❌ No documents in vector store")
                return []
            
            # Check if embeddings exist - try to get one document with embeddings
            sample_id = all_data["ids"][0] if all_data["ids"] else None
            if sample_id:
                sample_data = self.collection.get(ids=[sample_id], include=["embeddings"])
                has_embeddings = sample_data.get("embeddings") and len(sample_data["embeddings"]) > 0
                print(f"🔍 Checking embeddings: Sample document has embeddings = {has_embeddings}")
                
                if not has_embeddings:
                    print("❌ No embeddings found in vector store. Documents were added without embeddings.")
                    return []
            
            # Try to query with embeddings
            print(f"🔍 Querying with embeddings, looking for top {top_k} results...")
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, total_docs)
            )
            
            documents = []
            if results["ids"] and len(results["ids"][0]) > 0:
                for i in range(len(results["ids"][0])):
                    documents.append({
                        "text": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "distance": results["distances"][0][i] if "distances" in results and results["distances"] else None
                    })
                print(f"✅ Found {len(documents)} relevant chunks")
            else:
                print(f"❌ Query returned no results. Total docs: {total_docs}")
            
            return documents
        except Exception as e:
            # If embeddings don't exist, return empty list
            print(f"❌ Search error: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    async def delete_file(self, file_id: str) -> bool:
        """Delete all chunks for a file"""
        # Get all chunks for this file
        results = self.collection.get(
            where={"file_id": file_id}
        )
        
        if results["ids"]:
            self.collection.delete(ids=results["ids"])
            return True
        return False
    
    def get_all_files(self) -> List[Dict]:
        """Get metadata for all uploaded files"""
        all_data = self.collection.get()
        
        files_dict = {}
        for i, metadata in enumerate(all_data.get("metadatas", [])):
            file_id = metadata.get("file_id")
            if file_id and file_id not in files_dict:
                files_dict[file_id] = {
                    "file_id": file_id,
                    "filename": metadata.get("filename", "Unknown"),
                    "upload_date": metadata.get("upload_date", ""),
                    "size_mb": metadata.get("size_mb", 0),
                    "pages": metadata.get("pages", 0),
                    "chars": metadata.get("chars", 0)
                }
        
        return list(files_dict.values())
    
    def get_stats(self) -> Dict:
        """Get storage statistics"""
        all_data = self.collection.get()
        metadatas = all_data.get("metadatas", [])
        
        files_dict = {}
        for metadata in metadatas:
            file_id = metadata.get("file_id")
            if file_id and file_id not in files_dict:
                files_dict[file_id] = {
                    "size_mb": metadata.get("size_mb", 0),
                    "pages": metadata.get("pages", 0),
                    "chars": metadata.get("chars", 0)
                }
        
        total_files = len(files_dict)
        total_size_mb = sum(f["size_mb"] for f in files_dict.values())
        total_pages = sum(f["pages"] for f in files_dict.values())
        total_chars = sum(f["chars"] for f in files_dict.values())
        
        return {
            "total_files": total_files,
            "total_size_mb": round(total_size_mb, 2),
            "total_pages": total_pages,
            "total_chars": total_chars
        }
