/**
 * Unit Tests for Utility Functions
 * Testing pure functions that don't depend on external state
 */

// Mock Chrome API before importing content.js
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

const {
  validateEmotionLabelsResponse,
  detectPlatform
} = require('../../chrome-extension/content.js');

describe('Utility Functions', () => {
  describe('validateEmotionLabelsResponse', () => {
    test('should return true for valid emotion labels', () => {
      const validLabels = [
        { label: 'joy', explanation: 'User is happy' },
        { label: 'excitement', explanation: 'Shows enthusiasm' }
      ];
      
      expect(validateEmotionLabelsResponse(validLabels)).toBe(true);
    });

    test('should return false for missing label property', () => {
      const invalidLabels = [
        { explanation: 'Missing label' }
      ];
      
      expect(validateEmotionLabelsResponse(invalidLabels)).toBe(false);
    });

    test('should return false for missing explanation property', () => {
      const invalidLabels = [
        { label: 'joy' }
      ];
      
      expect(validateEmotionLabelsResponse(invalidLabels)).toBe(false);
    });

    test('should return true for empty array', () => {
      expect(validateEmotionLabelsResponse([])).toBe(true);
    });

    test('should validate all items in array', () => {
      const mixedLabels = [
        { label: 'joy', explanation: 'Valid' },
        { label: 'sadness' }
      ];
      
      expect(validateEmotionLabelsResponse(mixedLabels)).toBe(false);
    });

    test('should handle extra properties', () => {
      const labelsWithExtra = [
        { label: 'joy', explanation: 'Happy', extraProp: 'ignored' }
      ];
      
      expect(validateEmotionLabelsResponse(labelsWithExtra)).toBe(true);
    });
  });

  describe('detectPlatform', () => {
    // Mock window.location for these tests
    beforeEach(() => {
      delete global.window;
      global.window = {};
    });

    test('should detect messenger.com', () => {
      global.window.location = { hostname: 'www.messenger.com', pathname: '/' };
      expect(detectPlatform()).toBe('messenger');
    });

    test('should detect messenger.com without www', () => {
      global.window.location = { hostname: 'messenger.com', pathname: '/' };
      expect(detectPlatform()).toBe('messenger');
    });

    test('should return null for unsupported platform', () => {
      global.window.location = { hostname: 'www.facebook.com', pathname: '/' };
      expect(detectPlatform()).toBeNull();
    });

    test('should be case insensitive', () => {
      global.window.location = { hostname: 'WWW.MESSENGER.COM', pathname: '/' };
      expect(detectPlatform()).toBe('messenger');
    });
  });
});
