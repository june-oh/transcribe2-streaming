<h1 align="center">transcribe2-streaming</h1>

<p align="center">Cohere Transcribe 2로 말하는 동안 글자를 띄우는 음성인식.<br>파인튜닝 없이 오프라인 모델을 스트리밍으로 돌립니다.</p>

<p align="center">
  <a href="https://github.com/june-oh/transcribe2-streaming/blob/main/README.md">English</a> · <b>한국어</b> ·
  <a href="https://june-oh.github.io/transcribe2-streaming/">해설 글</a> ·
  <a href="https://github.com/june-oh/transcribe2-streaming/blob/main/EXPERIMENTS.md">실험 기록</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/demo-dark.svg">
  <img src="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/demo-light.svg" alt="FLEURS 한국어 test 문장 하나에서 이 패키지(Transcribe 2 2B, latency low)와 Nemotron 3.5 Streaming의 글자가 음성이 들어오는 동안 나타나는 데모">
</picture>

<sub>FLEURS 한국어 test 문장 하나를 벤치마크 기록 그대로 오디오 시간에 맞춰 다시 재생한 것입니다. 잘 된 문장을 고르지 않고 정해 둔 규칙으로 뽑았고 두 시스템 모두 한 군데씩 틀렸습니다. 음성과 함께 들을 수 있는 예시는 <a href="https://june-oh.github.io/transcribe2-streaming/#examples">해설 글</a>에 있습니다.</sub>

[Cohere Transcribe 2](https://huggingface.co/CohereLabs/cohere-transcribe-2.0)는 녹음 전체를 보고 답하는 오프라인 모델이라 말이 끝나야 결과가 나옵니다. `transcribe2-streaming`은 이 모델을 그대로 두고 돌리는 방식만 바꿔, 말하는 도중에 글자를 띄웁니다. 한 번 확정한 글자는 다시 고치지 않습니다.

## 설치

```bash
pip install transcribe2-streaming
```

최신 코드는 `pip install git+https://github.com/june-oh/transcribe2-streaming`으로 설치합니다.

Python 3.10 이상, PyTorch 2.4 이상, `transformers` 5.27 이상이 필요합니다. 단계마다 받은 오디오 전체를 다시 인코딩하므로 CUDA GPU를 권합니다. 모델 가중치(Apache-2.0)는 처음 쓸 때 Hugging Face에서 내려받습니다. Nano는 약 0.9 GB, 2B는 약 4.3 GB입니다.

## 설치 없이 써 보기

- [Hugging Face Space](https://huggingface.co/spaces/june-oh/transcribe2-streaming): 녹음 파일을 올리거나 마이크로 말하면 글자가 뜨는 것을 볼 수 있습니다.
- [Colab 노트북](https://colab.research.google.com/github/june-oh/transcribe2-streaming/blob/main/notebooks/demo.ipynb): 무료 GPU에서 패키지를 돌리고 내 오디오도 넣어 볼 수 있습니다.

## 쓰이는 곳

- [Live Dictation for Paseo](https://github.com/june-oh/paseo-live-dictation): 코딩 에이전트 앱 Paseo의 플러그인입니다. 이 패키지를 내 컴퓨터에서 돌려, 말하는 동안 프롬프트에 글자를 넣습니다.

## 빠르게 써 보기

```python
import librosa
from transcribe2_streaming import StreamingTranscriber

asr = StreamingTranscriber("nano")            # 또는 "2b"
audio, _ = librosa.load("speech.wav", sr=16000)

for update in asr.stream(audio):              # 파일을 실시간 입력처럼 흘려 보냄
    if update.new_text:
        print(f"{update.time:5.1f}s  {update.text}")
```

마이크처럼 조각이 계속 들어오면 16 kHz 모노 float32 조각을 `push()`로 넣고, 말이 끝나면 `finish()`를 부릅니다. 조각 크기는 상관없습니다.

```python
asr = StreamingTranscriber("2b", latency="low")
for chunk in microphone_chunks():             # 직접 만든 오디오 입력
    for update in asr.push(chunk):
        show(update.text)
final = asr.finish()                          # 남은 오디오를 마저 인식하고 스트림을 비움
```

마이크 예제와 파일 시뮬레이션 예제는 [`examples/`](https://github.com/june-oh/transcribe2-streaming/tree/main/examples)에 있습니다.

```bash
pip install sounddevice
python examples/mic.py --model nano --latency low
transcribe2-stream speech.wav --model 2b --latency low   # 명령줄
```

## OpenAI 호환 서버

`transcribe2-serve`는 OpenAI 전사 API와 같은 형식으로 `POST /v1/audio/transcriptions`를 제공합니다. OpenAI 클라이언트라면 base URL만 바꿔서 쓸 수 있습니다. 파일은 녹음 전체를 한 번에 오프라인으로 디코딩합니다. 그래서 스트리밍 결과보다 정확합니다.

```bash
transcribe2-serve --model 2b --language ko          # http://127.0.0.1:8791/v1
transcribe2-serve --host 0.0.0.0 --api-key SECRET   # 다른 컴퓨터에서 접속
```

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8791/v1", api_key="local")
text = client.audio.transcriptions.create(file=open("speech.wav", "rb"), model="2b").text
```

- `model` 필드로 `nano`나 `2b`를 고릅니다. `whisper-1` 같은 다른 이름은 `--model`로 지정한 모델을 씁니다. 모델은 처음 쓸 때 올라오고 메모리에 남습니다.
- WAV, FLAC, Ogg 등은 SoundFile로 바로 읽습니다. M4A나 WebM처럼 SoundFile이 읽지 못하는 녹음은 서버에 FFmpeg를 설치하고 PATH에 추가하세요. 서버는 파일 내용으로 형식을 판단합니다. FFmpeg 변환은 처리 시간 30초, 변환한 PCM은 50MiB로 제한합니다. 28초가 넘는 녹음은 조용한 지점에서 나눕니다.
- `response_format`은 `json`(기본), `text`, `verbose_json`, `srt`, `vtt`를 지원합니다. 단어 시각이 없으므로 뒤의 세 형식에는 구간이 하나만 들어갑니다.
- `--api-key`가 없으면 아무 키나 통과합니다. 웹 페이지에서 온 요청(`Origin` 헤더가 있는 요청)은 거부합니다.

## 동작 방식

오디오를 0.5초 단위로 처리합니다. 단계마다 다음을 합니다.

1. 지금까지 받은 오디오 뒤에 **0.32초 무음을 붙입니다**. 마지막 음절이 입력의 잘린 끝에 걸리지 않게 하려는 것입니다.
2. 이 오디오 전체를 인코더에 다시 넣고, 디코더는 이미 확정한 글자 뒤부터 이어서 씁니다.
3. 새 토큰마다 디코더의 크로스 어텐션이 오디오의 어디를 보는지 확인합니다. 그 위치가 실제 오디오 끝에서 **임계값** 안쪽이면 아직 덜 들은 소리로 보고 거기서 멈춥니다. 그 토큰은 다음 단계에서 다시 만듭니다. [AlignAtt](https://arxiv.org/abs/2305.11408) 방식입니다.

2B 모델은 정렬이 잘 맞는 크로스 어텐션 헤드 6개를 봅니다. 기본값인 끝에서 두 번째 층의 헤드들은 실제로 발화된 단어를 62%만 가리켰습니다. 자세한 설명과 그림은 [해설 글](https://june-oh.github.io/transcribe2-streaming/)에 있습니다.

## 정확도

FLEURS 한국어 test 382문장, CER은 [kocer](https://pypi.org/project/kocer/)로 쟀습니다. 지연은 단어가 끝난 뒤 그 글자가 화면에 뜨기까지의 평균 시간이며 계산 시간은 뺐습니다. 열마다 가장 좋은 값은 **굵게**, 두 번째는 <ins>밑줄</ins>입니다.

| 모델 | `latency` (임계값, 초) | CER (%) | 지연 (초) |
|---|---|--:|--:|
| 2B | `low` (0.32) | 2.14 | **0.26** |
| | `balanced` (0.64) | <ins>1.73</ins> | 0.58 |
| | `accurate` (1.28) | **1.52** | 1.22 |
| Nano | `low` (0.32) | 3.57 | <ins>0.34</ins> |
| | `balanced` (0.64) | 3.12 | 0.66 |
| | `accurate` (1.28) | 2.51 | 1.30 |

같은 모델을 오프라인으로 돌리면(문장 전체를 한 번에) 2B 1.44%, Nano 1.98%입니다. 스트리밍 전용으로 학습한 Nemotron 3.5 ASR Streaming 0.6B는 같은 데이터에서 0.25초에 4.53%입니다. 다른 시스템과의 전체 비교, 신뢰구간, 시도했다가 버린 설정, 재현 명령은 [EXPERIMENTS.md](https://github.com/june-oh/transcribe2-streaming/blob/main/EXPERIMENTS.md)에 있습니다.

### 영어

FLEURS 영어(en_us) test 647문장, WER은 Whisper 영어 정규화기(Open ASR Leaderboard 방식)를 거쳐 쟀습니다. 설정은 한국어 dev에서 고른 그대로이며 영어용으로 조정하지 않았고, test는 한 번만 돌렸습니다.

| 모델 | `latency` (임계값, 초) | WER (%) | 지연 (초) |
|---|---|--:|--:|
| 2B | `low` (0.32) | 8.28 | **0.37** |
| | `balanced` (0.64) | 7.02 | 0.69 |
| | `accurate` (1.28) | **5.46** | 1.34 |
| Nano | `low` (0.32) | 8.43 | <ins>0.41</ins> |
| | `balanced` (0.64) | 7.31 | 0.72 |
| | `accurate` (1.28) | <ins>6.33</ins> | 1.39 |

오프라인은 2B 4.34%, Nano 5.54%입니다. 같은 데이터에서 Whisper large-v3-turbo + AlignAtt는 0.84~1.62초에 8.58~6.84%(오프라인 6.12%), Nemotron 3.5 ASR Streaming 0.6B는 0.26~0.65초에 11.15~9.64%(오프라인 9.96%), SimulStreaming large-v3는 0.64초에 9.13%입니다.

## 한계

- **한국어로 조정하고, 한국어와 영어로 평가했습니다.** 모델은 14개 언어를 지원하고 패키지도 `language`를 그대로 넘깁니다. 무음 길이와 2B 헤드는 한국어(FLEURS dev)로만 골랐고, 영어에는 그대로 썼습니다. 다른 언어는 평가하지 않았습니다.
- **창이 길수록 계산이 늘어납니다.** 단계마다 창 전체를 다시 인코딩합니다. `max_window`초(기본 30초)를 넘으면 마지막으로 확정한 단어 앞의 오디오를 버리고 그 글자를 최종 결과로 넘깁니다. test 문장 51개를 이어 붙인 약 2분짜리 녹음 다섯 개에서 CER은 문장별로 돌렸을 때와 같았습니다(2.70%, Nano, `balanced`). RTX 4090에서 실시간 계수는 약 0.3이었습니다.
- **CPU에서는 Nano를 `step=1.5`로 쓰세요.** 단계마다 창을 다시 인코딩하므로, CPU에서는 Nano 한 단계가 0.7~0.9초 걸립니다. 기본값 0.5초 간격으로는 글자가 말을 따라가지 못합니다. 20스레드 데스크톱 CPU에서 실시간 계수가 한국어 1.46, 영어 1.20이었습니다. `step=1.5`로는 0.47과 0.32였고, 정확도는 그대로였습니다. FLEURS test 한국어 20문장과 영어 20문장에서 Nano의 한국어 CER은 GPU와 CPU 모두 5.54%였고, 영어 WER은 GPU 7.66%, CPU 7.18%였습니다. 대신 글자가 구 단위로 GPU보다 1~1.5초쯤 늦게 뜹니다. 2B는 CPU에서 실시간으로 쓰기에 너무 느립니다. 이 패키지는 Apple GPU(MPS)를 쓰지 않습니다.

## 인용

이 패키지를 쓰셨다면 [CITATION.cff](https://github.com/june-oh/transcribe2-streaming/blob/main/CITATION.cff)와 AlignAtt(Papi 외, Interspeech 2023)를 인용해 주세요. BibTeX는 [영문 README](https://github.com/june-oh/transcribe2-streaming/blob/main/README.md#citation)에 있습니다.

## 기여

버그 제보와 다른 언어에서 얻은 결과를 환영합니다. [CONTRIBUTING.md](https://github.com/june-oh/transcribe2-streaming/blob/main/CONTRIBUTING.md)를 참고하세요.

## 라이선스

코드는 [Apache-2.0](https://github.com/june-oh/transcribe2-streaming/blob/main/LICENSE)입니다. Transcribe 2 가중치도 Apache-2.0이며 패키지에 들어 있지 않습니다. `results/`의 FLEURS 문장과 `docs/audio/`의 음성(MP3 사본)은 Google, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)입니다.
