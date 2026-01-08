#models for open ai compatible request/response.
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict

#single message chat in conversion
#open ai -> message -> {role,content}

class ChatMessage(BaseModel):
    role:str = Field(...,description="user,system,assistant")
    content:str = Field(...,description="the message content")


class ChatCompletionRequest(BaseModel):
    """
    what client send to this gateway
    """
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "model": "gemini-2.5-flash",
                    "messages": [
                        {"role": "user", "content": "Tell me about cats"}
                    ],
                    "temperature": 0.7
                    # max_tokens is OMITTED (defaults to None)
                }
            ]
        }
    )

    model:str = Field(...,description="provider model")
    messages:List[ChatMessage] = Field(...,description="conversation")
    temperature:Optional[float] = Field(default=0.7,ge=0, le=2.0, description="sampling temperature")
    max_tokens:Optional[int] = Field(default=None,ge=1, description="Maximum tokens to generate. Leave empty for unlimited.",
        examples=[512])
    stream:Optional[bool] = Field(default=False, description="streaming not supported")


#Response Models

class Usage(BaseModel):
    """
    token usage ko lagi
    """
    prompt_tokens:int 
    completion_tokens:int
    total_tokens:int

class MessageResponse(BaseModel):
    """the response message"""
    role:str
    content:str

class Choice(BaseModel):
    """
    completion choice, for our case only 1
    """
    index:int = 0
    message:MessageResponse
    finish_reason:str = "stop"

class ChatCompletionResponse(BaseModel):
    "aggregating all"
    id:str = Field(..., description="unique response id")
    object: str = "chat.completion"
    created: int = Field(...,description="timestamp")
    model:str = Field(...,description="model used")
    choices: List[Choice]
    usage: Optional[Usage] = None