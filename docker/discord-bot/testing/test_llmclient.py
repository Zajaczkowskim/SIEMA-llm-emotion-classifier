import pytest # type: ignore
import aiohttp
from unittest.mock import patch, AsyncMock, MagicMock
from llmclient import LLMClient # type: ignore

@pytest.fixture
def client():
    """Creates an LLMClient instance for testing."""
    return LLMClient(api_url="http://localhost:11434", generate_endpoint="/generate", connection_timeout=600)

@pytest.fixture
def mock_session_factory():
    """
    Mocks aiohttp.ClientSession.
    Handles the double context manager pattern:
    1. async with ClientSession() as session
    2. async with session.get/post() as resp
    """
    with patch("aiohttp.ClientSession") as MockSessionClass:
        mock_session_instance = MockSessionClass.return_value
        
        mock_session_instance.__aenter__.return_value = mock_session_instance
        mock_session_instance.__aexit__.return_value = None

        yield mock_session_instance

@pytest.mark.asyncio
async def test_ping_success(client, mock_session_factory):
    """Tests successful connection return True."""
    mock_response = AsyncMock()
    mock_response.status = 200
    
    mock_session_factory.get.return_value.__aenter__.return_value = mock_response

    result = await client.ping()
    
    assert result is True
    mock_session_factory.get.assert_called_once_with(client.base_url)

@pytest.mark.asyncio
async def test_ping_failure_status(client, mock_session_factory):
    """Tests that a non-200 status code returns False."""
    mock_response = AsyncMock()
    mock_response.status = 500
    
    mock_session_factory.get.return_value.__aenter__.return_value = mock_response

    result = await client.ping()
    
    assert result is False

@pytest.mark.asyncio
async def test_ping_connection_error(client, mock_session_factory):
    """Tests that connection errors return False and log a warning."""
    mock_session_factory.get.side_effect = aiohttp.ClientError("Connection refused")

    with patch("llmclient.logger") as mock_logger:
        result = await client.ping()
        
        assert result is False
        mock_logger.warning.assert_called_once()
        assert "Model API ping failed" in mock_logger.warning.call_args[0][0]


@pytest.mark.asyncio
async def test_generate_response_success(client, mock_session_factory):
    """Tests that target_message_index is correctly added to the payload."""
    messages = [{"content": "A"}, {"content": "B"}]
    target_idx = 0

    mock_response = MagicMock()
    mock_response.json = AsyncMock(return_value={})
    
    mock_session_factory.post.return_value.__aenter__.return_value = mock_response

    await client.generate_response(messages, target_idx)

    call_kwargs = mock_session_factory.post.call_args[1]
    payload = call_kwargs['json']
    
    assert payload["messages"] == messages
    assert payload["target_message_index"] == target_idx

@pytest.mark.asyncio
async def test_generate_response_api_error(client, mock_session_factory):
    """Tests handling of aiohttp ClientErrors (logs error and re-raises)."""
    messages = [{"content": "fail"}]
    target_idx = 0

    mock_session_factory.post.side_effect = aiohttp.ClientError("Network Down")

    with patch("llmclient.logger") as mock_logger:
        with pytest.raises(aiohttp.ClientError):
             await client.generate_response(messages, target_idx)
        
        mock_logger.error.assert_called_once()
        assert "LLM API Connection Error" in mock_logger.error.call_args[0][0]

@pytest.mark.asyncio
async def test_generate_response_http_error(client, mock_session_factory):
    """Tests that HTTP errors (via raise_for_status) are caught and logged."""
    messages = [{"content": "fail"}]
    target_idx= 0

    mock_response = MagicMock()
    mock_response.json = AsyncMock()
    
    http_err = aiohttp.ClientResponseError(
        request_info=MagicMock(), history=(), status=500, message="Server Error"
    )
    mock_response.raise_for_status.side_effect = http_err
    
    mock_session_factory.post.return_value.__aenter__.return_value = mock_response

    with patch("llmclient.logger") as mock_logger:
        with pytest.raises(aiohttp.ClientError):
            await client.generate_response(messages, target_idx)
        
        mock_logger.error.assert_called_once()