function createExplanationBox(emotionLabels) {
    const explanationBox = document.createElement('div');
    explanationBox.className = 'explanation-box';
    
    if (emotionLabels && emotionLabels.length > 0) {
        explanationBox.innerHTML = `
            <div class="explanation-header">
                Detected Emotions in Conversation
            </div>
            ${emotionLabels.map(emotion => `
                <div class="emotion-card">
                    <div class="emotion-label">
                        ${emotion.label}
                    </div>
                    <div class="emotion-explanation">
                        ${emotion.explanation}
                    </div>
                </div>
            `).join('')}
        `;
    } else {
        explanationBox.innerHTML = `
            <div class="empty-state">
                <strong>No emotions detected</strong>
            </div>
        `;
    }
    
    return explanationBox;
}

function createButton(state) {
    const btn = document.createElement('button');
    btn.className = 'explain-btn';
    
    if (state === 'analyzing') {
        btn.disabled = true;
        btn.classList.add('loading');
        btn.innerHTML = '<span class="spinner"></span> Analyzing...';
    } else if (state === 'success') {
        btn.classList.add('success');
        btn.innerHTML = '✓ Explained';
    } else {
        btn.innerHTML = 'Explain with AI';
    }
    
    return btn;
}

function createReanalyzeButton() {
    const btn = document.createElement('button');
    btn.className = 'explain-btn reanalyze-btn';
    btn.innerHTML = '🔄 Re-analyze';
    btn.title = 'Analyze this message again';
    return btn;
}

function createTooltip(currentTheme, isAnalyzing, isExplained, cachedData) {
    const tooltip = document.createElement('div');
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
        tooltip.appendChild(btn);
        
        const explanationBox = createExplanationBox(cachedData.emotionLabels);
        tooltip.appendChild(explanationBox);
    }

    return tooltip;
}

function positionTooltip(tooltip, bubble) {
    const rect = bubble.getBoundingClientRect();
    tooltip.style.left = (rect.left + rect.width / 2 - tooltip.offsetWidth / 2) + 'px';
    tooltip.style.top = (rect.top - tooltip.offsetHeight - 10) + 'px';
}

function setupTooltipEvents(tooltip, hideTimeout, hideCallback) {
    tooltip.addEventListener('mouseenter', () => clearTimeout(hideTimeout));
    tooltip.addEventListener('mouseleave', () => {
        hideTimeout = setTimeout(() => {
            hideCallback();
        }, CONFIG.TIMEOUTS.TOOLTIP_HIDE);
    });
}

// CommonJS export for tests
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        createExplanationBox,
        createButton,
        createReanalyzeButton,
        createTooltip,
        positionTooltip,
        setupTooltipEvents
    };
}
