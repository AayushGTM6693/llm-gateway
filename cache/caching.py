import hashlib
import json
from typing import Optional, Any

import redis

from config import REDIS_URL, CACHE_TTL_SECONDS

class RedisCache: 
    """
    simple redis cache
    """
    def __init__(self, redis_url:str = REDIS_URL):
        self._client: Optional[redis.Redis] = None
        self._redis_url = redis_url
        self._connected = False

    def Connect(self)-> bool:
       try:
         self._client = redis.from_url(
            self._redis_url,
            decode_responses=True
        )
         self._client.ping()
         self._connected = True
         return True
       except redis.ConnectionError as e:
          print(f"redis connection failed: {e}")
          self._connected = False
          return False
       
    def Close (self) -> None:
      if self._client is not None: 
       try:
          self._client.close()
          self._connected = False
          print(f"redis connection closed")
          
       except Exception as e:
          print(f"closing redis failed: {e}")
          
          
          
    
    @property
    def is_connected(self)-> bool:
       """
       check if it is connected or not
       """
       return self._connected and self._client is not None
    
    def build_cache_key(
          self,
          model:str,
          messages:list[dict],
          temperature:float,
          max_tokens: int
    )-> str:
       """ 
       create a cache key from the params
         """
       #paylod -> json string -> hash -> return

       paylod = {
          "model": model,
          "messages":messages,
          "temperature":temperature,
          "max_tokens":max_tokens
       }

       paylod_str = json.dumps(paylod,sort_keys=True)

       hash_value = hashlib.sha256(paylod_str.encode()).hexdigest()

       return f"llm:cache:{hash_value}"
    
    def get(self,cache_key:str)-> Optional[dict]:
       #connection check ->  data get-> else return None
       
       try:
           if not self.is_connected:
              return None
           
           data = self._client.get(cache_key)
           if data:
              return json.loads(data)
           return None
       except Exception:
          return None
        
    def set(self, cache_key:str,response:dict,ttl_seconds:int = CACHE_TTL_SECONDS )-> bool:
       if not self.is_connected:
          return False
        
       try:
          self._client.setex(cache_key,  ttl_seconds,json.dumps(response))
          return True
       except Exception:
          return False
       

    #global cache instance
_cache_instance: Optional[RedisCache] = None

def get_cache()-> RedisCache:
   global _cache_instance

   if _cache_instance is None:
      _cache_instance = RedisCache()
      _cache_instance.Connect()

   return _cache_instance

      


              
     
       
    

    







