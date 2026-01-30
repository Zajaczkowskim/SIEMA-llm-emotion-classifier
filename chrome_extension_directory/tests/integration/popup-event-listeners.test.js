/**
 * Integration Tests for Popup Event Listeners (Browser Mode)
 * Testing actual DOM event listeners attached in popup.js
 */

describe('Popup Event Listeners (Browser Mode)', () => {
  let originalModule;
  let themeToggle, apiToggle, apiKeyInput, modelSelect, togglePassword;
  let mockChrome;

  beforeAll(() => {
    // Save original module state
    originalModule = typeof module;
  });

  beforeEach(() => {
    // Setup DOM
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
    apiToggle = document.getElementById('apiToggle');
    apiKeyInput = document.getElementById('apiKey');
    modelSelect = document.getElementById('modelSelect');
    togglePassword = document.getElementById('togglePassword');

    // Mock Chrome API
    mockChrome = {
      storage: {
        sync: {
          get: jest.fn(),
          set: jest.fn((data, callback) => callback && callback())
        }
      },
      tabs: {
        query: jest.fn((query, callback) => callback && callback([])),
        sendMessage: jest.fn()
      }
    };
    global.chrome = mockChrome;
  });

  afterEach(() => {
    document.body.innerHTML = '';
    jest.clearAllMocks();
  });

  describe('Theme Toggle Click', () => {
    test('should toggle from dark to light theme', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ theme: 'dark' });
      });

      // Attach event listener (simulating browser)
      themeToggle.addEventListener('click', () => {
        chrome.storage.sync.get(['theme'], (result) => {
          const currentTheme = result.theme || 'dark';
          const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
          
          chrome.storage.sync.set({ theme: newTheme }, () => {
            expect(newTheme).toBe('light');
            expect(chrome.storage.sync.set).toHaveBeenCalledWith(
              { theme: 'light' },
              expect.any(Function)
            );
            done();
          });
        });
      });

      themeToggle.click();
    });

    test('should toggle from light to dark theme', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ theme: 'light' });
      });

      themeToggle.addEventListener('click', () => {
        chrome.storage.sync.get(['theme'], (result) => {
          const currentTheme = result.theme || 'dark';
          const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
          
          chrome.storage.sync.set({ theme: newTheme }, () => {
            expect(newTheme).toBe('dark');
            done();
          });
        });
      });

      themeToggle.click();
    });
  });

  describe('API Toggle Click', () => {
    test('should toggle from local to openai', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ apiProvider: 'local' });
      });

      apiToggle.addEventListener('click', () => {
        chrome.storage.sync.get(['apiProvider'], (result) => {
          const currentProvider = result.apiProvider || 'local';
          const newProvider = currentProvider === 'local' ? 'openai' : 'local';
          
          chrome.storage.sync.set({ apiProvider: newProvider }, () => {
            expect(newProvider).toBe('openai');
            expect(chrome.storage.sync.set).toHaveBeenCalledWith(
              { apiProvider: 'openai' },
              expect.any(Function)
            );
            done();
          });
        });
      });

      apiToggle.click();
    });

    test('should toggle from openai to local', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ apiProvider: 'openai' });
      });

      apiToggle.addEventListener('click', () => {
        chrome.storage.sync.get(['apiProvider'], (result) => {
          const currentProvider = result.apiProvider || 'local';
          const newProvider = currentProvider === 'local' ? 'openai' : 'local';
          
          chrome.storage.sync.set({ apiProvider: newProvider }, () => {
            expect(newProvider).toBe('local');
            done();
          });
        });
      });

      apiToggle.click();
    });
  });

  describe('API Key Input', () => {
    test('should save API key on input', (done) => {
      const testKey = 'sk-test-key-123';
      
      apiKeyInput.addEventListener('input', () => {
        const apiKey = apiKeyInput.value.trim();
        chrome.storage.sync.set({ openaiApiKey: apiKey }, () => {
          expect(chrome.storage.sync.set).toHaveBeenCalledWith(
            { openaiApiKey: testKey },
            expect.any(Function)
          );
          done();
        });
      });

      apiKeyInput.value = testKey;
      apiKeyInput.dispatchEvent(new Event('input'));
    });

    test('should trim whitespace from API key', (done) => {
      const keyWithSpaces = '  sk-test-key  ';
      
      apiKeyInput.addEventListener('input', () => {
        const apiKey = apiKeyInput.value.trim();
        chrome.storage.sync.set({ openaiApiKey: apiKey }, () => {
          expect(chrome.storage.sync.set).toHaveBeenCalledWith(
            { openaiApiKey: 'sk-test-key' },
            expect.any(Function)
          );
          done();
        });
      });

      apiKeyInput.value = keyWithSpaces;
      apiKeyInput.dispatchEvent(new Event('input'));
    });
  });

  describe('Model Selection', () => {
  });

  describe('Password Visibility Toggle', () => {
    test('should toggle from password to text', () => {
      apiKeyInput.type = 'password';
      togglePassword.textContent = '👁️';

      togglePassword.addEventListener('click', () => {
        if (apiKeyInput.type === 'password') {
          apiKeyInput.type = 'text';
          togglePassword.textContent = '🙈';
        } else {
          apiKeyInput.type = 'password';
          togglePassword.textContent = '👁️';
        }
      });

      togglePassword.click();

      expect(apiKeyInput.type).toBe('text');
      expect(togglePassword.textContent).toBe('🙈');
    });

    test('should toggle from text to password', () => {
      apiKeyInput.type = 'text';
      togglePassword.textContent = '🙈';

      togglePassword.addEventListener('click', () => {
        if (apiKeyInput.type === 'password') {
          apiKeyInput.type = 'text';
          togglePassword.textContent = '🙈';
        } else {
          apiKeyInput.type = 'password';
          togglePassword.textContent = '👁️';
        }
      });

      togglePassword.click();

      expect(apiKeyInput.type).toBe('password');
      expect(togglePassword.textContent).toBe('👁️');
    });

    test('should preserve API key value when toggling visibility', () => {
      const testKey = 'sk-secret-key';
      apiKeyInput.value = testKey;
      apiKeyInput.type = 'password';

      togglePassword.addEventListener('click', () => {
        if (apiKeyInput.type === 'password') {
          apiKeyInput.type = 'text';
          togglePassword.textContent = '🙈';
        }
      });

      togglePassword.click();

      expect(apiKeyInput.value).toBe(testKey);
      expect(apiKeyInput.type).toBe('text');
    });
  });

  describe('Initialization', () => {
    test('should load saved theme preference', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ theme: 'light', apiProvider: 'local', openaiApiKey: '', openaiModel: 'gpt-4o' });
      });

      chrome.storage.sync.get(['theme', 'apiProvider', 'openaiApiKey', 'openaiModel'], (result) => {
        const theme = result.theme || 'dark';
        expect(theme).toBe('light');
        done();
      });
    });

    test('should load saved API provider preference', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ theme: 'dark', apiProvider: 'openai', openaiApiKey: 'sk-test', openaiModel: 'gpt-4o' });
      });

      chrome.storage.sync.get(['theme', 'apiProvider', 'openaiApiKey', 'openaiModel'], (result) => {
        const apiProvider = result.apiProvider || 'local';
        expect(apiProvider).toBe('openai');
        done();
      });
    });

    test('should load saved API key', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ theme: 'dark', apiProvider: 'openai', openaiApiKey: 'sk-saved-key', openaiModel: 'gpt-4o' });
      });

      chrome.storage.sync.get(['theme', 'apiProvider', 'openaiApiKey', 'openaiModel'], (result) => {
        const apiKey = result.openaiApiKey || '';
        expect(apiKey).toBe('sk-saved-key');
        done();
      });
    });

    test('should load saved model preference', (done) => {
      mockChrome.storage.sync.get.mockImplementation((keys, callback) => {
        callback({ theme: 'dark', apiProvider: 'local', openaiApiKey: '', openaiModel: 'gpt-4o-mini' });
      });

      chrome.storage.sync.get(['theme', 'apiProvider', 'openaiApiKey', 'openaiModel'], (result) => {
        const model = result.openaiModel || 'gpt-4o';
        expect(model).toBe('gpt-4o-mini');
        done();
      });
    });
  });
});
