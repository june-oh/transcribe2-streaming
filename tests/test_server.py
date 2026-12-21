import io
import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf

from transcribe2_streaming import server


def test_wav_without_ffmpeg(monkeypatch):
    monkeypatch.setenv("PATH", "")
    data = io.BytesIO()
    sf.write(data, np.ones((1600, 2)) * 0.25, 16000, format="WAV")
    result = server.load_audio(data.getvalue(), "wrong.m4a")
    assert result.shape == (1600,) and result.dtype == np.float32
    assert np.allclose(result, 0.25)


def test_missing_decoder(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(server.HttpError, match="FFmpeg") as error:
        server.load_audio(b"invalid", None)
    assert error.value.status == 400


@pytest.mark.parametrize("ext", ["m4a", "webm"])
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="optional FFmpeg")
def test_mobile(ext, tmp_path):
    path = tmp_path / ("sample." + ext)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1",
                    "-ac", "2", "-ar", "48000", str(path)], check=True)
    result = server.load_audio(path.read_bytes(), "upload.bin")
    assert 15500 <= len(result) <= 16500 and result.ndim == 1
    assert np.isfinite(result).all() and np.max(result) > 0.01


def test_timeout_removes_audio(monkeypatch, tmp_path):
    monkeypatch.setattr(server.tempfile, "tempdir", str(tmp_path))

    def timeout(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 30)

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(server.HttpError, match="FFmpeg"):
        server.load_audio(b"bad", "bad.bin")
    assert not list(tmp_path.iterdir())
