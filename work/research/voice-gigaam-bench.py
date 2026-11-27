import argparse
import json
import math
import os
import platform
from pathlib import Path
import re
import resource
import statistics
from collections.abc import Sequence
from time import perf_counter
from unicodedata import category

import gigaam
import numpy as np
import onnxruntime
import soundfile
import torch
from gigaam.onnx_utils import infer_onnx, load_onnx

parser = argparse.ArgumentParser()
parser.add_argument("action", choices=("torch", "onnx", "export"))
parser.add_argument("model", choices=("v4_ctc", "v4_rnnt"))
parser.add_argument("assets", type=Path)
parser.add_argument("samples", type=Path)
args = parser.parse_args()

torch.set_num_threads(2)
torch.set_num_interop_threads(1)

if args.action == "export":
    model = gigaam.load_model(args.model, device="cpu", download_root=str(args.assets))
    model.to_onnx(str(args.assets / "onnx" / args.model))
    raise SystemExit

if args.action == "torch":
    model = gigaam.load_model(args.model, device="cpu", download_root=str(args.assets))

    @torch.inference_mode()
    def infer(waveform):
        waves = torch.from_numpy(waveform).unsqueeze(0)
        lengths = torch.tensor([waves.shape[-1]])
        text = model.decode(*model.forward(waves, lengths))
        return {head: texts[0] for head, texts in text.items()}
else:
    sessions, config = load_onnx(
        str(args.assets / "onnx" / args.model), args.model, "CPUExecutionProvider", num_threads=2,
    )

    @torch.inference_mode()
    def infer(waveform):
        text = infer_onnx([waveform], config, sessions, batch_size=1, progress=False)
        return {head: texts[0] for head, texts in text.items()}

cold_s = perf_counter() - float(os.environ["VOICE_BENCH_STARTED"])


def audio(path):
    samples, sample_rate = soundfile.read(path, dtype="float32")
    assert sample_rate == 16000 and samples.ndim == 1 and samples.size > 0
    return samples


def clean(text):
    query = text.strip().lower()
    end = len(query)
    while end and (query[end - 1].isspace() or category(query[end - 1]).startswith("P")):
        end -= 1
    return query[:end]


def words(text):
    return re.findall(r"[^\W_]+", text.lower())


def distance(ref: Sequence, hyp: Sequence) -> int:
    previous = list(range(len(hyp) + 1))
    for i, left in enumerate(ref, start=1):
        row = [i]
        for j, right in enumerate(hyp, start=1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j-1] + (left != right)))
        previous = row
    return previous[-1]


timed = audio(args.samples / "timed.wav")
assert timed.size == 64000
for _ in range(5):
    infer(timed)

decode_s = []
for _ in range(30):
    started = perf_counter()
    infer(timed)
    decode_s.append(perf_counter() - started)

cases = json.loads((args.samples / "cases.json").read_text())
predictions = {
    case["id"]: infer(audio(args.samples / (case["id"] + ".wav"))) for case in cases
}
silence = {str(seconds): infer(np.zeros(16000 * seconds, dtype=np.float32)) for seconds in (1, 4, 15)}

quality = {}
for head in ("e2e", "raw"):
    word_errors = word_count = character_errors = character_count = exact = 0
    for case in cases:
        reference = case["spoken_query"]
        predicted = predictions[case["id"]][head]
        reference_words = words(reference)
        predicted_words = words(predicted)
        reference_characters = " ".join(reference_words)
        predicted_characters = " ".join(predicted_words)
        word_errors += distance(reference_words, predicted_words)
        word_count += len(reference_words)
        character_errors += distance(reference_characters, predicted_characters)
        character_count += len(reference_characters)
        exact += clean(reference) == clean(predicted)
    quality[head] = {
        "word_errors": word_errors,
        "reference_words": word_count,
        "character_errors": character_errors,
        "reference_characters": character_count,
        "exact": exact,
    }

rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
if platform.system() == "Linux":
    rss *= 1024

print(json.dumps({
    "model": args.model,
    "runtime": args.action,
    "system": platform.platform(),
    "python": platform.python_version(),
    "torch": torch.__version__,
    "onnxruntime": onnxruntime.__version__,
    "threads": torch.get_num_threads(),
    "clip_seconds": timed.size / 16000,
    "cold_s": cold_s,
    "peak_rss_bytes": rss,
    "decode_p50_s": statistics.median(decode_s),
    "decode_p95_s": sorted(decode_s)[math.ceil(0.95 * len(decode_s))-1],
    "decode_s": decode_s,
    "quality": quality,
    "silence": silence,
    "predictions": predictions,
}, ensure_ascii=False, indent=2))
