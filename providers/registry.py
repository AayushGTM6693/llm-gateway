#models -> adapter
from typing import Optional

from .base import BaseProvider
from .gemini import GeminiProvider

_providers:list[BaseProvider] = [
    GeminiProvider(),
    #wip for others
]

def get_provider(model:str)->Optional[BaseProvider]:
     
     for provider in _providers:
          if provider.supports_model(model):
               return provider
     return None

def list_supported_models()-> list[str]:
     
     models =[]
     for provider in _providers:
         models.extend(provider.get_supported_models()) 

     return models
          
     
