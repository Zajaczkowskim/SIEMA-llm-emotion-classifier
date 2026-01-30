import aiohttp
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self, api_url: str, generate_endpoint: str, connection_timeout:int=600):
        self.base_url = api_url.rstrip("/")
        self.generate_endpoint = generate_endpoint
        self.full_generate_url = f"{self.base_url}{self.generate_endpoint}"
        self.connection_timeout = aiohttp.ClientTimeout(total=connection_timeout)

    async def ping(self) -> bool:
        async with aiohttp.ClientSession(timeout=self.connection_timeout) as session:
            try:
                async with session.get(self.base_url) as resp:
                    return resp.status == 200
            except Exception as e:
                logger.warning(f"Model API ping failed: {e}")
                return False

    async def generate_response(self, messages: List[Dict[str, str]], target_index: int) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"messages": messages, "target_message_index": target_index}
         
        async with aiohttp.ClientSession(timeout=self.connection_timeout) as session:
            try:
                async with session.post(self.full_generate_url, json=payload) as resp:
                    resp.raise_for_status()
                    return await resp.json()
            except aiohttp.ClientResponseError as e:
                logger.error(f"LLM API HTTP Error {e.status}: {e.message}")
                raise
            except aiohttp.ClientError as e:
                logger.error(f"LLM API Connection Error: {e}")
                raise    
            except Exception as e:
                logger.error(f"Unexpected error in generate_response: {e}")
                raise