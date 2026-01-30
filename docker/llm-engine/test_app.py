import pytest # type: ignore
from fastapi.testclient import TestClient # type: ignore
from unittest.mock import patch, MagicMock
from pydantic import ValidationError

from app.main import app, extract_emotion_labels, ConversationInput

client = TestClient(app)

# --- Unit Tests ---

def test_root_endpoint():
    """Test the root endpoint returns a healthy status"""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_extract_emotion_labels_valid():
    """Test extraction of valid emotion labels from text"""
    text = '''<think>Analysis</think>
    {
      "emotion_labels": [
        {"label": "joy", "explanation": "User is happy"}
      ]
    }'''
    result = extract_emotion_labels(text)
    assert result is not None
    assert result[0]["label"] == "joy"

def test_extract_emotion_labels_invalid():
    """Test extraction fails gracefully when JSON is missing"""
    text = "Just some random text."
    result = extract_emotion_labels(text)
    assert result is None

def test_extract_emotion_labels_markdown():
    """Extract JSON wrapped in markdown code blocks."""
    text = '```json\n{"emotion_labels": [{"label": "fear", "explanation": "x"}]}\n```'
    result = extract_emotion_labels(text)
    assert result is not None
    assert result[0]["label"] == "fear"

def test_extract_emotion_labels_nested_braces():
    """Handle text containing braces within the explanation string."""
    text = '{"emotion_labels": [{"label": "joy", "explanation": "I felt {happy}."}]}'
    result = extract_emotion_labels(text)
    assert result is not None
    assert result[0]["explanation"] == "I felt {happy}."

# --- Integration Tests ---

def test_generate_valid_flow():
    """Test /generate endpoint with mocked Llama model"""
    valid_input = {
        "messages": [
            {"sender": "User1", "content": "Hello!"},
            {"sender": "User2", "content": "Hi there!"}
        ],
        "target_message_index": 1
    }

    mock_llm = MagicMock()
    
    mock_response = {
        "choices": [
            {
                "message": {
                    "content": '{"emotion_labels": [{"label": "joy", "explanation": "Test success"}]}'
                }
            }
        ]
    }
    mock_llm.create_chat_completion.return_value = mock_response
    
    with patch('app.main.get_model', return_value=mock_llm):
        response = client.post("/generate", json=valid_input)
        
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["emotion_labels"][0]["label"] == "joy"

def test_generate_model_error():
    """Test how the app handles crashes in the model"""
    valid_input = {"messages": [{"sender": "u", "content": "hi"}], "target_message_index": 0}
    
    mock_llm = MagicMock()
    mock_llm.create_chat_completion.side_effect = Exception("Model Crash")
    
    with patch('app.main.get_model', return_value=mock_llm):
        response = client.post("/generate", json=valid_input)
        assert response.status_code == 500
        assert "Model Crash" in response.text

# --- Validation Tests  ---

def test_validation_empty_messages():
    response = client.post("/generate", json={"messages": [], "target_message_index": 0})
    assert response.status_code == 422

def test_validation_invalid_index():
    payload = {
        "messages": [{"sender": "u", "content": "h"}],
        "target_message_index": 5
    }
    response = client.post("/generate", json=payload)
    assert response.status_code == 422

def test_validator_returns_value():
    """Verify field validator returns the value and not None."""
    data = {"messages": [{"sender": "A", "content": "B"}], "target_message_index": 0}
    model = ConversationInput(**data)
    assert model.target_message_index == 0

def test_validator_index_out_of_bounds():
    """Raise error when target index is larger than message list."""
    with pytest.raises(ValidationError):
        ConversationInput(
            messages=[{"sender": "A", "content": "B"}], # type: ignore
            target_message_index=5
        )

def test_validation_wrong_field_name():
    """
    Test validation error when input JSON has wrong field name
    """
    invalid_input = {
        "messages": [
            {"sender": "User1", "content": "Hello!"}
        ],
        "target_message": 0 
    }
    
    response = client.post("/generate", json=invalid_input)
    
    assert response.status_code == 422
    
    error_detail = response.json()["detail"]
    
    field_error = next((err for err in error_detail if "target_message_index" in err["loc"]), None)
    
    assert field_error is not None, "Expected validation error for 'target_message_index'"
    assert field_error["type"] == "missing"
