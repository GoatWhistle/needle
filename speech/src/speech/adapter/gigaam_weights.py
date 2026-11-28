from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

MODEL_NAME = "v4_ctc"
MODEL_HEAD = "raw"
DOWNLOAD_BLOCK_BYTES = 1024 * 1024


@dataclass(frozen=True, slots=True)
class Checkpoint:
    filename: str
    url: str
    size_bytes: int
    sha256: str


CHECKPOINT = Checkpoint(
    filename="v4_ctc.ckpt",
    url="https://cdn.chatwm.opensmodel.sberdevices.ru/GigaAM/v4_ctc.ckpt",
    size_bytes=472_398_109,
    sha256="ba841f31bfbaaadb0bf6501549e6875d5881b77285ba68e1479b381e74d32ba3",
)


def _valid_weights(path: Path, checkpoint: Checkpoint) -> bool:
    try:
        if path.stat().st_size != checkpoint.size_bytes:
            return False
        with path.open("rb") as source:
            return file_digest(source, "sha256").hexdigest() == checkpoint.sha256
    except OSError:
        return False


def require_weights(directory: Path, checkpoint: Checkpoint = CHECKPOINT) -> Path:
    path = directory / checkpoint.filename
    if not _valid_weights(path, checkpoint):
        raise RuntimeError(f"Missing or invalid GigaAM checkpoint at {path}. Run speech-prepare.")
    return path


def prepare_weights(directory: Path, checkpoint: Checkpoint = CHECKPOINT) -> Path:
    path = directory / checkpoint.filename
    if _valid_weights(path, checkpoint):
        return path
    directory.mkdir(parents=True, exist_ok=True)
    try:
        with TemporaryDirectory(dir=directory, prefix=f".{checkpoint.filename}-") as workspace:
            temporary = Path(workspace) / checkpoint.filename
            with temporary.open("wb") as output, urlopen(checkpoint.url, timeout=60) as response:
                remaining = checkpoint.size_bytes
                for block in iter(lambda: response.read(DOWNLOAD_BLOCK_BYTES), b""):
                    remaining -= len(block)
                    if remaining < 0:
                        raise RuntimeError("GigaAM checkpoint download exceeded the expected size")
                    output.write(block)
            if not _valid_weights(temporary, checkpoint):
                raise RuntimeError("GigaAM checkpoint download did not match the expected checksum")
            temporary.replace(path)
    except OSError as exc:
        raise RuntimeError(f"Cannot prepare the GigaAM checkpoint at {path}") from exc
    return path
