#!/bin/bash
set -e

# Copy model cache from local development machine to Docker build context if available
if [ -d "$HOME/.cache/huggingface/hub" ]; then
    echo "Found local Hugging Face model cache, copying to build context..."
    mkdir -p models_cache
    cp -r "$HOME/.cache/huggingface/hub/models--Imbatmann--chatterbox-nepali-tts" models_cache/ || true
    cp -r "$HOME/.cache/huggingface/hub/models--ResembleAI--chatterbox" models_cache/ || true
else
    echo "No local Hugging Face cache found. Models will be downloaded during build."
fi

echo "Building Docker image..."
docker build -t nepali-tts:latest .

echo "Running container..."
docker run --rm -p 8000:8000 nepali-tts:latest

echo "Container stopped."
