"""Hugging Face Space: watch Cohere Transcribe 2 transcribe a recording as if it were a live stream.

The recording is fed to the streaming recognizer in 0.1 s chunks. Every update shows what a live listener
would see at that moment. Committed text is never revised, so the transcript only grows.

On ZeroGPU the whole recording is streamed inside one short GPU call, and the updates are then replayed at
the audio clock, so the GPU is not held while the page plays them back. On CPU the updates are shown as
they are computed.
"""
import time
from pathlib import Path

import gradio as gr
import librosa
import numpy as np
import torch

from transcribe2_streaming import LATENCY, StreamingTranscriber
from transcribe2_streaming.core import FRAME_S, SR

try:
    import spaces  # present on Hugging Face Spaces
    ZERO_GPU = True
except ImportError:
    ZERO_GPU = False

ON_GPU = ZERO_GPU or torch.cuda.is_available()
DEVICE = "cuda" if ON_GPU else "cpu"
MODELS = ["2b", "nano"] if ON_GPU else ["nano"]
MAX_SECONDS = 120 if ON_GPU else 60
LANGUAGES = {
    "Korean": "ko", "English": "en", "Japanese": "ja", "Chinese": "zh", "Vietnamese": "vi", "French": "fr",
    "German": "de", "Spanish": "es", "Italian": "it", "Portuguese": "pt", "Dutch": "nl", "Polish": "pl",
    "Greek": "el", "Arabic": "ar",
}
EXAMPLES = sorted(str(p) for p in Path(__file__).parent.glob("ko_*.mp3"))
EXAMPLE_LABELS = [  # opening words of each FLEURS sentence, in the order of EXAMPLES
    "달의 표면은 돌과 먼지로…", "일본의 핵 관련 정부 기관에 따르면…", "보고서는 행정부의 현재 이라크 정책에…",
]

# load every offered model once at startup; requests reuse the weights
LOADED = {m: StreamingTranscriber(m, device=DEVICE) for m in MODELS}


def prepare(model, language, latency):
    """Set this request's language and latency on a loaded transcriber (the same steps as its constructor)."""
    asr = LOADED[model]
    asr.language = language
    probe = asr.proc.apply_transcription_request([np.zeros(SR, dtype=np.float32)], language=[language])
    asr.prompt = probe["decoder_input_ids"][0].tolist()
    asr.threshold = LATENCY[latency]
    asr.thr_frames = round(asr.threshold / FRAME_S)
    asr.reset()
    return asr


def stream_updates(audio, model, language, latency):
    """Every update of a simulated live stream, fed in 0.1 s chunks."""
    asr = prepare(model, language, latency)
    chunk = int(0.1 * SR)
    for i in range(0, len(audio), chunk):
        yield from asr.push(audio[i:i + chunk])
    yield asr.finish()


def all_updates(audio, model, language, latency):
    return list(stream_updates(audio, model, language, latency))


if ZERO_GPU:
    all_updates = spaces.GPU(duration=60)(all_updates)


def load_audio(audio_path):
    if not audio_path:
        raise gr.Error("Upload a recording or record one with the microphone first.")
    audio, _ = librosa.load(audio_path, sr=SR, mono=True)
    note = ""
    if len(audio) > MAX_SECONDS * SR:
        audio = audio[:MAX_SECONDS * SR]
        note = f" (first {MAX_SECONDS} s only)"
    return audio, note


def run(audio_path, model, language_name, latency, realtime):
    audio, note = load_audio(audio_path)
    duration = len(audio) / SR
    language = LANGUAGES[language_name]
    if ON_GPU:   # compute everything in one GPU call, then replay below
        updates = iter(all_updates(audio, model, language, latency))
    else:        # show each update as soon as it is computed
        updates = stream_updates(audio, model, language, latency)

    lines, compute, first = [], 0.0, None

    def stats(done):
        rtf = compute / duration if duration else 0.0
        return (f"{'Done.' if done else 'Streaming...'} Audio {duration:.1f} s{note} · "
                f"first text at {f'{first:.1f} s' if first is not None else '-'} of audio · "
                f"compute {compute:.1f} s (real-time factor {rtf:.2f}) · "
                f"{'GPU' if ON_GPU else 'CPU'}, model {model}, threshold {LATENCY[latency]} s")

    t0 = time.perf_counter()
    for u in updates:
        if realtime and ON_GPU:  # play back on the audio clock
            wait = u.time - (time.perf_counter() - t0)
            if wait > 0:
                time.sleep(wait)
        compute += u.compute
        if u.new_text:
            first = u.time if first is None else first
            lines.append(f"[{u.time:6.1f} s]  +{u.new_text}" + ("  (end of audio)" if u.is_final else ""))
        yield u.text, "\n".join(lines), stats(u.is_final)


DESCRIPTION = """
# Transcribe 2 Streaming

Streaming speech recognition with [Cohere Transcribe 2](https://huggingface.co/CohereLabs/cohere-transcribe-2.0),
an offline model, **with no fine-tuning**. Upload or record speech, and watch the text appear as if the audio
were arriving live. Text that has been shown is never revised.

On FLEURS Korean, Transcribe 2 2B reaches 2.14% CER at 0.26 s latency.
[GitHub](https://github.com/june-oh/transcribe2-streaming) ·
[results page](https://june-oh.github.io/transcribe2-streaming/) ·
[Colab notebook](https://colab.research.google.com/github/june-oh/transcribe2-streaming/blob/main/notebooks/demo.ipynb) ·
`pip install transcribe2-streaming`
"""

CPU_NOTE = """
This copy runs on a CPU, so only the 450M **Nano** model is offered and steps can take longer than real time.
"""

with gr.Blocks(title="Transcribe 2 Streaming") as demo:
    gr.Markdown(DESCRIPTION)
    if not ON_GPU:
        gr.Markdown(CPU_NOTE)
    with gr.Row():
        with gr.Column():
            audio_in = gr.Audio(sources=["upload", "microphone"], type="filepath", label="Speech")
            model_in = gr.Radio(MODELS, value=MODELS[0], label="Model",
                                info="2b: most accurate · nano: 450M, smaller and faster")
            lang_in = gr.Dropdown(list(LANGUAGES), value="Korean", label="Language",
                                  info="Settings were tuned on Korean; other languages work with the same settings.")
            latency_in = gr.Radio(list(LATENCY), value="balanced", label="Latency",
                                  info="low 0.32 s · balanced 0.64 s · accurate 1.28 s (AlignAtt threshold)")
            realtime_in = gr.Checkbox(value=True, label="Play at speaking speed",
                                      info="Off: show all updates at once.")
            go = gr.Button("Transcribe", variant="primary")
        with gr.Column():
            text_out = gr.Textbox(label="Transcript so far", lines=6)
            log_out = gr.Textbox(label="Updates (audio time → added text)", lines=12)
            stats_out = gr.Markdown()
    if EXAMPLES:
        gr.Examples([[p] for p in EXAMPLES], inputs=[audio_in], example_labels=EXAMPLE_LABELS,
                    label="Korean examples from FLEURS (Google, CC BY 4.0)")
    go.click(run, [audio_in, model_in, lang_in, latency_in, realtime_in], [text_out, log_out, stats_out])

demo.queue(default_concurrency_limit=1).launch()
