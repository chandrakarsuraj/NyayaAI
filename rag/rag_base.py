from abc import ABC, abstractmethod


class BaseRAGPipeline(ABC):

    @abstractmethod
    async def generate(self, query: str, config: dict):
        pass