# Emotion Classification in Text Conversations - Engineering Thesis

This repository contains the complete codebase and research materials for an engineering thesis focused on emotion classification in text-based conversations using fine-tuned Large Language Models (LLMs).

## 📋 Project Overview

The project consists of three main components:
1. **Chrome Extension** - Real-time emotion analysis for Facebook Messenger conversations
2. **Local LLM Engine** - Self-hosted inference server for emotion classification
3. **Discord Bot** - Conversational AI interface with emotion detection capabilities

The research explores fine-tuning techniques (Supervised Fine-Tuning and GRPO) on small language models (SmolLM, Qwen, Gemma) for emotion classification tasks.

## 🗂️ Repository Structure

```
engineering-thesis/
├── chrome_extension_directory/    # Chrome extension for Messenger emotion analysis
│   ├── chrome-extension/          # Extension source code
│   ├── tests/                     # Jest test suites (121 tests)
│   └── README.md                  # Installation & usage guide
│
├── docker/                        # Containerized services
│   ├── llm-engine/               # Local LLM inference server (FastAPI + llama-cpp-python)
│   │   └── README.md             # Setup instructions
│   └── discord-bot/              # Discord bot with emotion detection
│       └── README.md             # Setup instructions
│
├── notebooks/                     # Research & development notebooks
│   ├── data_mining/              # Dataset exploration and preprocessing
│   ├── data_cleaning/            # Data quality improvement
│   ├── fine_tuning/              # Model training experiments (SFT, GRPO)
│   ├── labels_generation/        # Automated emotion label generation
│   └── synthetic_data_generation/ # Synthetic conversation generation
│
├── TrainingRepository/            # Training data and model artifacts
│   ├── Data.zip                  # Processed datasets for training & evaluation
│   ├── QWEN/                     # Qwen model experiments & checkpoints
│   ├── GEMMA/                    # Gemma model experiments & checkpoints
│   ├── SMOLLM/                   # SmolLM model experiments & checkpoints
│   └── ValidationNotebooks/      # Model evaluation and comparison
│
├── data/                          # Raw and operational datasets
│   ├── realtalk/                 # RealTalk conversation dataset
│   ├── synthetic/                # Generated synthetic conversations
│   └── sft_labels/               # Supervised fine-tuning labels
│
└── labelling/                     # Human-labeled test sets for evaluation
    └── *.jsonl                   # Timestamped label files
```

## 🚀 Quick Start

### Prerequisites
- **Docker** (for LLM engine and Discord bot)
- **Node.js 18+** (for Chrome extension development)
- **Chrome/Chromium browser** (for extension)
- **Python 3.11+** (for notebooks)

### 1. Chrome Extension Setup

Navigate to the extension directory and follow the [installation guide](chrome_extension_directory/README.md):

```bash
cd chrome_extension_directory
npm install
npm test  # Verify setup (121 tests should pass)
```

Load the extension in Chrome:
1. Open `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked" → Select `chrome_extension_directory/chrome-extension`

### 2. Local LLM Engine Setup

Start the inference server using Docker:

```bash
cd docker/llm-engine
docker compose up -d --build
```

The API will be available at `http://127.0.0.1:8000`

**Note:** The Chrome extension is pre-configured to use this local endpoint.

For detailed configuration, see [LLM Engine README](docker/llm-engine/README.md).

### 3. Discord Bot Setup

Deploy the Discord bot:

```bash
cd docker/discord-bot
docker compose up -d --build
```

Configure your Discord token in `.env` before starting.

See [Discord Bot README](docker/discord-bot/README.md) for full setup.

## 🔬 Research Components

### Datasets

**RealTalk Dataset** (`data/realtalk/`)
- Source: Real human conversations from messenger platforms
- Format: JSON files with conversation threads
- Used for: Model fine-tuning and evaluation
  
  See [RealTalk Dataset](https://github.com/danny911kr/REALTALK/tree/main)

**Synthetic Dataset** (`data/synthetic/`)
- Generated using LLMs to augment training data
- Includes diverse emotional contexts and conversation patterns
- Used for: Data augmentation and model robustness

**Training Data** (`ResearchRepository/Data.zip`)
- Preprocessed and formatted datasets
- Includes train/validation/test splits
- Ready for model fine-tuning pipelines

### Model Experiments

The `ResearchRepository/` contains organized experiments for three models:

- **Qwen 2.5 500M parameters**
- **Gemma 3 270M parameters**
- **SmolLM2 135M parameters**

Each model directory includes:
- Training notebooks with hyperparameters
- Evaluation metrics and validation results

### Fine-Tuning Approaches

**Supervised Fine-Tuning (SFT)**
- Standard fine-tuning on labeled emotion data
- Notebooks in `notebooks/fine_tuning/sft/`
- Two variants: basic prompt and system prompt versions

**GRPO (Group Relative Policy Optimization)**
- Reinforcement learning-based fine-tuning
- Reward model for emotion classification accuracy
- Notebooks in `notebooks/grpo/` and `ResearchRepository/*/GRPO/`

## 🧪 Testing

### Chrome Extension Tests

```bash
cd chrome_extension_directory
npm test                    # All tests (121 tests)
npm run test:unit           # Unit tests only
npm run test:integration    # Integration tests only
npm run test:coverage       # Generate coverage report
```

### Discord Bot Tests

```bash
cd docker/discord-bot
docker compose run --build --rm tests
```


### LLM Engine Tests

```bash
cd docker/llm-engine
docker exec -it SIEMA-llm-backend pytest
```

## 📊 Notebooks Overview

**Data Pipeline:**
1. `data_mining/` - Raw data exploration and statistics
2. `data_cleaning/` - Noise removal and normalization
3. `labels_generation/` - Automated emotion labeling using LLMs
4. `synthetic_data_generation/` - Conversation generation for training

**Model Training:**
1. `fine_tuning/sft/` - Supervised fine-tuning experiments
2. `grpo/` - Reinforcement learning fine-tuning
3. `ResearchRepository/ValidationNotebooks/` - Model evaluation and comparison

## 🛠️ Technology Stack

**Frontend:**
- Chrome Extension (Manifest V3, Service Workers)
- HTML/CSS/JavaScript (no frameworks)
- Jest for testing (121 test cases, 9 test suites)

**Backend:**
- FastAPI (Python) for LLM inference server
- Discord.py for bot implementation
- llama-cpp-python for model inference
- Docker & Docker Compose for containerization

**Machine Learning:**
- Hugging Face Transformers & TRL
- Unsloth for model training
- Weights & Biases for experiment tracking
- Quantization: GGUF (Q4_K_M) for deployment

**Development:**
- Jupyter Notebooks for research
- Git for version control
- pytest for Python testing

## 📈 Results

Detailed evaluation results are available in `ResearchRepository/ValidationNotebooks/`:
- Model accuracy comparisons
- Emotion label distribution analysis

## 🔧 Configuration

### Chrome Extension
Configure via extension popup:
- Toggle between Local Model and OpenAI API
- Switch Light/Dark mode
- Select OpenAI model (gpt-4o, gpt-4o-mini)
- Input OpenAI API key

### LLM Engine
Configure via `docker/llm-engine/.env`:
- Model selection (Qwen, Gemma, SmolLM)
- Context window size
- Quantization level
- CPU/GPU allocation

### Discord Bot
Configure via `docker/discord-bot/.env`:
- Discord token
- Model API URL
- Enabling data gathering
  
## 📝 License

This is an academic research project. All code is provided for educational purposes.

## 🤝 Contributing

This repository contains thesis work and is not actively accepting contributions. However, feel free to:
- Open issues for bugs or questions
- Fork for your own research
- Cite this work in academic publications

## 📧 Contact

For questions about this research, please refer to the thesis documentation or open an issue in this repository.

---

**Note:** This project was developed as part of an engineering thesis. The codebase includes experimental features and research prototypes. For production use, additional hardening and optimization would be recommended.
