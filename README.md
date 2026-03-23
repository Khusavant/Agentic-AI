# 🤖 Agentic AI - Advanced Voice Assistant

Agentic AI is a modular, privacy-focused voice assistant powered by local LLMs and advanced audio processing. It combines wake-word detection, robust speech-to-text, and a data-driven tool routing system to provide a seamless desktop automation experience.

## 🚀 Key Features

### 🎙️ Advanced Audio Stack
- **Wake Word Detection**: Powered by `Porcupine` for ultra-low latency activation.
- **High-Accuracy STT**: Utilizes `faster-whisper` for fast and reliable speech recognition.
- **Voice Activity Detection (VAD)**: Integrated `Silero VAD` to handle noisy environments.
- **Noise Reduction**: Pre-processes audio to remove background hum and interference.

### 🧠 Intelligent Brain
- **Local LLM Integration**: Powered by `Ollama`, ensuring your data stays on your machine.
- **Conversation Memory**: Maintains stateful interactions with a persistent SQLite-backed memory system.
- **Smart Tool Routing**: Automatically identifies when a user request requires a system tool vs. a conversational response.

### 🛠️ Desktop & Cloud Tools
- **Productivity**: Create and read local notes, set reminders, and manage your clipboard.
- **System Control**: Adjust volume, take screenshots, and open/close desktop applications.
- **Web Integration**: Real-time web search and weather updates.
- **Safety First**: "Risky" actions (like closing applications) require explicit user confirmation.

## 📂 Project Structure

```text
Agentic AI/
├── src/
│   ├── agent/       # Tool routing and handler logic
│   ├── audio/       # STT/TTS and audio management
│   ├── brain/       # LLM orchestration and memory
│   ├── core/        # Main Assistant coordination
│   └── utils/       # Shared logging and text utilities
├── config/          # Project configurations
├── assets/          # Media and UI resources
└── main.py          # Entry point
```

## 🛠️ Technical Stack

- **Lanuage**: Python 3.11+
- **AI Models**: Ollama (LLM), Whisper (STT), Porcupine (Wake Word)
- **Audio**: Sounddevice, Pycaw, Silero-VAD
- **System**: Pillow (Screenshots), ddgs (Web Search)

## 📋 Prerequisites

Before you begin, ensure you have the following installed and configured:

1.  **Ollama**: [Download Ollama](https://ollama.com/download) (Required for the local "brain").
    - After installing, run this in your terminal to get the default model:
      ```bash
      ollama pull qwen2.5:7b
      ```
2.  **Picovoice Access Key**: [Get a free key here](https://console.picovoice.ai/) (Required for wake-word detection).
3.  **Python 3.11+**: [Download Python](https://www.python.org/downloads/).

## 🔧 Installation

1. **Clone the Repo**:
   ```bash
   git clone https://github.com/Khusavant/Agentic-AI.git
   cd Agentic-AI
   ```

2. **Setup Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment**:
   Create a `.env` file with your specific API keys or local configurations.

## 🎮 Usage

Run the assistant from the root directory:
```bash
python main.py
```

---
*Created with ❤️ for the world of Agentic Coding.*
