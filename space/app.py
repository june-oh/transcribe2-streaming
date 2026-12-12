"""Hugging Face Space: Cohere Transcribe 2 as a streaming recognizer.

Live microphone: the browser sends a chunk every 0.5 s. Each chunk is pushed into the shared model with
that session's stream state, in one short GPU call on ZeroGPU, so the text appears while you speak.

File or recording: the audio is fed in 0.1 s chunks inside one GPU call, and the updates are then replayed
at the audio clock, so the GPU is not held while the page plays them back.

Committed text is never revised, so the transcript only grows.
"""
import threading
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
    "Detect automatically": None, "Korean": "ko", "English": "en", "Japanese": "ja", "Chinese": "zh", "Vietnamese": "vi", "French": "fr",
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


# ---- live microphone: each browser chunk is pushed into the shared model with this session's stream state
STREAM_FIELDS = ["audio", "offset", "next_step", "speech_steps", "committed", "frames", "done_text", "_shown"]


def live_step(fields, audio, model, language, latency, final):
    """Restore one session's stream, push audio (or finish), and return the new state and updates."""
    asr = prepare(model, language, latency)
    asr._vad = None  # the speech gate runs on the CPU side, before audio reaches this call
    if fields:
        for k in STREAM_FIELDS:
            setattr(asr, k, fields[k])
    updates = asr.push(audio) if len(audio) else []
    if final:
        updates.append(asr.finish())
    fields = {k: getattr(asr, k) for k in STREAM_FIELDS}
    return fields, updates


if ZERO_GPU:
    all_updates = spaces.GPU(duration=60)(all_updates)
    live_step = spaces.GPU(duration=15)(live_step)

# the loaded models are shared, so one request uses them at a time; live steps are short and interleave
MODEL_LOCK = threading.Lock()


def locked(fn):
    def call(*args):
        with MODEL_LOCK:
            return fn(*args)
    return call


all_updates, live_step = locked(all_updates), locked(live_step)


def load_audio(audio_path):
    if not audio_path:
        raise gr.Error("No speech yet. Upload a file, or press Record, speak, and press Stop. "
                       "Transcription starts by itself when you stop.")
    audio, _ = librosa.load(audio_path, sr=SR, mono=True)
    note = ""
    if len(audio) > MAX_SECONDS * SR:
        audio = audio[:MAX_SECONDS * SR]
        note = f" (first {MAX_SECONDS} s only)"
    return audio, note


def log_line(u):
    """One line of the update log: audio time, added text, and how long the step took."""
    end = "  (end)" if u.is_final else ""
    return f"{u.time:6.1f} s  {u.compute * 1000:4.0f} ms  +{u.new_text}{end}"


def stats_line(state, done=False):
    steps, compute = state["steps"], state["compute"]
    avg = f"{compute / steps * 1000:.0f} ms per step" if steps else "-"
    first = f"{state['first']:.1f} s" if state["first"] is not None else "-"
    head = "Done." if done else ("Listening..." if state.get("live") else "Playing...")
    gate = "" if state.get("open", True) else " · waiting for speech"
    return (f"**{head}** Heard {state['heard'] / SR:.1f} s{state.get('note', '')}{gate} · "
            f"latency setting {LATENCY[state['latency']]} s · {avg} · first text at {first} · "
            f"{'GPU' if ON_GPU else 'CPU'}, {state['model']}")


def new_state(model, language_name, latency, live):
    return {"model": model, "language": LANGUAGES[language_name], "latency": latency, "live": live,
            "fields": None, "heard": 0, "text": "", "lines": [], "steps": 0, "compute": 0.0, "first": None}


def apply_updates(state, updates):
    for u in updates:
        state["steps"] += 1
        state["compute"] += u.compute
        state["text"] = u.text
        if u.new_text:
            state["first"] = u.time if state["first"] is None else state["first"]
            state["lines"].append(log_line(u))


def view(state, done=False):
    """Outputs in page order: stats, update log (newest first), transcript."""
    return stats_line(state, done), "\n".join(reversed(state["lines"])), state["text"]


# ---- live microphone
def to_16k(chunk):
    """A Gradio microphone chunk (rate, int samples) as 16 kHz mono float32."""
    rate, data = chunk
    data = np.asarray(data)
    if data.ndim > 1:
        data = data.mean(axis=1)
    if np.issubdtype(data.dtype, np.integer):
        data = data.astype(np.float32) / np.iinfo(data.dtype).max
    data = data.astype(np.float32)
    return librosa.resample(data, orig_sr=rate, target_sr=SR) if rate != SR else data


def live_start(model, language_name, latency):
    from transcribe2_streaming.core import _Vad
    state = new_state(model, language_name, latency, live=True)
    state.update(vad=_Vad(), pre=np.zeros(0, dtype=np.float32), open=False)
    return (state, *view(state))


def live_chunk(chunk, state):
    if state is None or chunk is None:
        return (*([gr.skip()] * 3), state)
    audio = to_16k(chunk)
    state["heard"] += len(audio)
    if state["heard"] > MAX_SECONDS * SR:
        state["note"] = f" (stops listening after {MAX_SECONDS} s)"
        return (*view(state), state)
    if not state["open"]:  # hold audio until the first speech, so silence does not reach the model
        state["pre"] = np.concatenate([state["pre"], audio])
        if not state["vad"].update(state["pre"], len(state["pre"])):
            return (*view(state), state)
        state["open"], audio, state["pre"] = True, state["pre"], None
    state["fields"], updates = live_step(state["fields"], audio, state["model"], state["language"],
                                         state["latency"], False)
    apply_updates(state, updates)
    return (*view(state), state)


def live_stop(state):
    if state is None:
        return (*([gr.skip()] * 3), None)
    if state["open"]:
        state["fields"], updates = live_step(state["fields"], np.zeros(0, dtype=np.float32), state["model"],
                                             state["language"], state["latency"], True)
        apply_updates(state, updates)
    return (*view(state, done=True), None)


# ---- a file, played as if it were live
def load_audio(audio_path):
    if not audio_path:
        raise gr.Error("Choose a file or an example first.")
    audio, _ = librosa.load(audio_path, sr=SR, mono=True)
    note = ""
    if len(audio) > MAX_SECONDS * SR:
        audio = audio[:MAX_SECONDS * SR]
        note = f" (first {MAX_SECONDS} s only)"
    return audio, note


def run_file(audio_path, model, language_name, latency):
    audio, note = load_audio(audio_path)
    state = new_state(model, language_name, latency, live=False)
    state["note"] = note
    updates = all_updates(audio, model, state["language"], latency)  # one GPU call, then replay
    t0 = time.perf_counter()
    for u in updates:
        wait = u.time - (time.perf_counter() - t0)
        if wait > 0:
            time.sleep(wait)
        state["heard"] = int(u.time * SR)
        apply_updates(state, [u])
        yield view(state, done=u.is_final)


DESCRIPTION = """
# Transcribe 2 Streaming

Press **Record** and speak. The text appears while you talk, and text that has been shown is never revised.
This is [Cohere Transcribe 2](https://huggingface.co/CohereLabs/cohere-transcribe-2.0), an offline model,
streamed **with no fine-tuning**. On FLEURS Korean, the 2B model reaches 2.14% CER at 0.26 s latency.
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
        with gr.Column(scale=2):
            live_in = gr.Audio(sources=["microphone"], streaming=True, label="Microphone", elem_id="live-mic")
            model_in = gr.Radio(MODELS, value=MODELS[0], label="Model",
                                info="2b: most accurate · nano: 450M, smaller and faster")
            lang_in = gr.Dropdown(list(LANGUAGES), value="Detect automatically", label="Language",
                                  info="Leave on automatic, or pick one if the first words come out wrong.")
            latency_in = gr.Radio(list(LATENCY), value="balanced", label="Latency",
                                  info="How long the model waits before it commits a word: "
                                       "low 0.32 s · balanced 0.64 s · accurate 1.28 s")
        with gr.Column(scale=3):
            stats_out = gr.Markdown("Press Record and speak.")
            log_out = gr.Textbox(label="Updates, newest first (audio time · step time · added text)", lines=7,
                                 max_lines=7, autoscroll=False)
            text_out = gr.Textbox(label="Transcript", lines=8, buttons=["copy"])
    with gr.Accordion("No microphone? Play a file as if it were live", open=False):
        file_in = gr.Audio(sources=["upload"], type="filepath", label="Audio file")
        go = gr.Button("Play and transcribe")
        if EXAMPLES:
            gr.Examples([[p] for p in EXAMPLES], inputs=[file_in], example_labels=EXAMPLE_LABELS,
                        label="Korean examples from FLEURS (Google, CC BY 4.0)")

    outputs = [stats_out, log_out, text_out]
    live_state = gr.State(None)
    live_in.start_recording(live_start, [model_in, lang_in, latency_in], [live_state, *outputs])
    live_in.stream(live_chunk, [live_in, live_state], [*outputs, live_state], stream_every=0.5,
                   time_limit=MAX_SECONDS + 10, concurrency_limit=8)
    live_in.stop_recording(live_stop, [live_state], [*outputs, live_state])
    go.click(run_file, [file_in, model_in, lang_in, latency_in], outputs)

# Gradio lists microphones when the microphone box first appears. If the browser has not granted access
# by then, it sees no named devices and says no microphone was found. Ask once on load; if access is
# granted after the box has already drawn an empty list, reload so it lists the devices.
MIC_FIX = """
<script>
window.addEventListener("load", async () => {
  if (!navigator.mediaDevices || !navigator.permissions) return;
  const before = (await navigator.permissions.query({ name: "microphone" })).state;
  if (before !== "prompt") return;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
  } catch (error) {
    return;
  }
  setTimeout(() => {
    // the placeholder "no microphone found" option has an empty value; real devices have an id
    const options = [...document.querySelectorAll("#live-mic select option")];
    if (!options.some((option) => option.value)) location.reload();
  }, 300);
});
</script>
"""

demo.queue(default_concurrency_limit=1).launch(head=MIC_FIX)
