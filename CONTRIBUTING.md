# Contributing

Bug reports, results on other languages and pull requests are welcome.

## Report a bug

Open an issue with the bug template. Include the model (`nano` or `2b`), the options you passed, your GPU, and the output of:

```bash
python -c "import transcribe2_streaming, transformers, torch; print(transcribe2_streaming.__version__, transformers.__version__, torch.__version__)"
```

## Set up

```bash
git clone https://github.com/june-oh/transcribe2-streaming
cd transcribe2-streaming
pip install -e ".[test]"
pytest -q tests
```

The tests in `tests/` run without model weights, so they also run on CPU in CI. `scripts/check_library.py` runs the real model and needs a GPU and the FLEURS data (see [EXPERIMENTS.md](EXPERIMENTS.md#reproduce)).

## Change a default

The defaults were chosen on the FLEURS Korean dev split, and test ran once. A pull request that changes a default must show its effect on dev with the scripts in `scripts/`. Please do not tune on test.

## Results on other languages

The package was measured on Korean only. If you run it on another language, open an issue with the data set, the split, the settings, and CER and delay. The padding length and the 2B heads may need other values.
