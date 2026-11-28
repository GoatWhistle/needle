from asyncio import TaskGroup
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from shutil import which

from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool

from speech.adapter.ffmpeg_decoder import FFmpegDecoder
from speech.adapter.gigaam_model import GigaAMRecognizer
from speech.adapter.gigaam_weights import MODEL_HEAD, MODEL_NAME, require_weights
from speech.controller.http import build_router
from speech.settings import model_directory, speech_threads
from speech.usecase.transcribe import AudioDecoder, Recognizer, Transcribe


def build_app(
    decoder: AudioDecoder,
    prepared_checkpoint: Callable[[], Path],
    load_recognizer: Callable[[Path], Recognizer],
) -> FastAPI:
    active: Transcribe | None = None

    async def load(checkpoint: Path) -> None:
        nonlocal active
        recognizer = await run_in_threadpool(load_recognizer, checkpoint)
        active = Transcribe(decoder, recognizer)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        nonlocal active
        checkpoint = await run_in_threadpool(prepared_checkpoint)
        try:
            async with TaskGroup() as tasks:
                tasks.create_task(load(checkpoint))
                yield
        finally:
            active = None

    app = FastAPI(lifespan=lifespan)
    app.include_router(build_router(lambda: active, MODEL_NAME, MODEL_HEAD))
    return app


def create_app() -> FastAPI:
    if which("ffmpeg") is None:
        raise RuntimeError("FFmpeg is required by the speech service")
    model_dir = model_directory()
    threads = speech_threads()
    return build_app(
        FFmpegDecoder(),
        lambda: require_weights(model_dir),
        lambda path: GigaAMRecognizer.from_checkpoint(path, threads),
    )
