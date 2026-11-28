from hashlib import sha256
from pathlib import Path

import pytest

from speech.adapter.gigaam_weights import Checkpoint, prepare_weights, require_weights


def test_missing_weights_name_the_preparation_service(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match=r"v4_ctc[.]ckpt.*speech-prepare"):
        require_weights(tmp_path)


def test_corrupt_weights_are_rejected_before_model_load(tmp_path: Path) -> None:
    checkpoint = Checkpoint("model.ckpt", "https://example.invalid/weights", 5, "bad digest")
    (tmp_path / checkpoint.filename).write_bytes(b"wrong")

    with pytest.raises(RuntimeError, match=r"model[.]ckpt.*speech-prepare"):
        require_weights(tmp_path, checkpoint)


def test_prepare_downloads_verified_weights_and_can_run_offline_again(tmp_path: Path) -> None:
    original = tmp_path / "source.ckpt"
    original.write_bytes(b"weights")
    checkpoint = Checkpoint("model.ckpt", original.as_uri(), 7, sha256(b"weights").hexdigest())
    directory = tmp_path / "models"

    installed = prepare_weights(directory, checkpoint)
    original.unlink()

    assert installed.read_bytes() == b"weights"
    assert prepare_weights(directory, checkpoint) == installed
    assert list(directory.iterdir()) == [installed]


def test_prepare_failure_does_not_replace_cached_weights_or_leave_a_partial_file(
    tmp_path: Path,
) -> None:
    original = tmp_path / "source.ckpt"
    original.write_bytes(b"bad payload")
    checkpoint = Checkpoint("model.ckpt", original.as_uri(), 7, sha256(b"weights").hexdigest())
    directory = tmp_path / "models"
    directory.mkdir()
    installed = directory / checkpoint.filename
    installed.write_bytes(b"old")

    with pytest.raises(RuntimeError, match="checkpoint"):
        prepare_weights(directory, checkpoint)

    assert installed.read_bytes() == b"old"
    assert list(directory.iterdir()) == [installed]
