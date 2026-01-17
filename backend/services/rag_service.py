from openai import OpenAI
from typing import Dict, List
from services.vector_store import VectorStore

class RAGService:
    def __init__(self, config, vector_store: VectorStore):
        self.config = config
        self.vector_store = vector_store
    
    async def chat(self, query: str, api_key: str) -> Dict:
        """Perform RAG-based chat"""
        # Initialize OpenAI client with user's API key
        client = OpenAI(api_key=api_key)
        
        # Generate query embedding
        embedding_response = client.embeddings.create(
            model=self.config.EMBEDDING_MODEL,
            input=query
        )
        query_embedding = embedding_response.data[0].embedding
        
        # Search for relevant chunks
        relevant_chunks = await self.vector_store.search(query_embedding, top_k=5)
        
        # Build context from chunks
        if not relevant_chunks:
            # If no chunks found, check if any documents exist
            all_files = self.vector_store.get_all_files()
            if not all_files:
                return {
                    "answer": "No documents have been uploaded yet. Please upload a document first.",
                    "sources": []
                }
            else:
                return {
                    "answer": "I'm having trouble finding relevant information in the uploaded documents. This might be because embeddings haven't been generated yet. Please try re-uploading the document, or ensure your API key was provided during upload.",
                    "sources": []
                }
        
        context = "\n\n".join([
            f"[Document: {chunk['metadata'].get('filename', 'Unknown')}]\n{chunk['text']}"
            for chunk in relevant_chunks
        ])
        
        # Generate response using GPT
        messages = [
            {
                "role": "system",
                "content": "You are a helpful assistant that answers questions based on the provided documents. "
                          "Use the context provided to answer the question. If the answer is not in the documents, say so. Always cite which document you're referencing."
            },
            {
                "role": "user",
                "content": f"Context from documents:\n\n{context}\n\n\nQuestion: {query}\n\nAnswer based on the context above:"
            }
        ]
        
        response = client.chat.completions.create(
            model=self.config.CHAT_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        answer = response.choices[0].message.content
        
        # Extract sources
        sources = list(set([
            chunk['metadata'].get('filename', 'Unknown')
            for chunk in relevant_chunks
        ]))
        
        return {
            "answer": answer,
            "sources": sources
        }
    
    async def generate_embeddings_for_file(self, file_id: str, api_key: str, chunks: List[Dict], metadata: Dict):
        """Generate and store embeddings for a file"""
        # Prepare texts, ids, and metadatas from chunks
        texts = [chunk["text"] for chunk in chunks]
        ids = [f"{file_id}_chunk_{chunk['chunk_index']}" for chunk in chunks]
        metadatas = [
            {
                "file_id": file_id,
                "filename": metadata.get("filename", "Unknown"),
                "chunk_index": chunk["chunk_index"],
                **metadata
            }
            for chunk in chunks
        ]
        
        if not texts:
            print(f"❌ No chunks to process for file_id: {file_id}")
            return
        
        print(f"📝 Generating embeddings for {len(texts)} chunks...")
        
        # Initialize OpenAI client
        client = OpenAI(api_key=api_key)
        
        # Generate embeddings in batches
        batch_size = 100
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            response = client.embeddings.create(
                model=self.config.EMBEDDING_MODEL,
                input=batch
            )
            batch_embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(batch_embeddings)
        
        print(f"✅ Generated {len(all_embeddings)} embeddings (dimension: {len(all_embeddings[0]) if all_embeddings else 0})")
        
        if len(all_embeddings) != len(texts):
            raise ValueError(f"Mismatch: {len(texts)} texts but {len(all_embeddings)} embeddings")
        
        # Store documents WITH embeddings directly (this sets the collection dimension correctly)
        print(f"📝 Storing {len(ids)} documents with embeddings in vector store...")
        self.vector_store.collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas,
            embeddings=all_embeddings
        )
        
        # Verify embeddings were stored
        verify_data = self.vector_store.collection.get(ids=[ids[0]], include=["embeddings"])
        has_embeddings = verify_data.get("embeddings") and len(verify_data["embeddings"]) > 0
        embed_dim = len(verify_data["embeddings"][0]) if has_embeddings and verify_data["embeddings"] else 0
        print(f"✅ Successfully stored {len(ids)} chunks with embeddings (dimension: {embed_dim}). Verification: {has_embeddings}")
