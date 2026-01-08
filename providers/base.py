from abc import ABC, abstractmethod
from typing import Optional

from models.schemas import ChatCompletionResponse

class BaseProvider(ABC):

    @property
    @abstractmethod
    def name(self):
        pass

   
    @abstractmethod
    def supports_model(self, model:str)-> bool:
       pass

    @abstractmethod
    def get_supported_models(self)-> list[str]:
        pass


    @abstractmethod
    async def chat_completion(self, model:str, messages:list[dict], temperature:float = 0.7, max_tokens:Optional[int] = None) -> ChatCompletionResponse:
        pass