from fastapi import FastAPI, HTTPException # type: ignore
from pydantic import BaseModel, Field, field_validator, ValidationInfo
from typing import List, Dict, Optional
import json
import re
from threading import Lock
from llama_cpp import Llama # type: ignore
import logging

from app.enviroment_setup import EnvironmentConfig


config = EnvironmentConfig()
MODEL_REPO = config.MODEL_REPO
MODEL_FILE = config.MODEL_FILENAME
N_GPU_LAYERS = config.N_GPU_LAYERS
CONTEXT_SIZE = config.CONTEXT_SIZE
MAX_TOKENS = config.MAX_TOKENS
TEMPERATURE = config.TEMPERATURE
TOP_P = config.TOP_P
LIST_OF_EMOTIONS = config.LIST_OF_EMOTIONS
SYSTEM_PROMPT = config.SYSTEM_PROMPT
USER_PROMPT = config.USER_PROMPT

app = FastAPI()

model_lock = Lock()
_model_cache = None

logging.getLogger("llama_cpp").setLevel(logging.WARNING)
logging.getLogger("asyncio").setLevel(logging.WARNING)
logging.log(logging.WARNING, "Logging level set to WARNING for llama_cpp and asyncio")

def get_model():
    """
    Loads the Llama CPP model singleton.
    """
    global _model_cache
    if _model_cache is None:
        logging.log(logging.INFO, f"Loading GGUF model: {MODEL_FILE} from {MODEL_REPO}...")
        
        _model_cache = Llama.from_pretrained(
            repo_id=MODEL_REPO,
            filename=MODEL_FILE,
            n_gpu_layers=N_GPU_LAYERS, 
            n_ctx=CONTEXT_SIZE,
            verbose=False
        )
        logging.log(logging.INFO, "Model loaded successfully.")
    
    return _model_cache


def extract_emotion_labels(text: str) -> Optional[List[Dict[str, str]]]:
    """
    Extract and validate emotion_labels JSON from model output.
    """
    try:
        json_pattern = r'\{[^{}]*"emotion_labels"\s*:\s*\[[^\]]*\][^{}]*\}'
        matches = re.findall(json_pattern, text, re.DOTALL)
        
        if not matches:
            return None
        
        for match in reversed(matches):  
            try:
                parsed = json.loads(match)
                
                if "emotion_labels" in parsed and isinstance(parsed["emotion_labels"], list):
                    valid = True
                    for label_obj in parsed["emotion_labels"]:
                        if not isinstance(label_obj, dict):
                            valid = False
                            break
                        if "label" not in label_obj or "explanation" not in label_obj:
                            valid = False
                            break
                        if label_obj["label"] not in LIST_OF_EMOTIONS:
                            logging.log(logging.WARNING, f"Warning: Label '{label_obj['label']}' not in predefined list")
                    
                    if valid:
                        return parsed["emotion_labels"]
            except json.JSONDecodeError:
                continue
        
        return None
    
    except Exception as e:
        logging.log(logging.ERROR, f"Error extracting emotion labels: {str(e)}")
        return None


class Message(BaseModel):
    sender: str
    content: str


class ConversationInput(BaseModel):
    messages: List[Message] = Field(..., min_length=1) 
    target_message_index: int = Field(..., ge=0)
    
    @field_validator('target_message_index')
    @classmethod
    def validate_target_message(cls, v: int, info: ValidationInfo):
        if 'messages' in info.data and v >= len(info.data['messages']):
            raise ValueError(f"target_message index {v} is out of range for {len(info.data['messages'])} messages")
        return v


@app.get("/")
def read_root():
    return {"status": "ok", "message": "FastAPI service is running"}


@app.post("/generate")
def generate_text(data: ConversationInput):
    try:
        llm = get_model()
        
        conversation_str = json.dumps({
            "messages": [m.model_dump() for m in data.messages],
            "target_message_index": data.target_message_index
        })

        target_message_index = data.target_message_index
        target_content = data.messages[data.target_message_index].content
        target_sender = data.messages[data.target_message_index].sender

        user_prompt = USER_PROMPT.format(
            conversation = conversation_str,
            target_message_index = target_message_index,
            target_content = target_content,
            target_sender = target_sender
        )
        
        with model_lock:
            response = llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,  
                top_p=TOP_P,
                stop=["<|im_end|>", "</s>"] 
            )
            
            text = response['choices'][0]['message']['content']
            
        emotion_labels = extract_emotion_labels(text)
        
        if emotion_labels:
            return {
                "response": text,
                "emotion_labels": emotion_labels,
                "valid": True
            }
        else:
            return {
                "response": text,
                "emotion_labels": None,
                "valid": False,
                "error": "No valid emotion_labels JSON found in response"
            }
    
    except ValueError as ve:
        logging.log(logging.ERROR, f"Validation error: {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logging.log(logging.ERROR, f"Error during generation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")