#gate way auth, gateway has its own api keys which is different from providers key
import hashlib
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from config import GATEWAY_API_KEYS

def validate_api_keys(creds:HTTPAuthorizationCredentials | None)-> str:
    """
    checks the api keys
    """
    if not creds:
        raise HTTPException(status_code=401,detail="Missing header")
    if creds.scheme.lower()!= "bearer":
        raise HTTPException(status_code=401, detail="auth must use bearer scheme")
    
    #exract api keys
    key = creds.credentials.strip()
    if not key:
        raise HTTPException(status_code=401, detail="no api key")
    if not key in GATEWAY_API_KEYS:
        raise HTTPException(status_code=401, detail="invalid api keys")
    
    return key

#takes raw api key and gives hash
def get_key_id(api_key:str)-> str:
    """
    api key -> hash
    """
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12]
