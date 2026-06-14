from pinecone import Pinecone, ServerlessSpec
from config import settings

def init_pinecone():
    if not settings.PINECONE_API_KEY:
        print("WARNING: No Pinecone API key configured. Skipping Vector DB initialziation.")
        return None
        
    try:
        pc = Pinecone(api_key=settings.PINECONE_API_KEY)
        
        # Check if index exists, create if not
        existing_indexes = [index_info["name"] for index_info in pc.list_indexes()]
        
        if settings.PINECONE_INDEX_NAME not in existing_indexes:
            print(f"Creating Pinecone index: {settings.PINECONE_INDEX_NAME}")
            pc.create_index(
                name=settings.PINECONE_INDEX_NAME,
                dimension=1536, # Assuming OpenAI embeddings for now; easily swappable
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"
                )
            )
        
        return pc.Index(settings.PINECONE_INDEX_NAME)
    except Exception as e:
        print(f"WARNING: Pinecone initialization failed. Skipping Vector DB initialization. Error: {e}")
        return None

vector_index = init_pinecone()
