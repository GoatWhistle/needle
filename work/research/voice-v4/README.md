# Voice stand evaluation

Run from the repository root with a voice-ready loopback stand. The protocol is in
[validation-plan.md](../../../docs/validation-plan.md#голосовой-поиск-прогон-v4).
The commands require the speech Python dev environment, the frontend Playwright dependencies,
Chromium and FFmpeg. Use `canonical` as the stand label when running the built release image.
For a provisional native macOS run use `--speech-pid <uvicorn-pid> --native-threads 2`
in place of `--speech-container` and set the stand label to `provisional`. The native runner
uses `ps` cumulative CPU and sampled RSS. It leaves kernel peak RSS and cgroup memory unset.

## Original microphone files

Set the clips directory to the local folder with `q01.webm` through `q30.webm`. The first command
scores the exact uploaded files, pairs their search results and records the speech CPU and memory
counters. The second replays those recordings through Chromium to time MediaRecorder, upload and
response parsing. It removes each temporary PCM WAV after its replay. Keep the source files and both
observations outside Git.

```sh
voice_clips=/absolute/path/to/recordings
voice_origin=http://127.0.0.1:8180
voice_container=needle-voice-speech-1
voice_stand=canonical
voice_results=$(mktemp -d)
uv run --locked --project speech python work/research/voice-v4/benchmark.py \
  --base-url "$voice_origin" --speech-container "$voice_container" --stand "$voice_stand" \
  --sample human --clips "$voice_clips" --output "$voice_results/human-api.json"
NODE_PATH="$PWD/frontend/node_modules" node work/research/voice-v4/browser.cjs \
  --base-url "$voice_origin" --stand "$voice_stand" --sample human \
  --clips "$voice_clips" --output "$voice_results/human-browser.json"
```

## Synthetic smoke

Use the same stand variables. These results cover one synthesized voice. The browser timing
repeats the same q28 clip across all measured trials.

```sh
voice_audio=$(mktemp -d)
trap 'rm -r "$voice_audio"' EXIT
mkdir -p "$voice_audio/opus"
python3 work/research/voice-gigaam-synthesize.py \
  work/research/voice-recording-queries.json "$voice_audio/wav"
for voice_wav in "$voice_audio/wav"/q*.wav; do
  voice_name=$(basename "$voice_wav" .wav)
  ffmpeg -nostdin -v error -i "$voice_wav" -c:a libopus "$voice_audio/opus/$voice_name.webm"
done
uv run --locked --project speech python work/research/voice-v4/benchmark.py \
  --base-url "$voice_origin" --speech-container "$voice_container" --stand "$voice_stand" \
  --sample synthetic --clips "$voice_audio/opus" --output "$voice_results/synthetic-api.json"
NODE_PATH="$PWD/frontend/node_modules" node work/research/voice-v4/browser.cjs \
  --base-url "$voice_origin" --stand "$voice_stand" --sample synthetic \
  --output "$voice_results/synthetic-browser.json"
```

## Archived synthetic runs

The archives contain observations and transcripts from Milena. They contain no audio.

| Run on 28 November 2026 | Raw JSON SHA-256 |
| --- | --- |
| [Native API and search with PostgreSQL 16.15](runs/2026-11-28-synthetic-native-api.json.gz) | `2c209dfcc75dcd3098f7828af56b1f9749b01211265f454aad3b771d9ba40653` |
| [Native browser ASR while PostgreSQL was unavailable](runs/2026-11-28-synthetic-native-browser-asr-only.json.gz) | `b504583853693f0f462cfeb40517cfa22bef6eb48b47c73a8937b69e9babe3f3` |
| [Native browser ASR after PostgreSQL recovery](runs/2026-11-28-synthetic-native-browser-repaired.json.gz) | `c92ffa8418f67e1407fe7f328898b98f895d0fbe190111323845764127d9d12e` |
