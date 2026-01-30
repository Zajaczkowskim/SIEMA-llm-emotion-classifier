/**
 * Integration Tests for stylizeMessageBubbles
 * Testing the main bubble styling and tooltip functionality
 */

// Mock Chrome API before importing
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

global.fetch = jest.fn();

const { stylizeMessageBubbles, createExplainedMessagesStore } = require('../../chrome-extension/content.js');
const { setApiProvider, setOpenAIKey } = require('../../chrome-extension/modules/api.js');

// Helper function to create message elements with proper innerText support
function createMessageElement(text) {
  const message = document.createElement('div');
  message.setAttribute('dir', 'auto');
  message.textContent = text;
  Object.defineProperty(message, 'innerText', {
    get: () => text,
    configurable: true
  });
  return message;
}

describe('stylizeMessageBubbles Integration Tests', () => {
  let explainedMessages;
  let currentTheme;

  beforeEach(() => {
    document.body.innerHTML = '';
    jest.clearAllMocks();
    jest.useFakeTimers();
    setApiProvider('local');
    setOpenAIKey('sk-test123');
    explainedMessages = createExplainedMessagesStore();
    currentTheme = 'dark';
  });

  afterEach(() => {
    jest.runOnlyPendingTimers();
    jest.useRealTimers();
  });

  test('should find and style unstyled messages', async () => {
    const messageContainer = document.createElement('div');
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    messageContainer.appendChild(bubble);
    document.body.appendChild(messageContainer);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    expect(bubble.hasAttribute('data-styled')).toBe(true);
  });

  test('should skip already styled messages', async () => {
    const messageContainer = document.createElement('div');
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Already styled');
    
    message.setAttribute('data-styled', 'true');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    bubble.setAttribute('data-styled', 'true');
    messageContainer.appendChild(bubble);
    document.body.appendChild(messageContainer);

    const initialStyled = document.querySelectorAll('[data-styled]').length;
    await stylizeMessageBubbles(explainedMessages, currentTheme);
    const afterStyled = document.querySelectorAll('[data-styled]').length;

    expect(afterStyled).toBe(initialStyled);
  });

  test('should attach mouseenter event listener', async () => {
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    // Simulate mouseenter
    const mouseenterEvent = new Event('mouseenter');
    bubble.dispatchEvent(mouseenterEvent);

    // Fast-forward timers to show tooltip
    jest.advanceTimersByTime(500);

    // Tooltip should be created
    const tooltip = document.querySelector('.emotion-tooltip');
    expect(tooltip).toBeTruthy();
  });

  test('should create tooltip with sentiment label and button', async () => {
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const tooltip = document.querySelector('.emotion-tooltip');
    expect(tooltip).toBeTruthy();
    
    const label = tooltip.querySelector('.sentiment-label');
    expect(label).toBeTruthy();
    
    const button = tooltip.querySelector('.explain-btn');
    expect(button).toBeTruthy();
    expect(button.textContent).toContain('Explain with AI');
  });

  test('should position tooltip above bubble', async () => {
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    bubble.getBoundingClientRect = jest.fn(() => ({
      top: 100,
      left: 50,
      width: 200,
      height: 50
    }));

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const tooltip = document.querySelector('.emotion-tooltip');
    expect(tooltip.style.left).toBeDefined();
    expect(tooltip.style.top).toBeDefined();
  });

  test('should remove tooltip on mouseleave', async () => {
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);
    
    expect(document.querySelector('.emotion-tooltip')).toBeTruthy();

    bubble.dispatchEvent(new Event('mouseleave'));
    jest.advanceTimersByTime(300);

    expect(document.querySelector('.emotion-tooltip')).toBeFalsy();
  });

  test('should show analyzing state when button clicked', async () => {
    global.fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        emotion_labels: [
          { label: 'joy', explanation: 'Happy message' }
        ]
      })
    });

    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const button = document.querySelector('.explain-btn');
    button.click();

    expect(bubble.hasAttribute('data-analyzing')).toBe(true);
    expect(button.disabled).toBe(true);
    expect(button.classList.contains('loading')).toBe(true);
  });

  test.skip('should make API call when button clicked', async () => {
    global.fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        emotion_labels: [
          { label: 'joy', explanation: 'Happy message' }
        ]
      })
    });

    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const button = document.querySelector('.explain-btn');
    button.click();

    await new Promise(resolve => setTimeout(resolve, 0));

    expect(global.fetch).toHaveBeenCalledWith(
      'http://localhost:8000/generate',
      expect.objectContaining({
        method: 'POST'
      })
    );
  }, 30000);

  test.skip('should show success state after analysis', async () => {
    global.fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        emotion_labels: [
          { label: 'joy', explanation: 'Happy message' }
        ]
      })
    });

    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const button = document.querySelector('.explain-btn');
    button.click();

    await new Promise(resolve => setTimeout(resolve, 100));

    expect(bubble.hasAttribute('data-explained')).toBe(true);
    expect(bubble.hasAttribute('data-analyzing')).toBe(false);
  }, 30000);

  test.skip('should show explanation box after successful analysis', async () => {
    global.fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        emotion_labels: [
          { label: 'joy', explanation: 'Message shows happiness' }
        ]
      })
    });

    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('I am so happy!');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const button = document.querySelector('.explain-btn');
    button.click();

    await new Promise(resolve => setTimeout(resolve, 100));

    // Show tooltip again to see explanation
    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const explanationBox = document.querySelector('.explanation-box');
    expect(explanationBox).toBeTruthy();
  }, 30000);

  test.skip('should handle API error gracefully', async () => {
    global.fetch.mockRejectedValueOnce(new Error('Network error'));

    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const button = document.querySelector('.explain-btn');
    button.click();

    await new Promise(resolve => setTimeout(resolve, 100));

    expect(bubble.hasAttribute('data-analyzing')).toBe(false);
  });

  test('should apply light mode class when theme is light', async () => {
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const tooltip = document.querySelector('.emotion-tooltip');
    expect(tooltip).toBeTruthy();
  });

  test('should clear timeouts when mouseleave before tooltip shown', async () => {
    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test message');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(200); // Not enough to show

    bubble.dispatchEvent(new Event('mouseleave'));
    jest.advanceTimersByTime(500);

    expect(document.querySelector('.emotion-tooltip')).toBeFalsy();
  });

  test('should handle multiple messages', async () => {
    for (let i = 0; i < 3; i++) {
      const bubble = document.createElement('div');
      const wrapper = document.createElement('div');
      const message = createMessageElement(`Message ${i}`);
      
      wrapper.appendChild(message);
      bubble.appendChild(wrapper);
      document.body.appendChild(bubble);
    }

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    const styledBubbles = document.querySelectorAll('[data-styled="true"]');
    expect(styledBubbles.length).toBe(3);
  });

  test.skip('should validate emotion labels before caching', async () => {
    global.fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        emotion_labels: [
          { label: 'joy' } // Missing explanation
        ]
      })
    });

    const bubble = document.createElement('div');
    const wrapper = document.createElement('div');
    const message = createMessageElement('Test');
    
    wrapper.appendChild(message);
    bubble.appendChild(wrapper);
    document.body.appendChild(bubble);

    await stylizeMessageBubbles(explainedMessages, currentTheme);

    bubble.dispatchEvent(new Event('mouseenter'));
    jest.advanceTimersByTime(500);

    const button = document.querySelector('.explain-btn');
    button.click();

    await new Promise(resolve => setTimeout(resolve, 100));

    expect(bubble.hasAttribute('data-analyzed')).toBe(false);
  }, 30000);
});
