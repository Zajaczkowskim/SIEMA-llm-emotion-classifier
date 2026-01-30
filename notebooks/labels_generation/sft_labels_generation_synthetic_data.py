import json
import numpy as np

from click import prompt
from matplotlib.pylab import beta
import google.generativeai as genai

input_file = "data/synthetic_conversations.jsonl" 
output_file = "data/combined_labeled_synthetic_conversations.jsonl"

API_KEYS = [
    "sample_key_1",
    "sample_key_2",
]

SYSTEM_PROMPT = """You are an expert emotion annotation assistant. Your task is to analyze a conversation and label the target message.

Analyze the following conversation: {conversation}.
Follow these steps precisely:
1. Analyze the message that is at target_message_index in messages list indexed starting from 0. Use the context of the preceding and following messages.
2. Identify all relevant emotion labels from the list: {list_of_emotions}. Use multiple labels if necessary. You can only use the provided labels.
3. Include a precise, one-sentence explanation for each detected emotion, justifying the label based on the context.
4. Create a chain of thought reasoning that explains how you arrived at each emotion label and its explanation. Put the reasoning inside <think></think> tag.

Return the chain of thought following by the valid JSON object in the exact structure below, with no additional text or markdown fences (```json):
{{
 "emotion_labels": [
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
EXAMPLE OUTPUT:
<think>Allright, the User asked me to explain the emotions begind the message at index 3, which is "Yeah as always, filling lunch at work". The preceding messages indicate that Krzysztof is inquiring about Michał's readiness for a meeting and his eating status. Michał's response suggests that he is still hungry and needs to eat quickly before the meeting. The target message suggests that Michał has eaten lunch at work, which stands in contrast to his previous statement about needing to eat quickly. This could imply that Michał is either being sarcastic or resigned about his eating habits at work. Therefore the emotions I can identify in this message are: frustration, overwhelm.</think>
{{
    "emotion_labels": [
        {{"label": "frustration", "explanation": "Michał is sarcastic about filling lunch at work. At the beginning of the conversation he explained that he needs to eat something and the 'as always' statement suggests that it's not the first time when his meal at work wasn't decent enough."}},
        {{"label": "overwhelm", "explanation": "The need to eat quickly before the meeting, combined with the context of his eating habits, suggests that Michał may be feeling overwhelmed by his schedule and responsibilities."}}
    ]
}}
"""


LIST_OF_EMOTIONS = [
    "joy",
    "sadness",
    "anger",
    "fear",
    "surprise",
    "disgust",
    "love",
    "optimism",
    "frustration",
    "anxiety",
    "embarrassment",
    "relief",
    "confusion",
    "excitement",
    "boredom",
    "loneliness",
    "guilt",
    "pride",
    "jealousy",
    "overwhelm",
    "hope",
    "disappointment",
    "curiosity",
    "gratitude",
    "contentment",
    "hatred",
    "neutrality",
]

def clean_response_text(text: str) -> str:
    """Robustly remove markdown fences and leading JSON labels from Gemini output."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    return text.strip()

api_key_index = 0
MAX_RETRIES = 10
alpha = 2
beta = 2
lines_to_skip = 0


import json, numpy as np, google.generativeai as genai

from dotenv import load_dotenv
import os
import time

load_dotenv()
API_KEYS = os.getenv("API_KEYS").split(",")

api_key_index = 0

def init_model():
    global api_key_index
    genai.configure(api_key=API_KEYS[api_key_index])
    return genai.GenerativeModel("gemini-2.5-flash")

model = init_model()

def switch_key():
    global api_key_index, model
    api_key_index += 1
    if api_key_index >= len(API_KEYS):
        raise RuntimeError("All API keys exhausted")
    print(f"Switching to next API key: {api_key_index}")
    model = init_model()

with open(output_file, 'a', encoding='utf-8') as outfile:
    with open(input_file, 'r', encoding='utf-8') as infile:

        for i, line in enumerate(infile):
            if i < lines_to_skip:
                continue

            json_line = json.loads(line)
            conv_len = len(json_line["messages"])
            target_message_index = int(np.round(np.random.beta(alpha, beta) * (conv_len - 1)))
            json_line["target_message_index"] = target_message_index

            clipped = np.random.random() < 0.5
            if clipped:
                json_line["messages"] = json_line["messages"][:target_message_index + 1]

            conversation = {
                "messages": json_line["messages"],
                "target_message_index": target_message_index
            }

            prompt = SYSTEM_PROMPT.replace(
                "{conversation}", json.dumps(conversation, ensure_ascii=False)
            ).replace(
                "{list_of_emotions}", ", ".join(LIST_OF_EMOTIONS)
            )

            for attempt in range(MAX_RETRIES):
                try:
                    response = model.generate_content(prompt)
                    print(f"API Response: {response}")
                    output_text = clean_response_text(response.text or "")

                    json_line["gemini_output"] = output_text
                    json_line["first_message_index"] = 0
                    json_line["last_message_index"] = (target_message_index if clipped else conv_len - 1)

                    outfile.write(json.dumps(json_line, ensure_ascii=False) + "\n")

                    print(f"Successfully processed line {i}")
                    break

                except Exception as e:
                    err = str(e).lower()
                    print(f"Retry {attempt + 1}/{MAX_RETRIES} — Error: {e}")

                    if any(word in err for word in ["quota", "rate", "limit", "429", "API key not valid."]):
                        switch_key()
                        time.sleep(1)
                        continue

                    if attempt == MAX_RETRIES - 1:
                        print(f"Failed on line {i}, moving on.")
                        break