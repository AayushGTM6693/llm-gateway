import json
import logging
import sys
from datetime import timezone, datetime
from typing import Optional, Any

class JSONFormatter(logging.Formatter):
    """
    log lai convert into single Json line
    """
    def format(self,record: logging.LogRecord) -> str:
        #base
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        #we need to skip the internal log
        skip_fields = {
                        "name", "msg", "args", "created", "filename", "funcName",
            "levelname", "levelno", "lineno", "module", "msecs",
            "pathname", "process", "processName", "relativeCreated",
            "stack_info", "exc_info", "exc_text", "thread", "threadName",
            "taskName", "message"
        }

        #setter
        for key,value in record.__dict__.items():
            if key not in skip_fields and not key.startswith("_"):
                log_data[key] = value


        return json.dumps(log_data)
    

def setup_logger(name:str = "gateway")-> logging.Logger:
    """
    creating and configuring logger
    """
    logger = logging.getLogger(name)
    #avoid duplication

    if logger.handlers:
        return logger
    
    logger.setLevel(logging.INFO)

    #showing on terminal with proper formatting.
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)

    #prpagation lai stop
    logger.propagate = False

    return logger

#global logger instance
gateway_logger = setup_logger()


def log_request(
       request_id:str,
       key_id:str,
       model:str,
       provider:str,
       cache_hit:str,
       latency:float,
       status:str,
       prompt_tokens:Optional[int] = None,
       completion_tokens:Optional[int] = None,
       error_type:Optional[str]  =None,
       error_message:Optional[str] = None,

)-> None:
    extra: dict[str,any] = {
        "request_id": request_id,
        "key_id": key_id,
        "model":model,
        "provider":provider,
        "cache_hit":cache_hit,
        "latency":round(latency,2),
        "status":status
    }

    #optional
    if  prompt_tokens is not None:
        extra["prompt_tokens"] = prompt_tokens

    if completion_tokens is not None:
        extra["completion_tokens"] = completion_tokens

    if error_type is not None:
        extra["error_type"] =error_type 

    if error_message is not None:
        extra["error_message"] = error_message


    if status == "error":
        gateway_logger.error("request failed", extra=extra)
    else:
        gateway_logger.info("request completed", extra=extra)
    






    

