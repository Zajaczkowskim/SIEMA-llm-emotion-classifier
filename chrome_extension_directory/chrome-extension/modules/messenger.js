async function getMessengerMessagesFlexible(clickedBubble) {
    const bubbles = document.querySelectorAll('div[dir="auto"]');
    let clickedIndex = -1
    const messages =  Array.from(bubbles).map((bubble, index) => {
        if (bubble === clickedBubble) {
            clickedIndex = index;
        }

        let sender = "Nieznany";

        const row = bubble.closest('[role="row"]');
        if (row) {
            let authorEl = [...row.querySelectorAll('span')]
                .find(s => {
                    const text = s.innerText || s.textContent;
                    return text && text.trim().length > 0;
                });

            if (authorEl) {
                sender = (authorEl.innerText || authorEl.textContent).trim();
                if (sender == "Wysłano") {
                    sender = "Me";
                }
            }
        }
        return {
            sender,
            content: (bubble.innerText || bubble.textContent).trim(),
        };
    });

    return {
        messages,
        clickedIndex
    };
}

function detectPlatform() {
    const hostname = window.location.hostname.toLowerCase();
    
    if (hostname.includes("messenger.com")) return "messenger";
    
    return null;
}

async function stylizeMessageBubbles(explainedMessages, currentTheme) {
    const messages = document.querySelectorAll('div[dir="auto"]:not([data-styled])');

    for (let message of messages) {
        const bubble = message.parentElement.parentElement;
        bubble.setAttribute('data-styled', 'true');

        let tooltip = null;
        let showTimeout = null;
        let hideTimeout = null;

        bubble.addEventListener('mouseenter', () => {
            clearTimeout(hideTimeout);
            showTimeout = setTimeout(() => {
                const messageKey = message.innerText.trim();
                const isAnalyzing = bubble.hasAttribute('data-analyzing');
                const isExplained = bubble.hasAttribute('data-explained');
                const cachedData = explainedMessages.get(messageKey);

                tooltip = document.createElement('div');
                tooltip.className = 'emotion-tooltip';
                
                if (currentTheme === 'light') {
                    tooltip.classList.add('light-mode');
                }

                const label = document.createElement('span');
                label.className = 'sentiment-label';
                tooltip.appendChild(label);

                if (isAnalyzing) {
                    const btn = createButton('analyzing');
                    tooltip.appendChild(btn);
                }
                else if (isExplained && cachedData) {
                    const btn = createButton('success');
                    btn.disabled = true;
                    tooltip.appendChild(btn);
                    
                    const reanalyzeBtn = createReanalyzeButton();
                    reanalyzeBtn.addEventListener('click', async (e) => {
                        e.stopPropagation();
                        e.preventDefault();

                        // Clear cache for this message
                        explainedMessages.delete(messageKey);
                        bubble.removeAttribute('data-explained');
                        bubble.setAttribute('data-analyzing', 'true');
                        
                        reanalyzeBtn.disabled = true;
                        reanalyzeBtn.classList.add('loading');
                        reanalyzeBtn.innerHTML = '<span class="spinner"></span> Re-analyzing...';
                        
                        try {
                            const { messages, clickedIndex } = await getMessengerMessagesFlexible(message);
                            const emotionLabels = await analyzeConversation(messages, clickedIndex);
                            
                            if (!validateEmotionLabelsResponse(emotionLabels)) {
                                throw new Error('Invalid emotion labels format');
                            }
                            
                            explainedMessages.set(messageKey, {
                                emotionLabels: emotionLabels,
                                timestamp: new Date().toISOString(),
                                conversationSnapshot: messages,
                                status: 'explained'
                            });
                            
                            bubble.removeAttribute('data-analyzing');
                            bubble.setAttribute('data-explained', 'true');
                            
                            if (tooltip && tooltip.isConnected) {
                                let explanationBox = tooltip.querySelector('.explanation-box');
                                if (explanationBox) {
                                    explanationBox.remove();
                                }
                                explanationBox = createExplanationBox(emotionLabels);
                                tooltip.appendChild(explanationBox);
                                
                                reanalyzeBtn.disabled = false;
                                reanalyzeBtn.classList.remove('loading');
                                reanalyzeBtn.innerHTML = '🔄 Re-analyze';
                            }
                        } catch (err) {
                            console.error('Failed to re-analyze:', err);
                            bubble.removeAttribute('data-analyzing');
                            bubble.setAttribute('data-explained', 'true');
                            
                            if (tooltip && tooltip.isConnected) {
                                let explanationBox = tooltip.querySelector('.explanation-box');
                                if (!explanationBox) {
                                    explanationBox = document.createElement('div');
                                    explanationBox.className = 'explanation-box';
                                    tooltip.appendChild(explanationBox);
                                }
                                
                                explanationBox.innerHTML = `
                                    <div class="error-message">
                                        <strong>Error:</strong> ${err.message}<br>
                                        Please try again later.
                                    </div>
                                `;
                                
                                reanalyzeBtn.disabled = false;
                                reanalyzeBtn.classList.remove('loading');
                                reanalyzeBtn.innerHTML = '🔄 Re-analyze';
                            }
                        }
                    });
                    tooltip.appendChild(reanalyzeBtn);
                    
                    const explanationBox = createExplanationBox(cachedData.emotionLabels);
                    tooltip.appendChild(explanationBox);
                }
                else {
                    const btn = createButton('default');
                    
                    btn.addEventListener('click', async (e) => {
                        e.stopPropagation();
                        e.preventDefault();

                        bubble.setAttribute('data-analyzing', 'true');
                        btn.disabled = true;
                        btn.classList.add('loading');
                        btn.innerHTML = '<span class="spinner"></span> Analyzing...';
                        
                        try {
                            const { messages, clickedIndex } = await getMessengerMessagesFlexible(message);
                            
                            const emotionLabels = await analyzeConversation(messages, clickedIndex);
                            
                            if (!validateEmotionLabelsResponse(emotionLabels)) {
                                throw new Error('Invalid emotion labels format');
                            }
                            
                            explainedMessages.set(messageKey, {
                                emotionLabels: emotionLabels,
                                timestamp: new Date().toISOString(),
                                conversationSnapshot: messages,
                                status: 'explained'
                            });
                            
                            bubble.removeAttribute('data-analyzing');
                            bubble.setAttribute('data-explained', 'true');
                            
                            if (tooltip && tooltip.isConnected && btn) {
                                try {
                                    btn.disabled = false;
                                    btn.classList.remove('loading');
                                    btn.classList.add('success');
                                    btn.innerHTML = '✓ Explained';
                                    
                                    let explanationBox = tooltip.querySelector('.explanation-box');
                                    if (!explanationBox) {
                                        explanationBox = createExplanationBox(emotionLabels);
                                        tooltip.appendChild(explanationBox);
                                    }
                                } catch (uiError) {
                                    console.warn('Failed to update tooltip UI:', uiError);
                                }
                            }
                            
                        } catch (err) {
                            console.error('Failed to analyze conversation:', err);
                            
                            bubble.removeAttribute('data-analyzing');
                            
                            if (tooltip && tooltip.isConnected && btn) {
                                try {
                                    let explanationBox = tooltip.querySelector('.explanation-box');
                                    if (!explanationBox) {
                                        explanationBox = document.createElement('div');
                                        explanationBox.className = 'explanation-box';
                                        tooltip.appendChild(explanationBox);
                                    }
                                    
                                    explanationBox.innerHTML = `
                                        <div class="error-message">
                                            <strong>Error:</strong> ${err.message}<br>
                                            Please try again later.
                                        </div>
                                    `;
                                    
                                    btn.disabled = false;
                                    btn.classList.remove('loading');
                                    btn.innerHTML = 'Explain with AI';
                                } catch (uiError) {
                                    console.warn('Failed to show error in tooltip:', uiError);
                                }
                            }
                        }
                    });
                    
                    tooltip.appendChild(btn);
                }

                document.body.appendChild(tooltip);

                const rect = bubble.getBoundingClientRect();
                tooltip.style.left = (rect.left + rect.width / 2 - tooltip.offsetWidth / 2) + 'px';
                tooltip.style.top = (rect.top - tooltip.offsetHeight - 10) + 'px';

                tooltip.addEventListener('mouseenter', () => clearTimeout(hideTimeout));
                tooltip.addEventListener('mouseleave', () => {
                    hideTimeout = setTimeout(() => {
                        tooltip?.remove();
                        tooltip = null;
                    }, CONFIG.TIMEOUTS.TOOLTIP_HIDE);
                });
            }, CONFIG.TIMEOUTS.TOOLTIP_SHOW);
        });

        bubble.addEventListener('mouseleave', () => {
            clearTimeout(showTimeout);
            hideTimeout = setTimeout(() => {
                tooltip?.remove();
                tooltip = null;
            }, CONFIG.TIMEOUTS.TOOLTIP_HIDE);
        });
    }
}

function startBubbleWatcher(stylizeCallback) {
    const observer = new MutationObserver((mutations) => {
        let shouldStyle = false;
        
        mutations.forEach(mutation => {
            if (mutation.type === 'childList') {
                mutation.addedNodes.forEach(node => {
                    if (node.nodeType === 1) { 
                        if (node.matches && (
                            node.matches('[role="row"]') ||
                            node.matches('[data-testid*="message"]') ||
                            node.querySelector('[role="row"]') ||
                            node.querySelector('[data-testid*="message"]')
                        )) {
                            shouldStyle = true;
                        }
                    }
                });
            }
        });
        
        if (shouldStyle) {
            setTimeout(stylizeCallback, 300);
        }
    });
    
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
    
    return observer;
}

// CommonJS export for tests
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        getMessengerMessagesFlexible,
        detectPlatform,
        stylizeMessageBubbles,
        startBubbleWatcher
    };
}
