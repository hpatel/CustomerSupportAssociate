import tempfile
import os
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from langchain_openai import OpenAIEmbeddings
from vector_store import vector_index
from config import settings

class RAGPipeline:
    def __init__(self):
        # We enforce swappability via standard LangChain embedding abstractions
        self.embeddings_model = None
        if settings.OPENAI_API_KEY:
            self.embeddings_model = OpenAIEmbeddings(openai_api_key=settings.OPENAI_API_KEY)
        # Note: could easily add `elif settings.GEMINI_API_KEY:` wrapper here
            
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=150,
            length_function=len
        )

    def ingest_pdf_bytes(self, file_bytes: bytes, source_name: str) -> dict:
        """Parses PDF bytes, chunks into RAG context, and upserts to Pinecone"""
        if not self.embeddings_model or not vector_index:
            return {"status": "skipped", "reason": "Missing Vector DB or Embedding keys"}

        # Determine extension based on source name
        suffix = ".pdf"
        if source_name.lower().endswith('.md'):
            suffix = ".md"

        # Clean up existing chunks for this source to avoid duplicates
        try:
            vector_index.delete(filter={"source": source_name})
        except Exception as e:
            print(f"Failed to delete old chunks for {source_name}: {e}")

        # Write to temp file for loader
        temp_fd, temp_path = tempfile.mkstemp(suffix=suffix)
        with os.fdopen(temp_fd, 'wb') as f:
            f.write(file_bytes)
            
        try:
            if suffix == ".md":
                from langchain_community.document_loaders import UnstructuredMarkdownLoader, TextLoader
                try:
                    loader = UnstructuredMarkdownLoader(temp_path)
                    docs = loader.load()
                except Exception:
                    loader = TextLoader(temp_path)
                    docs = loader.load()
            else:
                loader = PyPDFLoader(temp_path)
                docs = loader.load()

            chunks = self.text_splitter.split_documents(docs)
            
            # Embed mapping
            vectors_to_upsert = []
            texts = [chunk.page_content for chunk in chunks]
            embeddings = self.embeddings_model.embed_documents(texts)
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{source_name}_chunk_{i}"
                vectors_to_upsert.append({
                    "id": chunk_id,
                    "values": embeddings[i],
                    "metadata": {
                        "source": source_name,
                        "text": chunk.page_content,
                        "page": int(chunk.metadata.get("page", 0))
                    }
                })
                
            # Upsert into DB in batches
            batch_size = 100
            for i in range(0, len(vectors_to_upsert), batch_size):
                batch = vectors_to_upsert[i:i+batch_size]
                vector_index.upsert(vectors=batch)
                
            return {
                "status": "success", 
                "chunks_processed": len(chunks),
                "source": source_name
            }
            
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
