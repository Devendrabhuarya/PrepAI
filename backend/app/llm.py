from functools import lru_cache

from langchain_openai import ChatOpenAI

from app.config import get_settings


@lru_cache(maxsize=1)
def get_chat_model() -> ChatOpenAI:
    settings = get_settings()
    if settings.llm_provider != "openai":
        raise RuntimeError("The LLM provider is set to mock. Set LLM_PROVIDER=openai and OPENAI_API_KEY to use a hosted model.")
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is missing. Add it to backend/.env or use LLM_PROVIDER=mock.")
    return ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0.1, timeout=45, max_retries=2)


def llm_enabled() -> bool:
    settings = get_settings()
    return settings.llm_provider == "openai" and bool(settings.openai_api_key)
