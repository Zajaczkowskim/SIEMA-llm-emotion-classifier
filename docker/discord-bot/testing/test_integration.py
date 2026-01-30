import pytest  # type: ignore
import pytest_asyncio  # type: ignore
import os
import redis.asyncio as redis  # type: ignore
from unittest.mock import MagicMock, AsyncMock
from aioresponses import aioresponses  # type: ignore
import discord
from aiohttp import ClientError

from bot import (  # type: ignore
    SIEMABot,
    explain_emotions,
    add_message_to_context,
    add_target_message_to_context,
    show_current_context,
    explain_emotions_command,
    clear_context,
)

@pytest.fixture(scope="session")
def redis_config():
    """Redis connection configuration within the Docker network."""
    return {
        "host": os.getenv("REDIS_HOST", "redis_db"),
        "port": int(os.getenv("REDIS_PORT", "6379")),
        "db": int(os.getenv("REDIS_DB", 1)),
    }

@pytest_asyncio.fixture
async def cleanup_redis(redis_config):
    """Cleans up Redis before and after each test."""
    r = redis.Redis(**redis_config)
    await r.flushall()
    yield
    await r.flushall()
    await r.aclose()

@pytest_asyncio.fixture
async def real_bot(redis_config, cleanup_redis):
    """
    Bot instance connected to the real Redis (but mocked LLM via aioresponses).
    Initialization reads env vars from docker-compose context.
    """
    bot = SIEMABot()

    if bot.context_manager:
        await bot.context_manager.redis.aclose()
        bot.context_manager.redis = redis.Redis(**redis_config)

    yield bot

    if bot.context_manager:
        await bot.context_manager.redis.aclose()

@pytest.fixture
def mock_interaction():
    """
    Standard Interaction mock. 
    NOTE: We will assign .client = real_bot inside tests!
    """
    interaction = MagicMock(spec=discord.Interaction)

    user = MagicMock()
    user.id = 999
    user.name = "IntegrationTester"
    interaction.user = user

    interaction.guild = MagicMock()
    interaction.guild.name = "TestGuild"

    interaction.response.send_message = AsyncMock()
    interaction.response.defer = AsyncMock()
    interaction.followup.send = AsyncMock()
    
    return interaction

async def async_msg_iter(messages):
    for msg in messages:
        yield msg

# --- INTEGRATION TESTS ---

@pytest.mark.asyncio
async def test_integration_explain_emotions_guild_happy_path(
    real_bot, mock_interaction
):
    """
    Scenario: Happy path for 'explain_emotions' context menu command.
    """
    mock_interaction.client = real_bot

    target_msg = MagicMock(spec=discord.Message)
    target_msg.content = "Target message content"
    target_msg.author.name = "TargetUser"
    target_msg.channel.history = MagicMock()

    msg_before = MagicMock(spec=discord.Message)
    msg_before.content = "Message before"
    msg_before.author.name = "UserA"

    msg_after = MagicMock(spec=discord.Message)
    msg_after.content = "Message after"
    msg_after.author.name = "UserB"

    target_msg.channel.history.side_effect = [
        async_msg_iter([msg_before]),
        async_msg_iter([msg_after]),
    ]

    with aioresponses() as m:
        m.post(
            "http://fake-api/generate",
            payload={
                "response": "Hello World",
                "emotion_labels": [
                    {"label": "joy", "explanation": "Very good case."},
                ],
            },
            status=200,
        )

        await explain_emotions.callback(mock_interaction, target_msg)

    mock_interaction.response.defer.assert_awaited_once()
    mock_interaction.followup.send.assert_awaited_once()
    
    _, kwargs = mock_interaction.followup.send.call_args
    embed = kwargs["embed"]
    assert "joy" in str(embed.to_dict())


@pytest.mark.asyncio
async def test_integration_full_context_flow(real_bot, mock_interaction):
    """
    Scenario: Full flow of Context Management -> Explain with Context.
    """
    mock_interaction.client = real_bot
    user_id = mock_interaction.user.id

    def create_msg(content, author="User"):
        m = MagicMock(spec=discord.Message)
        m.content = content
        m.author.name = author
        return m

    await show_current_context.callback(mock_interaction)
    mock_interaction.response.send_message.assert_awaited_with(
        "Your context is empty.", ephemeral=True
    )
    mock_interaction.reset_mock()

    await add_message_to_context.callback(
        mock_interaction, create_msg("Msg 1", "A")
    )
    await add_message_to_context.callback(
        mock_interaction, create_msg("Msg 2", "B")
    )
    await add_target_message_to_context.callback(
        mock_interaction, create_msg("TARGET MSG", "C")
    )
    await add_message_to_context.callback(
        mock_interaction, create_msg("Msg 4", "D")
    )
    await add_message_to_context.callback(
        mock_interaction, create_msg("Msg 5", "E")
    )

    saved_context = await real_bot.context_manager.get_message_context(user_id)
    assert len(saved_context) == 5
    assert saved_context[2]["is_target"] is True

    mock_interaction.reset_mock()
    await show_current_context.callback(mock_interaction)

    mock_interaction.response.send_message.assert_awaited_once()
    args, _ = mock_interaction.response.send_message.call_args
    content = args[0]
    assert "Your current context:" in content
    assert "TARGET MSG" in content

    mock_interaction.reset_mock()

    with aioresponses() as m:
        m.post(
            "http://fake-api/generate",
            payload={
                "response": "Hello Context",
                "emotion_labels": [{"label": "joy", "explanation": "Ctx"}],
            },
            status=200,
        )

        await explain_emotions_command.callback(mock_interaction)

        requests = list(m.requests.values())
        assert len(requests) > 0
        json_payload = requests[0][0].kwargs["json"]

        assert len(json_payload["messages"]) == 5
        assert json_payload["target_message_index"] == 2

    mock_interaction.followup.send.assert_awaited_once()

    mock_interaction.reset_mock()
    await clear_context.callback(mock_interaction)

    mock_interaction.response.send_message.assert_awaited_with(
        "Your context has been cleared.", ephemeral=True
    )

    final_context = await real_bot.context_manager.get_message_context(user_id)
    assert len(final_context) == 0


@pytest.mark.asyncio
async def test_integration_explain_emotions_api_failure(real_bot, mock_interaction):
    """Test 500 Error from API."""
    mock_interaction.client = real_bot
    
    target_msg = MagicMock(spec=discord.Message)
    target_msg.content = "Target message"
    target_msg.author.name = "TargetUser"
    target_msg.channel.history = MagicMock()
    target_msg.channel.history.side_effect = [async_msg_iter([]), async_msg_iter([])]

    with aioresponses() as m:
        m.post(
            "http://fake-api/generate", 
            status=500,
            body="Internal Server Error"
        )

        await explain_emotions.callback(mock_interaction, target_msg)

    mock_interaction.response.defer.assert_awaited_once()
    mock_interaction.followup.send.assert_awaited_once()
    
    _, kwargs = mock_interaction.followup.send.call_args
    embed_dict = kwargs['embed'].to_dict()
    assert "No response from the model" in embed_dict['description']


@pytest.mark.asyncio
async def test_integration_explain_with_context_api_failure(real_bot, mock_interaction):
    """Test 500 Error from API in Context command."""
    mock_interaction.client = real_bot
    
    def create_msg(content):
        m = MagicMock(spec=discord.Message)
        m.content = content
        m.author.name = "User"
        return m

    await add_message_to_context.callback(mock_interaction, create_msg("Msg 1"))
    await add_target_message_to_context.callback(mock_interaction, create_msg("Target"))
    
    mock_interaction.reset_mock()

    with aioresponses() as m:
        m.post(
            "http://fake-api/generate", 
            status=500,
            body="Internal Server Error"
        )

        await explain_emotions_command.callback(mock_interaction)

    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    assert "No response from the model" in kwargs['embed'].to_dict()['description']


@pytest.mark.asyncio
async def test_integration_explain_emotions_connection_error(real_bot, mock_interaction):
    """Test Connection Refused (e.g. wrong URL)."""
    mock_interaction.client = real_bot
    
    target_msg = MagicMock(spec=discord.Message)
    target_msg.content = "Target"
    target_msg.author.name = "User"
    target_msg.channel.history = MagicMock()
    target_msg.channel.history.side_effect = [async_msg_iter([]), async_msg_iter([])]

    with aioresponses() as m:
        m.post(
            "http://fake-api/generate", 
            exception=ClientError("Connection refused")
        )

        await explain_emotions.callback(mock_interaction, target_msg)

    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    assert "No response from the model" in kwargs['embed'].to_dict()['description']


@pytest.mark.asyncio
async def test_integration_explain_with_context_connection_error(real_bot, mock_interaction):
    """Test Connection Refused in Context command."""
    mock_interaction.client = real_bot

    target_msg = MagicMock(spec=discord.Message)
    target_msg.content = "Target"
    target_msg.author.name = "User"
    target_msg.channel.history = MagicMock()
    target_msg.channel.history.side_effect = [async_msg_iter([]), async_msg_iter([])]
    
    await add_target_message_to_context.callback(
        mock_interaction, target_msg
    )
    
    mock_interaction.reset_mock()

    with aioresponses() as m:
        m.post(
            "http://fake-api/generate", 
            exception=ClientError("Connection refused")
        )

        await explain_emotions_command.callback(mock_interaction)

    mock_interaction.followup.send.assert_awaited_once()
    _, kwargs = mock_interaction.followup.send.call_args
    assert "No response from the model" in kwargs['embed'].to_dict()['description']