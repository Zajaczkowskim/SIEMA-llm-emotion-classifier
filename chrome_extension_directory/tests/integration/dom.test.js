/**
 * Integration Tests for DOM Manipulation
 * Testing functions that interact with the DOM
 */

const fs = require('fs');
const path = require('path');

// Mock Chrome API before importing
global.chrome = {
  storage: {
    sync: {
      get: jest.fn((keys, callback) => {
        callback({ theme: 'dark', apiProvider: 'local', openaiApiKey: '', openaiModel: 'gpt-4o' });
      })
    }
  },
  runtime: {
    onMessage: {
      addListener: jest.fn()
    }
  }
};

// Import real function from content.js
const { getMessengerMessagesFlexible } = require('../../chrome-extension/content.js');

describe('DOM Manipulation', () => {
  beforeEach(() => {
    // Load mock HTML
    const html = fs.readFileSync(
      path.resolve(__dirname, '../fixtures/mock-messenger.html'),
      'utf8'
    );
    document.body.innerHTML = html;
  });

  afterEach(() => {
    document.body.innerHTML = '';
  });

  describe('getMessengerMessagesFlexible', () => {
    test('should extract all messages from DOM', async () => {
      const bubbles = document.querySelectorAll('div[dir="auto"]');
      const result = await getMessengerMessagesFlexible(bubbles[0]);

      expect(result.messages).toHaveLength(3);
      expect(result.messages[0].content).toBe("I'm so happy today!");
      expect(result.messages[1].content).toBe("That's great! What happened?");
      expect(result.messages[2].content).toBe("I got promoted at work!");
    });

    test('should identify correct senders', async () => {
      const bubbles = document.querySelectorAll('div[dir="auto"]');
      const result = await getMessengerMessagesFlexible(bubbles[0]);

      expect(result.messages[0].sender).toBe("Alice");
      expect(result.messages[1].sender).toBe("Bob");
      expect(result.messages[2].sender).toBe("Me"); // "Wysłano" converts to "Me"
    });

    test('should find clicked message index', async () => {
      const bubbles = document.querySelectorAll('div[dir="auto"]');
      const result = await getMessengerMessagesFlexible(bubbles[1]);

      expect(result.clickedIndex).toBe(1);
    });

    test('should handle first message click', async () => {
      const bubbles = document.querySelectorAll('div[dir="auto"]');
      const result = await getMessengerMessagesFlexible(bubbles[0]);

      expect(result.clickedIndex).toBe(0);
    });

    test('should handle last message click', async () => {
      const bubbles = document.querySelectorAll('div[dir="auto"]');
      const lastBubble = bubbles[bubbles.length - 1];
      const result = await getMessengerMessagesFlexible(lastBubble);

      expect(result.clickedIndex).toBe(2);
    });

    test('should convert "Wysłano" to "Me"', async () => {
      const bubbles = document.querySelectorAll('div[dir="auto"]');
      const result = await getMessengerMessagesFlexible(bubbles[2]);

      expect(result.messages[2].sender).toBe("Me");
    });
  });
});
