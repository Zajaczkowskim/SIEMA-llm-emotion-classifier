import pytest # type: ignore
from unittest.mock import MagicMock, AsyncMock, patch
import discord
from discord.ext import commands
import aiohttp

from bot import ( # type: ignore # in this order tests have been written
    SIEMABot, 
    ping, 
    explain_emotions, 
    show_current_context, 
    add_message_to_context, 
    add_target_message_to_context, 
    clear_context,
    explain_emotions_command,
    run_inference_and_respond
) 

async def async_iter(items):
    for item in items:
        yield item

@pytest.fixture
def mock_env_vars():
    """
    Patches global variables used in bot's __init__.
    """
    module_name = "bot" 
    with patch.multiple(module_name, 
                        GATHER_DATA=True,
                        REDIS_HOST="localhost",
                        REDIS_PORT=6379,
                        REDIS_DB=0,
                        REDIS_PASSWORD=None,
                        MODEL_API_URL="http://fake-api/",
                        MODEL_GENERATE_ENDPOINT="generate",
                        MODEL_API_CONNECTION_TIMEOUT=600):
        yield


@pytest.fixture
def mock_bot_class_deps(mock_env_vars):
    """
    Mocks external classes required for SIEMABot initialization.
    Now includes LLMClient mock to prevent real network calls during bot init.
    """
    module_name = "bot"

    # Dodajemy patchowanie LLMClient
    with patch(f"{module_name}.DataGatherer") as MockGatherer, \
         patch(f"{module_name}.ContextManager") as MockContextManager, \
         patch(f"{module_name}.LLMClient") as MockLLMClient, \
         patch(f"{module_name}.logger") as MockLogger:
        
        MockContextManager.return_value = MagicMock()
        MockLLMClient.return_value = MagicMock()

        # Pamiętaj, żeby zaktualizować yield o nowy mock
        yield MockGatherer, MockContextManager, MockLogger, MockLLMClient

@pytest.fixture
def mock_interaction():
    """
    A unified Interaction mock supporting Dependency Injection.
    Structure: interaction -> client (Bot) -> [context_manager, llm_client, data_gatherer]
    """
    interaction = MagicMock(spec=discord.Interaction)

    fake_bot = MagicMock()

    fake_bot.context_manager = MagicMock()
    fake_bot.context_manager.add_message_to_context = AsyncMock()
    fake_bot.context_manager.add_target_message_to_context = AsyncMock()
    fake_bot.context_manager.get_message_context = AsyncMock()
    fake_bot.context_manager.clear_context = AsyncMock()
    fake_bot.context_manager.redis.ping = AsyncMock(return_value=True)

    fake_bot.llm_client = MagicMock()
    fake_bot.llm_client.generate_response = AsyncMock()
    fake_bot.llm_client.generate_response.return_value = {"reply": "Mocked Response"}
    fake_bot.llm_client.ping = AsyncMock(return_value=True) 
    
    fake_bot.data_gatherer = MagicMock()
    fake_bot.latency = 0.05
    
    interaction.client = fake_bot

    user = MagicMock()
    user.id = 12345
    user.name = "TestUser"
    user.__str__.return_value = "TestUser" # type: ignore
    interaction.user = user

    interaction.guild.name = "TestGuild"
    interaction.context.dm_channel = None 
    
    interaction.response.send_message = AsyncMock()
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()
    
    return interaction

@pytest.fixture
def mock_inference_deps():
    """
    Mocks dependencies specifically for testing COMMANDS (like explain_emotions).
    Used when we want to check if the command CALLED the orchestrator correctly.
    """
    module_name = "bot"
    
    with patch(f"{module_name}.logger") as mock_logger, \
         patch(f"{module_name}.run_inference_and_respond", new_callable=AsyncMock) as mock_run_inference, \
         patch(f"{module_name}.prepare_response", new_callable=AsyncMock) as mock_prepare_response:

        mock_prepare_response.return_value = discord.Embed(title="Test Response")

        yield mock_logger, mock_run_inference, mock_prepare_response

@pytest.fixture
def mock_inference_execution_deps():
    """
    Mocks dependencies INSIDE run_inference_and_respond.
    Used when we want to test the logic of the orchestrator itself.
    """
    module_name = "bot"
    
    with patch(f"{module_name}.logger") as mock_logger, \
         patch(f"{module_name}.prepare_response", new_callable=AsyncMock) as mock_prep_resp, \
         patch(f"{module_name}.prepare_gather_view", new_callable=AsyncMock) as mock_prep_view:
        
        mock_prep_resp.return_value = discord.Embed(title="Test")
        mock_prep_view.return_value = MagicMock()
        
        yield mock_logger, mock_prep_resp, mock_prep_view

@pytest.fixture
def mock_target_message():
    """Mocks a Discord Message object (target for context menu)."""
    message = MagicMock(spec=discord.Message)
    message.author.name = "TargetUser"
    message.content = "Target Content"
    message.channel.history = MagicMock()
    return message

def test_init_initializes_components_correctly(mock_bot_class_deps):
    """
    Test that Gatherer, ContextManager AND LLMClient are initialized correctly.
    """
    MockGatherer, MockContextManager, MockLogger, MockLLMClient = mock_bot_class_deps
    
    bot = SIEMABot()
    
    assert bot.data_gatherer is not None
    assert bot.context_manager is not None
    assert bot.llm_client is not None
    
    MockGatherer.assert_called_once()
    
    MockContextManager.assert_called_once_with(
        host="localhost", port=6379, db=0, password=None, 
        n_messages_in_context=10, expire_seconds=3600
    )
    
    MockLLMClient.assert_called_once_with(
        "http://fake-api/", "generate", 600
    )
    
    MockLogger.info.assert_called()

def test_init_skips_gatherer_if_disabled(mock_bot_class_deps):
    """Test that DataGatherer is None if GATHER_DATA is False."""
    MockGatherer, _, _, _ = mock_bot_class_deps

    module_name = "bot"
    with patch(f"{module_name}.GATHER_DATA", False):
        bot = SIEMABot()
        
        assert bot.data_gatherer is None
        MockGatherer.assert_not_called()

def test_init_handles_redis_error(mock_bot_class_deps):
    """Test that bot continues to load even if Redis fails to init."""
    _, MockContextManager, MockLogger, _ = mock_bot_class_deps

    MockContextManager.side_effect = Exception("Redis Connection Failed")

    bot = SIEMABot()
    
    assert bot.context_manager is None
    
    assert MockLogger.error.called
    assert "Error setting up Redis context manager" in MockLogger.error.call_args[0][0]

# ---- TESTS FOR SLASH COMMANDS ----

# ---- PING ----

@pytest.mark.asyncio
async def test_ping_success(mock_interaction):
    mock_interaction.client.latency = 0.05
    mock_interaction.client.context_manager.redis.ping.return_value = True
    mock_interaction.client.llm_client.ping.return_value = True
    
    with patch("bot.logger") as mock_logger:
        await ping.callback(mock_interaction)
        
        mock_logger.info.assert_any_call("TestUser used /ping on: Server: TestGuild")
        
        mock_interaction.client.llm_client.ping.assert_awaited_once()
        mock_interaction.client.context_manager.redis.ping.assert_awaited_once()
        mock_interaction.response.send_message.assert_awaited_once()
        
        args, kwargs = mock_interaction.response.send_message.call_args
        sent_object = kwargs.get('embed') or args[0]
        message_content = str(sent_object.to_dict()) if hasattr(sent_object, "to_dict") else str(sent_object)
        
        assert "Pong!" in message_content
        assert "50.00 ms" in message_content
        assert "Model API is reachable" in message_content
        assert "Redis is reachable" in message_content

@pytest.mark.asyncio
async def test_ping_model_api_failure(mock_interaction):
    mock_interaction.client.latency = 0.05
    mock_interaction.client.context_manager.redis.ping.return_value = True
    
    mock_interaction.client.llm_client.ping.return_value = False
    
    with patch("bot.logger") as mock_logger:
        await ping.callback(mock_interaction)
        
        args, kwargs = mock_interaction.response.send_message.call_args
        sent_object = kwargs.get('embed') or args[0]
        message = str(sent_object.to_dict()) if hasattr(sent_object, "to_dict") else str(sent_object)
        
        assert "Model latency:-1.00 ms" in message
        assert "Model API is unreachable" in message

@pytest.mark.asyncio
async def test_ping_redis_failure(mock_interaction):
    mock_interaction.client.latency = 0.05
    mock_interaction.client.llm_client.ping.return_value = True
    mock_interaction.client.context_manager.redis.ping.side_effect = Exception("Redis Connection Refused")

    with patch("bot.logger") as mock_logger:
        await ping.callback(mock_interaction)

        mock_logger.error.assert_called()
        assert "Error pinging Redis" in mock_logger.error.call_args[0][0]
        
        args, kwargs = mock_interaction.response.send_message.call_args
        sent_object = kwargs.get('embed') or args[0]
        message = str(sent_object.to_dict()) if hasattr(sent_object, "to_dict") else str(sent_object)
        
        assert "Redis latency:-1.00 ms" in message
        assert "Redis is unreachable" in message

@pytest.mark.asyncio
async def test_ping_location_logic_dm(mock_interaction):
    mock_interaction.client.latency = 0.05
    mock_interaction.client.context_manager.redis.ping.return_value = True
    mock_interaction.client.llm_client.ping.return_value = True
    
    mock_interaction.guild = None
    mock_interaction.context.dm_channel = True

    with patch("bot.logger") as mock_logger:
        await ping.callback(mock_interaction)
        
        mock_logger.info.assert_any_call(f"{mock_interaction.user} used /ping on: DM")

@pytest.mark.asyncio
async def test_ping_location_logic_unknown(mock_interaction):
    mock_interaction.client.latency = 0.05
    mock_interaction.client.context_manager.redis.ping.return_value = True
    mock_interaction.client.llm_client.ping.return_value = True

    mock_interaction.guild = None
    mock_interaction.context.dm_channel = None 
    
    with patch("bot.logger") as mock_logger:
        await ping.callback(mock_interaction)
        
        mock_logger.info.assert_any_call(f"{mock_interaction.user} used /ping on: Unknown (Could not determine location)")

# ---- EXPLAIN EMOTIONS ----

@pytest.mark.asyncio
async def test_explain_emotions_success_with_history(mock_inference_deps, mock_interaction, mock_target_message):
    """
    Tests the full happy path: successfully fetches history (before and after)
    and calls inference with the correct context window.
    """
    _, mock_run_inference, _ = mock_inference_deps

    msg_prev = MagicMock(spec=discord.Message)
    msg_prev.author.name = "PrevUser"
    msg_prev.content = "Prev Content"

    msg_next = MagicMock(spec=discord.Message)
    msg_next.author.name = "NextUser"
    msg_next.content = "Next Content"

    mock_target_message.channel.history.side_effect = [
        async_iter([msg_prev]), 
        async_iter([msg_next])
    ]

    await explain_emotions.callback(mock_interaction, mock_target_message)

    mock_interaction.response.defer.assert_awaited_once_with(ephemeral=True)
    
    assert mock_target_message.channel.history.call_count == 2

    mock_run_inference.assert_awaited_once()
    mock_run_inference.assert_awaited_once()
    args, _ = mock_run_inference.call_args
    
    passed_interaction, passed_messages, passed_index = args

    assert passed_interaction == mock_interaction
    assert len(passed_messages) == 3
    assert passed_messages[1]["content"] == "Target Content"
    assert passed_index == 1 

@pytest.mark.asyncio
async def test_explain_emotions_forbidden_history(mock_inference_deps, mock_interaction, mock_target_message):
    """
    Tests behavior when bot lacks permission to read message history.
    Should fall back to analyzing ONLY the target message (Graceful degradation).
    """
    mock_logger, mock_run_inference, _ = mock_inference_deps

    mock_target_message.channel.history.side_effect = discord.Forbidden(MagicMock(), "No perms")

    await explain_emotions.callback(mock_interaction, mock_target_message)

    mock_logger.warning.assert_called_with("No permission to read message history. Analyzing only the selected message.")

    mock_run_inference.assert_awaited_once()
    args, _ = mock_run_inference.call_args
    passed_interaction, passed_messages, passed_index = args

    assert len(passed_messages) == 1
    assert passed_messages[0]["content"] == "Target Content"
    assert passed_index == 0

@pytest.mark.asyncio
async def test_explain_emotions_generic_error(mock_inference_deps, mock_interaction, mock_target_message):
    """
    Tests generic exception during history fetch (e.g. Database crash).
    If it crashes before adding target, it results in 0 messages.
    """
    mock_logger, _, mock_prepare = mock_inference_deps

    mock_target_message.channel.history.side_effect = Exception("Database crash")

    await explain_emotions.callback(mock_interaction, mock_target_message)

    mock_logger.error.assert_called()
    assert "Error fetching message history" in mock_logger.error.call_args[0][0]

    mock_prepare.assert_awaited_once()
    mock_interaction.followup.send.assert_awaited_once()

@pytest.mark.asyncio
async def test_explain_emotions_works_in_dm(mock_inference_deps, mock_interaction, mock_target_message):
    """
    Tests that the command works in DMs (Direct Messages) even without a guild.
    It should analyze the single target message successfully.
    """
    _, mock_run_inference, _ = mock_inference_deps
    
    mock_interaction.guild = None
    
    mock_target_message.channel.history.side_effect = [
        async_iter([]), 
        async_iter([])
    ]
     
    await explain_emotions.callback(mock_interaction, mock_target_message)
    
    mock_run_inference.assert_awaited_once()
    
    args, _ = mock_run_inference.call_args
    _, passed_messages, passed_index = args
    
    assert len(passed_messages) == 1
    assert passed_index == 0

@pytest.mark.asyncio
async def test_explain_emotions_no_surrounding_messages(mock_inference_deps, mock_interaction, mock_target_message):
    """
    Tests happy path where permissions exist, but there is no history/future 
    (e.g., first message in a channel).
    """
    _, mock_run_inference, _ = mock_inference_deps

    mock_target_message.channel.history.side_effect = [
        async_iter([]), 
        async_iter([])
    ]

    await explain_emotions.callback(mock_interaction, mock_target_message)

    mock_run_inference.assert_awaited_once()
    args, _ = mock_run_inference.call_args
    _, passed_messages, passed_index = args

    assert len(passed_messages) == 1
    assert passed_index == 0

# --- CONTEXT MANAGEMENT ---
# --- TESTS: add_message_to_context ---

@pytest.mark.asyncio
async def test_add_message_success(mock_interaction, mock_target_message):
    mock_cm = mock_interaction.client.context_manager
    
    await add_message_to_context.callback(mock_interaction, mock_target_message)
    
    mock_cm.add_message_to_context.assert_awaited_once()
    _, kwargs = mock_cm.add_message_to_context.call_args
    assert kwargs["user_id"] == 12345
    assert kwargs["message_data"]["sender"] == "TargetUser"
    assert kwargs["message_data"]["content"] == "Target Content"
    assert kwargs["message_data"]["is_target"] is False # cause this command adds with target false

    mock_interaction.response.send_message.assert_awaited_with("Message added to your context.", ephemeral=True)

@pytest.mark.asyncio
async def test_add_message_no_manager(mock_interaction, mock_target_message):
    mock_interaction.client.context_manager = None
    await add_message_to_context.callback(mock_interaction, mock_target_message)
    
    mock_interaction.response.send_message.assert_awaited_with("Context management is not available.", ephemeral=True)

# --- TESTS: add_target_message_to_context ---

@pytest.mark.asyncio
async def test_add_target_success(mock_interaction, mock_target_message):
    mock_cm = mock_interaction.client.context_manager
    
    await add_target_message_to_context.callback(mock_interaction, mock_target_message)
    
    mock_cm.add_message_to_context.assert_awaited_once()
    _, kwargs = mock_cm.add_message_to_context.call_args
    assert kwargs["message_data"]["is_target"] is True
    
    mock_interaction.response.send_message.assert_awaited_with("Target message added to your context.", ephemeral=True)

@pytest.mark.asyncio
async def test_add_target_duplicate_error(mock_interaction, mock_target_message):
    """Tests proper error handling if a target message already exists in context."""
    mock_cm = mock_interaction.client.context_manager
    
    mock_cm.add_message_to_context.side_effect = ValueError("Target exists")
    
    await add_target_message_to_context.callback(mock_interaction, mock_target_message)
    
    # Check if error message is sent to user
    mock_interaction.response.send_message.assert_awaited_once()
    args, _ = mock_interaction.response.send_message.call_args
    assert "Error: Target exists" in args[0]

@pytest.mark.asyncio
async def test_add_target_no_manager(mock_interaction, mock_target_message):
    mock_interaction.client.context_manager = None
    await add_target_message_to_context.callback(mock_interaction, mock_target_message)
    mock_interaction.response.send_message.assert_awaited_with("Context management is not available.", ephemeral=True)

# --- TESTS: clear_context ---

@pytest.mark.asyncio
async def test_clear_context_success(mock_interaction):
    mock_cm = mock_interaction.client.context_manager
    
    await clear_context.callback(mock_interaction)
    
    mock_cm.clear_context.assert_awaited_with(user_id=12345)
    mock_interaction.response.send_message.assert_awaited_with("Your context has been cleared.", ephemeral=True)

@pytest.mark.asyncio
async def test_clear_context_no_manager(mock_interaction):
    mock_interaction.client.context_manager = None
    await clear_context.callback(mock_interaction)
    mock_interaction.response.send_message.assert_awaited_with("Context management is not available.", ephemeral=True)

# --- TESTS: show_current_context ---

@pytest.mark.asyncio
async def test_show_context_success_with_messages(mock_interaction):
    """Tests context display formatting when messages exist."""
    mock_cm = mock_interaction.client.context_manager
    
    mock_cm.get_message_context.return_value = [
        {"sender": "Alice", "content": "Hi", "is_target": False},
        {"sender": "Bob", "content": "Bye", "is_target": True}
    ]
    
    await show_current_context.callback(mock_interaction)
    
    mock_interaction.response.send_message.assert_awaited_once()
    args, _ = mock_interaction.response.send_message.call_args
    response_text = args[0]
    
    assert "Your current context:" in response_text
    assert "Message 0" in response_text
    assert "Target Message" in response_text
    assert "Alice" in response_text
    assert "Bob" in response_text

@pytest.mark.asyncio
async def test_show_context_empty(mock_interaction):
    """Tests the message sent when context is empty."""
    mock_cm = mock_interaction.client.context_manager
    
    mock_cm.get_message_context.return_value = []
    
    await show_current_context.callback(mock_interaction)
    
    mock_interaction.response.send_message.assert_awaited_with("Your context is empty.", ephemeral=True)

@pytest.mark.asyncio
async def test_show_context_no_manager(mock_interaction):
    mock_interaction.client.context_manager = None
    await show_current_context.callback(mock_interaction)
    mock_interaction.response.send_message.assert_awaited_with("Context management is not available.", ephemeral=True)


# --- EXPLAIN EMOTIONS COMMAND ---
@pytest.mark.asyncio
async def test_explain_context_success(mock_inference_deps, mock_interaction):
    """
    Tests happy path: Context has messages, one is target, inference is called.
    """
    mock_cm = mock_interaction.client.context_manager
    _, mock_run_inference, _ = mock_inference_deps
    
    mock_cm.get_message_context.return_value = [
        {"sender": "Alice", "content": "Hello", "is_target": False},
        {"sender": "Bob", "content": "I am the target", "is_target": True},
        {"sender": "Charlie", "content": "Bye", "is_target": False}
    ]
    
    await explain_emotions_command.callback(mock_interaction)

    mock_interaction.response.defer.assert_awaited_once_with(ephemeral=True)
    
    mock_run_inference.assert_awaited_once()
    args, _ = mock_run_inference.call_args
    _, passed_messages, passed_index = args
    
    assert len(passed_messages) == 3
    assert passed_index == 1

@pytest.mark.asyncio
async def test_explain_context_no_manager(mock_inference_deps, mock_interaction):
    """
    Tests failure when context manager is None.
    Updated logic: Should send an embed with 'Custom context management turned off'.
    """
    mock_interaction.client.context_manager = None
    _, mock_run_inference, mock_prepare = mock_inference_deps
    
    await explain_emotions_command.callback(mock_interaction)
    
    mock_prepare.assert_awaited_once()
    
    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    
    assert "Custom context management turned off" in kwargs["content"]
    assert kwargs["embed"] is not None
    
    mock_run_inference.assert_not_awaited()

@pytest.mark.asyncio
async def test_explain_context_empty(mock_inference_deps, mock_interaction):
    """
    Tests behavior when user's context is empty.
    Updated logic: Sends 'Empty context provided' via followup.
    """
    mock_cm = mock_interaction.client.context_manager
    _, mock_run_inference, mock_prepare = mock_inference_deps
    
    mock_cm.get_message_context.return_value = []
    
    await explain_emotions_command.callback(mock_interaction)
    
    mock_prepare.assert_awaited_once()
    
    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    
    assert "Empty context provided." in kwargs["content"]
    
    mock_run_inference.assert_not_awaited()

@pytest.mark.asyncio
async def test_explain_context_redis_error(mock_inference_deps, mock_interaction):
    """
    Tests graceful handling if Redis crashes. 
    Catches exception -> messages list empty -> sends Empty Context error.
    """
    mock_cm = mock_interaction.client.context_manager
    mock_logger, mock_run_inference, mock_prepare = mock_inference_deps
    
    mock_cm.get_message_context.side_effect = Exception("Redis Down")
    
    await explain_emotions_command.callback(mock_interaction)

    mock_logger.error.assert_called()
    assert "Error fetching context messages" in mock_logger.error.call_args[0][0]
    
    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    
    assert "Empty context provided." in kwargs["content"]
    mock_run_inference.assert_not_awaited()

@pytest.mark.asyncio
async def test_explain_context_no_target_flag(mock_inference_deps, mock_interaction):
    """
    Tests new logic: If no message has is_target=True, returns error instead of running inference.
    """
    mock_cm = mock_interaction.client.context_manager
    _, mock_run_inference, mock_prepare = mock_inference_deps
    
    mock_cm.get_message_context.return_value = [
        {"sender": "Alice", "content": "Just chat", "is_target": False},
        {"sender": "Bob", "content": "Also chat", "is_target": False}
    ]
    
    await explain_emotions_command.callback(mock_interaction)
    
    mock_run_inference.assert_not_awaited()
    
    mock_prepare.assert_awaited_once()
    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    
    assert "No target message provided." in kwargs["content"]

# ---- FUNCTION: run inference and respond ---
@pytest.mark.asyncio
async def test_inference_success_with_view(mock_inference_execution_deps, mock_interaction):
    """
    Tests the happy path using mocked LLMClient.
    """
    mock_logger, mock_prepare_resp, mock_prepare_view = mock_inference_execution_deps
    
    mock_interaction.client.llm_client.generate_response.return_value = {
        "response": "Hello Context",
        "emotion_labels": [{"label": "joy", "explanation": "Ctx"}],
    }
    
    test_messages = [{"content": "hi", "sender": "saddev"}]
    test_index = 0

    await run_inference_and_respond(mock_interaction, test_messages, test_index)
    
    mock_interaction.client.llm_client.generate_response.assert_awaited_once_with(test_messages, test_index)
    
    mock_prepare_view.assert_awaited_once()
    
    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    assert "view" in kwargs

@pytest.mark.asyncio
async def test_inference_api_failure(mock_inference_execution_deps, mock_interaction):
    """
    Tests behavior when LLMClient raises an exception.
    """
    mock_logger, mock_prepare_resp, _ = mock_inference_execution_deps
    
    mock_interaction.client.llm_client.generate_response.side_effect = Exception("API Down")
    
    test_messages = [{"content": "test", "sender": "saddev"}]
    
    await run_inference_and_respond(mock_interaction, test_messages, 0)
    
    mock_logger.error.assert_called()
    mock_prepare_resp.assert_awaited_once()
    mock_interaction.followup.send.assert_awaited_once()

@pytest.mark.asyncio
async def test_inference_no_feedback_view(mock_inference_execution_deps, mock_interaction):
    """
    Tests behavior when data gathering is disabled (prepare_gather_view returns None).
    """
    _, _, mock_prepare_view = mock_inference_execution_deps
    
    mock_prepare_view.return_value = None
    mock_interaction.client.llm_client.generate_response.return_value = {
        "response": "Hello Context",
        "emotion_labels": [{"label": "joy", "explanation": "Ctx"}],
    }
    
    test_messages = [{"content": "hi"}]
    
    await run_inference_and_respond(mock_interaction, test_messages, 0)
    
    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    
    assert "view" not in kwargs or kwargs["view"] is None