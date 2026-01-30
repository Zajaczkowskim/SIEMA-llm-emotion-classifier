import pytest # type: ignore
import json
from gatherer import DataGatherer # type: ignore

@pytest.mark.asyncio
async def test_gather_creates_file_and_writes_data(tmp_path):
    """Tests if gather method creates a file and writes JSONL data correctly."""

    save_dir = tmp_path / "data"
    filename = "test_data.jsonl"
    gatherer = DataGatherer(str(save_dir))
    
    test_data = {"id": 1, "message": "Hello World"}

    await gatherer.gather(test_data, filename)

    expected_file = save_dir / filename
    assert expected_file.exists() 

    with open(expected_file, 'r', encoding='utf-8') as f:
        content = f.read().strip()
        loaded_json = json.loads(content)
        
    assert loaded_json == test_data  

@pytest.mark.asyncio
async def test_gather_appends_data(tmp_path):
    """Tests if gather method appends data (append), not overwrites the file."""
    
    save_dir = tmp_path / "data"
    filename = "logs.jsonl"
    gatherer = DataGatherer(str(save_dir))
    
    data1 = {"step": 1}
    data2 = {"step": 2}

    await gatherer.gather(data1, filename)
    await gatherer.gather(data2, filename)

    expected_file = save_dir / filename
    
    with open(expected_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    assert len(lines) == 2 
    assert json.loads(lines[0]) == data1
    assert json.loads(lines[1]) == data2

@pytest.mark.asyncio
async def test_gather_creates_nested_directory(tmp_path):
    """Tests if gatherer creates nested directory structure if it doesn't exist."""
    
    nested_path = tmp_path / "level1" / "level2"
    gatherer = DataGatherer(str(nested_path))
    
    await gatherer.gather({"a": 1}, "test.json")
    
    assert nested_path.exists()     
    assert nested_path.is_dir()
    assert (nested_path / "test.json").exists()

@pytest.mark.asyncio
async def test_gather_handles_special_characters(tmp_path):
    """Tests if Unicode characters (Polish, Emojis) are preserved unescaped."""
    save_dir = tmp_path / "data"
    filename = "unicode.jsonl"
    gatherer = DataGatherer(str(save_dir))
    
    data = {"msg": "Zażółć gęślą jaźń 🚀"}
    
    await gatherer.gather(data, filename)
    
    expected_file = save_dir / filename
    with open(expected_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    loaded = json.loads(content)
    assert loaded["msg"] == "Zażółć gęślą jaźń 🚀"
    
    assert "ż" in content
    assert "🚀" in content