import pytest # type: ignore
from unittest.mock import MagicMock, AsyncMock
import discord
from unittest.mock import MagicMock, AsyncMock
from viewsandembeds import prepare_response, ThinkingView, FeedbackView, prepare_gather_view # type: ignore

@pytest.fixture
def mock_interaction():
    """Mocks Discord"""
    interaction = MagicMock()
    interaction.response.send_message = AsyncMock()
    interaction.followup.send = AsyncMock()
    interaction.response.edit_message = AsyncMock()
    interaction.message.embeds = [] 
    return interaction

@pytest.fixture
def mock_gatherer():
    """Mocks DataGatherer"""
    gatherer = MagicMock()
    gatherer.gather = AsyncMock()
    return gatherer

# --- TESTS OF PREPARE_RESPONSE ---

@pytest.mark.asyncio
async def test_prepare_response_handles_malformed_data():
    """Tests that the function safely handles missing keys and None values."""
    logger = MagicMock()
    analysis = {
        "message_count": 5,
        "time_taken": 1.5,
        "model_response": {
            "response": "Hello World",
            "emotion_labels": [
                {"label": "joy", "explanation": "Very good case."},    # 1. Valid
                {"explanation:": "Typo in key"},                       # 2. Missing label
                {"label": "anger"},                                    # 3. Missing explanation
                {"this one is empty": "none"},                         # 4. Garbage
                {"label": None, "explanation": None}                   # 5. Explicit None (The crash risk)
            ]
        }
    }

    embed = await prepare_response(analysis, logger)

    assert len(embed.fields) == 5

    assert embed.fields[0].name == "joy"
    assert embed.fields[0].value == "Very good case."

    assert embed.fields[1].name == "Unknown"
    assert embed.fields[1].value == "No explanation provided."

    assert embed.fields[2].name == "anger"
    assert embed.fields[2].value == "No explanation provided."

    assert embed.fields[3].name == "Unknown"
    assert embed.fields[3].value == "No explanation provided."

    assert embed.fields[4].name == "Unknown" 
    assert embed.fields[4].value == "No explanation provided."

@pytest.mark.asyncio
async def test_prepare_response_handles_no_labels_in_model_response():
    logger = MagicMock()
    analysis = {
        "message_count": 5,
        "time_taken": 1.5,
        "model_response": {
            "response": "Hello World"
        }
    }

    embed = await prepare_response(analysis, logger)

    assert isinstance(embed, discord.Embed)
    assert embed.title == "AI Emotion Analysis"
    assert "Taken 1.50 seconds" in embed.description # type: ignore
    assert "Analysed 5 messages" in embed.description # type: ignore
    
    assert len(embed.fields) == 1
    assert embed.fields[0].name == "No Labels Found"
    assert embed.fields[0].value == "The model did not return any emotion labels."

@pytest.mark.asyncio
async def test_prepare_response_handles_no_response_from_model():
    """Tests if prepare resonse handles analysis with no messages"""
    logger = MagicMock()
    analysis = {"message_count": 5}

    embed = await prepare_response(analysis, logger)
    assert "No response from the model." in embed.description # type: ignore

@pytest.mark.asyncio
async def test_prepare_response_handles_explicit_none_containers():
    """Tests if the function handles explicitly null dictionaries (common in JSON)."""
    logger = MagicMock()
    
    analysis = {
        "message_count": 5,
        "time_taken": 1.0,
        "model_response": None  
    }
    
    try:
        await prepare_response(analysis, logger)
    except AttributeError:
        pytest.fail("Function crashed on model_response=None")


@pytest.mark.asyncio
async def test_prepare_response_handles_empty_data():
    """Tests if prepare resonse handles analysis with no messages"""
    logger = MagicMock()
    analysis = {}

    embed = await prepare_response(analysis, logger)
    assert "No messages were analysed" in embed.description # type: ignore

# --- TESTS OF THINKING VIEW ---

@pytest.mark.asyncio
async def test_reveal_thinking_extracts_content(mock_interaction):
    """Tests if <think> is extracted properly"""
    data = {
        "model_response": {"response": "Hello <think>My logic process</think> World"}
    }
    view = ThinkingView(data)

    fake_button = MagicMock()
    await ThinkingView.reveal_thinking_callback(view, mock_interaction, fake_button) 

    mock_interaction.response.send_message.assert_awaited_once()

    args, kwargs = mock_interaction.response.send_message.call_args
    content = kwargs.get('content') or args[0] 
    
    assert "### Chain of Thought:" in content
    assert "My logic process" in content

@pytest.mark.asyncio
async def test_reveal_thinking_in_case_no_thinking(mock_interaction):
    """Tests if proper information is returned in case no thinking"""
    data = {
        "model_response": {"response": "Hello. I do not want to think about anything"}
    }
    view = ThinkingView(data)

    fake_button = MagicMock()
    await ThinkingView.reveal_thinking_callback(view, mock_interaction, fake_button) 

    mock_interaction.response.send_message.assert_awaited_once()

    args, kwargs = mock_interaction.response.send_message.call_args
    content = kwargs.get('content') or args[0] 
    
    assert "### Chain of Thought:" in content
    assert "No thinking process found." in content

@pytest.mark.asyncio
async def test_reveal_thinking_in_case_no_thinking_inside_think_tag(mock_interaction):
    """Tests if <think> is extracted properly"""
    data = {
        "model_response": {"response": "<think></think>"}
    }
    view = ThinkingView(data)

    fake_button = MagicMock()
    await ThinkingView.reveal_thinking_callback(view, mock_interaction, fake_button) 

    mock_interaction.response.send_message.assert_awaited_once()

    args, kwargs = mock_interaction.response.send_message.call_args
    content = kwargs.get('content') or args[0] 
    
    assert "### Chain of Thought:" in content
    assert "" in content

@pytest.mark.asyncio
async def test_reveal_thinking_in_case_partial_thinking_tag(mock_interaction):
    """Tests if <think> is extracted properly"""
    data = {
        "model_response": {"response": "<think> Not finished thinking"}
    }
    view = ThinkingView(data)

    fake_button = MagicMock()
    await ThinkingView.reveal_thinking_callback(view, mock_interaction, fake_button) 

    mock_interaction.response.send_message.assert_awaited_once()

    args, kwargs = mock_interaction.response.send_message.call_args
    content = kwargs.get('content') or args[0] 
    
    assert "### Chain of Thought:" in content
    assert "No thinking process found." in content

@pytest.mark.asyncio
async def test_reveal_thinking_in_case_partial_thinking_tag2(mock_interaction):
    """Tests if <think> is extracted properly"""
    data = {
        "model_response": {"response": "Not started thinking </think>"}
    }
    view = ThinkingView(data)

    fake_button = MagicMock()
    await ThinkingView.reveal_thinking_callback(view, mock_interaction, fake_button) 

    mock_interaction.response.send_message.assert_awaited_once()

    args, kwargs = mock_interaction.response.send_message.call_args
    content = kwargs.get('content') or args[0] 
    
    assert "### Chain of Thought:" in content
    assert "No thinking process found." in content

@pytest.mark.asyncio
async def test_reveal_thinking_pagination(mock_interaction):
    """Tests the division of long thinkings"""
    long_think = "A" * 2000
    data = {
        "model_response": {"response": f"<think>{long_think}</think>"}
    }
    view = ThinkingView(data)
    
    await ThinkingView.reveal_thinking_callback(view, mock_interaction, MagicMock())

    mock_interaction.response.send_message.assert_awaited_once()
    
    mock_interaction.followup.send.assert_awaited_once()

@pytest.mark.asyncio
async def test_reveal_thinking_multiple_tags(mock_interaction):
    """Tests that the last thinking block is used if multiple exist."""
    data = {
        "model_response": {"response": "<think>Idea A</think> ... <think>Idea B</think>"}
    }
    view = ThinkingView(data)
    await ThinkingView.reveal_thinking_callback(view, mock_interaction, MagicMock())

    args, kwargs = mock_interaction.response.send_message.call_args
    content = kwargs.get('content') or args[0]
    
    assert "Idea B" in content
    assert "Idea A" not in content

# --- TESTS OF FEEDBACK VIEW ---

@pytest.mark.asyncio
async def test_feedback_yes_saves_positive(mock_interaction, mock_gatherer):
    """Tests positive feedback"""
    analysis_data = {"some": "data"}
    view = FeedbackView(mock_gatherer, analysis_data)
    
    mock_interaction.message.embeds = [discord.Embed(title="Old")]

    await FeedbackView.yes(view, mock_interaction, MagicMock())
 
    mock_gatherer.gather.assert_awaited_once()
    call_args = mock_gatherer.gather.call_args[0]
    saved_data = call_args[0] 
    
    assert saved_data["feedback"] == "positive"
    assert saved_data["analysis"] == analysis_data
    assert "timestamp" in saved_data

    mock_interaction.response.edit_message.assert_awaited_once()
    _, kwargs = mock_interaction.response.edit_message.call_args
    new_embeds = kwargs.get('embeds')
    
    assert len(new_embeds) == 2
    assert new_embeds[1].color == discord.Color.green()

@pytest.mark.asyncio
async def test_feedback_no_saves_negative(mock_interaction, mock_gatherer):
    """Tests negative feedback"""
    analysis_data = {"some": "data"}
    view = FeedbackView(mock_gatherer, analysis_data)
    
    mock_interaction.message.embeds = [discord.Embed(title="Old")]

    await FeedbackView.no(view, mock_interaction, MagicMock())
 
    mock_gatherer.gather.assert_awaited_once()
    call_args = mock_gatherer.gather.call_args[0]
    saved_data = call_args[0] 
    
    assert saved_data["feedback"] == "negative"
    assert saved_data["analysis"] == analysis_data
    assert "timestamp" in saved_data

    mock_interaction.response.edit_message.assert_awaited_once()
    _, kwargs = mock_interaction.response.edit_message.call_args
    new_embeds = kwargs.get('embeds')
    
    assert len(new_embeds) == 2
    assert new_embeds[1].color == discord.Color.red()

@pytest.mark.asyncio
async def test_feedback_view_inherits_thinking_button(mock_gatherer):
    """Ensures FeedbackView retains the functionality of the parent ThinkingView."""
    view = FeedbackView(mock_gatherer, {"model_response": {"response": "<think>X</think>"}})
    
    reveal_button = next((child for child in view.children if getattr(child, "label", "") == "Reveal Thinking"), None)
    
    assert reveal_button is not None
    assert reveal_button.row == 0

# ---- TESTS OF GATHERING SETUP ----

@pytest.mark.asyncio
async def test_prepare_gather_view_returns_none_if_no_gatherer():
    """Test if turning off the gathering turns off also the gathering view"""
    logger = MagicMock()
    result = await prepare_gather_view({}, None, logger)
    assert result is None
    logger.warning.assert_called_once()

@pytest.mark.asyncio
async def test_prepare_gather_view_returns_feedback_view_if_gatherer_passed(mock_gatherer):
    """
    Tests if turnng on gathering invokes FeedbackView creation
    """
    logger = MagicMock()
    result = await prepare_gather_view({}, mock_gatherer, logger)
    assert type(result) is FeedbackView

