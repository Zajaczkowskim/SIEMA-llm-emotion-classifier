// Background script for handling API calls
// This script runs in the background and handles all network requests

importScripts('modules/config.js');
importScripts('modules/api.js');

console.log('Background script loaded');

// Initialize API settings from storage
chrome.storage.sync.get(['apiProvider', 'openaiApiKey', 'openaiModel'], (result) => {
    console.log('Background script initialized with settings:', {
        apiProvider: result.apiProvider,
        hasApiKey: !!result.openaiApiKey,
        model: result.openaiModel
    });
    
    if (result.apiProvider) {
        setApiProvider(result.apiProvider);
    }
    if (result.openaiApiKey) {
        setOpenAIKey(result.openaiApiKey);
    }
    if (result.openaiModel) {
        setOpenAIModel(result.openaiModel);
    }
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    console.log('Background received message:', message);
    
    if (message.action === 'setApiProvider') {
        setApiProvider(message.provider);
        console.log('API provider set to:', message.provider);
        sendResponse({ success: true });
        return false;
    }
    
    if (message.action === 'setOpenAIKey') {
        setOpenAIKey(message.key);
        console.log('OpenAI key updated');
        sendResponse({ success: true });
        return false;
    }
    
    if (message.action === 'setOpenAIModel') {
        setOpenAIModel(message.model);
        console.log('OpenAI model set to:', message.model);
        sendResponse({ success: true });
        return false;
    }
    
    if (message.action === 'analyzeConversation') {
        console.log('Analyzing conversation with', message.messagesList?.length, 'messages');
        
        analyzeConversation(message.messagesList, message.clickedIndex)
            .then(result => {
                console.log('Analysis successful, returning', result?.length, 'emotion labels');
                sendResponse({ 
                    success: true, 
                    result: result 
                });
            })
            .catch(error => {
                console.error('Analysis failed:', error);
                sendResponse({ 
                    success: false, 
                    error: error.message || 'Unknown error occurred'
                });
            });
        
        return true;
    }
    
    return false;
});

console.log('Background script ready to handle requests');
