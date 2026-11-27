from pydantic import BaseModel, ConfigDict

AUDIO_MULTIPART = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["audio"],
                    "properties": {"audio": {"type": "string", "format": "binary"}},
                }
            }
        },
    }
}


class SpeechStatusResponse(BaseModel):
    available: bool
    model: str | None
    max_seconds: int


class TranscribedQueryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    text: str
    raw_text: str
    duration_ms: int
    latency_ms: int
    model: str
