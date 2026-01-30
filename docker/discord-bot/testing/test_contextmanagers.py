import pytest # type: ignore
import json
from unittest.mock import MagicMock, AsyncMock, patch
from contextmanagers import ContextManager # type: ignore

@pytest.fixture
async def cm_mock():
    with patch("app.contextmanagers.redis.Redis") as MockRedis:
        mock_client = AsyncMock()
        MockRedis.return_value = mock_client
        
        mock_pipeline = AsyncMock()
        
        mock_client.pipeline = MagicMock(return_value=mock_pipeline)
        
        mock_pipeline.__aenter__.return_value = mock_pipeline
        mock_pipeline.__aexit__.return_value = None
        
        mock_pipeline.rpush = MagicMock()
        mock_pipeline.ltrim = MagicMock()
        mock_pipeline.expire = MagicMock()
        
        manager = ContextManager(host="localhost", port=6379, db=0)
        
        yield manager, mock_client

@pytest.mark.asyncio
async def test_add_message_valid_structure(cm_mock):
    """Tests adding a valid message structure."""
    manager, mock_redis = cm_mock
    user_id = 123
    data = {"sender": "user", "content": "hello", "is_target": False}
    
    await manager.add_message_to_context(user_id, data)
    
    mock_redis.pipeline.assert_called_once()
    
    pipeline = mock_redis.pipeline.return_value
    
    key = f"context:user:{user_id}"
    expected_json = json.dumps(data)
    pipeline.rpush.assert_called_with(key, expected_json)
    pipeline.ltrim.assert_called_with(key, -manager.n_messages_in_context, -1)
    pipeline.expire.assert_called_with(key, manager.expire_seconds)
    pipeline.execute.assert_awaited_once()

@pytest.mark.asyncio
async def test_add_target_message_checks_redis(cm_mock):
    """
    Tests if adding a target message checks existing messages in Redis.
    """
    manager, mock_redis = cm_mock
    user_id = 123
    key = f"context:user:{user_id}"
  
    new_target_data = {"sender": "bot", "content": "this is target", "is_target": True}

    existing_not_target_data = {"sender": "user", "content": "hi i m not target", "is_target": False}

    mock_redis.lrange.return_value = [
        json.dumps(existing_not_target_data).encode('utf-8')
    ]
    
    await manager.add_message_to_context(user_id, new_target_data)
    
    mock_redis.lrange.assert_awaited_with(key, 0, -1)
    
    pipeline = mock_redis.pipeline.return_value
    expected_json = json.dumps(new_target_data)
    
    pipeline.rpush.assert_called_with(key, expected_json)
    pipeline.execute.assert_awaited_once()

@pytest.mark.asyncio
async def test_add_message_invalid_structure(cm_mock):
    """Tests adding a message with invalid structure raises ValueError."""
    manager, _ = cm_mock

    data_missing_is_target = {"sender": "user", "content": "hi"} 
    
    with pytest.raises(ValueError):
        await manager.add_message_to_context(123, data_missing_is_target)

@pytest.mark.asyncio
async def test_add_message_correct_length_but_invalid_keys(cm_mock):
    """
    Tests that a dictionary with 3 keys (passing len check) 
    but wrong key names raises 'Missing required keys'.
    """
    manager, _ = cm_mock
    
    bad_keys_data = {
        "sender": "user", 
        "content": "hi", 
        "wrong_key": "oops" 
    }
    
    with pytest.raises(ValueError, match="Missing required keys"):
        await manager.add_message_to_context(123, bad_keys_data)

@pytest.mark.asyncio
async def test_get_message_context(cm_mock):
    """Tests retrieving and deserializing the context."""
    manager, mock_redis = cm_mock
    user_id = 123
    key = f"context:user:{user_id}"
    
    fake_data_in_redis = [
        json.dumps({"msg": 1}).encode("utf-8"),
        json.dumps({"msg": 2}).encode("utf-8")
    ]
    mock_redis.lrange.return_value = fake_data_in_redis
    
    result = await manager.get_message_context(user_id)
    
    mock_redis.lrange.assert_awaited_with(key, 0, -1)
    
    assert len(result) == 2
    assert result[0] == {"msg": 1}
    assert result[1] == {"msg": 2}

@pytest.mark.asyncio
async def test_add_second_target_raises_error(cm_mock):
    """Tests blocking the addition of a second 'is_target=True'."""
    manager, mock_redis = cm_mock
    user_id = 123
    
    existing_msg = {"sender": "bot", "content": "old", "is_target": True}

    mock_redis.lrange.return_value = [json.dumps(existing_msg).encode('utf-8')]
    
    new_target_msg = {"sender": "user", "content": "new", "is_target": True}

    with pytest.raises(ValueError, match="already a target message"):
        await manager.add_message_to_context(user_id, new_target_msg)

@pytest.mark.asyncio
async def test_clear_context(cm_mock):
    """Tests clearing the context for a user."""
    manager, mock_redis = cm_mock
    user_id = 999
    
    await manager.clear_context(user_id)
    
    mock_redis.delete.assert_awaited_with(f"context:user:{user_id}")

@pytest.mark.asyncio
async def test_add_target_message_empty_history(cm_mock):
    """Tests adding a target message when history is empty (first message)."""
    manager, mock_redis = cm_mock
    user_id = 456
    key = f"context:user:{user_id}"
    
    mock_redis.lrange.return_value = []
    
    target_data = {"sender": "bot", "content": "first message target", "is_target": True}
    
    await manager.add_message_to_context(user_id, target_data)
    
    pipeline = mock_redis.pipeline.return_value
    pipeline.rpush.assert_called()
    pipeline.execute.assert_awaited()

@pytest.mark.asyncio
async def test_add_message_extra_keys_raises_error(cm_mock):
    """Tests that dictionaries with extra keys are rejected."""
    manager, _ = cm_mock

    bad_data = {
        "sender": "user", 
        "content": "hi", 
        "is_target": False, 
        "extra_field": "should fail"
    }
    
    with pytest.raises(ValueError):
        await manager.add_message_to_context(123, bad_data)