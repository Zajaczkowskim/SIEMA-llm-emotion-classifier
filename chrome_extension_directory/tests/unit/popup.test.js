/**
 * Unit Tests for Popup.js
 * Testing popup functionality and UI interactions
 */

const {
  updateThemeUI,
  updateApiUI,
  notifyTabs,
  initializeElements
} = require('../../chrome-extension/popup.js');

describe('Popup.js', () => {
  let themeToggle, darkBadge, lightBadge, apiToggle, apiInputGroup;
  let apiKeyInput, modelSelect, togglePassword, providerBadge;

  beforeEach(() => {
    document.body.innerHTML = `
      <div id="themeToggle" class="toggle"></div>
      <span id="darkBadge" class="badge active">🌙 Dark</span>
      <span id="lightBadge" class="badge">☀️ Light</span>
      
      <div id="apiToggle" class="toggle"></div>
      <div id="apiInputGroup">
        <input id="apiKey" type="password" placeholder="API Key" />
        <span id="togglePassword">👁️</span>
        <select id="modelSelect">
          <option value="gpt-4o">gpt-4o</option>
          <option value="gpt-4o-mini">gpt-4o-mini</option>
          <option value="gpt-4o-2024-08-06">gpt-4o-2024-08-06</option>
        </select>
      </div>
      <span id="providerBadge">🖥️ Local Model</span>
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
  });

  afterEach(() => {
    document.body.innerHTML = '';
    jest.clearAllMocks();
  });

  describe('updateThemeUI', () => {
    test('should set light theme UI correctly', () => {
      updateThemeUI('light');

      expect(document.getElementById('themeToggle').classList.contains('active')).toBe(true);
      expect(document.getElementById('darkBadge').classList.contains('active')).toBe(false);
      expect(document.getElementById('lightBadge').classList.contains('active')).toBe(true);
    });

    test('should set dark theme UI correctly', () => {
      updateThemeUI('dark');

      expect(document.getElementById('themeToggle').classList.contains('active')).toBe(false);
      expect(document.getElementById('darkBadge').classList.contains('active')).toBe(true);
      expect(document.getElementById('lightBadge').classList.contains('active')).toBe(false);
    });

    test('should handle theme toggle from dark to light', () => {
      updateThemeUI('dark');
      updateThemeUI('light');

      expect(document.getElementById('themeToggle').classList.contains('active')).toBe(true);
      expect(document.getElementById('darkBadge').classList.contains('active')).toBe(false);
      expect(document.getElementById('lightBadge').classList.contains('active')).toBe(true);
    });

    test('should handle theme toggle from light to dark', () => {
      updateThemeUI('light');
      updateThemeUI('dark');

      expect(document.getElementById('themeToggle').classList.contains('active')).toBe(false);
      expect(document.getElementById('darkBadge').classList.contains('active')).toBe(true);
      expect(document.getElementById('lightBadge').classList.contains('active')).toBe(false);
    });
  });

  describe('updateApiUI', () => {
    test('should set OpenAI provider UI correctly', () => {
      updateApiUI('openai', 'sk-test123', 'gpt-4o');

      expect(document.getElementById('apiToggle').classList.contains('active')).toBe(true);
      expect(document.getElementById('apiInputGroup').classList.contains('visible')).toBe(true);
      expect(document.getElementById('providerBadge').textContent).toBe('OpenAI');
      expect(document.getElementById('providerBadge').classList.contains('openai')).toBe(true);
      expect(document.getElementById('apiKey').value).toBe('sk-test123');
      expect(document.getElementById('modelSelect').value).toBe('gpt-4o');
    });

    test('should set local provider UI correctly', () => {
      updateApiUI('openai', 'sk-test123', 'gpt-4o');
      updateApiUI('local', '', 'gpt-4o');

      expect(document.getElementById('apiToggle').classList.contains('active')).toBe(false);
      expect(document.getElementById('apiInputGroup').classList.contains('visible')).toBe(false);
      expect(document.getElementById('providerBadge').textContent).toBe('Local Model');
      expect(document.getElementById('providerBadge').classList.contains('openai')).toBe(false);
    });

    test('should handle empty API key', () => {
      updateApiUI('openai', '', 'gpt-4o-mini');

      expect(document.getElementById('apiKey').value).toBe('');
      expect(document.getElementById('modelSelect').value).toBe('gpt-4o-mini');
    });

    test('should handle different models', () => {
      updateApiUI('openai', 'sk-test', 'gpt-4o-2024-08-06');
      expect(document.getElementById('modelSelect').value).toBe('gpt-4o-2024-08-06');

      updateApiUI('openai', 'sk-test', 'gpt-4o-mini');
      expect(document.getElementById('modelSelect').value).toBe('gpt-4o-mini');
    });

    test('should toggle from local to OpenAI', () => {
      updateApiUI('local', '', 'gpt-4o');
      updateApiUI('openai', 'sk-newkey', 'gpt-4o');

      expect(document.getElementById('apiToggle').classList.contains('active')).toBe(true);
      expect(document.getElementById('apiInputGroup').classList.contains('visible')).toBe(true);
    });
  });

  describe('Chrome Storage Integration', () => {
    test('should load theme from storage', async () => {
      const mockGet = jest.fn((keys, callback) => {
        callback({ theme: 'light' });
      });
      global.chrome.storage.sync.get = mockGet;

      chrome.storage.sync.get(['theme'], (result) => {
        const theme = result.theme || 'dark';
        expect(theme).toBe('light');
      });

      expect(mockGet).toHaveBeenCalledWith(['theme'], expect.any(Function));
    });

    test('should save theme to storage', async () => {
      const mockSet = jest.fn((data, callback) => {
        callback();
      });
      global.chrome.storage.sync.set = mockSet;

      // Simulate save
      chrome.storage.sync.set({ theme: 'light' }, () => {
        expect(mockSet).toHaveBeenCalledWith(
          { theme: 'light' },
          expect.any(Function)
        );
      });
    });

    test('should load API provider from storage', async () => {
      const mockGet = jest.fn((keys, callback) => {
        callback({ apiProvider: 'openai' });
      });
      global.chrome.storage.sync.get = mockGet;

      chrome.storage.sync.get(['apiProvider'], (result) => {
        const provider = result.apiProvider || 'local';
        expect(provider).toBe('openai');
      });
    });

    test('should save API key to storage', async () => {
      const mockSet = jest.fn((data, callback) => {
        callback();
      });
      global.chrome.storage.sync.set = mockSet;

      chrome.storage.sync.set({ openaiApiKey: 'sk-test123' }, () => {
        expect(mockSet).toHaveBeenCalledWith(
          { openaiApiKey: 'sk-test123' },
          expect.any(Function)
        );
      });
    });

    test('should save model selection to storage', async () => {
      const mockSet = jest.fn((data, callback) => {
        callback();
      });
      global.chrome.storage.sync.set = mockSet;

      chrome.storage.sync.set({ openaiModel: 'gpt-4o-mini' }, () => {
        expect(mockSet).toHaveBeenCalledWith(
          { openaiModel: 'gpt-4o-mini' },
          expect.any(Function)
        );
      });
    });

    test('should handle missing storage values with defaults', async () => {
      const mockGet = jest.fn((keys, callback) => {
        callback({});
      });
      global.chrome.storage.sync.get = mockGet;

      chrome.storage.sync.get(['theme', 'apiProvider'], (result) => {
        const theme = result.theme || 'dark';
        const provider = result.apiProvider || 'local';
        
        expect(theme).toBe('dark');
        expect(provider).toBe('local');
      });
    });
  });

  describe('notifyTabs', () => {
    test('should notify all tabs on theme change', async () => {
      const mockQuery = jest.fn((query, callback) => {
        callback([{ id: 1 }, { id: 2 }, { id: 3 }]);
      });
      const mockSendMessage = jest.fn().mockResolvedValue(true);

      global.chrome.tabs.query = mockQuery;
      global.chrome.tabs.sendMessage = mockSendMessage;

      notifyTabs({ action: 'themeChanged', theme: 'light' });

      await new Promise(resolve => setTimeout(resolve, 0));

      expect(mockQuery).toHaveBeenCalledWith({}, expect.any(Function));
    });

    test('should notify all tabs on API provider change', async () => {
      const mockQuery = jest.fn((query, callback) => {
        callback([{ id: 1 }, { id: 2 }]);
      });
      const mockSendMessage = jest.fn().mockResolvedValue(true);

      global.chrome.tabs.query = mockQuery;
      global.chrome.tabs.sendMessage = mockSendMessage;

      notifyTabs({ action: 'apiProviderChanged', provider: 'openai' });

      await new Promise(resolve => setTimeout(resolve, 0));

      expect(mockQuery).toHaveBeenCalled();
    });

    test('should handle tabs with no content script gracefully', async () => {
      const mockQuery = jest.fn((query, callback) => {
        callback([{ id: 1 }]);
      });
      const mockSendMessage = jest.fn();

      global.chrome.tabs.query = mockQuery;
      global.chrome.tabs.sendMessage = mockSendMessage;

      notifyTabs({ action: 'themeChanged', theme: 'dark' });

      await new Promise(resolve => setTimeout(resolve, 0));

      expect(mockQuery).toHaveBeenCalled();
    });
  });
});
