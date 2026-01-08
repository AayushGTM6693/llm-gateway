import os
from dotenv import load_dotenv

load_dotenv()

#gateway auth
GATEWAY_API_KEYS:set [ str] = {
    k.strip()
   for k in os.getenv("GATEWAY_API_KEYS").split(",")
   if k.strip()
}

#provider api keys -> for now gemini
GEMINI_API_KEY:str = os.getenv('GEMINI_API_KEY', "")


#redis 
REDIS_URL:str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CACHE_TTL_SECONDS:int= int(os.getenv("CACHE_TTL_SECONDS", "3600"))


#validation 
def validate_config() -> None:
    errors =[]
    if not GATEWAY_API_KEYS:
        errors.append("gateway api keys are empty")

    if not GEMINI_API_KEY:
        errors.append("provider api key is missing")

    if errors:
        for e in errors:
            print(f"CONFIG ERROR: keys are missing: {e}")


    #not crashing



