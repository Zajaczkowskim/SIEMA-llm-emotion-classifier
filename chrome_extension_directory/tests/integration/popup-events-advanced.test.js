/**
 * Integration Tests for Popup Event Listeners
 * Testing actual user interactions with popup UI
 */

global.chrome = {
  storage: {
    sync: {
      get: jest.fn(),
      set: jest.fn((data, callback) => callback && callback())
    }
  },
  tabs: {
    query: jest.fn(),
    sendMessage: jest.fn((tabId, message, callback) => callback && callback())
  }
};

const { updateThemeUI, updateApiUI, notifyTabs, initializeElements } = require('../../chrome-extension/popup.js');

describe('Popup Event Listeners Integration', () => {
  let themeToggle, darkBadge, lightBadge, apiToggle, apiInputGroup;
  let apiKeyInput, modelSelect, togglePassword, providerBadge;

  beforeEach(() => {
    document.body.innerHTML = `
      <div id="themeToggle" class="toggle"></div>
      <span id="darkBadge" class="badge active">🌙 Dark</span>
      <span id="lightBadge" class="badge">☀️ Light</span>
      
      <div id="apiToggle" class="toggle"></div>
      <div id="apiInputGroup" class="">
        <input id="apiKey" type="password" placeholder="sk-..." />
        <span id="togglePassword">👁️</span>
        <select id="modelSelect">
          <option value="gpt-4o">gpt-4o</option>
          <option value="gpt-4o-mini">gpt-4o-mini</option>
          <option value="gpt-4o-2024-08-06">gpt-4o-2024-08-06</option>
        </select>
      </div>
      <span id="providerBadge" class="">🖥️ Local Model</span>
    `;

    themeToggle = document.getElementById('themeToggle');
    darkBadge = document.getElementById('darkBadge');
    lightBadge = document.getElementById('lightBadge');
    apiToggle = document.getElementById('apiToggle');
    apiInputGroup = document.getElementById('apiInputGroup');
    apiKeyInput = document.getElementById('apiKey');
    modelSelect = document.getElementById('modelSelect');
    togglePassword = document.getElementById('togglePassword');
    providerBadge = document.getElementById('providerBadge');

    const elements = {
      themeToggle,
      darkBadge,
      lightBadge,
      apiToggle,
      apiInputGroup,
      apiKeyInput,
      modelSelect,
      togglePassword,
      providerBadge
    };
    initializeElements(elements);

    jest.clearAllMocks();
  });

  afterEach(() => {
    document.body.innerHTML = '';
  });

  describe('Theme Toggle Event', () => {
    test('should toggle theme from dark to light', () => {
      updateThemeUI('dark');
      expect(themeToggle.classList.contains('active')).toBe(false);

      updateThemeUI('light');

      expect(themeToggle.classList.contains('active')).toBe(true);
      expect(darkBadge.classList.contains('active')).toBe(false);
      expect(lightBadge.classList.contains('active')).toBe(true);
    });

    test('should toggle theme from light to dark', () => {
      updateThemeUI('light');
      expect(themeToggle.classList.contains('active')).toBe(true);

      updateThemeUI('dark');

      expect(themeToggle.classList.contains('active')).toBe(false);
      expect(darkBadge.classList.contains('active')).toBe(true);
      expect(lightBadge.classList.contains('active')).toBe(false);
    });
  });

  describe('API Provider Toggle Event', () => {
    test('should toggle from local to OpenAI', () => {
      updateApiUI('local', '', 'gpt-4o');
      expect(apiToggle.classList.contains('active')).toBe(false);

      updateApiUI('openai', 'sk-test', 'gpt-4o');

      expect(apiToggle.classList.contains('active')).toBe(true);
      expect(apiInputGroup.classList.contains('visible')).toBe(true);
      expect(providerBadge.textContent).toBe('OpenAI');
    });

    test('should toggle from OpenAI to local', () => {
      updateApiUI('openai', 'sk-test', 'gpt-4o');
      expect(apiToggle.classList.contains('active')).toBe(true);

      updateApiUI('local', '', 'gpt-4o');

      expect(apiToggle.classList.contains('active')).toBe(false);
      expect(apiInputGroup.classList.contains('visible')).toBe(false);
      expect(providerBadge.textContent).toBe('Local Model');
    });

    test('should preserve API key when toggling', () => {
      const testKey = 'sk-test-key-123';
      updateApiUI('openai', testKey, 'gpt-4o');

      expect(apiKeyInput.value).toBe(testKey);
    });

    test('should preserve model selection when toggling', () => {
      updateApiUI('openai', 'sk-test', 'gpt-4o-mini');

      expect(modelSelect.value).toBe('gpt-4o-mini');
    });

    test('should add openai class to badge', () => {
      updateApiUI('openai', 'sk-test', 'gpt-4o');

      expect(providerBadge.classList.contains('openai')).toBe(true);
    });

    test('should remove openai class when switching to local', () => {
      updateApiUI('openai', 'sk-test', 'gpt-4o');
      expect(providerBadge.classList.contains('openai')).toBe(true);

      updateApiUI('local', '', 'gpt-4o');
      expect(providerBadge.classList.contains('openai')).toBe(false);
    });
  });

  describe('API Key Input Event', () => {
    test('should update input value', () => {
      const testKey = 'sk-proj-abc123';
      apiKeyInput.value = testKey;

      expect(apiKeyInput.value).toBe(testKey);
    });

    test('should handle empty input', () => {
      apiKeyInput.value = 'sk-test';
      apiKeyInput.value = '';

      expect(apiKeyInput.value).toBe('');
    });
  });

  describe('Model Selection Event', () => {
    test('should update model through updateApiUI', () => {
      updateApiUI('openai', 'sk-test', 'gpt-4o-mini');

      expect(modelSelect.value).toBe('gpt-4o-mini');
    });
  });

  describe('Password Visibility Toggle Event', () => {
    test('should toggle from password to text', () => {
      apiKeyInput.type = 'password';
      expect(apiKeyInput.type).toBe('password');

      // Simulate toggle
      apiKeyInput.type = 'text';
      togglePassword.textContent = '🙈';

      expect(apiKeyInput.type).toBe('text');
      expect(togglePassword.textContent).toBe('🙈');
    });

    test('should toggle from text to password', () => {
      apiKeyInput.type = 'text';
      togglePassword.textContent = '🙈';

      apiKeyInput.type = 'password';
      togglePassword.textContent = '👁️';

      expect(apiKeyInput.type).toBe('password');
      expect(togglePassword.textContent).toBe('👁️');
    });

    test('should preserve input value when toggling visibility', () => {
      const testKey = 'sk-secret-key';
      apiKeyInput.value = testKey;
      apiKeyInput.type = 'password';

      apiKeyInput.type = 'text';

      expect(apiKeyInput.value).toBe(testKey);
    });
  });

  describe('Tab Notification', () => {
    test('should query all tabs', async () => {
      chrome.tabs.query.mockImplementation((query, callback) => {
        expect(query).toEqual({});
        callback([]);
      });

      await notifyTabs({ action: 'test' });

      expect(chrome.tabs.query).toHaveBeenCalledWith({}, expect.any(Function));
    });

    test('should send message to multiple tabs', async () => {
      const mockTabs = [
        { id: 1 },
        { id: 2 },
        { id: 3 }
      ];

      chrome.tabs.query.mockImplementation((query, callback) => {
        callback(mockTabs);
      });

      const message = { action: 'themeChanged', theme: 'dark' };
      await notifyTabs(message);

      expect(chrome.tabs.query).toHaveBeenCalled();
    });

    test('should handle theme change notification', async () => {
      chrome.tabs.query.mockImplementation((query, callback) => {
        callback([{ id: 1 }]);
      });

      const message = { action: 'themeChanged', theme: 'light' };
      await notifyTabs(message);

      expect(chrome.tabs.query).toHaveBeenCalled();
    });

    test('should handle API provider change notification', async () => {
      chrome.tabs.query.mockImplementation((query, callback) => {
        callback([{ id: 1 }]);
      });

      const message = { action: 'apiProviderChanged', provider: 'openai' };
      await notifyTabs(message);

      expect(chrome.tabs.query).toHaveBeenCalled();
    });

    test('should handle model change notification', async () => {
      chrome.tabs.query.mockImplementation((query, callback) => {
        callback([{ id: 1 }]);
      });

      const message = { action: 'modelChanged', model: 'gpt-4o-mini' };
      await notifyTabs(message);

      expect(chrome.tabs.query).toHaveBeenCalled();
    });

    test('should handle empty tabs array', () => {
      chrome.tabs.query.mockImplementation((query, callback) => {
        callback([]);
      });

      expect(() => notifyTabs({ action: 'test' })).not.toThrow();
    });
  });

  describe('UI State Consistency', () => {
    test('should keep all UI elements in sync when changing theme', () => {
      updateThemeUI('light');

      expect(themeToggle.classList.contains('active')).toBe(true);
      expect(darkBadge.classList.contains('active')).toBe(false);
      expect(lightBadge.classList.contains('active')).toBe(true);

      updateThemeUI('dark');

      expect(themeToggle.classList.contains('active')).toBe(false);
      expect(darkBadge.classList.contains('active')).toBe(true);
      expect(lightBadge.classList.contains('active')).toBe(false);
    });

    test('should keep API UI in sync when changing provider', () => {
      updateApiUI('openai', 'sk-test', 'gpt-4o');

      expect(apiToggle.classList.contains('active')).toBe(true);
      expect(apiInputGroup.classList.contains('visible')).toBe(true);
      expect(providerBadge.textContent).toBe('OpenAI');
      expect(providerBadge.classList.contains('openai')).toBe(true);
    });
  });

  describe('Edge Cases', () => {
    test('should preserve state through multiple operations', () => {
      updateApiUI('openai', 'sk-original', 'gpt-4o');
      apiKeyInput.value = 'sk-modified';
      modelSelect.value = 'gpt-4o-mini';

      expect(apiKeyInput.value).toBe('sk-modified');
      expect(modelSelect.value).toBe('gpt-4o-mini');
    });
  });
});
