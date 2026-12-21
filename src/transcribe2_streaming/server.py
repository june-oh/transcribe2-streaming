"""transcribe2-serve: an OpenAI-compatible speech-to-text server backed by Cohere Transcribe 2.

POST /v1/audio/transcriptions takes the multipart form the OpenAI SDK sends (file, model, language,
prompt, response_format) and returns {"text": ...}. Each file is decoded offline: the whole recording
at once, which is more accurate than the streaming result. Any client that can talk to the OpenAI
transcription API can use it by changing its base URL to http://HOST:PORT/v1.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from email.parser import BytesParser
from email.policy import HTTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import MODELS, SR

MAX_BYTES = 50 * 1024 * 1024
# The 14 languages of Transcribe 2. Clients send ISO codes; some send a name ("Korean", "한국어").
LANGUAGES = {"en": "english", "ko": "korean", "ja": "japanese", "zh": "chinese", "vi": "vietnamese", "fr": "french",
             "de": "german", "es": "spanish", "it": "italian", "pt": "portuguese", "nl": "dutch", "pl": "polish",
             "el": "greek", "ar": "arabic"}
NAMES = {**{v: k for k, v in LANGUAGES.items()}, "한국어": "ko", "日本語": "ja", "中文": "zh", "tiếng việt": "vi",
         "français": "fr", "deutsch": "de", "español": "es", "italiano": "it", "português": "pt", "nederlands": "nl",
         "polski": "pl", "ελληνικά": "el", "العربية": "ar"}


def language_code(value):
    """An ISO code the model knows, or None for anything else (the server default applies then)."""
    v = (value or "").strip().lower()
    if not v:
        return None
    base = v.replace("_", "-").split("-")[0]
    return base if base in LANGUAGES else NAMES.get(v)
FORMATS = ("json", "text", "verbose_json", "srt", "vtt")


class HttpError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def parse_form(body, content_type):
    """Fields and files of a multipart/form-data body: {name: (filename or None, bytes)}."""
    msg = BytesParser(policy=HTTP).parsebytes(b"Content-Type: " + content_type.encode() + b"\r\n\r\n" + body)
    if not msg.is_multipart():
        raise HttpError(400, "Expected multipart/form-data.")
    form = {}
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if name:
            form[name] = (part.get_filename(), part.get_payload(decode=True) or b"")
    return form


# Only local media demuxers. Do not follow playlists or derive paths from upload names.
MEDIA_FORMATS = ("mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,ogg,mp3,aac,flac,amr,amrnb,"
                 "amrwb,wav,caf,aiff,asf,qcp,ac3,eac3,wv,au,avi,flv,mpc,tta")
_decode_slot = threading.BoundedSemaphore(1)


def _decode_media(data):
    """Use a seekable file for phone recordings whose MP4 index is at the end."""
    import numpy as np
    if not _decode_slot.acquire(blocking=False):
        raise HttpError(503, "Another recording is being decoded. Try again shortly.")
    try:
        with tempfile.TemporaryDirectory(prefix="transcribe2-") as folder:
            src = os.path.join(folder, "upload.bin")
            dst = os.path.join(folder, "audio.pcm")
            with open(src, "wb") as f:
                f.write(data)
            try:
                subprocess.run([
                    "ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
                    "-format_whitelist", MEDIA_FORMATS, "-threads", "1", "-i", src,
                    "-map", "0:a:0", "-vn", "-ac", "1", "-ar", str(SR),
                    "-fs", str(MAX_BYTES), "-f", "s16le", "-n", dst,
                ], check=True, timeout=30, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except FileNotFoundError as exc:
                raise HttpError(400, "Unsupported audio. Install FFmpeg on the server or send WAV.") from exc
            except (subprocess.SubprocessError, OSError) as exc:
                raise HttpError(400, "Could not decode the recording with FFmpeg.") from exc
            if os.path.getsize(dst) >= MAX_BYTES:
                raise HttpError(413, "Decoded audio exceeds the size limit.")
            return np.fromfile(dst, dtype="<i2").astype(np.float32) / 32768.0
    finally:
        _decode_slot.release()


def load_audio(data, filename):
    """Read uploaded bytes as mono float32 at 16 kHz, independent of filename."""
    import numpy as np
    import soundfile as sf
    try:
        audio, rate = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
        audio = audio.mean(axis=1)
    except (RuntimeError, ValueError):
        audio, rate = _decode_media(data), SR
    if not audio.size or not np.isfinite(audio).all():
        raise HttpError(400, "Empty or invalid audio.")
    if rate != SR:
        import librosa
        audio = librosa.resample(audio, orig_sr=rate, target_sr=SR)
    return np.ascontiguousarray(audio, dtype=np.float32)


def timestamp(seconds, sep):
    ms = round(seconds * 1000)
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}"


class Models:
    """Loads each model on first use and keeps it; one decode runs at a time."""

    def __init__(self, default, language, device):
        self.default, self.language, self.device = default, language, device
        self.loaded = {}
        self.lock = threading.Lock()

    def get(self, name):
        from .core import StreamingTranscriber
        if name not in self.loaded:
            self.loaded[name] = StreamingTranscriber(name, language=self.language, device=self.device)
        return self.loaded[name]

    def transcribe(self, audio, model=None, language=None):
        name = model if model in MODELS else self.default
        with self.lock:
            asr = self.get(name)
            return asr.transcribe_offline(audio, language=language or self.language), name


def make_handler(models, api_key):
    class Handler(BaseHTTPRequestHandler):
        server_version = "transcribe2-serve"

        def log_message(self, fmt, *args):
            sys.stderr.write(f"{self.address_string()} {fmt % args}\n")

        def send(self, status, body, content_type="application/json"):
            data = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode()
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def fail(self, exc):
            status = exc.status if isinstance(exc, HttpError) else 500
            kind = "invalid_request_error" if status < 500 else "server_error"
            self.send(status, {"error": {"message": str(exc), "type": kind}})

        def check(self):
            # A web page can post a form here, but cannot add an Authorization header without a CORS
            # preflight, which this server never answers. So browsers are refused.
            if self.headers.get("Origin"):
                raise HttpError(403, "Requests from web pages are not accepted.")
            auth = self.headers.get("Authorization", "")
            if api_key is not None and auth != f"Bearer {api_key}":
                raise HttpError(401, "Wrong or missing API key.")
            if api_key is None and not auth:
                raise HttpError(401, "Send an Authorization header. Any API key works.")

        def do_GET(self):
            try:
                path = self.path.split("?")[0].rstrip("/")
                if path in ("", "/health"):
                    return self.send(200, {"ok": True})
                self.check()
                if path.endswith("/models"):
                    return self.send(200, {"object": "list", "data": [
                        {"id": m, "object": "model", "owned_by": "transcribe2-streaming"} for m in MODELS]})
                raise HttpError(404, "Not found. Use POST /v1/audio/transcriptions.")
            except Exception as exc:
                self.fail(exc)

        def do_POST(self):
            try:
                self.check()
                # any prefix: a client may be given the base URL with or without /v1
                if not self.path.split("?")[0].rstrip("/").endswith("/audio/transcriptions"):
                    raise HttpError(404, "Not found. Use POST /v1/audio/transcriptions.")
                length = int(self.headers.get("Content-Length") or 0)
                if length > MAX_BYTES:
                    raise HttpError(413, "The file is larger than 50 MB.")
                form = parse_form(self.rfile.read(length), self.headers.get("Content-Type", ""))
                field = lambda k: (form.get(k, (None, b""))[1] or b"").decode("utf-8", "replace").strip()
                if "file" not in form or not form["file"][1]:
                    raise HttpError(400, "The form has no file.")
                fmt = field("response_format") or "json"
                if fmt not in FORMATS:
                    raise HttpError(400, f'response_format "{fmt}" is not supported.')
                audio = load_audio(form["file"][1], form["file"][0])
                t0 = time.perf_counter()
                text, name = models.transcribe(audio, field("model") or None, language_code(field("language")))
                sys.stderr.write(f"{name}: {len(audio) / SR:.1f} s of audio in {time.perf_counter() - t0:.2f} s\n")
                duration = len(audio) / SR
                if fmt == "text":
                    return self.send(200, text, "text/plain")
                if fmt == "srt":
                    return self.send(200, f"1\n{timestamp(0, ',')} --> {timestamp(duration, ',')}\n{text}\n", "text/plain")
                if fmt == "vtt":
                    return self.send(200, f"WEBVTT\n\n{timestamp(0, '.')} --> {timestamp(duration, '.')}\n{text}\n", "text/vtt")
                if fmt == "verbose_json":
                    return self.send(200, {"task": "transcribe", "language": field("language") or "", "duration": duration,
                                           "text": text, "segments": [{"id": 0, "start": 0.0, "end": duration, "text": text}]})
                return self.send(200, {"text": text})
            except Exception as exc:
                self.fail(exc)

    return Handler


def main(argv=None):
    ap = argparse.ArgumentParser(prog="transcribe2-serve", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1", help="address to listen on; 0.0.0.0 for other computers (set --api-key)")
    ap.add_argument("--port", type=int, default=8791)
    ap.add_argument("--model", default="nano", help='default model when a request names another one: "nano" or "2b"')
    ap.add_argument("--language", default=None, help="default language code, e.g. ko; unset lets the model detect it")
    ap.add_argument("--device", default=None, help="cuda or cpu (default: cuda when available)")
    ap.add_argument("--api-key", default=os.environ.get("TRANSCRIBE2_API_KEY"),
                    help="require this key (Bearer); also read from TRANSCRIBE2_API_KEY. Without it, any key works")
    ap.add_argument("--preload", action="store_true", help="load the default model before listening")
    args = ap.parse_args(argv)

    if args.host not in ("127.0.0.1", "localhost", "::1") and not args.api_key:
        print("warning: listening beyond this computer without --api-key; anyone on the network can use it", file=sys.stderr)
    if args.language is not None and language_code(args.language) is None:
        ap.error(f"--language {args.language}: use one of {', '.join(LANGUAGES)}")
    models = Models(args.model, language_code(args.language), args.device)
    if args.preload:
        models.get(args.model)
    httpd = ThreadingHTTPServer((args.host, args.port), make_handler(models, args.api_key))
    print(f"transcribe2-serve: http://{args.host}:{args.port}/v1/audio/transcriptions (default model {args.model})", file=sys.stderr)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
