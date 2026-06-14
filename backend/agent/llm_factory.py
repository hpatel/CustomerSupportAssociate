from config import settings
from langchain_core.messages import AIMessage

class DummyLLM:
    """A safe fallback LLM for when environment variables are set to 'test' or omitted."""
    def invoke(self, prompt: str):
        print("WARNING: Using Dummy LLM (No API Keys provided). Returning mock classification.")
        # Returning a predictable JSON string simulating an LLM structured response
        return AIMessage(content='{"intent": "refund", "justification": "Found refund keywords in test mode."}')

def get_llm():
    """
    Factory function demonstrating LLM swappability.
    Easily flips between OpenAI, Gemini, or a mock fallback based on configs.
    """
    is_openai_key = settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.lower() not in ["", "test", "000", "your_openai_api_key_here"]
    is_gemini_key = settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.lower() not in ["", "test", "000", "your_gemini_api_key_here"]
    
    model_name_lower = (settings.LLM_MODEL or "").lower()

    if is_gemini_key and ("gemini" in model_name_lower or not is_openai_key):
        from langchain_google_genai import ChatGoogleGenerativeAI
        model_name = settings.LLM_MODEL if settings.LLM_MODEL else "gemini-1.5-flash"
        return ChatGoogleGenerativeAI(temperature=0, google_api_key=settings.GEMINI_API_KEY, model=model_name)
        
    elif is_openai_key:
        from langchain_openai import ChatOpenAI
        model_name = settings.LLM_MODEL if settings.LLM_MODEL else "gpt-4o"
        return ChatOpenAI(temperature=0, openai_api_key=settings.OPENAI_API_KEY, model=model_name)
        
    else:
        # User explicitly requested handling for omitted / "test" keys
        return DummyLLM()
