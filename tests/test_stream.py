"""Run with a real model: T2S_AUDIO=path/to/16k.wav pytest tests/ (downloads Nano on first use)."""
import os

import numpy as np
import pytest

from transcribe2_streaming import LATENCY, StreamingTranscriber

AUDIO = os.environ.get("T2S_AUDIO")


def test_latency_presets():
    assert LATENCY == {"low": 0.32, "balanced": 0.64, "accurate": 1.28}


@pytest.fixture(scope="module")
def asr():
    if not AUDIO:
        pytest.skip("set T2S_AUDIO to a speech file to run the model tests")
    return StreamingTranscriber("nano")


@pytest.fixture(scope="module")
def audio():
    import librosa
    return librosa.load(AUDIO, sr=16000)[0]


def test_committed_text_only_grows(asr, audio):
    updates = list(asr.stream(audio))
    assert updates[-1].is_final and updates[-1].text
    for prev, cur in zip(updates, updates[1:]):
        assert cur.text.startswith(prev.text)
        assert cur.text == prev.text + cur.new_text


def test_chunk_size_does_not_matter(asr, audio):
    a = asr.transcribe(audio)
    b = None
    for b in asr.stream(audio, chunk=0.37):
        pass
    assert a == b.text


def test_silence_gives_nothing(asr):
    assert asr.transcribe(np.zeros(16000 * 2, dtype=np.float32)) == ""


def test_finish_resets(asr, audio):
    first = asr.transcribe(audio)
    assert asr.text == ""
    assert asr.transcribe(audio) == first
