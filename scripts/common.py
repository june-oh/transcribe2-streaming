"""Shared paths, model registry and FLEURS loading."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["HF_HOME"] = str(ROOT / "cache/hf")
os.environ["HF_HUB_OFFLINE"] = "1"

# ASR_SPLIT=dev selects the dev split (tuning); the default test split is the benchmark.
# ASR_LANG=en selects FLEURS en_us (run with the settings chosen on Korean dev); the default is Korean.
SPLIT = os.environ.get("ASR_SPLIT", "test")
LANG = os.environ.get("ASR_LANG", "ko")
if LANG == "ko":
    AUDIO_DIR = ROOT / f"data/fleurs_ko/{SPLIT}"
    TSV = ROOT / f"data/download/{SPLIT}.tsv"
    STREAM_DIR = ROOT / f"results/{SPLIT}"
else:
    AUDIO_DIR = ROOT / f"data/fleurs_{LANG}/{SPLIT}"
    TSV = ROOT / f"data/download_{LANG}/{SPLIT}.tsv"
    STREAM_DIR = ROOT / f"results/{LANG}/{SPLIT}"
# text normalisation used to align characters for the latency metrics: Korean drops Latin glosses in
# parentheses; English keeps every parenthetical
DELAY_NORM = "noparen" if LANG == "ko" else "nospace"
SR = 16000

MODELS = {
    "cohere2b": ("CohereLabs/cohere-transcribe-2.0", "48365bd792a8542f8a833ee468c261106a9dc80d", "cohere"),
    "nano": ("CohereLabs/cohere-transcribe-2.0-nano", "5c711e69110b7a9759876fe2e1ad4d831ab7bdc8", "cohere"),
    "whisper_v3": ("openai/whisper-large-v3", "06f233fe06e710322aca913c1bc4249a0d71fce1", "whisper"),
    "whisper_turbo": ("openai/whisper-large-v3-turbo", "41f01f3fe87f28c78e2fbf8b568835947dd65ed9", "whisper"),
}


def unescape(field: str) -> str:
    """FLEURS TSV keeps CSV-style quoting in some rows."""
    if len(field) >= 2 and field.startswith('"') and field.endswith('"'):
        return field[1:-1].replace('""', '"')
    return field


def load_rows():
    rows = []
    with open(TSV, encoding="utf-8") as f:
        for line in f:
            sid, fname, raw, norm, _chars, n_samples, gender = line.rstrip("\n").split("\t")
            rows.append({
                "utt_id": fname.removesuffix(".wav"),
                "sentence_id": int(sid),
                "audio_filepath": f"{SPLIT}/{fname}",
                "duration": int(n_samples) / SR,
                "gender": gender.lower(),
                "text": unescape(raw),
                "text_tsv": raw,
                "text_fleurs": norm,
            })
    return sorted(rows, key=lambda r: r["utt_id"])
