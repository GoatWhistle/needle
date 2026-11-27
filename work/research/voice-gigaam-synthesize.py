import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import wave

parser = argparse.ArgumentParser()
parser.add_argument("queries", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
cases = json.loads(args.queries.read_text())["cases"]
samples = args.output
samples.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(prefix="needle-v0-say-") as temporary:
    aiff = Path(temporary) / "sample.aiff"
    for case in cases:
        wav = samples / (case["id"] + ".wav")
        subprocess.run(
            ["say", "-v", "Milena", "-r", "170", "-o", aiff, case["spoken_query"]],
            check=True,
        )
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", aiff,
             "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav],
            check=True,
        )
        aiff.unlink()
    with wave.open(str(samples / "q28.wav"), "rb") as wav:
        pcm = wav.readframes(wav.getnframes())
    assert len(pcm) <= 4 * 16000 * 2
    with wave.open(str(samples / "timed.wav"), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.ljust(4 * 16000 * 2, b"\0"))
(samples / "cases.json").write_text(json.dumps(cases, ensure_ascii=False))
