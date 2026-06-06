# StudentOS Desktop Voice Assistant (Native Linux Integration)

This directory contains the Python Voice Assistant for StudentOS, specifically optimized and built to run natively on Linux environments.

## 🛠️ Linux System Dependencies

Because this agent interfaces directly with your microphone array and simulates native OS-level keyboard/mouse events, you **must** install the following system packages via your package manager before `pip install` will work correctly.

### Debian / Ubuntu
Run the following command in your terminal to install the necessary Linux system dependencies:

```bash
sudo apt update
sudo apt install -y portaudio19-dev python3-pyaudio xdotool gnome-screenshot
```

### Dependency Breakdown:
- **`portaudio19-dev` & `python3-pyaudio`**: Required for the `sounddevice` and `openwakeword` libraries to interface cleanly with ALSA/PulseAudio/PipeWire and capture the microphone stream without locking the hardware.
- **`xdotool`**: A Linux native X11 tool used by the AI to simulate keyboard typing and mouse movement autonomously.
- **`gnome-screenshot`**: Required for the AI to instantly capture screen contexts when requested.

---

## 🚀 Setup Instructions

1. Install the system dependencies listed above.
2. Activate your virtual environment: `source ~/venv_agentic_ai/bin/activate`
3. Install the Python packages: `pip install -r voice_agent/requirements.txt`
4. Make sure your `.env` file in the root directory contains your `SUPABASE_URL`, `SUPABASE_KEY`, and `GROQ_API_KEY`.
5. Run the assistant: `python3 voice_agent/assistant.py`

*Note: The `openwakeword` installation might trigger a massive download on first run as it pulls the wake word models. If you encounter issues with `tflite-runtime`, the relaxed requirement in `requirements.txt` allows it to use the ONNX runtime safely.*
