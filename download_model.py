from huggingface_hub import hf_hub_download, snapshot_download
from pathlib import Path
import os

NEPALI_REPO = "Imbatmann/chatterbox-nepali-tts"
NEPALI_FILES = ["t3_mtl_nepali_final.safetensors", "ref.wav"]

BASE_REPO = "ResembleAI/chatterbox"
BASE_FILES = [
    "ve.pt",
    "t3_mtl23ls_v2.safetensors",
    "s3gen.pt",
    "grapheme_mtl_merged_expanded_v1.json",
    "conds.pt",
    "Cangjie5_TC.json",
]

if __name__ == "__main__":
    print("Downloading Nepali fine-tuned weights and reference audio...")
    for file in NEPALI_FILES:
        ckpt_path = hf_hub_download(repo_id=NEPALI_REPO, filename=file)
        print(f"  ✓ {file}")

    print("\nDownloading base chatterbox model files...")
    base_path = snapshot_download(
        repo_id=BASE_REPO,
        repo_type="model",
        allow_patterns=BASE_FILES,
        token=os.getenv("HF_TOKEN"),
    )
    print(f"  ✓ All base model files cached in {base_path}")
    
    print("\n✅ All models ready for inference!")
