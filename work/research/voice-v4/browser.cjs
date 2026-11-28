const { execFileSync } = require("node:child_process");
const { existsSync, mkdtempSync, readFileSync, rmSync, unlinkSync, writeFileSync } = require("node:fs");
const { tmpdir } = require("node:os");
const { join, resolve } = require("node:path");
const { parseArgs } = require("node:util");
const { chromium } = require("playwright");

const manifest = resolve(__dirname, "../voice-recording-queries.json");
const fixture = resolve(__dirname, "../../../speech/tests/fixtures/kaspersky-milena.wav");
const demo = "касперский для бизнеса";
const repeats = 30;
const warmups = 3;

function recordingMs(wav) {
  const output = execFileSync(
    "ffprobe",
    ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
    { encoding: "utf8", timeout: 10_000 },
  );
  const duration = Number(output.trim());
  if (!Number.isFinite(duration) || duration <= 0 || duration >= 15) {
    throw new Error(`Invalid WAV duration for ${wav}`);
  }
  return Math.min(14_950, Math.ceil(duration * 1000) + 200);
}

async function browserFor(wav, run) {
  const browser = await chromium.launch({
    args: [
      "--use-fake-device-for-media-stream",
      "--use-fake-ui-for-media-stream",
      `--use-file-for-fake-audio-capture=${wav}%noloop`,
    ],
  });
  try {
    return await run(browser, recordingMs(wav));
  } finally {
    await browser.close();
  }
}

async function record(browser, origin, duration, id) {
  const context = await browser.newContext({ permissions: ["microphone"] });
  try {
    const page = await context.newPage();
    const harness = `${origin}/__needle_voice_v4__`;
    await page.route(harness, (route) =>
      route.fulfill({ status: 200, contentType: "text/html", body: "<!doctype html>" }),
    );
    await page.goto(harness);
    const result = await page.evaluate(async (captureMs) => {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
      });
      try {
        const mimeType = "audio/webm;codecs=opus";
        const recorder = new MediaRecorder(stream, { mimeType });
        const parts = [];
        recorder.addEventListener("dataavailable", (event) => parts.push(event.data));
        const stopped = new Promise((resolve, reject) => {
          recorder.addEventListener("stop", resolve, { once: true });
          recorder.addEventListener("error", reject, { once: true });
        });
        recorder.start();
        await new Promise((resolve) => setTimeout(resolve, captureMs));
        const started = performance.now();
        recorder.stop();
        await stopped;
        const form = new FormData();
        form.append("audio", new Blob(parts, { type: mimeType }), "recording.webm");
        let response;
        try {
          response = await fetch("/api/v1/speech/transcriptions", {
            method: "POST",
            body: form,
            redirect: "error",
            signal: AbortSignal.timeout(15_000),
          });
          const body = await response.json();
          return {
            status: response.status,
            code: body.code ?? null,
            text: body.text ?? null,
            elapsed_ms: performance.now() - started,
          };
        } catch (error) {
          return {
            status: response?.status ?? null,
            code: response ? "invalid_json_response" : error.name,
            text: null,
            elapsed_ms: performance.now() - started,
          };
        }
      } finally {
        stream.getTracks().forEach((track) => track.stop());
      }
    }, duration);
    return { id, chromium_version: browser.version(), ...result };
  } finally {
    await context.close();
  }
}

async function useWarmup(recordAt) {
  for (let index = 0; index < warmups; index += 1) {
    const sample = await recordAt();
    if (sample.status !== 200 || sample.text !== demo) {
      throw new Error(`The synthetic microphone warmup failed: ${JSON.stringify(sample)}`);
    }
  }
}

function convert(source, destination) {
  execFileSync(
    "ffmpeg",
    [
      "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe", "-f", "matroska",
      "-i", source, "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
      destination,
    ],
    { timeout: 15_000 },
  );
}

async function humanRun(origin, folder, cases) {
  for (const { id } of cases) {
    if (!existsSync(join(folder, `${id}.webm`))) throw new Error(`Missing input ${id}.webm`);
  }
  await browserFor(fixture, (browser, duration) =>
    useWarmup(() => record(browser, origin, duration, "q28")),
  );
  const workspace = mkdtempSync(join(tmpdir(), "needle-voice-replay-"));
  try {
    const samples = [];
    for (const { id } of cases) {
      const wav = join(workspace, `${id}.wav`);
      try {
        convert(join(folder, `${id}.webm`), wav);
        const sample = await browserFor(wav, (browser, duration) =>
          record(browser, origin, duration, id),
        );
        samples.push(sample);
      } catch (error) {
        samples.push({ id, status: null, code: error.name, text: null, elapsed_ms: null });
      } finally {
        if (existsSync(wav)) unlinkSync(wav);
      }
    }
    return samples;
  } finally {
    rmSync(workspace, { recursive: true, force: true });
  }
}

async function syntheticRun(origin) {
  return browserFor(fixture, async (browser, duration) => {
    const recordAt = () => record(browser, origin, duration, "q28");
    await useWarmup(recordAt);
    const samples = [];
    for (let index = 0; index < repeats; index += 1) {
      samples.push(await recordAt());
    }
    return samples;
  });
}

function latency(samples) {
  const elapsed = samples
    .filter((sample) => sample.status === 200 && typeof sample.text === "string")
    .map((sample) => sample.elapsed_ms)
    .sort((left, right) => left - right);
  const count = elapsed.length;
  if (count === 0) return { n: 0, p50: null, p95: null };
  const midpoint = Math.floor(count / 2);
  const median = count % 2 ? elapsed[midpoint] : (elapsed[midpoint - 1] + elapsed[midpoint]) / 2;
  return { n: count, p50: median, p95: elapsed[Math.ceil(0.95 * count) - 1] };
}

async function main() {
  const { values } = parseArgs({
    options: {
      "base-url": { type: "string" },
      sample: { type: "string" },
      stand: { type: "string" },
      clips: { type: "string" },
      output: { type: "string" },
    },
  });
  const origin = new URL(values["base-url"]);
  if (origin.protocol !== "http:" || !["localhost", "127.0.0.1"].includes(origin.hostname)) {
    throw new Error("--base-url must be an HTTP loopback origin");
  }
  const { sample, clips, output, stand } = values;
  if (!["human", "synthetic"].includes(sample) || !["provisional", "canonical"].includes(stand)
      || !output || (sample === "human" && !clips)) {
    throw new Error("Use --sample human|synthetic --stand canonical|provisional --output FILE and --clips DIR for human recordings");
  }
  const timestamp = new Date().toISOString();
  const cases = JSON.parse(readFileSync(manifest, "utf8")).cases;
  const samples = sample === "human"
    ? await humanRun(origin.origin, resolve(clips), cases)
    : await syntheticRun(origin.origin);
  const result = {
    timestamp,
    sample,
    stand,
    browser: require("playwright/package.json").version,
    measured_ms: latency(samples),
    failed: samples.filter((row) => row.status !== 200 || typeof row.text !== "string").length,
    samples,
  };
  writeFileSync(output, JSON.stringify(result, null, 2) + "\n", { flag: "wx" });
  process.stdout.write(JSON.stringify({ measured_ms: result.measured_ms, failed: result.failed }) + "\n");
}

main().catch((error) => {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
});
