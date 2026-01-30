import os
import json
import time
import uuid
from pathlib import Path
from dotenv import load_dotenv
import concurrent.futures
import random
import google.generativeai as genai

load_dotenv()

RETRY_DELAY = 5

API_KEYS = [
    os.getenv("API_KEY_1"),
    os.getenv("API_KEY_2"),
    os.getenv("API_KEY_3"),
    os.getenv("API_KEY_4"),
    os.getenv("API_KEY_5"),
    os.getenv("API_KEY_6"),
]


ALL_SCENARIOS = [
    "Two colleagues discussing school project",
    "Two colleagues share impressions about last night party",
    "Two interns talk about last meeting with the management",
    "A couple planning a vacation together",
    "A boy tries to rizz up a girl",
    "Two friends gossiping about a mutual acquaintance",
    "Colleagues exchanging information about a traffic jam",
    "Two friends (fans of opposite teams) discussing last night's game",
    "A person checking if their friend is coming to the party/night out",
    "A person checking if their friend came to the home safely",
    "A person expressing nervousness about an upcoming presentation",
    "A person comforting a friend who is going through a breakup",
    "An employee discussing stupid requirements of their client with their manager",
    "Developer talking with their project manager about the next milestone",
    "A doctor asking a nurse about the patient's condition",
    "A person in a sequence of messages complains about a relation with the interlocutor",
    "In reference to previous conversation, a person apologizes for their behavior",
    "In reference to previous conversation, a person makes a joke that the other person interprets straightforwardly",
    "A young player aggressively trash talks to his coach after not being selected for the starting lineup",
    "Grandma texts her grandchild asking when they will visit her",
    "Two people arguing",
    "A colleague missing a critical deadline",
    "A significant misunderstanding about a shared plan",
    "Debating a controversial topic (e.g., politics, ethics)",
    "A friend admitting a difficult truth",
    "A regular daily catch-up between close friends",
]

SCENARIO_PARTS = [
    ALL_SCENARIOS[0:5],
    ALL_SCENARIOS[5:10],
    ALL_SCENARIOS[10:15],
    ALL_SCENARIOS[15:20],
    ALL_SCENARIOS[20:25],
    ALL_SCENARIOS[25:26],
]

STYLE_MODIFIERS = [
    "informal chat/text-message style overusing slang", 
    "formal and polite tone",
    "highly sarcastic and passive-aggressive tone", 
    "calm, thoughtful, and analytical tone",
    "very expressive and dramatic language",
    "many messages with short, fragmented sentences",
]

OUTPUT_FILES = [
    "raw_conversations_with_metadata_part1.jsonl",
    "raw_conversations_with_metadata_part2.jsonl",
    "raw_conversations_with_metadata_part3.jsonl",
    "raw_conversations_with_metadata_part4.jsonl",
    "raw_conversations_with_metadata_part5.jsonl",
    "raw_conversations_with_metadata_part6.jsonl",
]

GENERATION_PROMPT_TEMPLATE = """
Generate a realistic conversation between 2 people, where one person can, but does not have to send multiple messages at once. Those conversations should be similar to real-life interactions from online chats like WhatsApp, Messenger, etc. Include natural elements like typos, internet slang, emojis.
The conversation should revolve around the topic: "{topic}".
One person wirtes using the following style: {style1} and the other person uses: {style2}.
The conversation should have between 3 and 20 messages.

Return ONLY a valid JSON object in the following structure, and do not include any surrounding text or markdown fences (```json):
{{
 "conversation_id": "{conv_id}",
 "messages": [
    {{"sender": "Name1", "content": "..."}},
    {{"sender": "Name2", "content": "..."}},
    ...
 ]
}}
"""

def clean_response_text(text: str) -> str:
    """Robustly remove markdown fences and leading JSON labels from Gemini output."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    return text.strip()

MAX_RETRIES = 10
CONVERSATION_MODEL_NAME = "gemini-2.5-flash"

def generate_synthetic_conversation(topic, style1, style2, conv_id, model):
    """Generates a single conversation using the model based on a diverse scenario."""
    
    prompt = GENERATION_PROMPT_TEMPLATE.format(
        conv_id=conv_id,
        topic=topic,
        style1=style1,
        style2=style2,
    )

    for attempt in range(MAX_RETRIES):
        try:
            response = model.generate_content(prompt)
            output_text = clean_response_text(response.text or "")
            
            if not output_text:
                raise ValueError("Empty response from Gemini during generation.")

            generated_conv = json.loads(output_text)

            if not isinstance(generated_conv.get('messages'), list):
                 raise ValueError("Generated JSON is structurally invalid or target index is out of bounds.")
            
            generated_conv["conversation_id"] = conv_id
            
            return generated_conv

        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error in generation for {conv_id} (attempt {attempt+1}/{MAX_RETRIES}): {e}")
            if 'output_text' in locals():
                print(f"Raw output:\n{output_text}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY + random.random() * 2)
            else:
                return None
        except Exception as e:
            print(f"Unexpected error in generation for {conv_id}: {e}")
            return None

def process_chunk(api_key: str, scenarios: list[str], output_file: str):
    genai.configure(api_key=api_key)  
    model = genai.GenerativeModel(CONVERSATION_MODEL_NAME)
    Path(output_file).unlink(missing_ok=True)
    with open(output_file, "a", encoding="utf-8") as f:
        for topic in scenarios:
            for i, style1 in enumerate(STYLE_MODIFIERS):
                for j, style2 in enumerate(STYLE_MODIFIERS):
                    conversation_id = str(uuid.uuid4())
                    conversation = generate_synthetic_conversation(topic, style1, style2, conversation_id, model)

                    raw_data_entry = {
                    "conversation_id": conversation_id,
                    "topic": topic,
                    "style1": style1,
                    "style2": style2,
                    "messages": conversation["messages"],
            }

                    f.write(json.dumps(raw_data_entry, ensure_ascii=False) + "\n")
    return f"{output_file} finished ✅"

if __name__ == "__main__":
    process_chunk(API_KEYS[0], SCENARIO_PARTS[0], OUTPUT_FILES[0])