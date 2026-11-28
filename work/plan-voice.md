# Plan: voice input on GigaAM

The buyer presses the microphone in the search box and says the query. The audio goes to a locally
running GigaAM model. The transcript is placed in the search box and the search runs, the same as a
typed query. The feature is a separate module: the stand starts and works without it, and turning
it on is one Compose profile plus one environment variable.

Voice input is not in the task card (`brief/TASK.md`, `brief/requirements.md`). It adds to task fit
(the buyer searches by meaning, now also by voice), to the demo and to deployment potential (a local
model, no external API, 0 ₽ per call). It must not slow down or break typed search, which is what
the jury measures. Hence the isolation rules below.

## Decisions taken

| # | Decision | Why |
|---|---|---|
| D1 | GigaAM runs in its own Compose service `speech`, under the profile `voice`, with its own image built from `speech/` at the repository root | torch and the model weights stay out of the backend image, which already holds BGE-M3 at 1.6 GiB RAM. A crash or slow decoding in `speech` cannot take search down |
| D2 | The browser talks only to the backend. The backend reaches `speech` through the port `SpeechRecognizer` | One public API with OpenAPI types and one error envelope. The port lets another engine (a cloud ASR, a streaming GigaAM) be swapped in without touching use cases or UI |
| D3 | The default is `SPEECH_RECOGNIZER=none`. The status endpoint then says "unavailable" and the UI hides the microphone | The stand starts without the module, as `AGENTS.md` requires for optional providers. There is no fake transcript: an absent engine is an honest absent state |
| D4 | First version: short recordings sent whole (batch), up to 15 s. Streaming partial text is the optional step V6 | A search query lasts 2–5 s. Batch is the simplest contract to test. GigaAM-v4 supports streaming, so V6 stays open |
| D5 | Model: GigaAM-v4 `v4_ctc`, `raw` head, PyTorch CPU, chosen by measurement in V0 | Both raw heads tied on word error rate under the latency cap. CTC had lower character error rate. PyTorch CTC used less peak memory and a smaller weights file. [V0 measurements](research/voice-gigaam.md#results) |
| D6 | Audio is never stored. Only the transcript is passed on as an ordinary query and journalled like a typed one | No personal voice data on the stand; one sentence in `docs/limitations.md` covers it |
| D7 | Transcript cleanup is a pure domain function in the backend. The search pipeline is unchanged | Brand names spoken in Russian («касперский», «астра») are already handled by the existing aliases and transliteration. Voice must not get its own search branch |

## Sources checked

- GigaAM repository, README, `pyproject.toml`, `evaluation.md` (read 28.11.2026):
  - package `gigaam`, MIT, Python ≥ 3.10;
  - core dependencies include `onnxruntime 1.23.*`; `torch>=2.6` is an extra;
  - ffmpeg must be on `PATH`;
  - API: `gigaam.load_model("v4_rnnt")` and `model.transcribe(path)` return `{"e2e": …, "raw": …}`;
  - ONNX export: `to_onnx(dir)`, then `gigaam.onnx_utils.load_onnx` / `infer_onnx`;
  - streaming: `load_model(..., streaming=True, future_context_ms=160)` with `transcribe_partial` and `flush`.
- Not stated there, so V0 must establish:
  - the short-form length limit of `transcribe`;
  - whether ONNX inference runs without torch;
  - the size of the weights and where they download;
  - the licence of the weights (check the model card of `ai-sage/GigaAM-v4`);
  - CPU latency.
- Our stack: ports live in `backend/src/app/usecase/interface/`, providers are chosen in
  `backend/src/app/main.py` and `settings.py`, routers are mounted through
  `controller/router.py`. The search box is `frontend/src/shared/ui/forms/search-combobox/`, used
  by `features/catalog-search/search-form.tsx` and the header slot in `app/app-header/`. nginx
  in the frontend proxies `/api`; its default request limit is 1 MB.

## Contracts

Fixed here so that the two implementation streams can work in parallel. A change goes through the
orchestrator.

### Speech service (internal, `http://speech:8000`)

- `GET /v1/health` → `200 {"status": "ready" | "loading", "model": "v4_ctc", "head": "raw"}`.
  Compose healthcheck waits for `ready`.
- `POST /v1/transcriptions`:
  - body is raw audio bytes;
  - `Content-Type` is one of `audio/webm`, `audio/ogg`, `audio/mp4`, `audio/wav`, `audio/mpeg`, parameters such as `;codecs=opus` allowed;
  - at most 1 MB and 15 s after decoding;
  - response `200 {"text": str, "duration_ms": int, "decode_ms": int, "model": str, "head": str}`;
  - empty speech gives `text: ""`, not an error.
- Errors: `{"code": str}` with `415 unsupported_audio`, `413 audio_too_large`,
  `422 audio_too_long`, `422 audio_unreadable`, `503 model_loading`.
- Audio is decoded with ffmpeg to 16 kHz mono PCM in memory or in a temporary file deleted in
  `finally`. No other files are written.

### Backend public API

- `GET /api/v1/speech/status` → `{"available": bool, "model": str | null, "max_seconds": 15}`.
  `available` is false when `SPEECH_RECOGNIZER=none` or the service health is not `ready`. The health
  result is cached for 10 s, so the status call does not hit `speech` on every page.
- `POST /api/v1/speech/transcriptions` takes multipart, field `audio`, at most 1 MB, and returns
  `{"text": str, "raw_text": str, "duration_ms": int, "latency_ms": int, "model": str}`. `text` is the
  cleaned query, `raw_text` is what the model returned.
- Errors, through `controller/errors.py` and `STATUS_BY_ERROR`, with keys in the frontend
  `errors:api.*` dictionaries:
  - `speech_unavailable` 503;
  - `audio_too_large` 413;
  - `audio_too_long` 422;
  - `audio_unsupported` 415;
  - `no_speech` 422, when the cleaned text is empty;
  - `speech_timeout` 504, after `SPEECH_TIMEOUT_S`, 10 s by default.
- Settings:
  - `SPEECH_RECOGNIZER=none|gigaam`;
  - `SPEECH_URL`, default `http://speech:8000`;
  - `SPEECH_TIMEOUT_S`.

  All three go into `.env.example`.

## Layout

```text
speech/                         own pyproject, uv.lock, Dockerfile; Python 3.12
  src/speech/
    domain/audio_limits.py      size, duration and content-type rules, pure
    usecase/transcribe.py       Transcribe use case; ports Recognizer, AudioDecoder
    adapter/gigaam_model.py     loads GigaAM once at startup (torch or ONNX, per V0)
    adapter/ffmpeg_decoder.py   bytes → 16 kHz mono samples
    controller/http.py          FastAPI routes and schemas of the contract above
    main.py                     composition root, lifespan loads and frees the model
    prepare.py                  one-shot weight download into the volume (like app.prepare_encoder)
  tests/                        unit tests with fakes; one marked test against real weights
backend/src/app/
  domain/spoken_query.py        clean_transcript: trims, lowercases, drops final punctuation
  usecase/interface/speech.py   SpeechRecognizer port, SpeechStatus and Transcript dataclasses
  usecase/transcribe_query.py   validates limits, calls the port, cleans, measures latency
  adapter/speech/gigaam_http.py httpx client for the speech service; maps its errors to port errors
  adapter/speech/unavailable.py implementation for SPEECH_RECOGNIZER=none
  controller/speech/            router.py, schema.py
frontend/src/features/voice-input/
  voice-button/                 microphone button and its states
  use-voice-recorder.ts         getUserMedia, MediaRecorder, 15 s cap, cancel
  voice-input.queries.ts        status query and transcription mutation via shared/api
```

The `speech` service follows the same layers as the backend, scaled down: domain and use case
import neither FastAPI nor gigaam; the adapters own those imports. The microphone reaches the
search box through a new optional `endSlot` prop on `SearchCombobox` (a `ReactNode` rendered next to
the submit button). The page wires `features/voice-input` into `features/catalog-search` through
props, because sibling features must not import each other.

## Execution rules

- Branch `feat/voice-input` from the current `feat/smart-search`, worktrees per stream
  (`../needle-voice-speech`, `../needle-voice-app`). The plan v4 agent keeps working in the main tree.
  Voice touches its shared files only additively and rebases before merge:
  - `main.py`;
  - `settings.py`;
  - `usecase/interface/__init__.py`;
  - `controller/router.py`;
  - `docs/api.md`;
  - `docker-compose.yml`;
  - `.env.example`;
  - `frontend/nginx.conf`.
- Stream A owns `speech/` and the `speech` service in Compose. Stream B owns everything under
  `backend/` and `frontend/` listed above. Contracts change only through the orchestrator.
- The search pipeline (`usecase/online_search.py`, `domain/intent.py` and the rest of the search) is
  not touched. A voice query is an ordinary `POST /api/v1/search` call from the frontend.
- Tests first for every rule:
  - limits;
  - cleanup;
  - error mapping;
  - unavailable state;
  - recorder states.
- Test doubles live only in `tests/`. No canned transcripts in `src/`.
- Rules from `backend/AGENTS.md` and `frontend/AGENTS.md` apply in full:
  - mypy strict, ruff;
  - 250-line files, no comments;
  - RU/EN dictionaries;
  - motion tokens;
  - own controls;
  - 375/1440 px, both themes.
- Every number (WER, latency, RAM) goes to `docs/evidence.md` with method, sample, date and machine.
- Commits follow the repository rules: Conventional Commits, English, lowercase subject ≤ 72
  characters, subject only. Scopes: `ml` for `speech/`, `backend`, `frontend`, `infra`.
- At most two subagents at a time; remove each worktree right after merge.

## Steps

### V0. Spike and measurement (stream A, before any product code)

Problem: the facts in "Not stated there" decide the image and the model.

Do:
- install `gigaam` pinned to a commit SHA in a throwaway venv;
- record the weight size, download location and weight licence;
- the voice set:
  - the user records 30 spoken queries from `benchmarks/eval-set-v1.json` and the task-phrasing set
    on a laptop microphone, `webm/opus` from the browser;
  - prepare the list and a one-page recording guide for the user;
  - until the recordings exist, generate a smoke set with macOS `say -v Milena`, labelled synthetic;
- measure, for `v4_ctc` and `v4_rnnt`, `e2e` and `raw`, torch CPU and ONNX:
  - WER and CER against the reference text;
  - exact match after `clean_transcript`;
  - decode p50 and p95 for a 4 s clip with 2 threads;
  - peak RSS;
  - cold start;
- find the length limit of `transcribe`.

Write the results to `work/research/voice-gigaam.md`: a table and the chosen model, head and
runtime with the reason. Rule for the choice: decode p95 under 1.5 s at 2 threads on the stand
machine, then the lowest WER. If ONNX runs without torch, prefer it for the image size.

Done: the memo exists. The choice is filled into D5 of this plan by the orchestrator.

### V1. Speech service (stream A)

- Tests first:
  - `audio_limits` (size, duration, content type);
  - `Transcribe` with a fake recognizer and decoder;
  - the HTTP contract with FastAPI `TestClient` and fakes;
  - one test marked `model` that transcribes a fixture clip with real weights.
- `prepare.py` downloads the weights into the volume `speech-models`. The service runs with
  `HF_HUB_OFFLINE=1` or an equivalent offline flag and fails at startup with a clear message when
  the weights are missing.
- The Dockerfile has python 3.12-slim, ffmpeg and CPU-only wheels; it installs strictly from
  `uv.lock`.
- Compose:
  - `speech-prepare` (one-shot) and `speech`, both under `profiles: ["voice"]`;
  - port bound to `127.0.0.1` only;
  - healthcheck on `/v1/health`;
  - `restart: unless-stopped`;
  - `SPEECH_THREADS` default 2;
  - memory limit from the V0 RSS plus 30 %.
- The model loads once in the lifespan. Requests are serialized with a semaphore of 1, so the
  CPU is not oversubscribed next to the backend.

Stand check: `docker compose --profile voice up -d --wait speech`, then a `curl` with a fixture clip
returns the text. `docker compose up` without the profile does not start `speech`.

### V2. Backend port, use case and endpoint (stream B, parallel to V1)

- Tests first:
  - `clean_transcript` cases: «Касперский.», «Астра Линукс, Воронеж?», «  », digits kept;
  - `TranscribeQuery` with a fake port: limits, `no_speech`, timeout mapping, latency field;
  - the `gigaam_http` adapter against an `httpx.MockTransport` that implements the contract
    above, error codes included;
  - the controller with the fake use case: multipart, 1 MB, error envelope;
  - `/status` for `none` and for an unreachable service;
  - the import-contract test stays green.
- Wire in `main.py`: build the recognizer from `Settings`, close its client at shutdown.
- `docs/api.md`: both endpoints and the error codes.
- `frontend/nginx.conf` and `deploy/local-https.conf`: `client_max_body_size 2m` on `/api/v1/speech/`.

### V3. Microphone in the search box (stream B, after V2's OpenAPI is generated)

- `npm run api:types`, then the feature `voice-input`. States:
  - `hidden`: status unavailable, no `MediaRecorder`, or not a secure context;
  - `idle`;
  - `asking`: the permission prompt is open;
  - `recording`: timer, input level drawn with transform/opacity only, stop on click, Escape cancels,
    auto-stop at 15 s;
  - `transcribing`: the button is pending with `aria-busy`;
  - `error`: permission denied, `no_speech` and the other API codes, by key `errors:api.<code>`.
- On success the transcript replaces the input text and `onSearch` runs. Focus returns to the input,
  so the buyer can correct the text and search again.
- Accessibility:
  - `aria-pressed` while recording;
  - an `aria-live` polite announcement of the start, the end and the recognized text;
  - Space and Enter toggle;
  - visible focus;
  - reduced motion follows the motion rules.
- The shared search form gets the button through `endSlot`. It is mounted in the header on the
  landing, catalog, and results views. The owner confirmed this placement on 28.11.2026.
- Tests:
  - Vitest for the recorder hook with a fake `MediaRecorder` in `tests/`;
  - the button states;
  - dictionary key parity;
  - one Playwright e2e with Chromium's fake media device (`--use-fake-device-for-media-stream`,
    `--use-file-for-fake-audio-capture` with a wav fixture) against the stand with the profile on;
  - axe checks.
- `npm run verify` green. Screenshots at 375 and 1440 px, light and dark, RU and EN, in every state.

### V4. Evaluation on the stand (stream A after V1, or whoever finishes first)

On 28.11.2026 the owner waived the run on microphone recordings. The published Milena run remains
the evidence for recognition quality and latency.

- Freeze the method in `docs/validation-plan.md` before the run:
  - the set is the 30 human recordings from V0 (the synthetic set is reported apart);
  - metrics:
    - WER and CER;
    - exact match of the cleaned transcript;
    - search equivalence: the voice query's first family and the typed query's first family are
      the same, through `POST /api/v1/evaluation/search` so the journal is not written;
    - end-to-end latency p50 and p95 from the end of recording to the transcript;
    - RAM of `speech`.
- Run and publish in `docs/evidence.md`, failures included. List the misheard brand names: they
  become alias candidates for the search track, not voice-side hacks.

### V5. Documentation and limits

- `docs/limitations.md`:
  - audio is not stored;
  - recordings are capped at 15 s;
  - no streaming yet;
  - the microphone needs a secure context (localhost or HTTPS), so a public stand must be HTTPS;
  - the weights licence from V0.
- `docs/design-decisions.md`: D1–D7 in short.
- README: how to turn it on (`--profile voice`, `SPEECH_RECOGNIZER=gigaam`) and what the stand does
  without it.
- `docs/evidence.md` cost note for the economics track: CPU time per query, RAM, 0 ₽ per call.

### V6. Optional: streaming partial text

Only after V4, and only if the end-to-end p95 exceeds 2 s or the user asks for it. The design:
- a WebSocket `/api/v1/speech/stream` proxied by the backend to a streaming GigaAM-v4 endpoint in
  `speech`;
- partial text shown in the input while the buyer speaks.

This needs its own contract review before work starts.

## Done

- `docker compose up` without the profile:
  - the stand behaves exactly as before;
  - `/api/v1/speech/status` says unavailable;
  - no microphone is shown.
- With `--profile voice` and `SPEECH_RECOGNIZER=gigaam`, a spoken «касперский для бизнеса» fills
  the shared header search box and gives the same result as the typed query. Verify on the landing,
  catalog, and results views at 375 and 1440 px.
- All checks green:
  - `speech` unit tests;
  - backend ruff, mypy and unit tests;
  - frontend `npm run verify`;
  - the voice e2e.
- `docs/evidence.md` holds the V4 numbers with method and sample. `work/research/voice-gigaam.md`
  holds the V0 measurements.

## Agent prompts

### Stream A: speech service

```text
Goal: implement steps V0, V1 and V4 of work/plan-voice.md in the needle repository.

Read first: AGENTS.md, backend/AGENTS.md and backend/ARCHITECTURE.md (the speech service mirrors
these layers), context/SESSION.md, then work/plan-voice.md in full. The contracts section is fixed;
if reality forces a change, stop and write the proposed change to work/research/voice-gigaam.md
instead of changing it yourself.

Work on branch feat/voice-input in the worktree ../needle-voice-speech. You own speech/ and the
speech and speech-prepare services in docker-compose.yml. Do not touch backend/ or frontend/ and do
not touch the search pipeline. Another agent works on plan v4 in the main tree: do not restart its
backend, use --no-deps and the voice profile only.

V0 comes first and ends with work/research/voice-gigaam.md: the measurement table, the chosen model,
head and runtime, and the reason. Prepare the 30-query recording list and the recording guide for
the user; until the human recordings exist use the macOS say smoke set and label it synthetic. Then
V1 with tests first, then V4 once the backend endpoint from stream B is merged.

Rules: tests before code for every rule; no comments in code; files under 250 lines; mypy strict
and ruff; dependencies pinned in uv.lock and gigaam pinned to a commit SHA; audio is never written
except to a temporary file deleted in finally; every number goes to docs/evidence.md with method,
sample, date and machine, bad results included. Commits: Conventional Commits, English, lowercase
subject up to 72 characters, subject only, scope ml or infra. At most two subagents at a time.
Before stopping, update context/SESSION.md with branch, SHA, what is done, next steps and failed
checks. Report which checks actually ran.
```

### Stream B: backend and frontend

```text
Goal: implement steps V2, V3 and V5 of work/plan-voice.md in the needle repository.

Read first: AGENTS.md, backend/AGENTS.md, backend/ARCHITECTURE.md, backend/API.md,
backend/TESTING.md, frontend/AGENTS.md, context/SESSION.md, then work/plan-voice.md in full. The
contracts section is fixed; build the backend adapter against it with httpx.MockTransport, so you do
not wait for the speech service. If a contract must change, stop and ask the orchestrator.

Work on branch feat/voice-input in the worktree ../needle-voice-app. You own the backend and
frontend files listed under Layout, plus additive edits to main.py, settings.py,
usecase/interface/__init__.py, controller/router.py, docs/api.md, .env.example, frontend/nginx.conf
and deploy/local-https.conf. The plan v4 agent edits some of the same shared files: keep your edits
additive and rebase before merging. Do not touch the search pipeline; a voice query is an ordinary
POST /api/v1/search from the frontend.

Order: V2 with tests first (clean_transcript, TranscribeQuery, gigaam_http adapter, controller,
status), then generate API types and build V3 (feature voice-input, endSlot on SearchCombobox, shared
header search form), then V5 docs. The stand must start and behave exactly as before with
SPEECH_RECOGNIZER=none: no microphone, status unavailable.

Rules: tests before code; test doubles only in tests/; no canned transcripts in src/; all UI text in
RU and EN dictionaries; motion only through tokens and shared/motion; own controls only; check 375 and
1440 px, both themes, both languages, every recorder state, and attach the screenshots to the
report. Checks: backend ruff, mypy and unit tests; frontend npm run verify; the Playwright voice e2e
with Chromium's fake audio device. Commits: Conventional Commits, English, lowercase subject up to
72 characters, subject only, scopes backend, frontend, infra. At most two subagents at a time.
Before stopping, update context/SESSION.md with branch, SHA, what is done, next steps and failed
checks. Report which checks actually ran.
```

## Order of work

V0 and V2 start together. V1 follows V0. V3 follows V2. V4 needs V1 and V2 merged and the human
recordings. V5 is last. After each stream reports, the orchestrator reviews it against this plan
before merging into `feat/smart-search`.

<sub>[Work](README.md) · [Plan v4](plan-v4.md) · [Audit 28.11](audits/2026-11-28-criteria.md)</sub>
