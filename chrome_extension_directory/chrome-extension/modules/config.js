const CONFIG = {
    API_BASE_URL: 'http://127.0.0.1:8000',
    OPENAI_API_URL: 'https://api.openai.com/v1/chat/completions',
    ENDPOINTS: {
        ANALYZE_CONVERSATION: '/generate'
    },
    TIMEOUTS: {
        TOOLTIP_SHOW: 500,
        TOOLTIP_HIDE: 300
    }
};

const LIST_OF_EMOTIONS = ["joy", "sadness", "anger", "fear", "surprise", "disgust", "love", "optimism", "frustration", "anxiety", "embarrassment", "relief", "confusion", "excitement", "boredom", "loneliness", "guilt", "pride", "jealousy", "overwhelm", "hope", "disappointment", "curiosity", "gratitude", "contentment", "hatred", "neutrality"];

const SYSTEM_PROMPT = `You are a helpful assistant specialized in analyzing conversations and labeling emotions.
Your task is to analyze a conversation and label the target message indicated by a target_message_index using the context of the preceding and following messages.
Identify all relevant emotion labels from the list: ${LIST_OF_EMOTIONS.join(", ")}. Use multiple labels if necessary.
Include a precise, one-sentence explanation for each detected emotion, justifying the label based on the context.
Output must be a valid JSON object following this exact structure:
{
 "emotion_labels": [
   {"label": "...", "explanation": "..."}
 ]
}
Always provide concise, accurate emotion labels using the predefined list.
Return only the JSON object with no additional text, markdown, or code fences.`;

// CommonJS export for tests
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        CONFIG,
        LIST_OF_EMOTIONS,
        SYSTEM_PROMPT
    };
}
