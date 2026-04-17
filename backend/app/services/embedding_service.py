from abc import ABC, abstractmethod
import openai
from sentence_transformers import SentenceTransformer


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed(self, texts: list) -> list:
        pass


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model: str = "text-embedding-3-small"):
        self.model = model
        self.client = openai.OpenAI()

    def embed(self, texts: list) -> list:
        response = self.client.embeddings.create(input=texts, model=self.model)
        return [item.embedding for item in response.data]


class LocalEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)

    def embed(self, texts: list) -> list:
        return self.model.encode(texts, show_progress_bar=False).tolist()


def get_embedding_provider(provider: str = "local") -> EmbeddingProvider:
    if provider == "openai":
        return OpenAIEmbeddingProvider()
    elif provider == "local":
        return LocalEmbeddingProvider()
    else:
        raise ValueError(f"Unknown embedding provider: {provider}")