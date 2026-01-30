let apiProvider = 'local';
let openaiApiKey = '';
let openaiModel = 'gpt-4o';

function setOpenAIKey(key) { 
    openaiApiKey = key; 
}

function setOpenAIModel(model) { 
    openaiModel = model; 
}

function setApiProvider(provider) { 
    apiProvider = provider; 
}

function getApiProvider() {
    return apiProvider;
}

async function analyzeConversation(messagesList, clickedIndex) {
    if (apiProvider === 'openai') {
        return analyzeWithOpenAI(messagesList, clickedIndex);
    } else {
        return analyzeWithLocalModel(messagesList, clickedIndex);
    }
}

async function analyzeWithLocalModel(messagesList, clickedIndex) {
    try {
        const url = `${CONFIG.API_BASE_URL}${CONFIG.ENDPOINTS.ANALYZE_CONVERSATION}`;
        
        const requestBody = {
            messages: messagesList.map(msg => ({
                sender: msg.sender,
                content: msg.content
            })),
            target_message_index: clickedIndex
        };
        
        const res = await fetch(url, {
            method: "POST",
            headers: { 
                "Content-Type": "application/json"
            },
            body: JSON.stringify(requestBody)
        });
        
        if (!res.ok) {
            const errorText = await res.text();
            throw new Error(`HTTP error! status: ${res.status}, message: ${errorText}`);
        }
        
        const data = await res.json();

        if (!data.emotion_labels || !Array.isArray(data.emotion_labels)) {
            throw new Error('Invalid response format: missing emotion_labels array');
        }
        
        return data.emotion_labels;
    } catch (error) {
        console.error('Error analyzing with local model:', error);
        throw error;
    }
}

async function analyzeWithOpenAI(messagesList, clickedIndex) {
    try {
        if (!openaiApiKey) {
            throw new Error('OpenAI API key not configured. Please add your API key in the extension settings.');
        }
        
        if (!openaiApiKey.startsWith('sk-')) {
            throw new Error('Invalid OpenAI API key format. Key should start with "sk-"');
        }
        
        const conversationMessages = messagesList.map((msg, idx) => {
            return `[Message ${idx}] ${msg.sender}: ${msg.content}`;
        }).join('\n');
        
        const userPrompt = `Analyze this conversation and detect emotions in the target message at index ${clickedIndex}:\n\n${conversationMessages}\n\nTarget message index: ${clickedIndex}`;
        
        const responseSchema = {
            type: "json_schema",
            json_schema: {
                name: "emotion_analysis",
                strict: true,
                schema: {
                    type: "object",
                    properties: {
                        emotion_labels: {
                            type: "array",
                            items: {
                                type: "object",
                                properties: {
                                    label: {
                                        type: "string",
                                        enum: LIST_OF_EMOTIONS
                                    },
                                    explanation: {
                                        type: "string"
                                    }
                                },
                                required: ["label", "explanation"],
                                additionalProperties: false
                            }
                        }
                    },
                    required: ["emotion_labels"],
                    additionalProperties: false
                }
            }
        };
        
        const requestBody = {
            model: openaiModel,
            messages: [
                { role: "system", content: SYSTEM_PROMPT },
                { role: "user", content: userPrompt }
            ],
            temperature: 1,
            max_tokens: 1000,
            response_format: responseSchema
        };
        
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 30000); 

        let res;
        try {
            res = await fetch(CONFIG.OPENAI_API_URL, {
                method: "POST",
                headers: { 
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${openaiApiKey}`
                },
                body: JSON.stringify(requestBody),
                signal: controller.signal
            });
        } catch (fetchError) {
            clearTimeout(timeoutId);
            if (fetchError.name === 'AbortError') {
                throw new Error('Request timeout. OpenAI is taking too long to respond.');
            }
            throw new Error(`Network error: ${fetchError.message}`);
        }
        
        clearTimeout(timeoutId);
        
        if (!res.ok) {
            let errorMessage = 'OpenAI API error';
            
            try {
                const errorData = await res.json();
                const apiError = errorData.error?.message || res.statusText;
                
                switch (res.status) {
                    case 401:
                        errorMessage = 'Invalid API key. Please check your OpenAI API key in settings.';
                        break;
                    case 429:
                        errorMessage = 'Rate limit exceeded. Please try again later or check your OpenAI plan.';
                        break;
                    case 500:
                    case 502:
                    case 503:
                        errorMessage = 'OpenAI server error. Please try again in a moment.';
                        break;
                    case 400:
                        errorMessage = `Bad request: ${apiError}`;
                        break;
                    default:
                        errorMessage = `API error (${res.status}): ${apiError}`;
                }
            } catch (parseError) {
                errorMessage = `HTTP error ${res.status}: ${res.statusText}`;
            }
            
            throw new Error(errorMessage);
        }
        
        const data = await res.json();
        
        if (!data.choices || !Array.isArray(data.choices) || data.choices.length === 0) {
            throw new Error('Invalid response structure from OpenAI');
        }
        
        if (!data.choices[0].message || !data.choices[0].message.content) {
            throw new Error('Empty response from OpenAI');
        }
        
        const content = data.choices[0].message.content.trim();
        
        if (!content) {
            throw new Error('OpenAI returned empty content');
        }
        
        let jsonData;
        try {
            jsonData = JSON.parse(content);
        } catch (parseError) {
            console.error('JSON parse error:', parseError);
            console.error('Content that failed to parse:', content);
            throw new Error('Failed to parse OpenAI response. Please try again.');
        }
        
        if (!jsonData.emotion_labels || !Array.isArray(jsonData.emotion_labels)) {
            throw new Error('Invalid response format from OpenAI');
        }
        
        if (jsonData.emotion_labels.length === 0) {
            console.warn('OpenAI returned empty emotion_labels array');
        }
        
        return jsonData.emotion_labels;
    } catch (error) {
        console.error('Error analyzing with OpenAI:', error);
        
        if (error.message.includes('OpenAI') || error.message.includes('API') || 
            error.message.includes('key') || error.message.includes('timeout')) {
            throw error;
        }
        
        throw new Error(`Failed to analyze with OpenAI: ${error.message}`);
    }
}

// CommonJS export for tests
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        setOpenAIKey,
        setOpenAIModel,
        setApiProvider,
        getApiProvider,
        analyzeConversation,
        analyzeWithLocalModel,
        analyzeWithOpenAI
    };
}
