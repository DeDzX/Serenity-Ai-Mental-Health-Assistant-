# 🧠 Serenity — Adaptive Mental Health AI Assistant

A safe, adaptive, memory-enabled AI assistant that provides mental health support using structured reasoning, emotional understanding, and safety guardrails.

> ⚕️ **Disclaimer**: This is an AI support tool, NOT a replacement for professional mental health care. If you're in crisis, please call **988** (Suicide & Crisis Lifeline) or text **HOME** to **741741**.

---

## ✨ Features

- **🤖 Conversational AI** — LLM-powered therapeutic responses via OpenRouter
- **😊 Emotion Detection** — Keyword + sentiment analysis with 12 emotion categories
- **🧠 Dual Memory System** — Short-term (session) + long-term (FAISS vector search)
- **🎯 Therapy Strategy Selector** — Adaptive CBT / DBT / Supportive approach
- **🛡️ Safety Guardrails** — Crisis detection, safe fallbacks, boundary enforcement
- **👤 User Profiles** — Persistent personalization and emotion tracking
- **⚡ Confidence Scoring** — Response quality assessment
- **🎨 Premium UI** — Dark glassmorphism chat interface with emotion timeline

---

## 🏗️ Architecture

```
User Input → Safety Filter → Emotion Detection → Memory Retrieval
    → Therapy Strategy Selection → LLM Generation → Confidence Scoring
    → Memory Update → Profile Update → Response
```

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.10+
- An [OpenRouter API key](https://openrouter.ai/keys)

### 2. Setup

```bash
# Clone the repository
cd project

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Download TextBlob data
python -m textblob.download_corpora
```

### 3. Configure Environment

```bash
# Copy the example env file
copy .env.example .env       # Windows
# cp .env.example .env       # macOS/Linux

# Edit .env and add your OpenRouter API key
# OPENROUTER_API_KEY=your_key_here
```

### 4. Run

```bash
# Start the server
uvicorn backend.main:app --reload --port 8000
```

Open **http://localhost:8000** in your browser.

---

## 📁 Project Structure

```
project/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Configuration & env vars
│   ├── pipeline.py          # Core pipeline orchestrator
│   ├── modules/
│   │   ├── safety.py        # Crisis detection & boundaries
│   │   ├── emotion.py       # Emotion detection & tracking
│   │   ├── memory.py        # Short-term + FAISS long-term memory
│   │   ├── therapy.py       # Therapy strategy selector
│   │   ├── agent.py         # LLM agent (OpenRouter)
│   │   ├── profile.py       # User profile management
│   │   └── confidence.py    # Response confidence scoring
│   ├── prompts/
│   │   └── system_prompt.py # Prompt engineering templates
│   ├── routes/
│   │   ├── chat.py          # Chat API endpoints
│   │   ├── history.py       # History/timeline endpoints
│   │   └── profile.py       # Profile endpoints
│   └── tests/
│       ├── test_safety.py
│       ├── test_emotion.py
│       └── test_pipeline.py
├── frontend/
│   ├── index.html           # Main chat interface
│   ├── css/style.css        # Design system
│   └── js/
│       ├── app.js           # Main application
│       ├── chat.js          # Chat functionality
│       ├── emotion.js       # Emotion visualization
│       └── api.js           # API client
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🧪 Running Tests

```bash
python -m pytest backend/tests/ -v
```

---

## 🔑 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat/` | Send message, get AI response |
| POST | `/api/chat/session` | Create new session |
| GET | `/api/history/{session_id}` | Get conversation history |
| GET | `/api/history/{session_id}/emotions` | Get emotion timeline |
| GET | `/api/profile/` | Get user profile |
| PUT | `/api/profile/name` | Update preferred name |
| PUT | `/api/profile/strategy` | Update preferred strategy |
| GET | `/api/health` | Health check |

---

## 🛡️ Safety Features

- **Crisis Detection**: Regex-based detection for suicidal ideation, self-harm, abuse
- **Hardcoded Crisis Responses**: Never LLM-generated for critical/high severity
- **Boundary Enforcement**: Refuses medical advice, diagnosis, medication queries
- **Resource Injection**: Automatic crisis hotline information
- **Persistent Disclaimer**: UI banner + first-message disclaimer

---

## 🔮 Future Improvements

- Fine-tuned emotion classifier (GoEmotions dataset)
- Local LLM support via Ollama
- Voice input (Whisper API)
- PostgreSQL + pgvector for production storage
- MLflow experiment tracking
- Multi-language support
- Clinical validation with mental health professionals

---

## 📄 License

MIT License — For educational and research purposes.
