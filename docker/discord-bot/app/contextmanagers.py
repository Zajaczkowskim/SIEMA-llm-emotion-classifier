import typing
import redis.asyncio as redis # type: ignore
import json

class ContextManager():
    def __init__(self, host: str, port: int, db: int, password: typing.Optional[str] = None, n_messages_in_context: int = 10, expire_seconds: int = 3600):
       self.redis = redis.Redis(host=host, port=port, db=db, password=password)
       self.n_messages_in_context = n_messages_in_context
       self.expire_seconds = expire_seconds

    async def _add_context(self, key: str, context: str):
        async with self.redis.pipeline() as pipe:
            pipe.rpush(key, context)
            pipe.ltrim(key, -self.n_messages_in_context, -1)
            pipe.expire(key, self.expire_seconds)
            await pipe.execute()
    
    async def _get_context(self, key: str) -> typing.List[str]:
        contexts = await self.redis.lrange(key, 0, -1)
        return [context.decode('utf-8') for context in contexts]
    
    async def clear_context(self, user_id: int):
        key = f"context:user:{user_id}"
        await self.redis.delete(key)
    
    async def add_message_to_context(self, user_id: int, message_data: dict):
        if len(message_data) != 3:
            raise ValueError(f"Message data must have exactly 3 keys, got {len(message_data)}")
            
        required_keys = {"sender", "content", "is_target"}
        if not required_keys.issubset(message_data):
            raise ValueError("Missing required keys")
        
        message = json.dumps(message_data)
        is_target = message_data["is_target"]
        if is_target:
            messages = await self.get_message_context(user_id)
            for other_message in messages: # type: ignore
                if other_message["is_target"] == True:
                    raise ValueError("There is already a target message in the context. Please clear the context before adding a new target message.")
                
        key = f"context:user:{user_id}"
        await self._add_context(key, message)

    async def get_message_context(self, user_id: int) -> typing.List[dict]:
        key = f"context:user:{user_id}"
        contexts = await self._get_context(key)
        return [json.loads(context) for context in contexts]