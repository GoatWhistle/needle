# GigaAM-v4 · V0 CPU spike

28 November 2026, MSK. [Voice implementation plan](../plan-voice.md).

## Pinned upstream and assets

- GigaAM-v4 is available from the public `gigaam_v4` branch at `fc30525741be9c11e4d014814a2df3113730da19`. The default branch resolved to `e9bbf2e773eedd217c6f0d3b89b9728c41332b7d` during the check and still described v3. Use a Git commit rather than installing the default branch or an unpinned package. [Pinned source](https://github.com/salute-developers/GigaAM/tree/fc30525741be9c11e4d014814a2df3113730da19) · [Default branch at time of check](https://github.com/salute-developers/GigaAM/tree/e9bbf2e773eedd217c6f0d3b89b9728c41332b7d)
- `v4_ctc` and `v4_rnnt` both have `e2e` and `raw` heads. `model.transcribe(path)[head].text` extracts the text. The short-form API caps decoded audio at 480,000 samples at 16 kHz (30 seconds inclusive). The product limit of 15 seconds fits. [Transcription implementation](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/model.py#L493-L511) · [Length check](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/model.py#L88-L99) · [Sample rate](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/preprocess.py#L5-L12)
- The upstream ONNX helper imports `torch` and constructs the torch-based log-mel feature extractor. The package entry point imports `torch` as well. The `torch` extra controls installation of dependencies, while the documented ONNX inference path still requires them. Keep PyTorch and TorchAudio in either candidate runtime. A torch-free ONNX implementation would require its own frontend and decoder with parity checks and is outside this spike. [Package metadata](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/pyproject.toml) · [ONNX imports](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/onnx_utils.py#L7-L22) · [Feature extractor](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/preprocess.py#L53-L80)
- The publisher distributes model weights under MIT on Hugging Face. The Python loader fetches its separate checkpoint format from the publisher CDN and defaults to `~/.cache/gigaam`. `HF_HUB_OFFLINE` does not control the Python loader’s CDN access. The service needs to validate prepared local assets before invoking the loader. [Weights license](https://huggingface.co/ai-sage/GigaAM-v4/blob/180301a192bb45bc2b2ca122e0d4aab24ffe7a96/LICENSE) · [CTC weight card](https://huggingface.co/ai-sage/GigaAM-v4/tree/5b81216afa29c8b5a1a3e64c424c8416e18c1e5b) · [RNNT weight card](https://huggingface.co/ai-sage/GigaAM-v4/tree/9fe3ebf50c9e0cce5eed60d546938632238b6a96) · [Python loader](https://github.com/salute-developers/GigaAM/blob/fc30525741be9c11e4d014814a2df3113730da19/gigaam/__init__.py#L28-L63)

| Official CDN file | Bytes, HTTP `Content-Length` on 28 Nov |
| --- | ---: |
| [CTC checkpoint](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_ctc.ckpt) | 472,398,109 |
| [RNNT checkpoint](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_rnnt.ckpt) | 486,368,170 |
| [RNNT e2e tokenizer](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_rnnt_e2e_tokenizer.model) | 14,686 |
| [RNNT raw tokenizer](https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_rnnt_raw_tokenizer.model) | 15,374 |

## Frozen smoke protocol

- The set contains 30 fixed phrases, including all ten organizer queries, six additional legacy variants and 14 task phrases. Russian readings of selected brands, numerals and acronyms are recorded separately from the original typed queries. The dataset drives the browser recorder and the synthetic smoke. [Recording guide](voice-recording-guide.md) · [Fixed query IDs and references](voice-recording-queries.json)
- Generate the spoken queries with macOS `say -v Milena`, convert to mono 16 kHz WAV and read the same decoded samples into PyTorch and ONNX. Keep the speech synthesis settings constant. The sample represents one synthetic voice. The human microphone assessment belongs to V4.
- Use the `spoken_query` field as the reference. Compute pooled word and character edit distances, divide by the corresponding total reference lengths and report the denominators. For these distances lowercase and extract Unicode alphanumeric runs, then join words with one space for CER. For exact match trim, lowercase, and remove trailing `. ! ? , ; : …` punctuation and surrounding spaces. Keep internal punctuation, spellings, digits and spacing in exact match.
- Use one repeated 4.000-second clip from `q28` («касперский для бизнеса»), with silence appended. Exclude audio decoding from runtime timing. Run five warm-ups and 30 measured inferences per model and runtime at two intra-op threads, one inter-op thread, and use median and nearest-rank p95. Upstream batch calls decode both heads through the same encoder pass, so these timings apply to both returned heads. Measure the processing from decoded samples through both texts. Record peak process RSS and cold weights-ready time from a fresh process with local weights. Run candidates sequentially on the stand machine.
- Advance a candidate only when its decode p95 is below 1.5 seconds, then use its lower-WER head. The documented ONNX runtime shares the torch dependency, so image size does not give it priority.

## Storefront placement discrepancy

V3 and its acceptance checklist assume two search boxes. Storefront commit `715de48` consolidated them. From the voice base `84c7410`, `SearchPage` constructs one `SearchForm` and portals it into the slot in `AppHeader`. The catalog and results reuse that portal. The design document specifies one header search field at every width. [Search page](../../frontend/src/pages/search/search-page.tsx#L67-L81) · [Header slot](../../frontend/src/app/app-header/app-header.tsx#L47) · [Storefront design](../../frontend/DESIGN.md#L67)

Proposed V3 change for approval: put the microphone in the shared form and verify it on the landing page, catalog, and results at both widths. The `endSlot` pattern and both speech APIs retain their planned contracts. If two visible boxes are required, the storefront needs a second page-level form and a design update. V3 placement is on hold pending the choice.

## Results

CPU measurements in progress.
