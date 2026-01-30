import os

class EnvironmentConfig:
    MODEL_REPO: str = os.getenv("MODEL_REPO", "ZajaczkowskiM/CHANGEDPROMPTqwen2.5-500M-grpo-after-sft-both-sysprompt-nothinking-GGUF-2")
    MODEL_FILENAME: str = os.getenv("MODEL_FILENAME", "qwen2.5-0.5b-instruct.Q4_K_M.gguf")
    N_GPU_LAYERS: int = int(os.getenv("N_GPU_LAYERS", "0"))
    CONTEXT_SIZE: int = int(os.getenv("CONTEXT_SIZE", "3000"))
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "3000"))
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "1.0"))
    TOP_P: float = float(os.getenv("TOP_P", "1.0"))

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

    SYSTEM_PROMPT: str = """You are an expert emotion annotation assistant. Your task is to analyze a conversation and label the target message.

    Follow these steps precisely:
    1. Analyze the message that is at target_message_index in messages list indexed starting from 0. Use the context of the preceding and following messages.
    2. Identify all relevant emotion labels from the list: {list_of_emotions}. Use multiple labels if necessary. You can only use the provided labels.
    3. Include a precise, one-sentence explanation for each detected emotion, justifying the label based on the context.

    Return just the valid JSON object in the exact structure below, with no additional text or markdown fences (```json):
    {{
    "emotion_labels": [
    {{"label": "...", "explanation": "..."}}
    ]
    }}""".format(list_of_emotions=", ".join(LIST_OF_EMOTIONS))

    USER_PROMPT: str = """
    ANALYZE THE FOLLOWING CONVERSATION:
    {conversation}

    Analyze the message at index {target_message_index}, which is '{target_content}' by '{target_sender}'.
    """