# Emotion Classifier Extension

Chrome extension that analyzes emotions in Facebook Messenger conversations using AI.

## Setup

### Prerequisites

- Chrome/Chromium browser
- Node.js (for running tests)
- Local AI server OR OpenAI API key

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd emotion-classifier-extension
```

2. Install dependencies (for testing):
```bash
npm install
```

3. Load extension in Chrome:
   - Open `chrome://extensions/`
   - Enable "Developer mode"
   - Click "Load unpacked"
   - Select the `chrome-extension` folder

### Configuration

#### Option 1: Local API (default)
Run a local API server on `http://localhost:8000` with endpoint `/generate`.

#### Option 2: OpenAI API
1. Click the extension icon in Chrome toolbar
2. Select "OpenAI" as API provider
3. Enter your OpenAI API key
4. Choose model (default: gpt-4o)

### API Requirements

The API endpoint must accept POST requests with this format:
```json
{
  "messages": [
    {"sender": "User", "content": "message text"}
  ],
  "target_message_index": 0,
  "system_prompt": "..."
}
```

Response format:
```json
{
  "emotion_labels": [
    {"label": "joy", "explanation": "..."}
  ]
}
```

## Usage

1. Open Facebook Messenger
2. Hover over any message
3. Click "Explain with AI" button in the tooltip
4. View detected emotions and explanations

## Testing

```bash
npm test              # Run all tests
npm run test:unit     # Unit tests only
npm run test:integration  # Integration tests only
npm run test:coverage # With coverage report
```
