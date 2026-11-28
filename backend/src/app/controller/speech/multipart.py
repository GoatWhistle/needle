from collections.abc import AsyncGenerator

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.domain.spoken_query import MAX_AUDIO_BYTES
from app.usecase.interface.speech import AudioTooLarge

MAX_MULTIPART_BYTES = 2 * MAX_AUDIO_BYTES


class InMemoryMultipart(MultiPartParser):
    spool_max_size = MAX_MULTIPART_BYTES


async def read_audio(request: Request) -> tuple[bytes, str]:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "multipart/form-data":
        raise _invalid_audio_field()

    try:
        form = await InMemoryMultipart(
            request.headers, _bounded_body(request), max_files=1, max_fields=0
        ).parse()
    except MultiPartException as exc:
        raise _invalid_audio_field() from exc
    try:
        audio = form.get("audio")
        if not isinstance(audio, UploadFile):
            raise _invalid_audio_field()
        if audio.size is not None and audio.size > MAX_AUDIO_BYTES:
            raise AudioTooLarge()
        return await audio.read(MAX_AUDIO_BYTES + 1), audio.content_type or ""
    finally:
        await form.close()


async def _bounded_body(request: Request) -> AsyncGenerator[bytes, None]:
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_MULTIPART_BYTES:
            raise AudioTooLarge()
        yield chunk


def _invalid_audio_field() -> RequestValidationError:
    return RequestValidationError([{"loc": ("body", "audio")}])
