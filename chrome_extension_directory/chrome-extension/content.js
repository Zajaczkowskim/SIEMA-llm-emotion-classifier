// Load dependencies for Node.js/tests (in browser, globals from manifest.json)
if (typeof module !== 'undefined' && module.exports) {
    const configModule = require('./modules/config.js');
    global.CONFIG = configModule.CONFIG;
    global.LIST_OF_EMOTIONS = configModule.LIST_OF_EMOTIONS;
    global.SYSTEM_PROMPT = configModule.SYSTEM_PROMPT;
    
    const utilsModule = require('./modules/utils.js');
    global.createExplainedMessagesStore = utilsModule.createExplainedMessagesStore;
    global.validateEmotionLabelsResponse = utilsModule.validateEmotionLabelsResponse;
    
    const messengerModule = require('./modules/messenger.js');
    global.getMessengerMessagesFlexible = messengerModule.getMessengerMessagesFlexible;
    global.detectPlatform = messengerModule.detectPlatform;
    global.stylizeMessageBubbles = messengerModule.stylizeMessageBubbles;
    global.startBubbleWatcher = messengerModule.startBubbleWatcher;
    
    const uiModule = require('./modules/ui.js');
    global.createButton = uiModule.createButton;
    global.createReanalyzeButton = uiModule.createReanalyzeButton;
    global.createExplanationBox = uiModule.createExplanationBox;
}

// Initialization of core variables
let explainedMessages = createExplainedMessagesStore();
let currentTheme = 'dark';

// Function to communicate with background.js
async function analyzeConversationFromContent(messagesList, clickedIndex) {
    return new Promise((resolve, reject) => {
        chrome.runtime.sendMessage(
            {
                action: 'analyzeConversation',
                messagesList: messagesList,
                clickedIndex: clickedIndex
            },
            (response) => {
                if (chrome.runtime.lastError) {
                    reject(new Error(chrome.runtime.lastError.message));
                    return;
                }
                
                if (response && response.success) {
                    resolve(response.result);
                } else {
                    reject(new Error(response?.error || 'Unknown error'));
                }
            }
        );
    });
}

if (typeof window !== 'undefined') {
    window.analyzeConversation = analyzeConversationFromContent;
}
if (typeof global !== 'undefined') {
    global.analyzeConversation = analyzeConversationFromContent;
}

// Browser-specific initialization
function initializeExtension() {
    console.log('Initializing extension...');
    if (typeof chrome !== 'undefined' && chrome.storage) {
        console.log('Chrome storage available, loading settings...');
        chrome.storage.sync.get(['theme', 'apiProvider', 'openaiApiKey', 'openaiModel'], (result) => {
            console.log('Storage loaded:', { 
                theme: result.theme, 
                apiProvider: result.apiProvider,
                hasApiKey: !!result.openaiApiKey,
                model: result.openaiModel 
            });
            currentTheme = result.theme || 'dark';
            
            // Send API configuration to background script
            if (result.apiProvider) {
                chrome.runtime.sendMessage({
                    action: 'setApiProvider',
                    provider: result.apiProvider
                });
            }
            if (result.openaiApiKey) {
                chrome.runtime.sendMessage({
                    action: 'setOpenAIKey',
                    key: result.openaiApiKey
                });
            }
            if (result.openaiModel) {
                chrome.runtime.sendMessage({
                    action: 'setOpenAIModel',
                    model: result.openaiModel
                });
            }
            
            console.log('Extension initialized successfully');
        });
    } else {
        console.warn('Chrome storage not available');
    }
}

if (typeof window !== 'undefined' && typeof process === 'undefined') {
    initializeExtension();
}

if (typeof chrome !== 'undefined' && chrome.runtime) {
    chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
        console.log('Content script received message:', message);
        
        if (message.action === 'themeChanged') {
            currentTheme = message.theme;
            console.log('Theme changed to:', currentTheme);
            
            document.querySelectorAll('.emotion-tooltip').forEach(tooltip => {
                if (currentTheme === 'light') {
                    tooltip.classList.add('light-mode');
                } else {
                    tooltip.classList.remove('light-mode');
                }
            });
            
            sendResponse({ success: true });
        } else if (message.action === 'apiProviderChanged') {
            chrome.runtime.sendMessage({
                action: 'setApiProvider',
                provider: message.provider
            });
            console.log('API provider changed to:', message.provider);
            sendResponse({ success: true });
        } else if (message.action === 'modelChanged') {
            // Forward to background script
            chrome.runtime.sendMessage({
                action: 'setOpenAIModel',
                model: message.model
            });
            console.log('Model changed to:', message.model);
            sendResponse({ success: true });
        }
    });
}

async function main() {
    const platform = detectPlatform();
    
    if (!platform) {
        const message = `Unsupported platform \nURL: ${window.location.href}\nSupported: messenger.com`;
        alert(message);
        return;
    }
    
    setTimeout(() => {
        const stylize = () => stylizeMessageBubbles(explainedMessages, currentTheme);
        stylize();
        startBubbleWatcher(stylize);
    }, 1000);
}

// Running with delay so that all content is loaded and messages can be scraped
function runWithDelay() {
    setTimeout(() => {
        console.log("Running main() with 1 seconds delay...");
        main();
    }, 1000);    
}

if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', runWithDelay);
    } else {
        runWithDelay();
    }
}

if (typeof window !== 'undefined') {
    window.debugMessenger = main;
    window.stylizeBubbles = () => stylizeMessageBubbles(explainedMessages, currentTheme);
}

if (typeof module !== 'undefined' && module.exports) {
    const configModule = require('./modules/config.js');
    const uiModule = require('./modules/ui.js');
    const messengerModule = require('./modules/messenger.js');
    const utilsModule = require('./modules/utils.js');
    
    module.exports = {
        ...configModule,
        analyzeConversation: analyzeConversationFromContent,
        ...uiModule,
        ...messengerModule,
        ...utilsModule,
        main
    };
}
