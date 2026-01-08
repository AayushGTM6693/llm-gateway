import time
import uuid
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from contextlib import asynccontextmanager

from config import validate_config
from models.schemas import ChatCompletionRequest, ChatCompletionResponse
from auth import validate_api_keys, get_key_id
from cache import get_cache
from providers import get_provider, list_supported_models
from logging_utils import log_request, gateway_logger


#setup


bearer_scheme = HTTPBearer(auto_error=False)

@asynccontextmanager
async def lifespan(app:FastAPI):
    validate_config()

    #checking redis connection
    cache = get_cache()
    if cache.is_connected:
        gateway_logger.info("redis is connected")

    else:
        gateway_logger.warning("redis connection failed")


    gateway_logger.info(
        "Gateway started",
        extra={"supported models are": list_supported_models()}
    )
    yield
    gateway_logger.info("shutting down the gateway...")

    #closing redis connection

    cache.Close()

        
        

    

    
     

app = FastAPI(
title="LLM GATEWAY POC",
description="open ai compatible gateway",
version="1.0",
lifespan=lifespan
)



    #endpoints
@app.get("/health")
def health():
        cache = get_cache()
        return {
            "status":"ok",
            "cache_connected": cache.is_connected,
            "supported_models":list_supported_models()
        }
    

@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(
        payload:ChatCompletionRequest,
        request:Request,
        creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
    )-> ChatCompletionResponse:
        
        #1 gen req id's.

        request_id = f"req-{uuid.uuid4().hex[:8]}"
        start_time = time.perf_counter()

        #2  gateway auth.

        try:
            gw_key = validate_api_keys(creds)
            key_id = get_key_id(gw_key)
        except HTTPException:
            raise

        #3 check cache for exsisting response.

        cache = get_cache()
        cache_hit = False
        # need to build the cache key to check cache hit or miss.

        messages_as_dicts = [m.model_dump() for m in payload.messages]

        cache_key = cache.build_cache_key(
            model=payload.model,
            messages=messages_as_dicts,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens

 )
        cached_response = cache.get(cache_key)
        if cached_response:
            cache_hit = True
            latency_ms = (time.perf_counter() - start_time) * 1000


            log_request(
                request_id= request_id,
                key_id= key_id,
                model=payload.model,
                provider = "cache",
                cache_hit= True,
                latency=latency_ms,
                status="success"
            )

            return ChatCompletionResponse(** cached_response)
        

        #4 find the provider

        provider = get_provider(payload.model)
        if not provider:
            latency_ms = (time.perf_counter() - start_time) * 1000

            log_request(
                request_id= request_id,
                key_id= key_id,
                model=payload.model,
                provider = "none",
                cache_hit= False,
                latency=latency_ms,
                status="error",
                error_type="unsupported_model",
                error_message=f"model '{payload.model}' is not supported. Currently Supported: {list_supported_models()}"

            )

            raise HTTPException(
                status_code=400,
                detail=f"Model '{payload.model}' is not supported. Supported: {list_supported_models()}"
            )


            #5 call the provider

        try:
         response = await provider.chat_completion(
            model=payload.model,
            messages=messages_as_dicts,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens



         )
        except Exception as e:

         latency_ms = (time.perf_counter() - start_time) * 1000
            
         log_request(
                request_id=request_id,
                key_id=key_id,
                model=payload.model,
                provider=provider.name,
                cache_hit=False,
                latency=latency_ms,
                status="error",
                error_type="provider_error",
                error_message=str(e)
            )
        
         raise HTTPException(status_code=502, detail=f"provider error: {str(e)}")
        
        #6 cache the response
        cache.set(cache_key,response.model_dump())

        #7 log and return
        latency_ms = (time.perf_counter() - start_time) * 1000
         
        log_request (
        request_id=request_id,
        key_id=key_id,
        model=payload.model,
        provider=provider.name,
        cache_hit=False,
        latency=latency_ms,
        status="success",
        prompt_tokens=response.usage.prompt_tokens if response.usage else None,
        completion_tokens=response.usage.completion_tokens if response.usage else None

        )

        return response




        



    












