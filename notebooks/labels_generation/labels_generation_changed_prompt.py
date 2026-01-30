from datetime import datetime
import os
import json
import time
from pathlib import Path
from tqdm import tqdm 
from dotenv import load_dotenv
import concurrent.futures
import random
import google.generativeai as genai
from utils.realtalk_import import Importer

load_dotenv()

PATH = os.path.join(".", "data", "realtalk")
OUTPUT_PATH = os.path.join(".", "data", "sft_labels")

LIST_OF_EMOTIONS = [
   "positive",
   "negative",
   "neutral"
]

SYSTEM_PROMPT = """You are an expert emotion annotation assistant. Your task is to analyze a conversation and label the target message.

Follow these steps precisely:
1. Analyze the message that is at target_message_index in messages list indexed starting from 0. Use the context of the preceding and following messages.
2. Identify all relevant sentiment labels from the list: {list_of_emotions}. You can only use the provided labels.
3. For each detected sentiment, provide a concise explanation justifying why that label was assigned based on the context.
4. You can repeat the same label multiple times and use different labels if different aspects of the message correspond to different emotions. 
4. Create a chain of thought reasoning that explains how you arrived at each sentiment label and its explanation. Put the reasoning inside <think></think> tag.

Return the chain of thought followed by the valid JSON object in the exact structure below, with no additional text or markdown fences (```json):
<think> Put your reasoning here. </think>
{{
 "sentiments": [
   {{"label": "...", "explanation": "..."}}
 ]
}}
EXAMPLE INPUT:
{{
    "messages": [
        {{"sender": "Krzysztof", "content": "Hey, what's up? Ready for the meeting later?"}},
        {{"sender": "Michał", "content": "Yeah, just have to eat sth quick"}},
        {{"sender": "Krzysztof", "content": "havent u eaten yet"}},
        {{"sender": "Michał", "content": "Yeah as always, filling lunch at work"}},
        {{"sender": "Krzysztof", "content": "Oh I see"}},
        {{"sender": "Krzysztof", "content": "See u then"}},
    ],
    "target_message_index": 3
}}

Analyze the message at index 3, which is "Yeah as always, filling lunch at work" by Michał.

EXAMPLE OUTPUT:
<think>Allright, the User asked me to explain the emotions begind the message at index 3, which is "Yeah as always, filling lunch at work". The preceding messages indicate that Krzysztof is inquiring about Michał's readiness for a meeting and his eating status. Michał's response suggests that he is still hungry and needs to eat quickly before the meeting. The target message suggests that Michał has eaten lunch at work, which stands in contrast to his previous statement about needing to eat quickly. This could imply that Michał is either being sarcastic or resigned about his eating habits at work. Therefore the emotions I can identify in this message are: frustration, overwhelm.</think>
{{
    "sentiments": [
        {{"label": "negative", "explanation": "Michał is sarcastic about filling lunch at work. At the beginning of the conversation he explained that he needs to eat something and the 'as always' statement suggests that it's not the first time when his meal at work wasn't decent enough."}},
        {{"label": "negative", "explanation": "The need to eat quickly before the meeting, combined with the context of his eating habits, suggests that Michał may be feeling overwhelmed by his schedule and responsibilities."}}
    ]
}}

ANALYZE THE FOLLOWING CONVERSATION:
{conversation}

Analyze the message at index {target_message_index}, which is {target_content} by {target_sender}.
"""

MAX_RETRIES = 10
CONVERSATION_MODEL_NAME = "gemini-2.5-flash"

RETRY_DELAY = 5

API_KEYS = [
    os.getenv("API_KEY_1"),
    os.getenv("API_KEY_2"),
]

def clean_response_text(text: str) -> str:
    """Robustly remove markdown fences and leading JSON labels from Gemini output."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    return text.strip()


def process_chunk(api_key, clean_conversations: list[str], metadata: list[dict], prompt_creator,output_file: str):
    genai.configure(api_key=api_key)   # type: ignore
    model = genai.GenerativeModel(CONVERSATION_MODEL_NAME) # type: ignore
    
    Path(output_file).unlink(missing_ok=True)

    with open(output_file, "a", encoding="utf-8") as f:
        for conv, meta in tqdm(zip(clean_conversations, metadata), desc="Processing prompts", unit="prompt"):
            try:
                prompt = prompt_creator(conv)
                task = generate_sft_output(prompt, conv, meta, model)
                f.write(json.dumps(task, ensure_ascii=False) + "\n")
            except Exception as e:
                print(f"⚠️ Error while processing prompt: {e}")

    return f"{output_file} finished ✅"


def generate_sft_output(prompt, conv, meta,model):

    for attempt in range(MAX_RETRIES):
        try:
            response = model.generate_content(prompt)
            
            if not response:
                raise ValueError("Empty response from Gemini during generation.")

            if hasattr(response, "to_dict"):
                safe_response = response.to_dict()
            elif hasattr(response, "text"):
                safe_response = response.text
            else:
                safe_response = str(response)

            result = {
                	"messages": conv["messages"],
                    "session": meta["session"],
                    "original_target_message_index": meta["original_message_index"],
                    "original_first_message_index": meta["first_message_index"],
                    "original_last_message_index": meta["last_message_index"],
                    "target_message_index": meta["original_message_index"] - meta["first_message_index"],
                    "first_message_index": meta["first_message_index"] - meta["first_message_index"],
                    "last_message_index": meta["last_message_index"] - meta["first_message_index"],
                    "gemini_output": safe_response     
                }

            # Test serializacji – jeśli się nie uda, rzuć błąd
            json.dumps(result, ensure_ascii=False)

            return result

        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error in generation (attempt {attempt+1}/{MAX_RETRIES}): {e}")
            if 'output_text' in locals():
                print(f"Raw output:\n{response}") # type: ignore
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY + random.random() * 2)
            else:
                return None
        except Exception as e:
            print(f"Unexpected error in generation: {e}")
            print(f"Error in generation (attempt {attempt+1}/{MAX_RETRIES}): {e}")
            if 'output_text' in locals():
                print(f"Raw output:\n{response}") # type: ignore
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY + random.random() * 2)
            else:
                return None
        
def prompt_creator(conversation: dict) -> str:
    return SYSTEM_PROMPT.format(
        conversation=conversation,
        target_message_index=conversation["target_message_index"],
        target_content=conversation["messages"][conversation["target_message_index"]]["content"],
        target_sender=conversation["messages"][conversation["target_message_index"]]["sender"],
        list_of_emotions=LIST_OF_EMOTIONS
    )    

if __name__ == "__main__":
    start = 0
    stop = 5

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    if not os.path.exists(OUTPUT_PATH) or not os.path.isdir(OUTPUT_PATH):
        os.makedirs(OUTPUT_PATH)

    name = os.path.join(OUTPUT_PATH, f"sft_realtalk_changed_prompt_test_{ts}.jsonl")

    importer = Importer(PATH)
    importer.read_all_into_dict()
    importer.analize_data()
    clean_conversations, metadata = importer.clear_and_sample_data(
        messages_preceding_target=7,
        messages_following_target=2,
        repetions="session",
        repeat_modifier=0.3,
        target_message_sample_params=(10,10)
    )

    #prompts = [SYSTEM_PROMPT.format(conversation=c, list_of_emotions=LIST_OF_EMOTIONS) for c in clean_conversations]
    process_chunk(API_KEYS[0], clean_conversations[start:], metadata, prompt_creator, name)