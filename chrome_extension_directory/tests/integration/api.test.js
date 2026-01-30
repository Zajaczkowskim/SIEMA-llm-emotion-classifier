/**
 * Integration Tests for API Communication
 * Testing API calls with mocked fetch responses
 */

const apiResponses = require('../fixtures/api-responses.json');
const conversations = require('../fixtures/conversations.json');

global.chrome = {
  storage: {
    sync: {
      get: jest.fn((keys, callback) => {
        callback({ theme: 'dark', apiProvider: 'local', openaiApiKey: 'sk-test', openaiModel: 'gpt-4o' });
      })
    }
  },
  runtime: {
    onMessage: {
      addListener: jest.fn()
    }
  }
};

const { analyzeWithLocalModel, analyzeWithOpenAI, analyzeConversation, setOpenAIKey, setOpenAIModel, setApiProvider } = require('../../chrome-extension/modules/api.js');

describe('API Integration Tests', () => {
  beforeEach(() => {
    global.fetch = jest.fn();
    setOpenAIKey('');
    setOpenAIModel('gpt-4o');
    setApiProvider('local');
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  describe('analyzeWithLocalModel', () => {

    test('should make POST request to local API', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => apiResponses.validLocalResponse
      });

      const messages = conversations.sampleConversations[0].messages;
      const targetIndex = 0;

      await analyzeWithLocalModel(messages, targetIndex);

      expect(fetch).toHaveBeenCalledTimes(1);
      expect(fetch).toHaveBeenCalledWith(
        'http://127.0.0.1:8000/generate',
        expect.objectContaining({
          method: 'POST',
          headers: { 'Content-Type': 'application/json' }
        })
      );
    });

    test('should return emotion labels on success', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => apiResponses.validLocalResponse
      });

      const messages = conversations.sampleConversations[0].messages;
      const result = await analyzeWithLocalModel(messages, 0);

      expect(result).toEqual(apiResponses.validLocalResponse.emotion_labels);
      expect(result).toHaveLength(2);
      expect(result[0]).toHaveProperty('label');
      expect(result[0]).toHaveProperty('explanation');
    });

    test('should throw error on HTTP error', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 500,
        text: async () => 'Internal Server Error'
      });

      const messages = conversations.sampleConversations[0].messages;

      await expect(
        analyzeWithLocalModel(messages, 0)
      ).rejects.toThrow('HTTP error! status: 500');
    });

    test('should throw error on invalid response format', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => ({ invalid: 'response' })
      });

      const messages = conversations.sampleConversations[0].messages;

      await expect(
        analyzeWithLocalModel(messages, 0)
      ).rejects.toThrow('Invalid response format');
    });

    test('should format messages correctly in request', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => apiResponses.validLocalResponse
      });

      const messages = [
        { sender: 'Alice', content: 'Hello' },
        { sender: 'Bob', content: 'Hi there' }
      ];

      await analyzeWithLocalModel(messages, 0);

      const callArgs = fetch.mock.calls[0][1];
      const requestBody = JSON.parse(callArgs.body);

      expect(requestBody.messages).toEqual([
        { sender: 'Alice', content: 'Hello' },
        { sender: 'Bob', content: 'Hi there' }
      ]);
      expect(requestBody.target_message_index).toBe(0);
    });
  });

  describe('analyzeWithOpenAI', () => {

    test('should validate API key is present', async () => {
      const messages = conversations.sampleConversations[0].messages;
      
      setOpenAIKey('');
      await expect(
        analyzeWithOpenAI(messages, 0)
      ).rejects.toThrow('OpenAI API key not configured');
    });

    test('should validate API key format', async () => {
      const messages = conversations.sampleConversations[0].messages;
      
      setOpenAIKey('invalid-key');
      await expect(
        analyzeWithOpenAI(messages, 0)
      ).rejects.toThrow('Invalid OpenAI API key format');
    });

    test('should make POST request to OpenAI API', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => apiResponses.validOpenAIResponse
      });

      const messages = conversations.sampleConversations[0].messages;
      setOpenAIKey('sk-test123');
      await analyzeWithOpenAI(messages, 0);

      expect(fetch).toHaveBeenCalledWith(
        'https://api.openai.com/v1/chat/completions',
        expect.objectContaining({
          method: 'POST',
          headers: expect.objectContaining({
            'Authorization': 'Bearer sk-test123'
          })
        })
      );
    });

    test('should return emotion labels on success', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => apiResponses.validOpenAIResponse
      });

      const messages = conversations.sampleConversations[0].messages;
      setOpenAIKey('sk-test123');
      const result = await analyzeWithOpenAI(messages, 0);

      expect(result).toHaveLength(2);
      expect(result[0].label).toBe('sadness');
    });

    test('should handle 401 unauthorized error', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 401,
        json: async () => apiResponses.openAIError401
      });

      const messages = conversations.sampleConversations[0].messages;
      setOpenAIKey('sk-invalid');

      await expect(
        analyzeWithOpenAI(messages, 0)
      ).rejects.toThrow('Invalid API key');
    });

    test('should handle 429 rate limit error', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 429,
        json: async () => apiResponses.openAIError429
      });

      const messages = conversations.sampleConversations[0].messages;
      setOpenAIKey('sk-test123');

      await expect(
        analyzeWithOpenAI(messages, 0)
      ).rejects.toThrow('Rate limit exceeded');
    });

    test('should handle 500 server error', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 500,
        json: async () => apiResponses.openAIError500
      });

      const messages = conversations.sampleConversations[0].messages;
      setOpenAIKey('sk-test123');

      await expect(
        analyzeWithOpenAI(messages, 0)
      ).rejects.toThrow('OpenAI server error');
    });

    test('should include structured output schema in request', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => apiResponses.validOpenAIResponse
      });

      const messages = conversations.sampleConversations[0].messages;
      setOpenAIKey('sk-test123');
      await analyzeWithOpenAI(messages, 0);

      const callArgs = fetch.mock.calls[0][1];
      const requestBody = JSON.parse(callArgs.body);

      expect(requestBody.response_format).toBeDefined();
      expect(requestBody.response_format.type).toBe('json_schema');
      expect(requestBody.response_format.json_schema.schema.properties.emotion_labels).toBeDefined();
    });

    test('should use correct model', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: async () => apiResponses.validOpenAIResponse
      });

      const messages = conversations.sampleConversations[0].messages;
      setOpenAIKey('sk-test123');
      setOpenAIModel('gpt-4o-mini');
      await analyzeWithOpenAI(messages, 0);

      const callArgs = fetch.mock.calls[0][1];
      const requestBody = JSON.parse(callArgs.body);

      expect(requestBody.model).toBe('gpt-4o-mini');
    });
  });
});
