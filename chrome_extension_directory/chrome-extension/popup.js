let themeToggle, darkBadge, lightBadge, apiToggle, apiInputGroup;
let apiKeyInput, modelSelect, togglePassword, providerBadge;

function initializeElements(elements = null) {
    if (elements) {
        themeToggle = elements.themeToggle;
        darkBadge = elements.darkBadge;
        lightBadge = elements.lightBadge;
        apiToggle = elements.apiToggle;
        apiInputGroup = elements.apiInputGroup;
        apiKeyInput = elements.apiKeyInput;
        modelSelect = elements.modelSelect;
        togglePassword = elements.togglePassword;
        providerBadge = elements.providerBadge;
    } else if (!themeToggle) {
        themeToggle = document.getElementById('themeToggle');
        darkBadge = document.getElementById('darkBadge');
        lightBadge = document.getElementById('lightBadge');
        apiToggle = document.getElementById('apiToggle');
        apiInputGroup = document.getElementById('apiInputGroup');
        apiKeyInput = document.getElementById('apiKey');
        modelSelect = document.getElementById('modelSelect');
        togglePassword = document.getElementById('togglePassword');
        providerBadge = document.getElementById('providerBadge');
    }
}

if (typeof module === 'undefined') {
    initializeElements();
    
    chrome.storage.sync.get(['theme', 'apiProvider', 'openaiApiKey', 'openaiModel'], (result) => {
        const theme = result.theme || 'dark';
        const apiProvider = result.apiProvider || 'local';
        const apiKey = result.openaiApiKey || '';
        const model = result.openaiModel || 'gpt-4o';
        
        updateThemeUI(theme);
        updateApiUI(apiProvider, apiKey, model);
    });
}

if (typeof module === 'undefined') {
    themeToggle.addEventListener('click', () => {
        chrome.storage.sync.get(['theme'], (result) => {
            const currentTheme = result.theme || 'dark';
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            
            chrome.storage.sync.set({ theme: newTheme }, () => {
                console.log('Theme changed to:', newTheme);
                updateThemeUI(newTheme);
                notifyTabs({ action: 'themeChanged', theme: newTheme });
            });
        });
    });

    apiToggle.addEventListener('click', () => {
        chrome.storage.sync.get(['apiProvider'], (result) => {
            const currentProvider = result.apiProvider || 'local';
            const newProvider = currentProvider === 'local' ? 'openai' : 'local';
            
            chrome.storage.sync.set({ apiProvider: newProvider }, () => {
                console.log('API provider changed to:', newProvider);
                updateApiUI(newProvider, apiKeyInput.value, modelSelect.value);
                notifyTabs({ action: 'apiProviderChanged', provider: newProvider });
                chrome.runtime.sendMessage({
                    action: 'setApiProvider',
                    provider: newProvider
                });
            });
        });
    });

    apiKeyInput.addEventListener('input', () => {
        const apiKey = apiKeyInput.value.trim();
        chrome.storage.sync.set({ openaiApiKey: apiKey }, () => {
            console.log('API key saved');
            chrome.runtime.sendMessage({
                action: 'setOpenAIKey',
                key: apiKey
            });
        });
    });

    modelSelect.addEventListener('change', () => {
        const model = modelSelect.value;
        chrome.storage.sync.set({ openaiModel: model }, () => {
            console.log('Model changed to:', model);
            notifyTabs({ action: 'modelChanged', model: model });
            chrome.runtime.sendMessage({
                action: 'setOpenAIModel',
                model: model
            });
        });
    });

    togglePassword.addEventListener('click', () => {
        if (apiKeyInput.type === 'password') {
            apiKeyInput.type = 'text';
            togglePassword.textContent = '🙈';
        } else {
            apiKeyInput.type = 'password';
            togglePassword.textContent = '👁️';
        }
    });
}

function updateThemeUI(theme) {
    if (theme === 'light') {
        themeToggle.classList.add('active');
        darkBadge.classList.remove('active');
        lightBadge.classList.add('active');
    } else {
        themeToggle.classList.remove('active');
        darkBadge.classList.add('active');
        lightBadge.classList.remove('active');
    }
}

function updateApiUI(provider, apiKey, model) {
    if (provider === 'openai') {
        apiToggle.classList.add('active');
        apiInputGroup.classList.add('visible');
        providerBadge.textContent = 'OpenAI';
        providerBadge.classList.add('openai');
        
        if (apiKey) {
            apiKeyInput.value = apiKey;
        }
        modelSelect.value = model;
    } else {
        apiToggle.classList.remove('active');
        apiInputGroup.classList.remove('visible');
        providerBadge.textContent = 'Local Model';
        providerBadge.classList.remove('openai');
    }
}

function notifyTabs(message) {
    chrome.tabs.query({}, (tabs) => {
        if (!tabs) return;
        tabs.forEach(tab => {
            if (tab.url && (tab.url.includes('messenger.com'))) {
                chrome.tabs.sendMessage(tab.id, message, (response) => {
                    if (chrome.runtime.lastError) {
                        console.log('Could not send message to tab:', tab.id, chrome.runtime.lastError.message);
                    } else {
                        console.log('Message sent to tab:', tab.id, message);
                    }
                });
            }
        });
    });
}

if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        updateThemeUI,
        updateApiUI,
        notifyTabs,
        initializeElements
    };
}
