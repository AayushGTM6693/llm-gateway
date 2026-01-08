import time
import uuid
from typing import Optional

import httpx
from config import GEMINI_API_KEY
from models.schemas import ChatCompletionResponse, MessageResponse, Choice, Usage

from .base import BaseProvider

class GeminiProvider(BaseProvider):

    base_url = "https://generativelanguage.googleapis.com/v1"

    supported_models ={
        "gemini-2.5-flash": "gemini-2.5-flash",
        "gemini-2.0-flash": "gemini-2.0-flash",
        "gemini-pro": "gemini-1.5-pro",  
        "gemini-1.5-pro": "gemini-1.5-pro",
    }
    def __init__(self):
        self._api_keys = GEMINI_API_KEY
        print(f"DEBUG: GEMINI_API_KEY loaded: {GEMINI_API_KEY[:20]}..." if GEMINI_API_KEY else "EMPTY!")

        self._client= httpx.AsyncClient(timeout=60.0)

    @property
    def name(self):
        return "gemini"
    
    def supports_model(self, model:str)-> bool:
        return model in self.supported_models
    
    def _get_gemini_models(self, model)-> str:
        return self.supported_models.get(model,model)
    
    def get_supported_models(self)-> list[str]:
        return list(self.supported_models.keys())
    
#req translation

    def translate_req_to_gemini(self, messages:list[dict])-> tuple[list[dict], Optional[dict]]:
        """
        Translate OpenAI messages to Gemini format.
        
        OpenAI format:

        {
  "model": "gpt-4.1-mini",
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful coding assistant."
    },
    {
      "role": "user",
      "content": "Explain REST APIs in simple terms."
    }
  ],
  "temperature": 0.7,
  "max_tokens": 300
}
 and 
            [
                {"role": "system", "content": "You are helpful"},
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi!"},
                {"role": "user", "content": "How are you?"}
            ]
        
        Gemini format:

         {
  "contents": [
    {
      "parts": [
        {
          "text": "Explain REST APIs in simple terms."
        }
      ]
    }
  ],
  "generationConfig": {
    "temperature": 0.7,
    "maxOutputTokens": 300
  }
}

and 

            contents: [
                {"role": "user", "parts": [{"text": "Hello"}]},
                {"role": "model", "parts": [{"text": "Hi!"}]},
                {"role": "user", "parts": [{"text": "How are you?"}]}
            ]
            systemInstruction: {"parts": [{"text": "You are helpful"}]}
        
        Key differences:
            - "system" messages go to separate systemInstruction field
            - "assistant" role becomes "model"
            - "content" string becomes "parts": [{"text": ...}]
        
        Returns:
            Tuple of (contents list, system_instruction dict or None)
        """

        contents=[]
        system_instruction = None

        for msg in messages:
            content = msg["content"]
            role = msg["role"]

            if role == "system":
                #system msg goes to system instructions
                if system_instruction is None:
                    system_instruction = {"parts":[{"text": content}]}
                else:
                    system_instruction["parts"].append({"text":content})

            elif role ==  "assistant":
                contents.append({"role":"model", "parts":[{"text":content}]})

            elif role == "user":
                # user -> user nai
                contents.append({"role":"user", "parts":[{"text": content}]})

        return contents, system_instruction
    
    #building gemini request

    def _build_gemini_req(self, messages:list[dict], temperature:float, max_tokens:Optional[int])-> dict:

        contents,system_instruction = self.translate_req_to_gemini(messages)

        request_body = {
            "contents" : contents,
            "generationConfig": {
                "temperature": temperature
            }
        }

        if system_instruction:
            request_body["systemInstruction"] = system_instruction

        if max_tokens:
            request_body["generationConfig"]["maxOutputTokens"] = max_tokens

        return request_body



    #response translation -> gemini to openai

    def _translate_gemini_response(self, gemini_response:dict,model:str)-> ChatCompletionResponse:
          """
        Translate Gemini response to OpenAI format.
        
        Gemini response:
            {
                "candidates": [{
                    "content": {
                        "parts": [{"text": "Hello!"}],
                        "role": "model"
                    },
                    "finishReason": "STOP"
                }],
                "usageMetadata": {
                    "promptTokenCount": 10,
                    "candidatesTokenCount": 5,
                    "totalTokenCount": 15
                }
            }
        
        OpenAI response:
            {
                "id": "chatcmpl-xxx",
                "object": "chat.completion",
                "created": 1234567890,
                "model": "gemini-flash",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": "Hello!"},
                    "finish_reason": "stop"
                }],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15
                }
            }
        """
          
          #extract the generated text
          candidates = gemini_response.get("candidates",[])
          if not candidates:
              raise ValueError("gemini response has no candidates")
          first_candidates = candidates[0]
          content_parts = first_candidates.get("content",{}).get("parts",[])

          #combine text-> coz multimodel ho issue aauna sakxa

          text_content= ""
          for part in content_parts:
              if "text" in part:
                  text_content += part["text"]

            

        #map finish reason
          gemini_finsh = first_candidates.get("finishReason", "STOP")
          finish_reason_map = {
            "STOP": "stop",
            "MAX_TOKENS": "length",
            "SAFETY": "content_filter",
            "RECITATION": "content_filter",
        }
          finish_reason= finish_reason_map.get(gemini_finsh, "stop")

        #extract usage
          usage_metadata= gemini_response.get("usageMetadata", {})
          usage = None
          if usage_metadata:
              usage = Usage(
                  prompt_tokens=usage_metadata.get("promptTokenCount", 0),
                  completion_tokens= usage_metadata.get("candidatesTokenCount",0),
                  total_tokens=usage_metadata.get("totalTokenCount", 0),
                    )
              
        #building open ai format response
          return ChatCompletionResponse (
              id=f"chatcmpl-{uuid.uuid4().hex[:12]}",
              created=int(time.time()),
              model=model,
              choices= [Choice (
                  index=0,
                  message=MessageResponse(
                      role="assistant",
                      content=text_content
                  ),
                  finish_reason=finish_reason

              )],
              usage=usage
          )
    
    async def chat_completion(self, model:str, messages:list[dict],temperature:float = 0.7,max_tokens:Optional[int]= None ):
        #map model -> build gemini req-> call gemini(post) -> check for error-> translate the response

        gemini_model = self._get_gemini_models(model)

        url = f"{self.base_url}/models/{gemini_model}:generateContent"

        request_body = self._build_gemini_req(messages, temperature, max_tokens)

        gemini_response = await self._client.post(
            url,
            json=request_body,
            params={"key": self._api_keys},
            headers={"content-Type":"application/json"},
            )
        if gemini_response.status_code != 200:
            error_detail = gemini_response.text
            raise Exception(f"gemini api error: status code: {gemini_response.status_code} message: {error_detail}")
        
        response = gemini_response.json()
        #open ai compatible response 

        compatible_response = self._translate_gemini_response(response, model)
        return compatible_response



        







          






         


            
               

    
