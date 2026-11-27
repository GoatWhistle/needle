# GigaAM-v4 · V0 CPU spike

28 November 2026, MSK. [Voice implementation plan](../plan-voice.md).

## Pinned upstream and assets

- GigaAM-v4 is available from the public `gigaam_v4` branch at `fc30525741be9c11e4d014814a2df3113730da19`. The default branch resolved to `e9bbf2e773eedd217c6f0d3b89b9728c41332b7d` during the check and still described v3. Use a Git commit rather than installing the default branch or an unpinned package. [Pinned source](https://github.com/salute-developers/GigaAM/tree/fc30525741be9c11e4d014814a2df3113730da19) · [Default branch at time of check](https://github.com/salute-developers/GigaAM/tree/e9bbf2e773eedd217c6f0d3b89b9728c41332b7d)
- `v4_ctc` and `v4_rnnt` both have `e2e` and `raw` heads. `model.transcribe(path)[head].text` extracts the text. The short-form API caps decoded audio at 480,000 samples at 16 kHz (30 seconds inclusive). The product limit of 15 seconds fits. [Transcription implementation](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/model.py#L493-L511) · [Length check](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/model.py#L88-L99) · [Sample rate](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/preprocess.py#L5-L12)
- The upstream ONNX helper imports `torch` and constructs the torch-based log-mel feature extractor. The package entry point imports `torch` as well. The `torch` extra controls installation of dependencies, while the documented ONNX inference path still requires them. Keep PyTorch and TorchAudio in either candidate runtime. A torch-free ONNX implementation would require its own frontend and decoder with parity checks and is outside this spike. [Package metadata](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/pyproject.toml) · [ONNX imports](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/onnx_utils.py#L7-L22) · [Feature extractor](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/preprocess.py#L53-L80)
- The publisher distributes model weights under MIT on Hugging Face. The Python loader fetches its separate checkpoint format from the publisher CDN and defaults to `~/.cache/gigaam`. `HF_HUB_OFFLINE` does not control the Python loader’s CDN access. The service needs to validate prepared local assets before invoking the loader. [Weights license](https://huggingface.co/ai-sage/GigaAM-v4/blob/180301a192bb45bc2b2ca122e0d4aab24ffe7a96/LICENSE) · [CTC weight card](https://huggingface.co/ai-sage/GigaAM-v4/tree/5b81216afa29c8b5a1a3e64c424c8416e18c1e5b) · [RNNT weight card](https://huggingface.co/ai-sage/GigaAM-v4/tree/9fe3ebf50c9e0cce5eed60d546938632238b6a96) · [Python loader](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/__init__.py#L28-L63)

| Official CDN file | Downloaded bytes on 28 Nov | SHA-256 |
| --- | ---: | --- |
| [CTC checkpoint](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_ctc.ckpt) | 472,398,109 | `ba841f31bfbaaadb0bf6501549e6875d5881b77285ba68e1479b381e74d32ba3` |
| [RNNT checkpoint](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_rnnt.ckpt) | 486,368,170 | `3b44d3f09af3619e5a36efa86debc2807158e077457d41f683b9155ca7bd5f19` |
| [RNNT e2e tokenizer](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_rnnt_e2e_tokenizer.model) | 14,686 | `f547bcb38e071694ef1ddb25d9d40c86b4ab88cd0b16ab9fd52f27dd52c48e39` |
| [RNNT raw tokenizer](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_rnnt_raw_tokenizer.model) | 15,374 | `dcbe2598d1b374065091832970593a06065d498a43fbb1787de73e180d0556bc` |

Both checkpoint MD5s also matched the pinned loader's checksums. The separate torch-free virtual environment installed pinned GigaAM and its core dependencies. Importing `gigaam.onnx_utils` failed with `ModuleNotFoundError: No module named 'torch'` in the installed package. Both ONNX benchmarks below ran with torch installed.

## Frozen smoke protocol

- The set contains 30 fixed phrases, including all ten organizer queries, six additional legacy variants and 14 task phrases. Russian readings of selected brands, numerals and acronyms are recorded separately from the original typed queries. The dataset drives the browser recorder and the synthetic smoke. [Recording guide](voice-recording-guide.md) · [Fixed query IDs and references](voice-recording-queries.json)
- Generate the spoken queries with macOS `say -v Milena -r 170`, convert to 16-bit mono 16 kHz WAV and read the same decoded samples into PyTorch and ONNX. The sample represents one synthetic voice. The human microphone assessment belongs to V4.
- Use the `spoken_query` field as the reference. Compute pooled word and character edit distances, divide by the corresponding total reference lengths and report the denominators. For these distances lowercase and extract Unicode alphanumeric runs, then join words with one space for CER. For exact match use the same rule as the backend at `66f2869`: trim, lowercase and remove trailing Unicode punctuation and whitespace. Keep internal punctuation, spellings, digits and spacing in exact match.
- Use one repeated 4.000-second clip from `q28` («касперский для бизнеса»), with silence appended. Exclude audio decoding from runtime timing. Run five warm-ups and 30 measured inferences per model and runtime at two intra-op threads, one inter-op thread, and use median and nearest-rank p95. Upstream batch calls decode both heads through the same encoder pass, so these timings apply to both returned heads. Measure the processing from decoded samples through both texts. Record peak process RSS and cold weights-ready time from a fresh process with local weights. Run candidates sequentially on the stand machine.
- Advance a candidate only when its decode p95 is below 1.5 seconds, then use its lower-WER head. The documented ONNX runtime shares the torch dependency, so image size does not give it priority.

## Storefront placement discrepancy

V3 and its acceptance checklist assume two search boxes. Storefront commit `715de48` consolidated them. From the voice base `84c7410`, `SearchPage` constructs one `SearchForm` and portals it into the slot in `AppHeader`. The catalog and results reuse that portal. The design document specifies one header search field at every width. [Search page](../../frontend/src/pages/search/search-page.tsx#L67-L81) · [Header slot](../../frontend/src/app/app-header/app-header.tsx#L47) · [Storefront design](../../frontend/DESIGN.md#L67)

The owner approved the existing shared search box on 28 November 2026. V3 puts the microphone in the shared form using `endSlot`. Acceptance covers the landing page, catalog, and results at both widths.

## Results

**D5 selection: `v4_ctc`, `raw`, PyTorch CPU.** All four runtimes cleared the 1.5 s p95 gate. Both raw heads tied for lowest WER. CTC had lower CER and a smaller checkpoint. RNNT raw matched more whole phrases. CTC PyTorch used less peak RSS than the exported ONNX alternative and avoids preparing a 951,909,902-byte graph. Cap the speech container at 2,073 MiB, the rounded-up value of 1,594.125 MiB peak process RSS plus 30%.

Quality uses 30 Milena clips, 111 words and 720 characters, on the stand machine on 28 November 2026. The two runtimes produced identical results across all 30 clips for each model and head. These are synthetic utterances. The reference spellings for numeric phrases follow how they were spoken, so a head that renders a number as digits incurs edit distance.

| Model | Head | WER | CER | Exact cleaned |
| --- | --- | ---: | ---: | ---: |
| CTC | e2e | 49/111 (44.14%) | 158/720 (21.94%) | 11/30 |
| **CTC** | **raw** | **33/111 (29.73%)** | **69/720 (9.58%)** | **12/30** |
| RNNT | e2e | 47/111 (42.34%) | 173/720 (24.03%) | 11/30 |
| RNNT | raw | 33/111 (29.73%) | 92/720 (12.78%) | 15/30 |

Runtime uses Docker 29.0.1, Linux 6.12.54 aarch64 and CPython 3.12.15 on an Apple M4 Pro with 24 GiB host RAM and 7.65 GiB assigned to Docker. The ASR processes had a two-CPU quota, no network and two inference threads. Runtime builds used PyTorch 2.8.0+cpu, TorchAudio 2.8.0, ONNX Runtime 1.23.2 and FFmpeg 7.1.5. Cold start is one sample per candidate and includes Python imports and readying the local model. OS caches were warm across the sequence. RSS is the process high-water mark through model load, the timed clip, the 30 quality clips and the silence probes. The existing stand ran alongside the spike.

| Model | Runtime | Decode p50, ms | Decode p95, ms | Cold start, s | Peak RSS, MiB | Raw observations |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **CTC** | **PyTorch CPU** | **251.9** | **290.8** | **3.701** | **1,594.1** | [JSON](voice-gigaam-v0/v4_ctc-torch.json) |
| CTC | ONNX CPU | 187.8 | 198.6 | 3.734 | 1,678.1 | [JSON](voice-gigaam-v0/v4_ctc-onnx.json) |
| RNNT | PyTorch CPU | 276.8 | 320.5 | 3.017 | 1,621.5 | [JSON](voice-gigaam-v0/v4_rnnt-torch.json) |
| RNNT | ONNX CPU | 200.1 | 225.1 | 4.162 | 1,678.6 | [JSON](voice-gigaam-v0/v4_rnnt-onnx.json) |

- All four candidates recognized «касперский для бизнеса» on both heads. CTC sometimes invented a character on a digital-silence clip. The raw head said «д» at one second and was empty at four and 15 seconds. RNNT returned empty on both heads at all three lengths. V1 should bypass inference for all-zero decoded PCM and treat punctuation-only model output as empty. Performance on silent microphone recordings with nonzero background noise remains unknown.
- The macOS boundary check ran the real `transcribe` method for each model using 16 kHz mono WAV files with 480,000 and 480,001 samples. Both accepted the first and rejected the second. The service's stricter 240,000-sample limit remains in effect.
- TorchAudio 2.8.0 needed `libgomp1` on the slim Linux image. The first V0 build tried pairing Torch 2.15.0 with absent TorchAudio 2.15.0. The matched 2.8.0 wheels are published for the supported Linux architectures. [Torch CPU index](https://download.pytorch.org/whl/cpu/torch/) · [TorchAudio CPU index](https://download.pytorch.org/whl/cpu/torchaudio/)

## Reproduce the spike

Run from the repository root on the Mac with Milena installed. The speech samples stay in a temporary directory. The JSON output includes the individual predictions, timing samples, and silence probes.

```sh
spike=$(mktemp -d)
trap 'rm -rf "$spike"' EXIT
mkdir -p "$spike/assets" "$spike/build/source" "$spike/results"
python3 work/research/voice-gigaam-synthesize.py \
  work/research/voice-recording-queries.json "$spike/samples"

git clone --single-branch --branch gigaam_v4 \
  https://github.com/salute-developers/GigaAM.git "$spike/upstream"
git -C "$spike/upstream" archive fc30525741be9c11e4d014814a2df3113730da19 \
  | tar -x -C "$spike/build/source"
for file in v4_ctc.ckpt v4_rnnt.ckpt v4_rnnt_e2e_tokenizer.model v4_rnnt_raw_tokenizer.model; do
  curl -fSL "https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/$file" -o "$spike/assets/$file"
done
```

Build this disposable image using the already built stand backend as its base. The original `needle-backend:latest` resolved to digest `sha256:fcd466a04d678689bc1b74052484571ce584bc2c01daaf31edebcdad5d6fa987`. Use the following for `$spike/build/Dockerfile`.

```dockerfile
FROM ghcr.io/astral-sh/uv:0.11.33 AS uv
FROM needle-backend:latest
COPY --from=uv /uv /usr/local/bin/uv
COPY source /tmp/gigaam-pinned
USER root
ENV UV_HTTP_TIMEOUT=180
RUN uv pip install --python /opt/venv/bin/python --index https://download.pytorch.org/whl/cpu \
    'torch==2.8.0+cpu' 'torchaudio==2.8.0'
RUN uv pip install --python /opt/venv/bin/python /tmp/gigaam-pinned
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ffmpeg \
    && rm -rf /var/lib/apt/lists/*
USER app
```

```sh
docker build -t needle-voice-v0:spike "$spike/build"
for model in v4_ctc v4_rnnt; do
  for runtime in torch export onnx; do
    docker run --rm --network none --cpus=2 --user 0 \
      -e OMP_NUM_THREADS=2 -e OPENBLAS_NUM_THREADS=2 -e MKL_NUM_THREADS=2 \
      --mount "type=bind,source=$spike/assets,target=/assets" \
      --mount "type=bind,source=$spike/samples,target=/samples,readonly" \
      --mount "type=bind,source=$PWD/work/research,target=/spike,readonly" \
      --entrypoint python needle-voice-v0:spike \
      -c 'import os, sys, time; os.environ["VOICE_BENCH_STARTED"]=str(time.perf_counter()); os.execv(sys.executable,[sys.executable,*sys.argv[1:]])' \
      /spike/voice-gigaam-bench.py "$runtime" "$model" /assets /samples \
      > "$spike/results/$model-$runtime.json"
  done
done
```
