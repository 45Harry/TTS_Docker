import io
import os
from pathlib import Path
from typing import cast

import torch
import soundfile as sf
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response, StreamingResponse
from huggingface_hub import hf_hub_download, snapshot_download
from pydantic import BaseModel
from safetensors.torch import load_file

from chatterbox.mtl_tts import (
    ChatterboxMultilingualTTS,
    T3,
    T3Config,
    S3Gen,
    VoiceEncoder,
    MTLTokenizer,
    Conditionals,
    SUPPORTED_LANGUAGES,
    load_safetensors,
)

MODEL_REPO = "Imbatmann/chatterbox-nepali-tts"
WEIGHT_FILE = "t3_mtl_nepali_final.safetensors"
REF_FILE = "ref.wav"
REF_PATH: Path | None = None
BASE_MODEL_REPO = "ResembleAI/chatterbox"
BASE_MODEL_FILES = [
    "ve.pt",
    "t3_mtl23ls_v2.safetensors",
    "s3gen.pt",
    "grapheme_mtl_merged_expanded_v1.json",
    "conds.pt",
    "Cangjie5_TC.json",
]

app = FastAPI(title="Nepali TTS Service", version="0.1.0")
model = None
cache = {}  # Cache for pre-computed audio
SUPPORTED_LANGUAGES.setdefault("ne", "Nepali")
device = "cuda" if torch.cuda.is_available() else "cpu"

class TTSRequest(BaseModel):
    text: str
    language_id: str = "ne"
    exaggeration: float = 0.5
    temperature: float = 0.8
    audio_prompt_path: str | None = None

@app.on_event("startup")
def startup_load_model():
    global model
    if model is not None:
        return

    print(f"Starting Nepali TTS service on device: {device}")
    print("Downloading Nepali fine-tuned weights and reference audio...")

    ckpt_path = hf_hub_download(repo_id=MODEL_REPO, filename=WEIGHT_FILE)
    ref_path = hf_hub_download(repo_id=MODEL_REPO, filename=REF_FILE)

    print("Downloading base chatterbox model files...")
    base_ckpt_dir = Path(
        snapshot_download(
            repo_id=BASE_MODEL_REPO,
            repo_type="model",
            allow_patterns=BASE_MODEL_FILES,
            token=os.getenv("HF_TOKEN"),
        )
    )

    t3 = T3(T3Config(text_tokens_dict_size=2455))
    base_t3_state: dict = load_safetensors(base_ckpt_dir / "t3_mtl23ls_v2.safetensors")  # type: ignore
    if "model" in base_t3_state.keys():
        base_t3_state = base_t3_state["model"][0]

    # Load base weights into the larger Nepali vocabulary model, preserving the extra token row.
    t3.load_state_dict(
        {k: v for k, v in base_t3_state.items() if k not in ["text_emb.weight", "text_head.weight"]},
        strict=False,
    )
    t3.text_emb.weight.data[: base_t3_state["text_emb.weight"].shape[0]] = base_t3_state["text_emb.weight"]
    t3.text_head.weight.data[: base_t3_state["text_head.weight"].shape[0]] = base_t3_state["text_head.weight"]
    t3.to(device).eval()

    s3gen = S3Gen()
    s3gen.load_state_dict(
        torch.load(base_ckpt_dir / "s3gen.pt", map_location="cpu", weights_only=True)
    )
    s3gen.to(device).eval()

    ve = VoiceEncoder()
    ve.load_state_dict(
        torch.load(base_ckpt_dir / "ve.pt", map_location="cpu", weights_only=True)
    )
    ve.to(device).eval()

    tokenizer = MTLTokenizer(str(base_ckpt_dir / "grapheme_mtl_merged_expanded_v1.json"))

    conds: Conditionals | None = None
    conds_path = base_ckpt_dir / "conds.pt"
    if conds_path.exists():
        conds = Conditionals.load(conds_path, map_location="cpu").to(device)

    raw = load_file(ckpt_path)
    cleaned = {k.replace("patched_model.", "").replace("model.", ""): v for k, v in raw.items()}
    t3.load_state_dict(cleaned, strict=False)

    model = ChatterboxMultilingualTTS(
        t3=t3,
        s3gen=s3gen,
        ve=ve,
        tokenizer=tokenizer,
        device=device,
        conds=conds,  # type: ignore
    )

    # Apply quantization for faster inference (if supported)
    try:
        model.t3 = torch.quantization.quantize_dynamic(model.t3, {torch.nn.Linear}, dtype=torch.qint8)
        model.s3gen = torch.quantization.quantize_dynamic(model.s3gen, {torch.nn.Linear}, dtype=torch.qint8)
        model.ve = torch.quantization.quantize_dynamic(model.ve, {torch.nn.Linear}, dtype=torch.qint8)
        print("Quantization applied successfully.")
    except Exception as e:
        print(f"Quantization failed: {e}. Running in FP32 mode.")

    global REF_PATH
    REF_PATH = Path(ref_path)
    if not REF_PATH.exists():
        raise FileNotFoundError(f"Reference voice file not found: {REF_PATH}")

    print(f"Model and reference audio loaded. ref.wav path: {REF_PATH}")

    # Note: Pre-computing common phrases disabled to avoid blocking startup.
    # Caching happens on-demand in generate endpoints.
    print("Model ready for inference with on-demand caching.")

@app.get("/health")
def health_check():
    return {"status": "ok", "device": str(device)}

@app.post("/generate")
def generate_audio(request: TTSRequest):
    global model, cache
    if model is None:
        raise HTTPException(status_code=503, detail="Model is still loading")

    # Check cache first
    if request.text in cache:
        return Response(content=cache[request.text], media_type="audio/wav")

    prompt = Path(request.audio_prompt_path) if request.audio_prompt_path else REF_PATH
    if prompt is None or not prompt.exists():
        raise HTTPException(status_code=400, detail=f"Audio prompt file not found: {prompt}")

    try:
        audio = model.generate(
            text=request.text,
            language_id=request.language_id,
            audio_prompt_path=prompt,
            exaggeration=request.exaggeration,
            temperature=request.temperature,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    pcm = audio.squeeze(0).cpu().numpy()
    buffer = io.BytesIO()
    sf.write(buffer, pcm, model.sr, format="WAV")
    wav_data = buffer.getvalue()

    # Cache the result
    cache[request.text] = wav_data

    return Response(content=wav_data, media_type="audio/wav")

@app.post("/generate_stream")
def generate_audio_stream(request: TTSRequest):
    global model, cache
    if model is None:
        raise HTTPException(status_code=503, detail="Model is still loading")

    # Check cache first
    if request.text in cache:
        def stream_cached():
            yield cache[request.text]
        return StreamingResponse(stream_cached(), media_type="audio/wav")

    prompt = Path(request.audio_prompt_path) if request.audio_prompt_path else REF_PATH
    if prompt is None or not prompt.exists():
        raise HTTPException(status_code=400, detail=f"Audio prompt file not found: {prompt}")

    try:
        audio = model.generate(
            text=request.text,
            language_id=request.language_id,
            audio_prompt_path=prompt,
            exaggeration=request.exaggeration,
            temperature=request.temperature,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    pcm = audio.squeeze(0).cpu().numpy()
    buffer = io.BytesIO()
    sf.write(buffer, pcm, model.sr, format="WAV")
    wav_data = buffer.getvalue()

    # Cache the result
    cache[request.text] = wav_data

    def stream_audio():
        chunk_size = 4096
        for i in range(0, len(wav_data), chunk_size):
            yield wav_data[i:i+chunk_size]

    return StreamingResponse(stream_audio(), media_type="audio/wav")

@app.get("/generate_test")
def generate_test():
    request = TTSRequest(text="नमस्ते, यो नेपाली तेस्टीङ हो।")
    return generate_audio(request)
