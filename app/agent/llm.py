"""Factory LLM & embedding Sumopod (OpenAI-compatible)."""

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from app.config import get_settings


def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    s = get_settings()
    return ChatOpenAI(
        model=s.llm_model,
        api_key=s.sumopod_api_key,
        base_url=s.sumopod_base_url,
        temperature=temperature,
    )


def get_embeddings() -> OpenAIEmbeddings:
    s = get_settings()
    return OpenAIEmbeddings(
        model=s.embedding_model,
        api_key=s.sumopod_api_key,
        base_url=s.sumopod_base_url,
    )
