# engine-sounds work log (read this to continue the project)

Rule (Sajib, 2026-12-16): after EVERY task add a section here (what was done, files, job ids, numbers, not verified,
next) and commit it. Add, do not overwrite old sections.
Wish: English voice first; Bangla later. Kaggle GPU only after his yes.

## Task 1: audit (code read only)
Mix is in scripts/render_html.py mux(): compressor + dynamic loudnorm over the whole voice track.

## Tasks 2-3
- scripts/ear_probe.py (job 7320ace0ed56469aa1e235218f5811a2, one voice, one sentence), level vs neutral raw -> mixed:
  whisper -4.8 -> -2.5 dB; sad -1.5 -> -0.9; angry +1.0 -> -0.5. The mix flattens styles (filter not isolated).
  Pitch sad/angry 149/157 Hz.
- scripts/ear_testset.py: 18 edge lines + labels.json. scripts/ear_levels.py + test (passed, job fea732a2).
- Not verified: jump limit 6 LU is a guess; not run on a real video; ear tests are not in CI (need ffmpeg).

## Task 4: sfx timing
- scripts/ear_onsets.py + test (job d6bd6e55bc3443878b43cdbd55dd7956).
- 'wrong' 0.18 s is its loudest point (second tone), onset 0.000; mix adds about 0.01 s.
- whoosh peaks at 0.18 s, code comment says 0.11 (fix in task 13). Music timing not checked.

## Task 5: emotion check
- scripts/ear_emotion.py, emotion2vec+ base (job ee38df7508a74abca90061c9af5a1d3a).
- RAVDESS 216 files: 93.1% all labels, 93.5% five; neutral 100, happy 94, sad 94, angry 98, fearful 83.
- All 18 edge lines heard as neutral.
- Not verified: accuracy on TTS voices; possible overlap of RAVDESS with model training; no whisper class.
- Run: host python on runner (setup python), pip torch (cpu) funasr huggingface_hub soundfile, apt-get update + ffmpeg;
  RAVDESS: https://zenodo.org/api/records/1188976/files/Audio_Speech_Actors_01-24.zip/content (send a user agent;
  CC BY-NC-SA, measuring only). About 7 minutes.

## Task 11 step 1: Chatterbox
- Job 480f8f882adb4e2cba5fe08adab9e912 FAILED: ModuleNotFoundError playwright (ear_testset imports render_html).
  Fix: pip install playwright too. Rerun started after this note; its job id is in the project note.

- Result (job 6e7961cf932f4a4ebe2c675a2d8ce436, 12-16): 27 lines (3 sentences x 9 styles), CPU. Generate 527 s, listen 56 s, 30 takes;
  total 625 s. emotion2vec heard 26/27 neutral, 1 sad (s2 sad:1.5). Not judged by ear; emotion2vec accuracy on TTS not verified.

## Plan from here (Sajib agreed 2026-12-16)
1. Measure Chatterbox English lines. 2. Orpheus and Qwen3-TTS (licences to verify on model cards; Kaggle: ask).
3. Sajib picks by ear. 4. Put the winner in, fix the mix. No more time on edge emotion settings.
Task 6 (naturalness score) is still open. Task 12 (Bangla) is postponed.

## engine-final task 10: naturalness ear (2026-12-16)
- scripts/ear_naturalness.py + test_ear_naturalness.py (in CI python list). Model UTMOS22 strong via torch.hub tarepan/SpeechMOS:v1.2.0; licence MIT (SpeechMOS + UTMOS22 weights, per model cards).
- Run (job 2f49606823cf4082ac04039bb760d5e4, python runner, CPU): 18 edge lines + 72 damaged copies, whole run 40 s incl. model download. Cheap: no heavy batch needed.
- Clean lines: mean MOS 4.43 (4.36-4.49); styles all 4.41-4.46 (neutral 4.46, whisper 4.45, happy 4.43).
- Clean > damaged (18 pairs each, rate): clip 1.00 (MOS 2.77), noise 1.00 (1.56), muffled 1.00 (4.29, gap only 0.13), pitch+speed 1.00 (3.73).
- It CAN: catch clipping, noise, wrong pitch/speed. Muffled is a weak signal (gap 0.13).
- It CANNOT: tell styles/emotion apart (all about 4.4), judge words or accent. Only 18 lines, one voice (edge), numpy damage: sample small. Not checked on Chatterbox lines or by human ear. Rate 1.00 on 18 pairs is NOT a proven 90 percent.
- Next: task 11 joins this into ear_report.py; run it on Chatterbox lines in the heavy batch.

## engine-final task 11: ear report (2026-12-16)
- scripts/ear_report.py + test_ear_report.py (CI list). Run: `PYTHONPATH=scripts python3 scripts/ear_report.py AUDIO lines.json [--sfx STEM cues.json] [--models]`. Default needs only ffmpeg + numpy; --models adds emotion2vec + UTMOS (torch + funasr).
- Live test (job 130d26f8b1614e59b837abb4017afb06, 3 edge lines joined, CPU): whole run 24 s after install. Lines: level -22.9/-24.5/-22.0 dB, pitch 164/146/158 Hz, pace 4.97/4.09/5.23 w/s, MOS 4.49/4.35/4.43, jumps none. Emotion heard neutral for neutral, sad and angry (edge cannot show emotion, as in task 5).
- Trust labels in the report: level, pitch, pace, jumps = accuracy not measured (UNSURE); emotion = 0.93 on acted RAVDESS but TTS not verified (UNSURE); naturalness = 18/18 but n=18 (UNSURE); sfx onset n=13 (UNSURE). Nothing is claimed above what was measured.
- analyze_media wiring: NOT done on purpose. Its workflow installs only numpy + ai-edge-litert; torch + funasr add minutes and model downloads. It stays a run_command script (add to skill text later).
- Fix found: torch.hub.load asks the GitHub API (fork check) and a shared runner was rate limited (KeyError 'Authorization'); load_model now passes skip_validation=True (3d551df).
- Not verified: --sfx path of ear_report (only ear_onsets itself was tested, task 4); Chatterbox lines (heavy batch).

## engine-final task 12: English voice research (2026-12-16, web, nothing run by us)
- Licence + CPU, from model cards / READMEs (speed numbers are THIRD-PARTY, other hardware: not verified on our runner):
  - Chatterbox: MIT (known). Our CPU run: 527 s to generate 27 lines (task 11 step 1); audio seconds not recorded, so RTF NOT measured.
  - Kokoro-82M: Apache-2.0. Already in make_video (q8 ONNX, CPU). Third-party RTF 0.3-0.5 on 4-6 core laptop CPUs (faster than real time). Preset voices only, no emotion control.
  - Qwen3-TTS 0.6B / 1.7B: Apache-2.0 (seen on README copies + NVIDIA model card; re-check original card before use). Third-party CPU int4 ONNX RTF about 2.0-2.3 on a 4-vCPU box (slower than real time). 0.6B-Base = voice clone from ~3 s reference; ONNX/MNN CPU ports exist.
  - Orpheus 3B: Apache-2.0 (Llama-3B base). CPU speed: NO number found, UNSURE; a 3B model on 4 CPUs is likely slow (my guess, not measured). Smaller sizes announced; not checked if released.
  - Step-Audio-EditX 3B: Apache-2.0, but needs an NVIDIA GPU (12-16 GB, tested on L40S). REJECTED (GPU only, no Kaggle).
- Provisional pick: default = Chatterbox (MIT, emotion levers); fallback = Kokoro (Apache, CPU, fast, already installed). Qwen3-TTS 0.6B = optional third candidate for the S6 A/B. Final pick by Sajib's ear (task 31).
- Not verified: any quality claim; RTF on our runner; Chatterbox RTF.

## engine-final task 17: why line lengths differ (2026-12-16, code reading only, nothing rendered)
- Found: torch seed and pause wobble used n = position among the lines being synthesized (only uncached ones, per shard). Sharded, unsharded and part-cached runs can give one line a different take and length.
- Fix: STABLE_SEED=1 seeds from text + style + rate. OFF by default, not wired in the workflows (task 32).
- Not verified: that this explains why live lines were LONGER (it explains different, not the direction). Same pinned torch 2.6.0 and chatterbox-tts 0.1.7 in both workflows. Proof needs per-line durations from two real runs (heavy batch).

## T15 MIX_V2 audio A/B (2026-12-17, job 4eee3479, render image :dev, edge en-US-AriaNeural, 3 lines, no music/sfx)
- Raw line RMS dB: normal -19.5, quiet (volume -60) -28.2, loud (+40) -15.6 (spread 12.6).
- MIX_V2=0: -15.1 / -17.1 / -12.7, spread 4.4; -15.8 LUFS, peak -1.5, LRA 5.8.
- MIX_V2=1: -15.1 / -15.5 / -14.6, spread 0.9; -15.8 LUFS, peak -1.5, LRA 4.0.
- WARNING for T16: per-line level match removes an intended whisper (quiet line ends 0.4 dB under normal). Keep the flag OFF until whisper lines are exempt.
- Not checked: by ear, with music/sfx, Chatterbox lines, de-esser/EQ effect alone.

## T16 MIX_V2 without voice loudnorm (2026-12-17, render image :dev, edge en-US-AriaNeural, same sentence per style)
- Static per-line gain + alimiter, +2 dB makeup (ac31ba7, check PASS). Job b69bce78: normal/whisper/angry/sad -15.5 / -20.6 / -14.8 / -16.6 dB RMS; -16.6 LUFS, peak -1.5. Whisper 5.1 dB under normal (old mix 2.3, job 1aefffdf).
- Sine music at 0.2: -15.5 / -20.5 / -14.8 / -16.5; -16.5 LUFS.
- Sad vs angry (job af6ba0c4, raw clips): pitch 186 vs 200 Hz (normal 204), spoken 3.04 vs 2.36 s.
- Not checked: by ear, real music/sfx, Chatterbox lines.
