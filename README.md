# Nepali TTS Docker Service

This project provides a Dockerized endpoint for the `Imbatmann/chatterbox-nepali-tts` model.

## Architecture

The Chatterbox Nepali TTS is a **fine-tuned model**, not a complete standalone model:

- **Fine-tuned component**: T3 transformer (expanded from 2454→2455 tokens for Nepali)
  - Source: Imbatmann/chatterbox-nepali-tts
  
- **Base components** (required):
  - Voice Encoder (VE) — extracts speaker embeddings
  - S3Gen vocoder — speech tokens → audio waveform
  - Tokenizer — text → tokens
  - Conditionals — speaker features
  - Source: ResembleAI/chatterbox

The service loads the base model architecture and applies the Nepali fine-tuned weights on top.

## Local setup

1. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
3. Download model files locally:
   ```bash
   python download_model.py
   ```
4. Run the service:
   ```bash
   uvicorn server:app --host 0.0.0.0 --port 8000
   ```

## API

- `GET /health` — service health check
- `POST /generate` — generate Nepali speech

Example request:

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"text":"नमस्ते, मलाई आवाज दिनुहोस्।"}' --output output.wav
```

## Docker

Build and run:

```bash
docker build -t nepali-tts .
docker run --rm -p 8000:8000 nepali-tts
```

> For faster Hugging Face downloads, set `HF_TOKEN` in your environment before starting the service.

Then call:

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"text":"नमस्ते, यो डकरized टिटिएस हो।"}' --output output.wav
```

## Notes

- For best latency in production, run on GPU hardware and install a GPU-compatible `torch` build.
- On CPU, generation is functional but slow. For real-time voice agents, GPU is strongly recommended.
- The service preloads the model once at startup and returns WAV audio directly.
