"""Streaming recognition with Cohere Transcribe 2, an offline encoder-decoder model, without any training.

At every step the audio received so far is encoded again, with a short stretch of silence appended, and the
decoder continues greedily after the text already committed. It stops at the first token whose cross-attention
points within `threshold` seconds of the end of the real audio (AlignAtt). Committed text is never revised.
"""
from __future__ import annotations

from dataclasses import dataclass
import time

import numpy as np
import torch
import transformers

SR = 16000
FRAME_S = 0.08          # Transcribe 2 encoder frame
SINK_S = 0.64           # leading frames ignored by the stop rule (attention sink), NeMo default
TOKENS_PER_S = 15       # generation budget per second of audio, against runaway loops
TOKENS_PER_STEP_S = 10  # cap per streaming step, NeMo max_tokens_per_one_second

MODELS = {
    "nano": ("CohereLabs/cohere-transcribe-2.0-nano", "5c711e69110b7a9759876fe2e1ad4d831ab7bdc8"),
    "2b": ("CohereLabs/cohere-transcribe-2.0", "48365bd792a8542f8a833ee468c261106a9dc80d"),
}

# Cross-attention heads (layer, head) that track the audio best, picked on FLEURS-ko dev with the reference
# teacher-forced. Nano's default (all heads of layer L-2) already aligns well, so it keeps the default.
TUNED_HEADS = {
    "CohereLabs/cohere-transcribe-2.0": [(3, 5), (6, 3), (5, 5), (4, 4), (4, 3), (7, 0)],
}

LATENCY = {"low": 0.32, "balanced": 0.64, "accurate": 1.28}
REPLACEMENT_CHAR = chr(0xFFFD)  # what decode() shows for an incomplete multi-byte character


@dataclass
class Update:
    """What the recognizer shows after one step."""
    time: float        # seconds of audio received when this step ran
    text: str          # all committed text so far (never revised)
    new_text: str      # the part of `text` added by this step
    is_final: bool     # True only for the update returned by finish()
    compute: float     # seconds spent on this step


class _Vad:
    """Causal Silero VAD gate: opens at the first 32 ms frame that holds speech, and stays open."""

    def __init__(self):
        import silero_vad
        self.it = silero_vad.VADIterator(silero_vad.load_silero_vad(), sampling_rate=SR)
        self.pos = 0
        self.open = False

    def reset(self):
        self.it.reset_states()
        self.pos = 0
        self.open = False

    def update(self, audio, upto):
        while not self.open and self.pos + 512 <= upto:
            if self.it(torch.from_numpy(np.ascontiguousarray(audio[self.pos:self.pos + 512]))):
                self.open = True
            self.pos += 512
        return self.open


class StreamingTranscriber:
    """Feed 16 kHz mono float32 audio with push(); call finish() at the end of the utterance or stream.

    model       "nano", "2b", or a Hugging Face repo id / local path of a Transcribe 2 checkpoint
    language    language code passed to the model (pad and heads were tuned on Korean)
    latency     "low" (0.32 s), "balanced" (0.64 s) or "accurate" (1.28 s): the AlignAtt threshold
    threshold   AlignAtt threshold in seconds; overrides `latency`
    step        seconds of audio between two decoding steps
    pad         seconds of silence appended to the partial audio before encoding
    heads       "auto" (tuned heads where known), "default" (all heads of decoder layer L-2) or [(layer, head)]
    vad         wait for speech (Silero VAD) before decoding
    wait_steps  steps with speech to wait before the first output
    max_window  seconds of audio kept in the encoder window; older audio is dropped at a committed word start
    """

    def __init__(self, model="nano", *, language="ko", latency="balanced", threshold=None, step=0.5, pad=0.32,
                 heads="auto", vad=True, wait_steps=2, max_window=30.0, device=None, dtype=None, revision=None):
        repo, rev = MODELS.get(model, (model, None))
        revision = revision or rev
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        dtype = dtype or (torch.bfloat16 if self.device.startswith("cuda") else torch.float32)
        self.dtype = dtype
        self.proc = transformers.AutoProcessor.from_pretrained(repo, revision=revision)
        self.model = transformers.AutoModelForSpeechSeq2Seq.from_pretrained(
            repo, revision=revision, dtype=dtype, attn_implementation="eager").to(self.device).eval()
        self.language = language
        probe = self.proc.apply_transcription_request([np.zeros(SR, dtype=np.float32)], language=[language])
        self.prompt = probe["decoder_input_ids"][0].tolist()
        self.eos = self.proc.tokenizer.eos_token_id
        dec = self.model.config.decoder_config
        if heads == "auto":
            heads = TUNED_HEADS.get(repo, "default")
        if heads == "default":
            heads = [(dec.num_hidden_layers - 2, h) for h in range(dec.num_attention_heads)]
        self.heads = [tuple(h) for h in heads]

        if threshold is None:
            threshold = LATENCY[latency]
        self.threshold, self.step_s, self.pad = float(threshold), float(step), float(pad)
        self.thr_frames = round(self.threshold / FRAME_S)
        self.sink_frames = round(SINK_S / FRAME_S)
        self.wait_steps, self.max_window = int(wait_steps), float(max_window)
        self._vad = _Vad() if vad else None
        self.reset()

    # ------------------------------------------------------------------ state
    def reset(self):
        """Forget the current stream."""
        self.audio = np.zeros(0, dtype=np.float32)  # current encoder window
        self.offset = 0          # samples dropped from the front of the stream
        self.next_step = 1       # index of the next step, counted on the stream clock
        self.speech_steps = 0
        self.committed, self.frames = [], []   # tokens of the current window, and the frame each one attended
        self.done_text = []      # text of windows already dropped
        self._shown = ""
        if self._vad:
            self._vad.reset()

    @property
    def text(self):
        """All committed text so far."""
        return self._join(self.committed)

    # ------------------------------------------------------------------ model
    @torch.inference_mode()
    def _encode(self, audio):
        inputs = self.proc.apply_transcription_request([audio], language=[self.language])
        inputs = inputs.to(self.device, dtype=self.dtype)
        enc = self.model.model.encoder(inputs["input_features"], attention_mask=inputs["attention_mask"])
        return enc, int(enc.last_hidden_state.shape[1])

    @torch.inference_mode()
    def _decode(self, enc, n_frames, max_new, use_stop):
        """Greedy continuation of prompt + committed. Returns (tokens, attended frames)."""
        feed, cache, toks, frames = self.prompt + self.committed, None, [], []
        for _ in range(max(0, max_new)):
            out = self.model(encoder_outputs=enc, decoder_input_ids=torch.tensor([feed], device=self.device),
                             cache=cache, use_cache=True, output_attentions=True)
            cache = out.cache
            tok = int(out.logits[0, -1].argmax())
            if tok == self.eos:
                break
            att = torch.stack([out.cross_attentions[l][0, h, -1].float() for l, h in self.heads]).mean(0)
            sink = self.sink_frames if att.shape[0] > self.sink_frames else att.shape[0] // 2
            most = int(att[sink:].argmax()) + sink
            if use_stop and n_frames - (most + 1) < self.thr_frames:
                break  # attends too close to the end of the received audio: not heard well enough yet
            toks.append(tok)
            frames.append(most)
            feed = [tok]
        return toks, frames

    def _word_start(self, tok):
        return self.proc.tokenizer.convert_ids_to_tokens(tok).startswith("▁")

    def _join(self, tokens):
        # a step can stop between the byte tokens of one syllable; hold the incomplete character back
        tail = self.proc.tokenizer.decode(tokens, skip_special_tokens=True).rstrip(REPLACEMENT_CHAR).strip()
        return " ".join([t for t in self.done_text + [tail] if t])

    # ------------------------------------------------------------------ window
    def _slide(self):
        """Drop old audio once the window is full. The cut is placed at the start of the last committed word,
        whose tokens stay as the decoder prefix; everything before it is final."""
        starts = [i for i, t in enumerate(self.committed) if self._word_start(t)]
        i = starts[-1] if starts else 0
        if i > 0:
            cut = max(0.0, self.frames[i] * FRAME_S - 0.32)
            keep = self.committed[i:], self.frames[i:]
            self.done_text.append(self.proc.tokenizer.decode(self.committed[:i], skip_special_tokens=True).strip())
        elif self.committed:  # one word filled the window: finalize it whole
            cut = (self.frames[-1] + 1) * FRAME_S
            keep = [], []
            self.done_text.append(self.proc.tokenizer.decode(self.committed, skip_special_tokens=True).strip())
        else:                 # nothing committed: keep the last few seconds
            cut = len(self.audio) / SR - 5.0
            keep = [], []
        n = min(len(self.audio), max(0, int(cut * SR)))
        shift = round(n / SR / FRAME_S)
        self.audio = self.audio[n:]
        self.offset += n
        self.committed, self.frames = keep[0], [max(0, f - shift) for f in keep[1]]

    # ------------------------------------------------------------------ steps
    def _run(self, final):
        t0 = time.perf_counter()
        x = self.audio
        if self.pad and not final:
            x = np.concatenate([x, np.zeros(int(self.pad * SR), dtype=np.float32)])
        enc, n = self._encode(x)
        if self.pad and not final:
            n = min(n, int(round(len(self.audio) / SR / FRAME_S)))
        dur = len(self.audio) / SR
        budget = int(TOKENS_PER_S * dur) + 10 - len(self.committed)
        if final:
            toks, frames = self._decode(enc, n, budget, use_stop=False)
        else:
            toks, frames = self._decode(enc, n, min(budget, max(1, int(TOKENS_PER_STEP_S * self.step_s))), True)
        self.committed += toks
        self.frames += frames
        if self.device.startswith("cuda"):
            torch.cuda.synchronize()
        text = self.text
        if not final and not text.startswith(self._shown):
            # byte tokens of one syllable can decode differently once the next byte arrives; keep what is shown
            text = self._shown
        new = text[len(self._shown):] if text.startswith(self._shown) else text
        self._shown = text
        return Update((self.offset + len(self.audio)) / SR, text, new, final, time.perf_counter() - t0)

    def push(self, audio):
        """Add audio (1-D float32 at 16 kHz). Returns the updates of the steps this audio completed (often 0 or 1)."""
        audio = np.asarray(audio, dtype=np.float32).reshape(-1)
        updates = []
        start = 0
        while start < len(audio):
            boundary = int(round(self.next_step * self.step_s * SR)) - self.offset
            take = min(len(audio) - start, max(0, boundary - len(self.audio)))
            self.audio = np.concatenate([self.audio, audio[start:start + take]])
            start += take
            if len(self.audio) < boundary:
                break
            self.next_step += 1
            if self._vad is not None and not self._vad.update(self.audio, len(self.audio)):
                continue
            # the VAD reads the window from its first sample; after a slide the gate is already open
            self.speech_steps += 1
            if self.speech_steps < self.wait_steps:
                continue
            if len(self.audio) / SR > self.max_window:
                self._slide()
            updates.append(self._run(final=False))
        return updates

    def finish(self):
        """Decode the rest without the stop rule and return the final update. The stream is reset afterwards."""
        if len(self.audio) == 0 and not self.committed:
            upd = Update(self.offset / SR, self.text, "", True, 0.0)
        else:
            if len(self.audio) / SR > self.max_window:
                self._slide()
            upd = self._run(final=True)
        self.reset()
        return upd

    # ------------------------------------------------------------------ helpers
    def stream(self, audio, chunk=0.1):
        """Simulate a live stream from a whole array: yields every update, then the final one."""
        audio = np.asarray(audio, dtype=np.float32).reshape(-1)
        c = int(chunk * SR)
        for i in range(0, len(audio), c):
            yield from self.push(audio[i:i + c])
        yield self.finish()

    def transcribe(self, audio):
        """Streaming result for a whole array (what a live stream would have ended with)."""
        upd = None
        for upd in self.stream(audio):
            pass
        return upd.text

    def set_language(self, language):
        """Change the language for the next stream; None lets the model detect it."""
        self.language = language
        probe = self.proc.apply_transcription_request([np.zeros(SR, dtype=np.float32)], language=[language])
        self.prompt = probe["decoder_input_ids"][0].tolist()

    def transcribe_offline(self, audio, language=...):
        """Offline greedy decoding of a whole array, with no stop rule: the best text the model gives.

        Audio longer than 28 s is cut at the quietest 100 ms in the last 8 s before each cut, and each
        piece is decoded on its own. With VAD on, a piece without speech is skipped. `language` defaults
        to the transcriber's own; pass None to let the model detect it. The stream state is reset.
        """
        audio = np.asarray(audio, dtype=np.float32).reshape(-1)
        keep = (self.language, self.prompt)
        if language is not ...:
            self.set_language(language)
        longest, look, hop = 28 * SR, 8 * SR, SR // 10
        parts, start = [], 0
        try:
            while start < len(audio):
                end = min(len(audio), start + longest)
                if end < len(audio):
                    frames = audio[end - look:end].reshape(-1, hop)
                    end = end - look + int(np.argmin(np.square(frames).sum(1))) * hop + hop // 2
                piece = audio[start:end]
                start = end
                if self._vad:
                    self._vad.reset()
                    if len(piece) < int(0.2 * SR) or not self._vad.update(piece, len(piece)):
                        continue
                self.committed = []
                enc, n = self._encode(piece)
                toks, _ = self._decode(enc, n, int(TOKENS_PER_S * len(piece) / SR) + 10, False)
                text = self.proc.tokenizer.decode(toks, skip_special_tokens=True).rstrip(REPLACEMENT_CHAR).strip()
                if text:
                    parts.append(text)
        finally:
            self.language, self.prompt = keep
            self.reset()
        return " ".join(parts)
