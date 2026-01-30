function validateEmotionLabelsResponse(emotionLabels) {
    return emotionLabels.every(item => 
        item.hasOwnProperty('label') && 
        item.hasOwnProperty('explanation')
    );
}

function createExplainedMessagesStore() {
    return new Map();
}

// CommonJS export for tests
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        validateEmotionLabelsResponse,
        createExplainedMessagesStore
    };
}
