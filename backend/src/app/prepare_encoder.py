from pathlib import Path

from huggingface_hub import hf_hub_download
from huggingface_hub.constants import HF_HUB_CACHE

from app.adapter.embeddings.snapshot import MODEL, REVISION, checksum

FILES = (
    "config.json",
    "modules.json",
    "sentence_bert_config.json",
    "config_sentence_transformers.json",
    "1_Pooling/config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "sentencepiece.bpe.model",
    "pytorch_model.bin",
)
WEIGHTS_DIGEST = "b5e0ce3470abf5ef3831aa1bd5553b486803e83251590ab7ff35a117cf6aad38"


def prepare() -> None:
    location = Path(HF_HUB_CACHE) / ("models--" + MODEL.replace("/", "--")) / "snapshots" / REVISION
    for name in FILES:
        if not (location / name).is_file():
            hf_hub_download(MODEL, name, revision=REVISION, token=False)
    if checksum(location / "pytorch_model.bin") != WEIGHTS_DIGEST:
        raise ValueError(f"Invalid model weights in {location}. Restore the pinned revision.")
    print(f"Local encoder ready: {MODEL}@{REVISION}")


if __name__ == "__main__":
    prepare()
