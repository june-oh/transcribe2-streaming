# Claim audit: transcribe2-streaming docs vs raw results

- Verdict: **WARN** (reason_code `scope_and_evidence_gaps`)
- Generated: 2026-12-11T05:58:34+00:00; reviewer: claude subagent (same family as executor; codex reviewer unavailable)
- Total claims: 310 (the Korean and English blocks of index.template.html are counted separately)
- Status counts: ambiguous_mapping 6, config_mismatch 2, exact_match 70, missing_evidence 9, rounding_ok 218, scope_overclaim 2, unsupported_claim 3

## Summary

Every number matches the raw evidence after rounding. That covers all CER values (kocer.csv), delays, paired-bootstrap CIs (compare.txt), utterance counts (382 test / 226 dev) and head hit rates (62/97/95%). It also covers the long-window numbers, rescored with scripts/score_long.py (2.39/0.92/3.50/2.38/4.25, total 2.70 vs 2.70), the chart points and the per-utterance CERs in examples.json. No number_mismatch was found. The bold/underline marks in all three tables are correct for the rows shown. The chart point labels (app.js SETTINGS order) match their runs. The non-matches are wording, scope and missing-evidence problems. None of them changes a headline number.

Checks of note:

- **Delay column mapping.** Every delay in the documents equals `delay_ca0_mean` (computation-unaware), not `delay_mean` (computation-aware). EXPERIMENTS.md says this in its caveats, so it is not a defect in the documents. The audit brief's description of `delay_mean` was wrong. Offline runs have identical `laal_ca0`, which confirms that ca0 means compute = 0.
- `frozen_test_summary.csv` / `frozen_test_kocer.csv`: all 39 frozen runs are identical to the matching rows of `summary.csv` / `kocer.csv`.
- examples.json: the sampling rule gives the same 3 ids. The last step text equals the run's final committed text, and every step text occurs in the run events.
- Dev/test overlap: 0 shared references, 0 shared utt_ids.
- Committed-text prefix check over all test runs: every violation comes from a byte-level token that leaves U+FFFD at the end of the string (3 cases replace an already shown syllable for one step). No word-level rewrites.

## Issues and fixes

| ID | Location | Claim | Status | Evidence | Fix |
|---|---|---|---|---|---|
| C006 | README.md Install | Weights about 0.9 GB (Nano) / 4.1 GB (2B) | missing_evidence | none in raw evidence | Cite model card file sizes, or drop the sizes |
| C028 | README.md Limits | Model covers 14 languages | missing_evidence | none in raw evidence (model card) | External fact; cite the model card |
| C032 | README.md intro | Committed text is never rewritten | ambiguous_mapping | Runs: committed_text is a prefix of the next committed_text except where a byte-level token leaves U+FFFD. In 3 utterances (nano t0.64 pad, nano t1.28 pad, 2B waitk) a syllable already shown ('셰', '훌') turns into U+FFFD bytes for one step | True at token level, not at string level. Strip incomplete UTF-8 tails before committing or displaying, or say 'never rewritten at the token level'. The evidence comes from the simulator, not the package. |
| C037 | EXPERIMENTS.md Results | All AlignAtt runs use a 0.5 s step | scope_overclaim | Simulator AlignAtt runs are s0.5, but the SimulStreaming AlignAtt rows in the same section use min chunk 1.0 s (simulv3/simulturbo_alignatt_s1_vac) | Say 'All AlignAtt runs in our simulator use a 0.5 s step' |
| C069 | EXPERIMENTS.md Before/after | seed 42 | missing_evidence | not recorded in compare.txt | Write the seed into the compare.txt output |
| C120 | EXPERIMENTS.md Caveats | The same code measured RTF 0.11 in one session and 0.23 in another | ambiguous_mapping | test nano t0.64 no-pad rtf 0.109 vs test nano t0.64 pad0.32 rtf 0.229 (different configs); dev nano t0.64 no-pad and pad both 0.234 | Name the two runs, e.g. nano t0.64 no-pad: 0.109 (test session) vs 0.234 (dev session). On test, 0.11 and 0.23 come from different configs |
| C121 | EXPERIMENTS.md Caveats | FLEURS utterances are under 26 s | scope_overclaim | test max dur 25.80 s; dev max dur 29.76 s | Say 'FLEURS-ko test utterances are under 26 s (dev max 29.8 s)' |
| C122 | EXPERIMENTS.md Caveats | Transcribe 2's 35 s window | missing_evidence | none in raw evidence | Cite the model card or config |
| C123 | EXPERIMENTS.md Caveats | Long-form audio needs a sliding window, and that is not covered here | unsupported_claim | Contradicted by the EXPERIMENTS 'Long audio' section and README Limits (30 s sliding window, long_window_nano.json) | Stale sentence. Replace with 'The package slides a 30 s window; see Long audio below' |
| C125 | EXPERIMENTS.md Package check | Final text same for 382 of 382 utterances | missing_evidence | no saved check_library output in raw evidence | Save the check_library.py output under results/test/ |
| C158 | index.template.html [ko] Why silence | 66% of differing characters were committed near the input end | missing_evidence | no stream_diag output in raw evidence | Save the stream_diag.py output (split, run pair, definition of 'near the end') under results/ |
| C207 | index.template.html [ko] Paired | 2B balanced is 3.05 points below SimulStreaming large-v3 [2.19, 4.04] | ambiguous_mapping | compare.txt uses simulv3_alignatt_s1_vac; Table 2 shows two large-v3 rows (min chunk 0.5 s and 1.0 s) | Add 'min chunk 1.0 s' to the bullet |
| C211 | index.template.html [ko] Paired | whisper_streaming often broke down because of faster-whisper's temperature fallback | unsupported_claim | wsturbo_la2_s1_vac_T0 (fallback off) is worse: 86.86% vs 23.17%; EXPERIMENTS reports the same | The ablation does not support the causal claim. Say 'often broke down (repo defaults: beam 5 + temperature fallback; turning fallback off made it worse, 86.9%)' |
| C214 | index.template.html [ko] Settings | Shared: 0.5 s steps, output from the 2nd speech step, Silero VAD, bfloat16, greedy decoding | config_mismatch | True only for the simulator runs. Nemotron uses 80-1120 ms chunks, official SimulStreaming uses min chunk 0.5/1.0 s, and whisper_streaming uses beam 5 + temperature fallback (EXPERIMENTS caveat) | Label the bullet 'Our simulator (Transcribe 2 and Whisper AlignAtt)', or list the Nemotron and official settings separately |
| C215 | index.template.html [ko] Limits | RTF 0.11 vs 0.23 for the same code | ambiguous_mapping | see the EXPERIMENTS caveat: on test, 0.109 and 0.229 are no-pad vs pad runs | Name the runs, as in EXPERIMENTS |
| C216 | index.template.html [ko] Limits | 14 languages | missing_evidence | none in raw evidence | Cite the model card |
| C223 | index.template.html [en] Why silence | 66% of differing characters were committed near the input end | missing_evidence | no stream_diag output in raw evidence | Save the stream_diag.py output (split, run pair, definition of 'near the end') under results/ |
| C272 | index.template.html [en] Paired | 2B balanced is 3.05 points below SimulStreaming large-v3 [2.19, 4.04] | ambiguous_mapping | compare.txt uses simulv3_alignatt_s1_vac; Table 2 shows two large-v3 rows (min chunk 0.5 s and 1.0 s) | Add 'min chunk 1.0 s' to the bullet |
| C276 | index.template.html [en] Paired | whisper_streaming often broke down because of faster-whisper's temperature fallback | unsupported_claim | wsturbo_la2_s1_vac_T0 (fallback off) is worse: 86.86% vs 23.17%; EXPERIMENTS reports the same | The ablation does not support the causal claim. Say 'often broke down (repo defaults: beam 5 + temperature fallback; turning fallback off made it worse, 86.9%)' |
| C279 | index.template.html [en] Settings | Shared: 0.5 s steps, output from the 2nd speech step, Silero VAD, bfloat16, greedy decoding | config_mismatch | True only for the simulator runs. Nemotron uses 80-1120 ms chunks, official SimulStreaming uses min chunk 0.5/1.0 s, and whisper_streaming uses beam 5 + temperature fallback (EXPERIMENTS caveat) | Label the bullet 'Our simulator (Transcribe 2 and Whisper AlignAtt)', or list the Nemotron and official settings separately |
| C280 | index.template.html [en] Limits | RTF 0.11 vs 0.23 for the same code | ambiguous_mapping | see the EXPERIMENTS caveat: on test, 0.109 and 0.229 are no-pad vs pad runs | Name the runs, as in EXPERIMENTS |
| C281 | index.template.html [en] Limits | 14 languages | missing_evidence | none in raw evidence | Cite the model card |

## Full claim table

| ID | Location | Claim | Evidence | Status |
|---|---|---|---|---|
| C001 | README.md chart alt text | 2B 2.14% at 0.26 s | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32: 0.021391, 0.2572 | rounding_ok |
| C002 | README.md chart alt text | Nano 3.57% at 0.34 s | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.32_k2_pad0.32: 0.035710, 0.3377 | rounding_ok |
| C003 | README.md chart alt text | Whisper turbo thr0.32 3.17% at 0.27 s | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t0.32_k2: 0.031710, 0.2652 | rounding_ok |
| C004 | README.md chart alt text | Nemotron 560 ms 4.53% at 0.25 s | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) nemotron_cache_L6_560ms: 0.045275, 0.2462 | rounding_ok |
| C005 | README.md chart alt text | SimulStreaming large-v3 min chunk 1.0 s 4.78% at 0.64 s | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) simulv3_alignatt_s1_vac: 0.047826, 0.6351 | rounding_ok |
| C006 | README.md Install | Weights about 0.9 GB (Nano) / 4.1 GB (2B) | none in raw evidence | missing_evidence |
| C007 | README.md How it works | step 0.5 s, pad 0.32 s | run names *_s0.5_*_pad0.32; src core.py defaults step=0.5, pad=0.32 | exact_match |
| C008 | README.md How it works | Default L-2 heads on 2B point at the spoken word only 62% of the time | results/dev/heads_cohere2b.json sets.default_L-2_all.hit=0.61998 | rounding_ok |
| C009 | README.md Accuracy | FLEURS Korean test, 382 utterances | kocer.csv utts=382 for every run; 382 lines per run file | exact_match |
| C010 | README.md Accuracy table | 2B low: CER 2.14% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 kocer=0.021391 | rounding_ok |
| C011 | README.md Accuracy table | 2B low: delay 0.26 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 =0.2572 | rounding_ok |
| C012 | README.md Accuracy table | 2B balanced: CER 1.73% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 kocer=0.017333 | rounding_ok |
| C013 | README.md Accuracy table | 2B balanced: delay 0.58 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 =0.5786 | rounding_ok |
| C014 | README.md Accuracy table | 2B accurate: CER 1.52% | results/test/kocer.csv cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 kocer=0.015246 | rounding_ok |
| C015 | README.md Accuracy table | 2B accurate: delay 1.22 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 =1.2205 | rounding_ok |
| C016 | README.md Accuracy table | Nano low: CER 3.57% | results/test/kocer.csv nano_alignatt_s0.5_t0.32_k2_pad0.32 kocer=0.035710 | rounding_ok |
| C017 | README.md Accuracy table | Nano low: delay 0.34 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.32_k2_pad0.32 =0.3377 | rounding_ok |
| C018 | README.md Accuracy table | Nano balanced: CER 3.12% | results/test/kocer.csv nano_alignatt_s0.5_t0.64_k2_pad0.32 kocer=0.031188 | rounding_ok |
| C019 | README.md Accuracy table | Nano balanced: delay 0.66 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.64_k2_pad0.32 =0.6573 | rounding_ok |
| C020 | README.md Accuracy table | Nano accurate: CER 2.51% | results/test/kocer.csv nano_alignatt_s0.5_t1.28_k2_pad0.32 kocer=0.025101 | rounding_ok |
| C021 | README.md Accuracy table | Nano accurate: delay 1.30 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t1.28_k2_pad0.32 =1.2961 | rounding_ok |
| C022 | README.md Accuracy table | Bold/underline CER: 1.52 best, 1.73 second | column values 2.14,1.73,1.52,3.57,3.12,2.51 | exact_match |
| C023 | README.md Accuracy table | Bold/underline delay: 0.26 best, 0.34 second | column values 0.26,0.58,1.22,0.34,0.66,1.30 | exact_match |
| C024 | README.md Accuracy table | latency presets 0.32/0.64/1.28 s | run names t0.32/t0.64/t1.28; core.py LATENCY | exact_match |
| C025 | README.md Accuracy | Offline 2B 1.44% | results/test/kocer.csv cohere2b_offline=0.014377 | rounding_ok |
| C026 | README.md Accuracy | Offline Nano 1.98% | results/test/kocer.csv nano_offline=0.019768 | rounding_ok |
| C027 | README.md Accuracy | Nemotron 0.6B 4.53% at 0.25 s | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) nemotron_cache_L6_560ms: 0.045275, 0.2462 | rounding_ok |
| C028 | README.md Limits | Model covers 14 languages | none in raw evidence (model card) | missing_evidence |
| C029 | README.md Limits | 51 test utterances joined into five ~2 min recordings | long_window_nano.json: 11+10+9+11+10 utt_ids; dur 127.1-134.3 s | exact_match |
| C030 | README.md Limits | Sliding window CER equals per-utterance CER, 2.70% (Nano, balanced) | scripts/score_long.py re-run on long_window_nano.json + nano_alignatt_s0.5_t0.64_k2_pad0.32: 2.70% / 2.70% | exact_match |
| C031 | README.md Limits | RTF about 0.3 on RTX 4090 | long_window_nano.json rtf 0.283-0.317 | rounding_ok |
| C032 | README.md intro | Committed text is never rewritten | Runs: committed_text is a prefix of the next committed_text except where a byte-level token leaves U+FFFD. In 3 utterances (nano t0.64 pad, nano t1.28 pad, 2B waitk) a syllable already shown ('셰', '훌') turns into U+FFFD bytes for one step | ambiguous_mapping |
| C033 | EXPERIMENTS.md setup | 2B default L-2 heads 62% | heads_cohere2b.json default_L-2_all.hit=0.6200 | rounding_ok |
| C034 | EXPERIMENTS.md setup | Six heads picked on dev hit about 97% | heads_cohere2b.json top6.hit=0.9703 (same heads as core.py TUNED_HEADS) | rounding_ok |
| C035 | EXPERIMENTS.md setup | Nano default hits 95% | heads_nano.json default_L-2_all.hit=0.9492 | rounding_ok |
| C036 | EXPERIMENTS.md Results | 382 utterances, kocer 0.5.3 | kocer.csv utts=382; compare.txt header 'kocer 0.5.3' | exact_match |
| C037 | EXPERIMENTS.md Results | All AlignAtt runs use a 0.5 s step | Simulator AlignAtt runs are s0.5, but the SimulStreaming AlignAtt rows in the same section use min chunk 1.0 s (simulv3/simulturbo_alignatt_s1_vac) | scope_overclaim |
| C038 | EXPERIMENTS.md Before/after table (before) | Nano 0.32: CER 4.63% | results/test/kocer.csv nano_alignatt_s0.5_t0.32_k2 kocer=0.046319 | rounding_ok |
| C039 | EXPERIMENTS.md Before/after table (before) | Nano 0.32: delay 0.22 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.32_k2 =0.2173 | rounding_ok |
| C040 | EXPERIMENTS.md Before/after table (after) | Nano 0.32: CER 3.57% | results/test/kocer.csv nano_alignatt_s0.5_t0.32_k2_pad0.32 kocer=0.035710 | rounding_ok |
| C041 | EXPERIMENTS.md Before/after table (after) | Nano 0.32: delay 0.34 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.32_k2_pad0.32 =0.3377 | rounding_ok |
| C042 | EXPERIMENTS.md Before/after table | Nano 0.32 delta CER -1.06 [-1.85, -0.48] | results/test/compare.txt matching block | exact_match |
| C043 | EXPERIMENTS.md Before/after table (before) | Nano 0.64: CER 3.75% | results/test/kocer.csv nano_alignatt_s0.5_t0.64_k2 kocer=0.037507 | rounding_ok |
| C044 | EXPERIMENTS.md Before/after table (before) | Nano 0.64: delay 0.56 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.64_k2 =0.5608 | rounding_ok |
| C045 | EXPERIMENTS.md Before/after table (after) | Nano 0.64: CER 3.12% | results/test/kocer.csv nano_alignatt_s0.5_t0.64_k2_pad0.32 kocer=0.031188 | rounding_ok |
| C046 | EXPERIMENTS.md Before/after table (after) | Nano 0.64: delay 0.66 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.64_k2_pad0.32 =0.6573 | rounding_ok |
| C047 | EXPERIMENTS.md Before/after table | Nano 0.64 delta CER -0.63 [-1.38, -0.14] | results/test/compare.txt matching block | exact_match |
| C048 | EXPERIMENTS.md Before/after table (before) | Nano 1.28: CER 2.79% | results/test/kocer.csv nano_alignatt_s0.5_t1.28_k2 kocer=0.027884 | rounding_ok |
| C049 | EXPERIMENTS.md Before/after table (before) | Nano 1.28: delay 1.25 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t1.28_k2 =1.2546 | rounding_ok |
| C050 | EXPERIMENTS.md Before/after table (after) | Nano 1.28: CER 2.51% | results/test/kocer.csv nano_alignatt_s0.5_t1.28_k2_pad0.32 kocer=0.025101 | rounding_ok |
| C051 | EXPERIMENTS.md Before/after table (after) | Nano 1.28: delay 1.30 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t1.28_k2_pad0.32 =1.2961 | rounding_ok |
| C052 | EXPERIMENTS.md Before/after table | Nano 1.28 delta CER -0.28 [-0.93, +0.09] | results/test/compare.txt matching block | exact_match |
| C053 | EXPERIMENTS.md Before/after table (before) | 2B 0.32: CER 2.70% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.32_k2 kocer=0.027014 | rounding_ok |
| C054 | EXPERIMENTS.md Before/after table (before) | 2B 0.32: delay 0.19 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2 =0.1913 | rounding_ok |
| C055 | EXPERIMENTS.md Before/after table (after) | 2B 0.32: CER 2.14% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 kocer=0.021391 | rounding_ok |
| C056 | EXPERIMENTS.md Before/after table (after) | 2B 0.32: delay 0.26 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 =0.2572 | rounding_ok |
| C057 | EXPERIMENTS.md Before/after table | 2B 0.32 delta CER -0.56 [-0.95, -0.24] | results/test/compare.txt matching block | exact_match |
| C058 | EXPERIMENTS.md Before/after table (before) | 2B 0.64: CER 1.84% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.64_k2 kocer=0.018377 | rounding_ok |
| C059 | EXPERIMENTS.md Before/after table (before) | 2B 0.64: delay 0.56 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.64_k2 =0.5646 | rounding_ok |
| C060 | EXPERIMENTS.md Before/after table (after) | 2B 0.64: CER 1.73% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 kocer=0.017333 | rounding_ok |
| C061 | EXPERIMENTS.md Before/after table (after) | 2B 0.64: delay 0.58 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 =0.5786 | rounding_ok |
| C062 | EXPERIMENTS.md Before/after table | 2B 0.64 delta CER -0.10 [-0.25, +0.03] | results/test/compare.txt matching block | exact_match |
| C063 | EXPERIMENTS.md Before/after table (before) | 2B 1.28: CER 1.62% | results/test/kocer.csv cohere2b_alignatt_s0.5_t1.28_k2 kocer=0.016174 | rounding_ok |
| C064 | EXPERIMENTS.md Before/after table (before) | 2B 1.28: delay 1.24 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t1.28_k2 =1.2414 | rounding_ok |
| C065 | EXPERIMENTS.md Before/after table (after) | 2B 1.28: CER 1.52% | results/test/kocer.csv cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 kocer=0.015246 | rounding_ok |
| C066 | EXPERIMENTS.md Before/after table (after) | 2B 1.28: delay 1.22 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 =1.2205 | rounding_ok |
| C067 | EXPERIMENTS.md Before/after table | 2B 1.28 delta CER -0.09 [-0.19, -0.01] | results/test/compare.txt matching block | exact_match |
| C068 | EXPERIMENTS.md Before/after | Paired bootstrap 10,000 resamples | compare.txt '10,000 bootstrap resamples' | exact_match |
| C069 | EXPERIMENTS.md Before/after | seed 42 | not recorded in compare.txt | missing_evidence |
| C070 | EXPERIMENTS.md Before/after | Padding adds about 0.1 s of delay at the lowest threshold | Nano 0.217->0.338 (+0.12), 2B 0.191->0.257 (+0.07) | rounding_ok |
| C071 | EXPERIMENTS.md Before/after | Nano pad thr0.32 (3.57%, 0.34 s) beats Nano no-pad thr0.64 (3.75%, 0.56 s) | kocer 0.035710 vs 0.037507; ca0 0.3377 vs 0.5608 (point estimates, no paired CI) | rounding_ok |
| C072 | EXPERIMENTS.md Other systems table | 2B low: CER 2.14% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 kocer=0.021391 | rounding_ok |
| C073 | EXPERIMENTS.md Other systems table | 2B low: delay 0.26 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 =0.2572 | rounding_ok |
| C074 | EXPERIMENTS.md Other systems table | 2B balanced: CER 1.73% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 kocer=0.017333 | rounding_ok |
| C075 | EXPERIMENTS.md Other systems table | 2B balanced: delay 0.58 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 =0.5786 | rounding_ok |
| C076 | EXPERIMENTS.md Other systems table | Nano low: CER 3.57% | results/test/kocer.csv nano_alignatt_s0.5_t0.32_k2_pad0.32 kocer=0.035710 | rounding_ok |
| C077 | EXPERIMENTS.md Other systems table | Nano low: delay 0.34 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.32_k2_pad0.32 =0.3377 | rounding_ok |
| C078 | EXPERIMENTS.md Other systems table | Nano balanced: CER 3.12% | results/test/kocer.csv nano_alignatt_s0.5_t0.64_k2_pad0.32 kocer=0.031188 | rounding_ok |
| C079 | EXPERIMENTS.md Other systems table | Nano balanced: delay 0.66 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.64_k2_pad0.32 =0.6573 | rounding_ok |
| C080 | EXPERIMENTS.md Other systems table | Whisper turbo thr0.32: CER 3.17% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t0.32_k2 kocer=0.031710 | rounding_ok |
| C081 | EXPERIMENTS.md Other systems table | Whisper turbo thr0.32: delay 0.27 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t0.32_k2 =0.2652 | rounding_ok |
| C082 | EXPERIMENTS.md Other systems table | Whisper turbo thr0.64: CER 2.77% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t0.64_k2 kocer=0.027652 | rounding_ok |
| C083 | EXPERIMENTS.md Other systems table | Whisper turbo thr0.64: delay 0.59 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t0.64_k2 =0.5895 | rounding_ok |
| C084 | EXPERIMENTS.md Other systems table | Nemotron 80 ms: CER 5.13% | results/test/kocer.csv nemotron_cache_L0_80ms kocer=0.051304 | rounding_ok |
| C085 | EXPERIMENTS.md Other systems table | Nemotron 80 ms: delay 0.09 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L0_80ms =0.0871 | rounding_ok |
| C086 | EXPERIMENTS.md Other systems table | Nemotron 320 ms: CER 4.71% | results/test/kocer.csv nemotron_cache_L3_320ms kocer=0.047130 | rounding_ok |
| C087 | EXPERIMENTS.md Other systems table | Nemotron 320 ms: delay 0.15 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L3_320ms =0.1494 | rounding_ok |
| C088 | EXPERIMENTS.md Other systems table | Nemotron 560 ms: CER 4.53% | results/test/kocer.csv nemotron_cache_L6_560ms kocer=0.045275 | rounding_ok |
| C089 | EXPERIMENTS.md Other systems table | Nemotron 560 ms: delay 0.25 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L6_560ms =0.2462 | rounding_ok |
| C090 | EXPERIMENTS.md Other systems table | Nemotron 1120 ms: CER 4.47% | results/test/kocer.csv nemotron_cache_L13_1120ms kocer=0.044696 | rounding_ok |
| C091 | EXPERIMENTS.md Other systems table | Nemotron 1120 ms: delay 0.50 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L13_1120ms =0.5041 | rounding_ok |
| C092 | EXPERIMENTS.md Other systems table | SimulStreaming large-v3 min chunk 1.0 s: CER 4.78% | results/test/kocer.csv simulv3_alignatt_s1_vac kocer=0.047826 | rounding_ok |
| C093 | EXPERIMENTS.md Other systems table | SimulStreaming large-v3 min chunk 1.0 s: delay 0.64 s | results/test/summary.csv (delay_ca0_mean) simulv3_alignatt_s1_vac =0.6351 | rounding_ok |
| C094 | EXPERIMENTS.md Other systems table | SimulStreaming large-v3-turbo min chunk 1.0 s: CER 7.91% | results/test/kocer.csv simulturbo_alignatt_s1_vac kocer=0.079130 | rounding_ok |
| C095 | EXPERIMENTS.md Other systems table | SimulStreaming large-v3-turbo min chunk 1.0 s: delay 0.71 s | results/test/summary.csv (delay_ca0_mean) simulturbo_alignatt_s1_vac =0.7060 | rounding_ok |
| C096 | EXPERIMENTS.md Other systems table | whisper_streaming LA-2 min chunk 1.0 s: CER 23.17% | results/test/kocer.csv wsturbo_la2_s1_vac kocer=0.231652 | rounding_ok |
| C097 | EXPERIMENTS.md Other systems table | whisper_streaming LA-2 min chunk 1.0 s: delay 1.69 s | results/test/summary.csv (delay_ca0_mean) wsturbo_la2_s1_vac =1.6881 | rounding_ok |
| C098 | EXPERIMENTS.md Other systems table | Official rows: min chunk 1.0 s, VAC | run names simulv3/simulturbo_alignatt_s1_vac, wsturbo_la2_s1_vac | exact_match |
| C099 | EXPERIMENTS.md Other systems table | Bold/underline CER: 1.73 best, 2.14 second | 13 rows shown | exact_match |
| C100 | EXPERIMENTS.md Other systems table | Bold/underline delay: 0.09 best, 0.15 second | 13 rows shown | exact_match |
| C101 | EXPERIMENTS.md Offline references | Offline 2B 1.44% | results/test/kocer.csv cohere2b_offline=0.014377 | rounding_ok |
| C102 | EXPERIMENTS.md Offline references | Offline Nano 1.98% | results/test/kocer.csv nano_offline=0.019768 | rounding_ok |
| C103 | EXPERIMENTS.md Offline references | Offline Whisper turbo 2.08% | results/test/kocer.csv whisper_turbo_offline=0.020812 | rounding_ok |
| C104 | EXPERIMENTS.md Offline references | Offline Nemotron 4.72% | results/test/kocer.csv nemotron_offline=0.047188 | rounding_ok |
| C105 | EXPERIMENTS.md Paired | Nano thr0.32 vs Nemotron 560 ms: -0.96 [-1.64, -0.13] | compare.txt | exact_match |
| C106 | EXPERIMENTS.md Paired | 2B thr0.32 vs Whisper turbo thr0.32: -1.03 [-1.37, -0.71] | compare.txt | exact_match |
| C107 | EXPERIMENTS.md Paired | 2B thr0.64 vs SimulStreaming large-v3: -3.05 [-4.04, -2.19] | compare.txt (simulv3_alignatt_s1_vac; only large-v3 row in this table) | exact_match |
| C108 | EXPERIMENTS.md Paired | Nano thr0.64 vs Whisper turbo thr0.64: no significant difference | compare.txt -0.35 [-1.14, +0.25], no * | exact_match |
| C109 | EXPERIMENTS.md Paired | summary.csv has FTL, final lag, LAAL, RTF, erasure | summary.csv columns ftl, final_lag, laal, rtf, erasure | exact_match |
| C110 | EXPERIMENTS.md Dev table | Baseline 3.42% / 0.56 s | results/dev/kocer.csv + summary.csv: nano_alignatt_s0.5_t0.64_k2 kocer 0.034186, ca0 0.5550 | rounding_ok |
| C111 | EXPERIMENTS.md Dev table | Pad 0.16: 3.00% | results/dev/kocer.csv + summary.csv: ..._pad0.16 kocer 0.029986 | rounding_ok |
| C112 | EXPERIMENTS.md Dev table | Pad 0.32: 2.86% (bold, best) | results/dev/kocer.csv + summary.csv: ..._pad0.32 kocer 0.028619 | rounding_ok |
| C113 | EXPERIMENTS.md Dev table | Pad 0.64: 3.04% | results/dev/kocer.csv + summary.csv: ..._pad0.64 kocer 0.030384 | rounding_ok |
| C114 | EXPERIMENTS.md Dev table | Pad 1.28: 3.16% | results/dev/kocer.csv + summary.csv: ..._pad1.28 kocer 0.031647 | rounding_ok |
| C115 | EXPERIMENTS.md Dev table | Hold last eojeol: 2.71% / 1.11 s | results/dev/kocer.csv + summary.csv: ..._t0.64_k2_hold1 kocer 0.027060, ca0 1.1088 | rounding_ok |
| C116 | EXPERIMENTS.md Dev table | thr 0.16 + hold: 3.48% / 0.63 s, worse than padding | results/dev/kocer.csv + summary.csv: nano_alignatt_s0.5_t0.16_k2_hold1 kocer 0.034770, ca0 0.6284 vs pad0.32 2.86% / 0.617 | rounding_ok |
| C117 | EXPERIMENTS.md Dev table | p(best)-p(EOS)<0.5: 3.30% / 0.88 s | results/dev/kocer.csv + summary.csv: ..._em0.5 kocer 0.033010, ca0 0.8799 | rounding_ok |
| C118 | EXPERIMENTS.md Dev table | Top-2 heads (Nano): 3.53% / 0.53 s | results/dev/kocer.csv + summary.csv: ..._hdtop2 kocer 0.035260, ca0 0.5315 | rounding_ok |
| C119 | EXPERIMENTS.md Dev table | Dev 226 utterances, no sentence shared with test | dev runs have 226 lines; 0 shared refs and 0 shared utt_ids with test | exact_match |
| C120 | EXPERIMENTS.md Caveats | The same code measured RTF 0.11 in one session and 0.23 in another | test nano t0.64 no-pad rtf 0.109 vs test nano t0.64 pad0.32 rtf 0.229 (different configs); dev nano t0.64 no-pad and pad both 0.234 | ambiguous_mapping |
| C121 | EXPERIMENTS.md Caveats | FLEURS utterances are under 26 s | test max dur 25.80 s; dev max dur 29.76 s | scope_overclaim |
| C122 | EXPERIMENTS.md Caveats | Transcribe 2's 35 s window | none in raw evidence | missing_evidence |
| C123 | EXPERIMENTS.md Caveats | Long-form audio needs a sliding window, and that is not covered here | Contradicted by the EXPERIMENTS 'Long audio' section and README Limits (30 s sliding window, long_window_nano.json) | unsupported_claim |
| C124 | EXPERIMENTS.md Caveats | whisper_streaming --no-fallback: 86.9% | wsturbo_la2_s1_vac_T0 kocer 0.868638 | rounding_ok |
| C125 | EXPERIMENTS.md Package check | Final text same for 382 of 382 utterances | no saved check_library output in raw evidence | missing_evidence |
| C126 | EXPERIMENTS.md Long audio table | Rec 1 length 134.3 s | long_window_nano.json dur=134.32 | rounding_ok |
| C127 | EXPERIMENTS.md Long audio table | Rec 1 long-window CER 2.39% | score_long.py re-run | exact_match |
| C128 | EXPERIMENTS.md Long audio table | Rec 1 one-by-one CER 1.99% | score_long.py re-run | exact_match |
| C129 | EXPERIMENTS.md Long audio table | Rec 1 RTF 0.32 | long_window_nano.json rtf=0.3173 | rounding_ok |
| C130 | EXPERIMENTS.md Long audio table | Rec 1 slowest step 0.57 s | long_window_nano.json step_max=0.57 | rounding_ok |
| C131 | EXPERIMENTS.md Long audio table | Rec 2 length 129.4 s | long_window_nano.json dur=129.44 | rounding_ok |
| C132 | EXPERIMENTS.md Long audio table | Rec 2 long-window CER 0.92% | score_long.py re-run | exact_match |
| C133 | EXPERIMENTS.md Long audio table | Rec 2 one-by-one CER 1.15% | score_long.py re-run | exact_match |
| C134 | EXPERIMENTS.md Long audio table | Rec 2 RTF 0.29 | long_window_nano.json rtf=0.2914 | rounding_ok |
| C135 | EXPERIMENTS.md Long audio table | Rec 2 slowest step 0.26 s | long_window_nano.json step_max=0.2616 | rounding_ok |
| C136 | EXPERIMENTS.md Long audio table | Rec 3 length 131.3 s | long_window_nano.json dur=131.28 | rounding_ok |
| C137 | EXPERIMENTS.md Long audio table | Rec 3 long-window CER 3.50% | score_long.py re-run | exact_match |
| C138 | EXPERIMENTS.md Long audio table | Rec 3 one-by-one CER 3.50% | score_long.py re-run | exact_match |
| C139 | EXPERIMENTS.md Long audio table | Rec 3 RTF 0.29 | long_window_nano.json rtf=0.2851 | rounding_ok |
| C140 | EXPERIMENTS.md Long audio table | Rec 3 slowest step 0.23 s | long_window_nano.json step_max=0.2268 | rounding_ok |
| C141 | EXPERIMENTS.md Long audio table | Rec 4 length 127.1 s | long_window_nano.json dur=127.12 | rounding_ok |
| C142 | EXPERIMENTS.md Long audio table | Rec 4 long-window CER 2.38% | score_long.py re-run | exact_match |
| C143 | EXPERIMENTS.md Long audio table | Rec 4 one-by-one CER 2.62% | score_long.py re-run | exact_match |
| C144 | EXPERIMENTS.md Long audio table | Rec 4 RTF 0.28 | long_window_nano.json rtf=0.2833 | rounding_ok |
| C145 | EXPERIMENTS.md Long audio table | Rec 4 slowest step 0.21 s | long_window_nano.json step_max=0.2091 | rounding_ok |
| C146 | EXPERIMENTS.md Long audio table | Rec 5 length 128.7 s | long_window_nano.json dur=128.72 | rounding_ok |
| C147 | EXPERIMENTS.md Long audio table | Rec 5 long-window CER 4.25% | score_long.py re-run | exact_match |
| C148 | EXPERIMENTS.md Long audio table | Rec 5 one-by-one CER 4.25% | score_long.py re-run | exact_match |
| C149 | EXPERIMENTS.md Long audio table | Rec 5 RTF 0.30 | long_window_nano.json rtf=0.2983 | rounding_ok |
| C150 | EXPERIMENTS.md Long audio table | Rec 5 slowest step 0.21 s | long_window_nano.json step_max=0.2104 | rounding_ok |
| C151 | EXPERIMENTS.md Long audio table | All: 51 utterances, 10.8 min | 51 utt_ids; sum dur 650.88 s = 10.85 min | rounding_ok |
| C152 | EXPERIMENTS.md Long audio table | All: 2.70% long / 2.70% one-by-one | score_long.py re-run: 2.70 / 2.70 | exact_match |
| C153 | index.template.html [ko] lede | 382 FLEURS Korean sentences, RTX 4090 | kocer.csv utts=382 | exact_match |
| C154 | index.template.html [ko] lede | 2B: 0.26 s mean delay, 2.14% CER | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32: 0.021391, 0.2572 | rounding_ok |
| C155 | index.template.html [ko] lede | More accurate than Nemotron 3.5 Streaming | 2.14% vs best Nemotron 4.47% (any chunk) | exact_match |
| C156 | index.template.html [ko] chart note | whisper_streaming 23.2%, 1.69 s | wsturbo_la2_s1_vac 0.231652, 1.6881 | rounding_ok |
| C157 | index.template.html [ko] Fixed cuts | 3 s pieces: Nano CER 6.54% | nano_cut_c3 kocer 0.065391 | rounding_ok |
| C158 | index.template.html [ko] Why silence | 66% of differing characters were committed near the input end | no stream_diag output in raw evidence | missing_evidence |
| C159 | index.template.html [ko] Why silence | Pad length chosen on dev among 0.16/0.32/0.64/1.28 s | dev runs ..._pad0.16/0.32/0.64/1.28 exist; 0.32 has the lowest CER | exact_match |
| C160 | index.template.html [ko] heads | 2B default heads right 62% | heads_cohere2b.json 0.6200 | rounding_ok |
| C161 | index.template.html [ko] heads | 2B six heads 97% | heads_cohere2b.json top6 0.9703 | rounding_ok |
| C162 | index.template.html [ko] heads | Nano default 95% | heads_nano.json 0.9492 | rounding_ok |
| C163 | index.template.html [ko] results | Five systems, same 382 sentences | 5 system families in chart/table; utts=382 | exact_match |
| C164 | index.template.html [ko] Table 2 | 2B low: CER 2.14% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 kocer=0.021391 | rounding_ok |
| C165 | index.template.html [ko] Table 2 | 2B low: delay 0.26 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 =0.2572 | rounding_ok |
| C166 | index.template.html [ko] Table 2 | 2B balanced: CER 1.73% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 kocer=0.017333 | rounding_ok |
| C167 | index.template.html [ko] Table 2 | 2B balanced: delay 0.58 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 =0.5786 | rounding_ok |
| C168 | index.template.html [ko] Table 2 | 2B accurate: CER 1.52% | results/test/kocer.csv cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 kocer=0.015246 | rounding_ok |
| C169 | index.template.html [ko] Table 2 | 2B accurate: delay 1.22 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 =1.2205 | rounding_ok |
| C170 | index.template.html [ko] Table 2 | Nano low: CER 3.57% | results/test/kocer.csv nano_alignatt_s0.5_t0.32_k2_pad0.32 kocer=0.035710 | rounding_ok |
| C171 | index.template.html [ko] Table 2 | Nano low: delay 0.34 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.32_k2_pad0.32 =0.3377 | rounding_ok |
| C172 | index.template.html [ko] Table 2 | Nano balanced: CER 3.12% | results/test/kocer.csv nano_alignatt_s0.5_t0.64_k2_pad0.32 kocer=0.031188 | rounding_ok |
| C173 | index.template.html [ko] Table 2 | Nano balanced: delay 0.66 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.64_k2_pad0.32 =0.6573 | rounding_ok |
| C174 | index.template.html [ko] Table 2 | Nano accurate: CER 2.51% | results/test/kocer.csv nano_alignatt_s0.5_t1.28_k2_pad0.32 kocer=0.025101 | rounding_ok |
| C175 | index.template.html [ko] Table 2 | Nano accurate: delay 1.30 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t1.28_k2_pad0.32 =1.2961 | rounding_ok |
| C176 | index.template.html [ko] Table 2 | Whisper turbo thr0.32: CER 3.17% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t0.32_k2 kocer=0.031710 | rounding_ok |
| C177 | index.template.html [ko] Table 2 | Whisper turbo thr0.32: delay 0.27 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t0.32_k2 =0.2652 | rounding_ok |
| C178 | index.template.html [ko] Table 2 | Whisper turbo thr0.64: CER 2.77% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t0.64_k2 kocer=0.027652 | rounding_ok |
| C179 | index.template.html [ko] Table 2 | Whisper turbo thr0.64: delay 0.59 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t0.64_k2 =0.5895 | rounding_ok |
| C180 | index.template.html [ko] Table 2 | Whisper turbo thr1.28: CER 2.29% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t1.28_k2 kocer=0.022899 | rounding_ok |
| C181 | index.template.html [ko] Table 2 | Whisper turbo thr1.28: delay 1.22 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t1.28_k2 =1.2234 | rounding_ok |
| C182 | index.template.html [ko] Table 2 | Nemotron 80 ms: CER 5.13% | results/test/kocer.csv nemotron_cache_L0_80ms kocer=0.051304 | rounding_ok |
| C183 | index.template.html [ko] Table 2 | Nemotron 80 ms: delay 0.09 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L0_80ms =0.0871 | rounding_ok |
| C184 | index.template.html [ko] Table 2 | Nemotron 320 ms: CER 4.71% | results/test/kocer.csv nemotron_cache_L3_320ms kocer=0.047130 | rounding_ok |
| C185 | index.template.html [ko] Table 2 | Nemotron 320 ms: delay 0.15 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L3_320ms =0.1494 | rounding_ok |
| C186 | index.template.html [ko] Table 2 | Nemotron 560 ms: CER 4.53% | results/test/kocer.csv nemotron_cache_L6_560ms kocer=0.045275 | rounding_ok |
| C187 | index.template.html [ko] Table 2 | Nemotron 560 ms: delay 0.25 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L6_560ms =0.2462 | rounding_ok |
| C188 | index.template.html [ko] Table 2 | Nemotron 1120 ms: CER 4.47% | results/test/kocer.csv nemotron_cache_L13_1120ms kocer=0.044696 | rounding_ok |
| C189 | index.template.html [ko] Table 2 | Nemotron 1120 ms: delay 0.50 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L13_1120ms =0.5041 | rounding_ok |
| C190 | index.template.html [ko] Table 2 | SimulStreaming large-v3 min chunk 0.5 s: CER 7.06% | results/test/kocer.csv simulv3_alignatt_s0.5_vac kocer=0.070609 | rounding_ok |
| C191 | index.template.html [ko] Table 2 | SimulStreaming large-v3 min chunk 0.5 s: delay 0.39 s | results/test/summary.csv (delay_ca0_mean) simulv3_alignatt_s0.5_vac =0.3892 | rounding_ok |
| C192 | index.template.html [ko] Table 2 | SimulStreaming large-v3 min chunk 1.0 s: CER 4.78% | results/test/kocer.csv simulv3_alignatt_s1_vac kocer=0.047826 | rounding_ok |
| C193 | index.template.html [ko] Table 2 | SimulStreaming large-v3 min chunk 1.0 s: delay 0.64 s | results/test/summary.csv (delay_ca0_mean) simulv3_alignatt_s1_vac =0.6351 | rounding_ok |
| C194 | index.template.html [ko] Table 2 | SimulStreaming large-v3-turbo min chunk 1.0 s: CER 7.91% | results/test/kocer.csv simulturbo_alignatt_s1_vac kocer=0.079130 | rounding_ok |
| C195 | index.template.html [ko] Table 2 | SimulStreaming large-v3-turbo min chunk 1.0 s: delay 0.71 s | results/test/summary.csv (delay_ca0_mean) simulturbo_alignatt_s1_vac =0.7060 | rounding_ok |
| C196 | index.template.html [ko] Table 2 | whisper_streaming LA-2 min chunk 1.0 s: CER 23.17% | results/test/kocer.csv wsturbo_la2_s1_vac kocer=0.231652 | rounding_ok |
| C197 | index.template.html [ko] Table 2 | whisper_streaming LA-2 min chunk 1.0 s: delay 1.69 s | results/test/summary.csv (delay_ca0_mean) wsturbo_la2_s1_vac =1.6881 | rounding_ok |
| C198 | index.template.html [ko] Table 2 | Offline 2B 1.44% | results/test/kocer.csv cohere2b_offline=0.014377 | rounding_ok |
| C199 | index.template.html [ko] Table 2 | Offline Nano 1.98% | results/test/kocer.csv nano_offline=0.019768 | rounding_ok |
| C200 | index.template.html [ko] Table 2 | Offline Whisper turbo 2.08% | results/test/kocer.csv whisper_turbo_offline=0.020812 | rounding_ok |
| C201 | index.template.html [ko] Table 2 | Offline Nemotron 4.72% | results/test/kocer.csv nemotron_offline=0.047188 | rounding_ok |
| C202 | index.template.html [ko] Table 2 | Bold/underline CER among streaming rows: 1.52 best, 1.73 second | 17 streaming rows | exact_match |
| C203 | index.template.html [ko] Table 2 | Bold/underline delay among streaming rows: 0.09 best, 0.15 second | 17 streaming rows | exact_match |
| C204 | index.template.html [ko] Paired | 2B low is 1.03 points below Whisper turbo [0.71, 1.37] | compare.txt -1.03 [-1.37, -0.71] (sign flipped consistently) | exact_match |
| C205 | index.template.html [ko] Paired | Nano low is 0.96 points below Nemotron 560 ms [0.13, 1.64] | compare.txt -0.96 [-1.64, -0.13] | exact_match |
| C206 | index.template.html [ko] Paired | Nemotron is 0.09 s faster | 0.3377-0.2462=0.0915 | rounding_ok |
| C207 | index.template.html [ko] Paired | 2B balanced is 3.05 points below SimulStreaming large-v3 [2.19, 4.04] | compare.txt uses simulv3_alignatt_s1_vac; Table 2 shows two large-v3 rows (min chunk 0.5 s and 1.0 s) | ambiguous_mapping |
| C208 | index.template.html [ko] Paired | Nano balanced vs Whisper turbo 0.64: no significant difference | compare.txt [-1.14, +0.25] | exact_match |
| C209 | index.template.html [ko] Paired | Nemotron shows text within 0.1 s; Transcribe 2 is more accurate at 0.25 s or more | Nemotron 80 ms ca0 0.0871; 2B low 0.257 s at 2.14%, below every Nemotron CER | rounding_ok |
| C210 | index.template.html [ko] Paired | SimulStreaming sometimes repeated a whole sentence at the end | simulturbo_alignatt_s1_vac final hyps repeat the full sentence (e.g. ref '그곳은 안전한 수영이...'); 2 utts over 1.5x ref length in each SimulStreaming s1 run | exact_match |
| C211 | index.template.html [ko] Paired | whisper_streaming often broke down because of faster-whisper's temperature fallback | wsturbo_la2_s1_vac_T0 (fallback off) is worse: 86.86% vs 23.17%; EXPERIMENTS reports the same | unsupported_claim |
| C212 | index.template.html [ko] Settings | Test 382 sentences (80 min) | sum of test durations = 80.08 min | rounding_ok |
| C213 | index.template.html [ko] Settings | Dev 226 sentences, no overlap with test | 226 lines; 0 shared refs/ids | exact_match |
| C214 | index.template.html [ko] Settings | Shared: 0.5 s steps, output from the 2nd speech step, Silero VAD, bfloat16, greedy decoding | True only for the simulator runs. Nemotron uses 80-1120 ms chunks, official SimulStreaming uses min chunk 0.5/1.0 s, and whisper_streaming uses beam 5 + temperature fallback (EXPERIMENTS caveat) | config_mismatch |
| C215 | index.template.html [ko] Limits | RTF 0.11 vs 0.23 for the same code | see the EXPERIMENTS caveat: on test, 0.109 and 0.229 are no-pad vs pad runs | ambiguous_mapping |
| C216 | index.template.html [ko] Limits | 14 languages | none in raw evidence | missing_evidence |
| C217 | index.template.html [ko] Limits | Sliding window past 30 s; 51 sentences in 5 recordings of ~2 min; CER equal at 2.70% (Nano, 0.64 s) | core.py max_window=30.0; long_window_nano.json; score_long.py re-run 2.70/2.70 | exact_match |
| C218 | index.template.html [en] lede | 382 FLEURS Korean sentences, RTX 4090 | kocer.csv utts=382 | exact_match |
| C219 | index.template.html [en] lede | 2B: 0.26 s mean delay, 2.14% CER | results/test/kocer.csv/results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32: 0.021391, 0.2572 | rounding_ok |
| C220 | index.template.html [en] lede | More accurate than Nemotron 3.5 Streaming | 2.14% vs best Nemotron 4.47% (any chunk) | exact_match |
| C221 | index.template.html [en] chart note | whisper_streaming 23.2%, 1.69 s | wsturbo_la2_s1_vac 0.231652, 1.6881 | rounding_ok |
| C222 | index.template.html [en] Fixed cuts | 3 s pieces: Nano CER 6.54% | nano_cut_c3 kocer 0.065391 | rounding_ok |
| C223 | index.template.html [en] Why silence | 66% of differing characters were committed near the input end | no stream_diag output in raw evidence | missing_evidence |
| C224 | index.template.html [en] Why silence | Pad length chosen on dev among 0.16/0.32/0.64/1.28 s | dev runs ..._pad0.16/0.32/0.64/1.28 exist; 0.32 has the lowest CER | exact_match |
| C225 | index.template.html [en] heads | 2B default heads right 62% | heads_cohere2b.json 0.6200 | rounding_ok |
| C226 | index.template.html [en] heads | 2B six heads 97% | heads_cohere2b.json top6 0.9703 | rounding_ok |
| C227 | index.template.html [en] heads | Nano default 95% | heads_nano.json 0.9492 | rounding_ok |
| C228 | index.template.html [en] results | Five systems, same 382 sentences | 5 system families in chart/table; utts=382 | exact_match |
| C229 | index.template.html [en] Table 2 | 2B low: CER 2.14% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 kocer=0.021391 | rounding_ok |
| C230 | index.template.html [en] Table 2 | 2B low: delay 0.26 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32 =0.2572 | rounding_ok |
| C231 | index.template.html [en] Table 2 | 2B balanced: CER 1.73% | results/test/kocer.csv cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 kocer=0.017333 | rounding_ok |
| C232 | index.template.html [en] Table 2 | 2B balanced: delay 0.58 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 =0.5786 | rounding_ok |
| C233 | index.template.html [en] Table 2 | 2B accurate: CER 1.52% | results/test/kocer.csv cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 kocer=0.015246 | rounding_ok |
| C234 | index.template.html [en] Table 2 | 2B accurate: delay 1.22 s | results/test/summary.csv (delay_ca0_mean) cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32 =1.2205 | rounding_ok |
| C235 | index.template.html [en] Table 2 | Nano low: CER 3.57% | results/test/kocer.csv nano_alignatt_s0.5_t0.32_k2_pad0.32 kocer=0.035710 | rounding_ok |
| C236 | index.template.html [en] Table 2 | Nano low: delay 0.34 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.32_k2_pad0.32 =0.3377 | rounding_ok |
| C237 | index.template.html [en] Table 2 | Nano balanced: CER 3.12% | results/test/kocer.csv nano_alignatt_s0.5_t0.64_k2_pad0.32 kocer=0.031188 | rounding_ok |
| C238 | index.template.html [en] Table 2 | Nano balanced: delay 0.66 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t0.64_k2_pad0.32 =0.6573 | rounding_ok |
| C239 | index.template.html [en] Table 2 | Nano accurate: CER 2.51% | results/test/kocer.csv nano_alignatt_s0.5_t1.28_k2_pad0.32 kocer=0.025101 | rounding_ok |
| C240 | index.template.html [en] Table 2 | Nano accurate: delay 1.30 s | results/test/summary.csv (delay_ca0_mean) nano_alignatt_s0.5_t1.28_k2_pad0.32 =1.2961 | rounding_ok |
| C241 | index.template.html [en] Table 2 | Whisper turbo thr0.32: CER 3.17% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t0.32_k2 kocer=0.031710 | rounding_ok |
| C242 | index.template.html [en] Table 2 | Whisper turbo thr0.32: delay 0.27 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t0.32_k2 =0.2652 | rounding_ok |
| C243 | index.template.html [en] Table 2 | Whisper turbo thr0.64: CER 2.77% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t0.64_k2 kocer=0.027652 | rounding_ok |
| C244 | index.template.html [en] Table 2 | Whisper turbo thr0.64: delay 0.59 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t0.64_k2 =0.5895 | rounding_ok |
| C245 | index.template.html [en] Table 2 | Whisper turbo thr1.28: CER 2.29% | results/test/kocer.csv whisper_turbo_alignatt_s0.5_t1.28_k2 kocer=0.022899 | rounding_ok |
| C246 | index.template.html [en] Table 2 | Whisper turbo thr1.28: delay 1.22 s | results/test/summary.csv (delay_ca0_mean) whisper_turbo_alignatt_s0.5_t1.28_k2 =1.2234 | rounding_ok |
| C247 | index.template.html [en] Table 2 | Nemotron 80 ms: CER 5.13% | results/test/kocer.csv nemotron_cache_L0_80ms kocer=0.051304 | rounding_ok |
| C248 | index.template.html [en] Table 2 | Nemotron 80 ms: delay 0.09 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L0_80ms =0.0871 | rounding_ok |
| C249 | index.template.html [en] Table 2 | Nemotron 320 ms: CER 4.71% | results/test/kocer.csv nemotron_cache_L3_320ms kocer=0.047130 | rounding_ok |
| C250 | index.template.html [en] Table 2 | Nemotron 320 ms: delay 0.15 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L3_320ms =0.1494 | rounding_ok |
| C251 | index.template.html [en] Table 2 | Nemotron 560 ms: CER 4.53% | results/test/kocer.csv nemotron_cache_L6_560ms kocer=0.045275 | rounding_ok |
| C252 | index.template.html [en] Table 2 | Nemotron 560 ms: delay 0.25 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L6_560ms =0.2462 | rounding_ok |
| C253 | index.template.html [en] Table 2 | Nemotron 1120 ms: CER 4.47% | results/test/kocer.csv nemotron_cache_L13_1120ms kocer=0.044696 | rounding_ok |
| C254 | index.template.html [en] Table 2 | Nemotron 1120 ms: delay 0.50 s | results/test/summary.csv (delay_ca0_mean) nemotron_cache_L13_1120ms =0.5041 | rounding_ok |
| C255 | index.template.html [en] Table 2 | SimulStreaming large-v3 min chunk 0.5 s: CER 7.06% | results/test/kocer.csv simulv3_alignatt_s0.5_vac kocer=0.070609 | rounding_ok |
| C256 | index.template.html [en] Table 2 | SimulStreaming large-v3 min chunk 0.5 s: delay 0.39 s | results/test/summary.csv (delay_ca0_mean) simulv3_alignatt_s0.5_vac =0.3892 | rounding_ok |
| C257 | index.template.html [en] Table 2 | SimulStreaming large-v3 min chunk 1.0 s: CER 4.78% | results/test/kocer.csv simulv3_alignatt_s1_vac kocer=0.047826 | rounding_ok |
| C258 | index.template.html [en] Table 2 | SimulStreaming large-v3 min chunk 1.0 s: delay 0.64 s | results/test/summary.csv (delay_ca0_mean) simulv3_alignatt_s1_vac =0.6351 | rounding_ok |
| C259 | index.template.html [en] Table 2 | SimulStreaming large-v3-turbo min chunk 1.0 s: CER 7.91% | results/test/kocer.csv simulturbo_alignatt_s1_vac kocer=0.079130 | rounding_ok |
| C260 | index.template.html [en] Table 2 | SimulStreaming large-v3-turbo min chunk 1.0 s: delay 0.71 s | results/test/summary.csv (delay_ca0_mean) simulturbo_alignatt_s1_vac =0.7060 | rounding_ok |
| C261 | index.template.html [en] Table 2 | whisper_streaming LA-2 min chunk 1.0 s: CER 23.17% | results/test/kocer.csv wsturbo_la2_s1_vac kocer=0.231652 | rounding_ok |
| C262 | index.template.html [en] Table 2 | whisper_streaming LA-2 min chunk 1.0 s: delay 1.69 s | results/test/summary.csv (delay_ca0_mean) wsturbo_la2_s1_vac =1.6881 | rounding_ok |
| C263 | index.template.html [en] Table 2 | Offline 2B 1.44% | results/test/kocer.csv cohere2b_offline=0.014377 | rounding_ok |
| C264 | index.template.html [en] Table 2 | Offline Nano 1.98% | results/test/kocer.csv nano_offline=0.019768 | rounding_ok |
| C265 | index.template.html [en] Table 2 | Offline Whisper turbo 2.08% | results/test/kocer.csv whisper_turbo_offline=0.020812 | rounding_ok |
| C266 | index.template.html [en] Table 2 | Offline Nemotron 4.72% | results/test/kocer.csv nemotron_offline=0.047188 | rounding_ok |
| C267 | index.template.html [en] Table 2 | Bold/underline CER among streaming rows: 1.52 best, 1.73 second | 17 streaming rows | exact_match |
| C268 | index.template.html [en] Table 2 | Bold/underline delay among streaming rows: 0.09 best, 0.15 second | 17 streaming rows | exact_match |
| C269 | index.template.html [en] Paired | 2B low is 1.03 points below Whisper turbo [0.71, 1.37] | compare.txt -1.03 [-1.37, -0.71] (sign flipped consistently) | exact_match |
| C270 | index.template.html [en] Paired | Nano low is 0.96 points below Nemotron 560 ms [0.13, 1.64] | compare.txt -0.96 [-1.64, -0.13] | exact_match |
| C271 | index.template.html [en] Paired | Nemotron is 0.09 s faster | 0.3377-0.2462=0.0915 | rounding_ok |
| C272 | index.template.html [en] Paired | 2B balanced is 3.05 points below SimulStreaming large-v3 [2.19, 4.04] | compare.txt uses simulv3_alignatt_s1_vac; Table 2 shows two large-v3 rows (min chunk 0.5 s and 1.0 s) | ambiguous_mapping |
| C273 | index.template.html [en] Paired | Nano balanced vs Whisper turbo 0.64: no significant difference | compare.txt [-1.14, +0.25] | exact_match |
| C274 | index.template.html [en] Paired | Nemotron shows text within 0.1 s; Transcribe 2 is more accurate at 0.25 s or more | Nemotron 80 ms ca0 0.0871; 2B low 0.257 s at 2.14%, below every Nemotron CER | rounding_ok |
| C275 | index.template.html [en] Paired | SimulStreaming sometimes repeated a whole sentence at the end | simulturbo_alignatt_s1_vac final hyps repeat the full sentence (e.g. ref '그곳은 안전한 수영이...'); 2 utts over 1.5x ref length in each SimulStreaming s1 run | exact_match |
| C276 | index.template.html [en] Paired | whisper_streaming often broke down because of faster-whisper's temperature fallback | wsturbo_la2_s1_vac_T0 (fallback off) is worse: 86.86% vs 23.17%; EXPERIMENTS reports the same | unsupported_claim |
| C277 | index.template.html [en] Settings | Test 382 sentences (80 min) | sum of test durations = 80.08 min | rounding_ok |
| C278 | index.template.html [en] Settings | Dev 226 sentences, no overlap with test | 226 lines; 0 shared refs/ids | exact_match |
| C279 | index.template.html [en] Settings | Shared: 0.5 s steps, output from the 2nd speech step, Silero VAD, bfloat16, greedy decoding | True only for the simulator runs. Nemotron uses 80-1120 ms chunks, official SimulStreaming uses min chunk 0.5/1.0 s, and whisper_streaming uses beam 5 + temperature fallback (EXPERIMENTS caveat) | config_mismatch |
| C280 | index.template.html [en] Limits | RTF 0.11 vs 0.23 for the same code | see the EXPERIMENTS caveat: on test, 0.109 and 0.229 are no-pad vs pad runs | ambiguous_mapping |
| C281 | index.template.html [en] Limits | 14 languages | none in raw evidence | missing_evidence |
| C282 | index.template.html [en] Limits | Sliding window past 30 s; 51 sentences in 5 recordings of ~2 min; CER equal at 2.70% (Nano, 0.64 s) | core.py max_window=30.0; long_window_nano.json; score_long.py re-run 2.70/2.70 | exact_match |
| C283 | docs/chart-data.json + app.js SETTINGS | 2B point [0.257, 2.14] labelled 'low' | cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32: ca0 0.2572, kocer 0.021391 | rounding_ok |
| C284 | docs/chart-data.json + app.js SETTINGS | 2B point [0.579, 1.73] labelled 'balanced' | cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32: ca0 0.5786, kocer 0.017333 | rounding_ok |
| C285 | docs/chart-data.json + app.js SETTINGS | 2B point [1.22, 1.52] labelled 'accurate' | cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32: ca0 1.2205, kocer 0.015246 | rounding_ok |
| C286 | docs/chart-data.json + app.js SETTINGS | nano point [0.338, 3.57] labelled 'low' | nano_alignatt_s0.5_t0.32_k2_pad0.32: ca0 0.3377, kocer 0.035710 | rounding_ok |
| C287 | docs/chart-data.json + app.js SETTINGS | nano point [0.657, 3.12] labelled 'balanced' | nano_alignatt_s0.5_t0.64_k2_pad0.32: ca0 0.6573, kocer 0.031188 | rounding_ok |
| C288 | docs/chart-data.json + app.js SETTINGS | nano point [1.296, 2.51] labelled 'accurate' | nano_alignatt_s0.5_t1.28_k2_pad0.32: ca0 1.2961, kocer 0.025101 | rounding_ok |
| C289 | docs/chart-data.json + app.js SETTINGS | whisper point [0.265, 3.17] labelled 'threshold 0.32 s' (ko label equivalent) | whisper_turbo_alignatt_s0.5_t0.32_k2: ca0 0.2652, kocer 0.031710 | rounding_ok |
| C290 | docs/chart-data.json + app.js SETTINGS | whisper point [0.589, 2.77] labelled 'threshold 0.64 s' (ko label equivalent) | whisper_turbo_alignatt_s0.5_t0.64_k2: ca0 0.5895, kocer 0.027652 | rounding_ok |
| C291 | docs/chart-data.json + app.js SETTINGS | whisper point [1.223, 2.29] labelled 'threshold 1.28 s' (ko label equivalent) | whisper_turbo_alignatt_s0.5_t1.28_k2: ca0 1.2234, kocer 0.022899 | rounding_ok |
| C292 | docs/chart-data.json + app.js SETTINGS | nemotron point [0.087, 5.13] labelled 'chunk 80 ms' (ko label equivalent) | nemotron_cache_L0_80ms: ca0 0.0871, kocer 0.051304 | rounding_ok |
| C293 | docs/chart-data.json + app.js SETTINGS | nemotron point [0.149, 4.71] labelled 'chunk 320 ms' (ko label equivalent) | nemotron_cache_L3_320ms: ca0 0.1494, kocer 0.047130 | rounding_ok |
| C294 | docs/chart-data.json + app.js SETTINGS | nemotron point [0.246, 4.53] labelled 'chunk 560 ms' (ko label equivalent) | nemotron_cache_L6_560ms: ca0 0.2462, kocer 0.045275 | rounding_ok |
| C295 | docs/chart-data.json + app.js SETTINGS | nemotron point [0.504, 4.47] labelled 'chunk 1120 ms' (ko label equivalent) | nemotron_cache_L13_1120ms: ca0 0.5041, kocer 0.044696 | rounding_ok |
| C296 | docs/chart-data.json + app.js SETTINGS | simul point [0.389, 7.06] labelled 'min chunk 0.5 s' (ko label equivalent) | simulv3_alignatt_s0.5_vac: ca0 0.3892, kocer 0.070609 | rounding_ok |
| C297 | docs/chart-data.json + app.js SETTINGS | simul point [0.635, 4.78] labelled 'min chunk 1.0 s' (ko label equivalent) | simulv3_alignatt_s1_vac: ca0 0.6351, kocer 0.047826 | rounding_ok |
| C298 | docs/examples.json | rule: test, 5-10 s, random.Random(0).sample(sorted ids, 3) | re-running the rule on test ids gives the same 3 ids | exact_match |
| C299 | docs/examples.json | utt 3532153482913705087 2b: CER 0.0% (and step texts) | cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C300 | docs/examples.json | utt 3532153482913705087 nano: CER 0.0% (and step texts) | nano_alignatt_s0.5_t0.64_k2_pad0.32 per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C301 | docs/examples.json | utt 3532153482913705087 whisper: CER 0.0% (and step texts) | whisper_turbo_alignatt_s0.5_t0.64_k2 per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C302 | docs/examples.json | utt 3532153482913705087 nemotron: CER 0.0% (and step texts) | nemotron_cache_L6_560ms per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C303 | docs/examples.json | utt 3846981030131063538 2b: CER 2.7% (and step texts) | cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 per-utt kocer 2.70%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C304 | docs/examples.json | utt 3846981030131063538 nano: CER 0.0% (and step texts) | nano_alignatt_s0.5_t0.64_k2_pad0.32 per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C305 | docs/examples.json | utt 3846981030131063538 whisper: CER 0.0% (and step texts) | whisper_turbo_alignatt_s0.5_t0.64_k2 per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C306 | docs/examples.json | utt 3846981030131063538 nemotron: CER 2.7% (and step texts) | nemotron_cache_L6_560ms per-utt kocer 2.70%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C307 | docs/examples.json | utt 10621726497080042953 2b: CER 0.0% (and step texts) | cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32 per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C308 | docs/examples.json | utt 10621726497080042953 nano: CER 0.0% (and step texts) | nano_alignatt_s0.5_t0.64_k2_pad0.32 per-utt kocer 0.00%; final step == run's final committed text; every step text occurs in run events | exact_match |
| C309 | docs/examples.json | utt 10621726497080042953 whisper: CER 2.1% (and step texts) | whisper_turbo_alignatt_s0.5_t0.64_k2 per-utt kocer 2.13%; final step == run's final committed text; every step text occurs in run events | rounding_ok |
| C310 | docs/examples.json | utt 10621726497080042953 nemotron: CER 2.1% (and step texts) | nemotron_cache_L6_560ms per-utt kocer 2.13%; final step == run's final committed text; every step text occurs in run events | rounding_ok |

## Evidence files

- `results/test/kocer.csv`
- `results/test/summary.csv`
- `results/test/frozen_test_summary.csv`
- `results/test/frozen_test_kocer.csv`
- `results/test/compare.txt`
- `results/test/long_window_nano.json`
- `results/test/runs/*.jsonl.gz`
- `results/dev/summary.csv`
- `results/dev/kocer.csv`
- `results/dev/heads_nano.json`
- `results/dev/heads_cohere2b.json`
- `results/dev/runs/*.jsonl.gz`

Used only for config checks: `src/transcribe2_streaming/core.py` (LATENCY, TUNED_HEADS, defaults). `scripts/score_long.py` was re-run read-only with the existing kocer 0.5.3 venv.

## Resolution (2026-12-11)

| Finding | Action |
|---|---|
| Long-form audio "not covered" (stale) | EXPERIMENTS.md points to the Long audio section |
| "FLEURS utterances are under 26 s" | Test under 26 s, dev under 30 s; 35 s window cited from the model card |
| "All AlignAtt runs use a 0.5 s step" | Scoped to our simulator; SimulStreaming minimum chunk stated |
| "Shared: 0.5 s steps … greedy" | Scoped to this package and the Whisper simulator runs |
| whisper_streaming breakdown cause | Replaced by the measured default (23.17%) and fallback-off (86.86%) results |
| SimulStreaming large-v3 in paired differences | Names the 1.0 s minimum chunk run |
| RTF 0.11 vs 0.23 | Names the runs: same Nano setting, test session 0.11, dev session 0.23 |
| "Committed text is never rewritten" | Fixed in the package: an incomplete trailing syllable is held back, and a step whose byte tokens regroup keeps the previous text. Because of this hold, "shown text only grew" is true by construction and is not evidence. The evidence is how often the hold fires: in the frozen test logs of the padded Nano runs, t0.32 held 0 of 7,751 steps, t0.64 held 1 of 7,751 and t1.28 held 2 of 7,751 (consecutive). Every other AlignAtt and Nemotron run held 0. On long audio with the sliding window (`test/check_long_nano_t0.64.txt`), 0 of 1,279 steps across 5 recordings, final text identical 5/5 (Nano only; 2B runs the same slide code). Final text from the package is identical to the simulator for 382/382 test utterances (`test/check_library_nano_t0.64.txt`). Blog examples and the README demo apply the same rule to the logs (`scripts/build_examples.py`, `docs/src/demo.py`); example CER unchanged |
| 66% figure without saved output | `dev/diag_nano_t0.64.txt`: (22 unheard + 100 edge) / 185 differing characters = 66% |
| "382 of 382 identical" without saved output | `test/check_library_nano_t0.64.txt` |
| Seed 42 not in compare.txt | Pointed to `scripts/stream_compare.py`, where the seed is set |
| Model card facts | Checked against the Hugging Face API: 14 languages, safetensors 0.91 GB (Nano) and 4.29 GB (2B, README corrected from 4.1 to 4.3 GB), 35 s split |
