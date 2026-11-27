from app.usecase.interface.speech import SpeechStatus, SpeechUnavailable, Transcript


class UnavailableSpeechRecognizer:
    async def status(self) -> SpeechStatus:
        return SpeechStatus(available=False, model=None)

    async def transcribe(self, audio: bytes, content_type: str) -> Transcript:
        raise SpeechUnavailable()

    async def aclose(self) -> None:
        pass
