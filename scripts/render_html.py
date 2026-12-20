"""Render a render_html request (env HTML_PAYLOAD) to out/video.mp4."""
import asyncio
import base64
import concurrent.futures
import hashlib
import json
import mimetypes
import multiprocessing
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request
import wave
import zlib

import numpy as np
from playwright.sync_api import sync_playwright

ORIGIN = "http://render.local/"
OUT = pathlib.Path("out")
SR = 44100
MAX_SECONDS = 600
MAX_DOWNLOAD = 25 * 1024 * 1024
AUDIO_FORMATS = {".mp3": "mp3", ".wav": "wav", ".ogg": "ogg", ".m4a": "mov"}

# Mix targets. The voice sits at a clear speaking level, music about 10 LU under it.
# music_volume 0.35 (the old default) means "music at MUSIC_LUFS"; other values scale from there.
VOICE_LUFS = -16
MUSIC_LUFS = -26
V2_MAKEUP_DB = 2.0  # MIX_V2 has no final loudnorm: raise the lines so the whole mix lands near VOICE_LUFS
MUSIC_BASE_VOLUME = 0.35


def load_spec():
    payload = os.environ["HTML_PAYLOAD"]
    if payload.startswith("repo:") and os.environ.get("GITHUB_REF_NAME") not in ("main", "master"):
        # Test hook for branch runs only: render a spec file stored under examples/ in the repo.
        rel = payload[5:].strip()
        if not rel.startswith("examples/") or ".." in rel:
            sys.exit("repo: payload must be a path under examples/")
        spec = json.loads(open(rel, encoding="utf-8").read())
        if spec.get("html_file"):
            html_rel = spec.pop("html_file")
            if not html_rel.startswith("examples/") or ".." in html_rel:
                sys.exit("html_file must be a path under examples/")
            spec["html"] = open(html_rel, encoding="utf-8").read()
        for key, value in {"fps": 60, "music": "default", "music_volume": 0.35, "sfx": [], "assets": [],
                           "preview_times": [], "preview": False, "rate": 0, "voice": "en-US-AriaNeural"}.items():
            spec.setdefault(key, value)
        return spec
    raw = base64.b64decode(payload, validate=True)
    inflater = zlib.decompressobj(31)  # gzip
    data = inflater.decompress(raw, 4_000_000)
    if inflater.unconsumed_tail or not inflater.eof:
        sys.exit("Payload is too large or damaged")
    return json.loads(data)


class HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse a redirect that leaves https before the request is sent."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            sys.exit("Download redirected away from https")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url, path):
    if not url.startswith("https://"):
        sys.exit("Only https downloads are allowed")
    request = urllib.request.Request(url, headers={"User-Agent": "docuvideo"})
    with urllib.request.build_opener(HttpsOnlyRedirect).open(request, timeout=60) as response:
        if not response.geturl().startswith("https://"):
            sys.exit("Download redirected away from https")
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        sys.exit(f"File is larger than {MAX_DOWNLOAD} bytes: {path.name}")
    path.write_bytes(data)


CUT_NOTES = []


def cut_out(path):
    """Make a plain light background transparent (flood fill from the edges) and save as PNG."""
    from PIL import Image, ImageDraw, ImageFilter
    img = Image.open(path).convert("RGB")
    w, h = img.size
    marker = (255, 0, 255)
    work = img.copy()
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)]:
        if sum(work.getpixel(seed)) > 600:  # start only from light pixels
            ImageDraw.floodfill(work, seed, marker, thresh=40)
    arr = np.asarray(work)
    bg = (arr[..., 0] == 255) & (arr[..., 1] == 0) & (arr[..., 2] == 255)
    share = float(bg.mean())
    alpha = Image.fromarray(np.where(bg, 0, 255).astype("uint8"), "L")
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    out = img.convert("RGBA")
    out.putalpha(alpha)
    out.save(path, "PNG")
    if share < 0.02:
        CUT_NOTES.append(f"cutout {path.name}: background not removed (is it plain white?)")
    elif share > 0.97:
        CUT_NOTES.append(f"cutout {path.name}: almost everything removed (subject too light?)")


def probe(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]))


async def tts(text, voice, rate, path, pitch=0, volume=0):
    """Save speech to path and return word timings in seconds."""
    import edge_tts
    for attempt in range(3):
        try:
            speaker = edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", volume=f"{volume:+d}%",
                                           pitch=f"{pitch:+d}Hz", boundary="WordBoundary")
            words = []
            with open(path, "wb") as out:
                async for chunk in speaker.stream():
                    if chunk["type"] == "audio":
                        out.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        start = chunk["offset"] / 1e7
                        words.append({"text": chunk["text"], "start": start, "end": start + chunk["duration"] / 1e7})
            return words
        except Exception:
            if attempt == 2:
                raise
            await asyncio.sleep(3)


def chatterbox_voice(lines, voice, rate):
    """Speak all English lines with Chatterbox. Returns {index: (path, words)}; {} means use edge-tts."""
    picked = [i for i, line in enumerate(lines) if (line.get("voice") or voice).startswith("en-")]
    if not picked:
        return {}
    began = time.time()
    try:
        import voice_chatterbox as cb
        jobs = []
        for i in picked:
            line = lines[i]
            role = cb.line_role(line, i, len(lines))
            line_rate = line.get("rate")
            jobs.append((line["text"], role, int(rate if line_rate is None else line_rate), OUT / f"voice{i:03d}.wav"))
        words, notes = cb.synthesize(jobs, log=lambda m: print(m, flush=True))
    except Exception as error:  # one voice for the whole video, so fall back for every line
        CUT_NOTES.append(f"voice engine: edge-tts (Chatterbox FAILED: {str(error)[:300]})")
        print(CUT_NOTES[-1], flush=True)
        return {}
    CUT_NOTES.append(f"voice engine: chatterbox, {time.time() - began:.0f}s to generate")
    CUT_NOTES.extend(notes[:8])
    return {i: (job[3], w) for i, job, w in zip(picked, jobs, words)}


LINE_GAINS = []  # style level in dB per voice clip, filled by make_voice and used by MIX_V2


def make_voice(lines, voice, rate, engine="chatterbox", prepared=None):
    """Return clips [(path, start, tempo)], timings for the page and the time the last line ends.

    A line without "start" begins "pause" seconds after the previous one. Lines never overlap.
    """
    clips, timings, end = [], [], 0.0
    LINE_GAINS.clear()
    if prepared is not None:  # sharded run: every line was already spoken, {i: (path, words, kind)}
        ready = {i: (pathlib.Path(p), w) for i, (p, w, kind) in prepared.items() if kind == "cb"}
    else:
        ready = chatterbox_voice(lines, voice, rate) if engine == "chatterbox" else {}
    for i, line in enumerate(lines):
        if i in ready:
            path, words = ready[i]
        elif prepared is not None:
            path, words = pathlib.Path(prepared[i][0]), prepared[i][1]
        else:
            path = OUT / f"voice{i:03d}.mp3"
            line_rate = line.get("rate")
            from voice_edge import edge_settings
            e_voice, e_rate, e_pitch, e_volume = edge_settings(
                line, voice, int(rate if line_rate is None else line_rate))
            words = asyncio.run(tts(line["text"], e_voice, e_rate, path, e_pitch, e_volume))
        length = probe(path)
        default_pause = 0.55 if i in ready else 0.35
        style = line.get("style")
        if style:  # an emotion sets its own pause before the line
            try:
                import voice_chatterbox as cb
                if i in ready or cb.split_role(style)[0].partition(":")[0] in cb.EMOTIONS:
                    default_pause = cb.settings(style)[4]
            except Exception:
                pass
        pause = line.get("pause", default_pause)
        start = line.get("start")
        start = end + pause if start is None else max(start, end)
        tempo = 1.0
        following = lines[i + 1].get("start") if i + 1 < len(lines) else None
        if following is not None and following - start - 0.1 > 0:
            tempo = min(1.35, max(1.0, length / (following - start - 0.1)))  # speed up a little to fit
        # Chatterbox wavs are already trimmed: use the real length so pauses are not cut short.
        spoken = (length if i in ready else (words[-1]["end"] if words else length)) / tempo
        end = start + spoken
        timings.append({
            "start": round(start, 3), "end": round(end, 3), "text": line["text"],
            "words": [{"text": w["text"], "start": round(start + w["start"] / tempo, 3),
                       "end": round(start + w["end"] / tempo, 3)} for w in words],
        })
        clips.append((path, start, tempo))
        from voice_chatterbox import style_gain_db
        LINE_GAINS.append(style_gain_db(style))
    return clips, timings, end


def write_wav(path, samples):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes((np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes())


def effect(name):
    """Synthesize one sound effect. All are soft: slow attacks, no bright hiss, low peak level."""
    def sine(freq, length, decay):
        t = np.arange(int(length * SR)) / SR
        return np.sin(2 * np.pi * freq * t) * np.exp(-decay * t) * np.minimum(1, t / 0.008)

    def noise(length, low, high, peak=0.5):
        n = int(length * SR)
        raw = np.random.default_rng(7).standard_normal(n + 400)
        out = np.zeros(n)
        value = 0.0
        smooth = np.linspace(low, high, n)
        for i in range(n):  # one-pole low-pass with a moving cutoff
            value += smooth[i] * (raw[i] - value)
            out[i] = value
        x = np.arange(n) / n  # envelope: rise to `peak` (fraction of length), then fall; peak=0.5 equals the old sin^2
        rise = np.sin(0.5 * np.pi * np.minimum(x, peak) / peak) ** 2
        fall = np.cos(0.5 * np.pi * np.clip((x - peak) / (1 - peak), 0, 1)) ** 2
        return out * np.where(x < peak, rise, fall)

    def sweep(f0, f1, length, decay):
        t = np.arange(int(length * SR)) / SR
        phase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
        return np.sin(phase) * np.exp(-decay * t) * np.minimum(1, t / 0.01)

    def join(parts, gap):
        out = np.zeros(int(gap * SR) * (len(parts) - 1) + max(len(x) for x in parts))
        for i, part in enumerate(parts):
            at = int(gap * SR) * i
            out[at:at + len(part)] += part
        return out

    def soften(x, release=0.05):
        r = max(1, min(len(x), int(release * SR)))
        x = x.copy()
        x[-r:] *= np.linspace(1, 0, r)
        return x

    if name == "whoosh":  # low, airy swell
        return noise(0.55, 0.02, 0.16, 0.2) * 2.0  # loudest at ~0.11 s, in step with the motion start
    if name == "swish":  # short, dark brush
        return noise(0.3, 0.16, 0.035, 0.2) * 2.0
    if name == "pop":  # soft bubble
        return soften(sweep(380, 620, 0.14, 22)) * 0.5
    if name == "click":
        return soften(sine(1500, 0.03, 120)) * 0.35
    if name == "tick":
        return soften(sine(1000, 0.06, 70)) * 0.35
    if name == "ding":  # warm bell
        return soften(sine(1046, 1.2, 3.5) + 0.3 * sine(2093, 1.2, 6), 0.2) * 0.32
    if name == "correct":
        return join([soften(sine(f, 0.55, 6)) * 0.3 for f in (523, 659, 784)], 0.1)
    if name == "wrong":
        return join([soften(sine(f, 0.3, 8)) * 0.35 for f in (220, 165)], 0.16)
    if name == "riser":
        return soften(sweep(220, 900, 1.0, 0.3) * np.linspace(0, 0.2, SR), 0.1)
    if name == "slide":  # element glides in: short brush plus a rising glide
        return join([noise(0.24, 0.05, 0.14, 0.2) * 1.2, soften(sweep(180, 420, 0.22, 10)) * 0.3], 0)
    if name == "strike":  # strike-through: dull thud and a quick scratch
        return join([soften(sine(140, 0.14, 32)) * 0.5, noise(0.1, 0.22, 0.05) * 1.4], 0)
    if name == "highlight":  # marker swipe
        return join([soften(sweep(600, 1100, 0.2, 9)) * 0.28, noise(0.2, 0.04, 0.1, 0.3) * 0.8], 0)
    if name == "reveal":  # soft high shimmer, brighter than "correct"
        return join([soften(sine(f, 0.5, 7)) * 0.22 for f in (659, 880, 1175)], 0.07)
    try:  # extra sounds: only names that are not built in above (see scripts/sfx_library.py)
        import sfx_library
        return sfx_library.make(name)
    except Exception as error:  # a broken extra sound must never stop a render
        print(f"sfx_library: {name}: {str(error)[:120]}", flush=True)
        return None


def sfx_track(cues, seconds, path):
    mix = np.zeros(int(seconds * SR) + 1)
    cache, used = {}, 0
    for cue in cues[:300]:
        try:
            at, name, volume = float(cue["at"]), str(cue["name"]), float(cue.get("volume", 0.8))
        except (KeyError, TypeError, ValueError):
            continue
        if not 0 <= at < seconds:
            continue
        first = name not in cache
        if first:
            cache[name] = effect(name)
        sound = cache[name]
        if sound is None:
            if first:
                note = f"sfx '{name}' is not a known sound: skipped (list_toolbox shows every name)"
                print("WARNING " + note, flush=True)
                try:
                    with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
                        handle.write("\n" + note)
                except OSError:
                    pass
            continue
        i = int(at * SR)
        seg = sound[: len(mix) - i]
        mix[i:i + len(seg)] += seg * min(1.0, max(0.0, volume))
        used += 1
    if used:
        if PRESET:  # SOUND_PRESET=1: sfx gain and reverb tail from the preset (duck is not wired yet)
            import sound_presets
            n = len(mix)
            mix = sound_presets.reverb(mix * PRESET["sfx_gain"], PRESET["reverb_mix"], PRESET["reverb_decay"])[:n]
        peak = float(np.max(np.abs(mix)))
        if peak > 0.9:  # stacked effects must not hard-clip before the mix chain
            mix = mix * (0.9 / peak)
        write_wav(path, mix)
    return used


def mood_music(mood, seconds, path):
    """Music for a mood (happy sad tense epic calm funny romantic), made by code: see scripts/mood_music.py."""
    import mood_music as mm
    write_wav(path, mm.make(mood, seconds))


def default_music(seconds, path):
    """A calm, warm background loop: slow pad, soft bass and a few gentle plucks."""
    mix = np.zeros(int(seconds * SR) + SR)

    def tone(freq, at, length, volume):
        t = np.arange(int(length * SR)) / SR
        env = np.minimum(1, t / 0.04) * np.exp(-3 * t / length) * np.minimum(1, (length - t) / 0.05)
        i = int(at * SR)
        seg = (np.sin(2 * np.pi * freq * t) * env * volume)[: max(0, len(mix) - i)]
        mix[i : i + len(seg)] += seg

    def pad(freq, at, length, volume):
        t = np.arange(int(length * SR)) / SR
        env = np.minimum(1, t / 1.2) * np.minimum(1, (length - t) / 1.2)
        i = int(at * SR)
        seg = (np.sin(2 * np.pi * freq * t) * env * volume)[: max(0, len(mix) - i)]
        mix[i : i + len(seg)] += seg

    chords = [[220, 261.6, 329.6], [174.6, 220, 261.6], [261.6, 329.6, 392], [196, 246.9, 293.7]]
    for bar in range(int(seconds // 5) + 1):
        chord = chords[bar % 4]
        for freq in chord:
            for detune in (0.997, 1.003):
                pad(freq * detune, bar * 5, 5.6, 0.05)
        tone(chord[0] / 2, bar * 5, 5, 0.12)
        for n in range(5):
            tone(chord[(n * 2) % 3] * 2, bar * 5 + 0.5 + n, 0.9, 0.05)
    write_wav(path, mix[: int(seconds * SR)])


def mix_v2_on():
    """MIX_V2=1 turns on the extra voice processing (level match per line, EQ, de-esser). Off by default."""
    return os.environ.get("MIX_V2") == "1"


PRESET = None  # set by apply_preset when SOUND_PRESET=1 and the spec names a sound_preset


def sound_preset_on():
    """SOUND_PRESET=1 lets spec['sound_preset'] (clean, punchy, cinematic, calm) set music level, sfx gain and sfx reverb. Off by default."""
    return os.environ.get("SOUND_PRESET") == "1"


def apply_preset(spec):
    """Flag off or no sound_preset in the spec: change nothing and return None. Otherwise set music_volume and PRESET."""
    global PRESET
    PRESET = None
    if not sound_preset_on() or not spec.get("sound_preset"):
        return None
    import sound_presets
    PRESET = sound_presets.preset(str(spec["sound_preset"]))
    spec["music_volume"] = PRESET["music_volume"]
    return PRESET


def line_gain_db(path, target):
    """Static gain in dB that brings one voice file to `target` LUFS (0 if it cannot be measured)."""
    run = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True)
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", run.stderr)
    if not found or float(found[-1]) < -50:
        return 0.0
    return target - float(found[-1])


def voice_line_filter(index, n, tempo, start, v2, gain_db=0.0):
    """Filter text for one voice line. v2 adds a per-line level match so quiet and loud lines sit together."""
    level = f"volume={gain_db:.2f}dB,alimiter=limit=0.84:level=false," if v2 else ""
    return (f"[{index}:a]atempo={tempo:.3f},{level}adelay={int(start * 1000)}:all=1,"
            f"aresample={SR}[v{n}]")


def voice_eq_filter(v2):
    """EQ and de-esser for the joined voice (v2 only): trim mud, add presence, tame hiss."""
    if not v2:
        return ""
    return ("equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2,"
            "deesser=i=0.4:m=0.5:f=0.5,")


def mux(silent, final, total, clips, music, music_volume, effects):
    """Mix voice, music and effects as separate stems, then set the final loudness.

    Voice: join lines, remove rumble, even out the level, set to VOICE_LUFS.
    Music: filtered, set to MUSIC_LUFS (scaled by music_volume), ducked while someone speaks.
    Effects: softened, peak-limited, ducked a little under speech.
    """
    if not clips and not music and not effects:
        silent.replace(final)
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent)]
    graph, mix, index = [], [], 1
    voices = []
    for n, (path, start, tempo) in enumerate(clips):
        cmd += ["-i", str(path)]
        gain = 0.0
        if mix_v2_on():  # line target = VOICE_LUFS plus what the style asks for
            gain = line_gain_db(path, VOICE_LUFS + V2_MAKEUP_DB + (LINE_GAINS[n] if n < len(LINE_GAINS) else 0.0))
        graph.append(voice_line_filter(index, n, tempo, start, mix_v2_on(), gain))
        voices.append(f"[v{n}]")
        index += 1
    keys = int(bool(music)) + int(bool(effects)) if voices else 0
    if voices:
        dynamics = ("alimiter=limit=0.84:level=false" if mix_v2_on() else
                    "acompressor=threshold=0.125:ratio=3:attack=8:release=120:makeup=1.5,"
                    f"loudnorm=I={VOICE_LUFS}:TP=-2:LRA=7")
        chain = (f"{''.join(voices)}amix=inputs={len(voices)}:duration=longest:normalize=0,apad,"
                 f"atrim=0:{total:.3f},highpass=f=80,{voice_eq_filter(mix_v2_on())}"
                 f"{dynamics},aresample={SR}")
        if keys:
            chain += f",asplit={1 + keys}[vo]" + "".join(f"[k{j}]" for j in range(keys))
        else:
            chain += "[vo]"
        graph.append(chain)
        mix.append("[vo]")
    key = 0
    if music:
        path, fmt = music
        cmd += ["-protocol_whitelist", "file", "-stream_loop", "-1", "-f", fmt, "-i", str(path)]
        graph.append(f"[{index}:a]aresample={SR},atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
                     f"highpass=f=60,lowpass=f=9000,loudnorm=I={MUSIC_LUFS}:TP=-3:LRA=7,"
                     f"volume={music_volume / MUSIC_BASE_VOLUME:.3f},"
                     f"afade=t=out:st={max(0, total - 1):.3f}:d=1[m]")
        index += 1
        if voices:  # lower the music while someone is speaking
            graph.append(f"[m][k{key}]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[m2]")
            key += 1
            mix.append("[m2]")
        else:
            mix.append("[m]")
    if effects:
        cmd += ["-i", str(effects)]
        graph.append(f"[{index}:a]aresample={SR},lowpass=f=7500,alimiter=limit=0.35:level=false[s]")
        index += 1
        if voices:
            graph.append(f"[s][k{key}]sidechaincompress=threshold=0.03:ratio=3:attack=10:release=250[s2]")
            key += 1
            mix.append("[s2]")
        else:
            mix.append("[s]")
    # v2 with voice: levels are already set, only limit peaks, so quiet lines are not lifted again
    final_level = ("alimiter=limit=0.84:level=false" if mix_v2_on() and voices else
                   f"alimiter=limit=0.95:level=false,loudnorm=I={VOICE_LUFS}:TP=-1.5:LRA=11")
    graph.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=longest:normalize=0,"
                 f"{final_level},aresample=48000,apad[a]")
    cmd += ["-filter_complex", ";".join(graph), "-map", "0:v", "-map", "[a]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", str(final)]
    subprocess.run(cmd, check=True)


def audio_report(path):
    """Measure the finished mix so its level can be checked without listening."""
    try:
        result = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                                 "-f", "null", "-"], capture_output=True, text=True)
        text = result.stderr
        summary = text[text.rfind("Summary:"):]
        loud = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
        lra = re.search(r"LRA:\s+(-?[\d.]+) LU", summary)
        peak = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)
        if not (loud and peak):
            return ""
        i, tp = float(loud.group(1)), float(peak.group(1))
        notes = []
        if i > -14:
            notes.append("loud")
        if i < -19:
            notes.append("quiet")
        if tp > -1:
            notes.append("peaks near clipping")
        spread = float(lra.group(1)) if lra else 0.0
        line = f"audio: loudness {i:.1f} LUFS, range {spread:.1f} LU, true peak {tp:.1f} dBTP"
        return line + (" WARNING: " + ", ".join(notes) if notes else " (balanced)")
    except Exception as error:
        return f"audio: could not measure ({str(error)[:80]})"


def extra_libs():
    """Libraries named in scripts/libs.json (files inside LIBS_DIR) and the scripts/fx-*.js wrappers. They are served
    as lib/<name>.js and cost nothing unless a page asks for them with <script src="lib/<name>.js">."""
    found = {}
    here = pathlib.Path(__file__).parent
    for wrapper in sorted(here.glob("fx-*.js")):
        found[f"lib/{wrapper.stem}.js"] = wrapper
    base = os.environ.get("LIBS_DIR")
    if base:
        manifest = json.loads((here / "libs.json").read_text(encoding="utf-8"))
        for name, rel in manifest.items():
            path = pathlib.Path(base) / rel
            if ".." not in rel and path.is_file():
                found[f"lib/{name}.js"] = path
    return found


def inject(html, timings):
    """Put VOICE, SFX, the toolbox and GSAP in front of the page's own scripts."""
    data = json.dumps(timings, ensure_ascii=False).replace("<", "\\u003c")
    tags = (f'<meta charset="utf-8"><script>window.VOICE={data};window.SFX=[];</script>'
            f'<script src="{ORIGIN}lib/toolbox.js"></script>')
    if os.environ.get("GSAP_JS"):
        tags += f'<script src="{ORIGIN}lib/gsap.js"></script>'
    for pattern in (r"<head[^>]*>", r"<html[^>]*>", r"<!doctype[^>]*>"):
        found = re.search(pattern, html, re.IGNORECASE)
        if found:
            return html[:found.end()] + tags + html[found.end():]
    return tags + html


def preview_times(spec, timings, duration, total):
    times = spec.get("preview_times") or []
    if not times:
        times = [v["start"] + min(0.9, (v["end"] - v["start"]) * 0.85) for v in timings]
        if len(times) < 6:
            times += [duration * (i + 0.5) / 6 for i in range(6 - len(times))]
        times.sort()
        if len(times) > 9:
            times = [times[round(i * (len(times) - 1) / 8)] for i in range(9)]
    return [min(max(0, t), total - 0.001) for t in times[:9]]


def motion_scan(frame, total):
    """Preview check (project engine-detail-upgrade task 5): look at the whole video every ~total/150 s (0.2 s at least) and measure
    brightness and frame-to-frame change. Returns (report lines, time of the biggest change or None). Flashes, big jumps and long stills show up
    as numbers even when the 9 contact frames miss them."""
    try:
        import io
        import numpy as np
        from PIL import Image
    except Exception as error:
        return [f"motion scan: skipped ({error})"], None
    step = max(0.2, total / 150)
    ts, bright, diff, prev = [], [], [], None
    t = 0.0
    while t < total - 0.001:
        try:
            im = np.asarray(Image.open(io.BytesIO(frame(t))).convert("L").resize((54, 96)), dtype=float)
        except Exception:
            t += step
            continue
        ts.append(t)
        bright.append(float(im.mean()))
        diff.append(0.0 if prev is None else float(np.abs(im - prev).mean()))
        prev = im
        t += step
    if len(ts) < 3:
        return ["motion scan: too few frames"], None
    lines = [f"motion scan: {len(ts)} frames every {step:.2f}s (brightness 0-255, change = mean pixel change)"]
    order = sorted(range(1, len(ts)), key=lambda i: -diff[i])
    peaks = []
    for i in order:
        if all(abs(ts[i] - ts[j]) >= 1.0 for j in peaks):
            peaks.append(i)
        if len(peaks) == 4:
            break
    lines.append("biggest changes: " + ", ".join(f"{ts[i]:.2f}s ({diff[i]:.0f})" for i in peaks))
    flashes = [ts[i] for i in range(1, len(ts) - 1)
               if (bright[i] - bright[i - 1]) * (bright[i] - bright[i + 1]) > 0 and min(abs(bright[i] - bright[i - 1]), abs(bright[i] - bright[i + 1])) > 35]
    lines.append("flashes (one-frame brightness spike >35): " + (", ".join(f"{x:.2f}s" for x in flashes[:6]) if flashes else "none"))
    stills, start = [], None
    for i in range(1, len(ts) + 1):
        still = i < len(ts) and diff[i] < 0.3
        if still and start is None:
            start = ts[i - 1]
        if not still and start is not None:
            if ts[i - 1] - start >= 3.0:
                stills.append(f"{start:.1f}-{ts[i - 1]:.1f}s")
            start = None
    lines.append("still for 3 s or more: " + (", ".join(stills[:4]) if stills else "none"))
    return lines, ts[peaks[0]] if peaks else None


def contact_sheet(count, width, height):
    portrait = height > width
    # Fewer frames per sheet means bigger frames (image viewers shrink anything over ~1500 px).
    if portrait:
        cols, thumb = (3, 420) if count <= 6 else (5, 300)
    else:
        cols, thumb = (2, 700) if count <= 6 else (3, 500)
    cols = min(count, cols)
    rows = (count + cols - 1) // cols
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "1", "-i", str(OUT / "p%02d.jpg"),
                    "-vf", f"scale={thumb}:-2,tile={cols}x{rows}:padding=6:color=white",
                    "-frames:v", "1", "-q:v", "4", str(OUT / "preview.jpg")], check=True)


def motion_strip(count, width, height):
    # Consecutive frames 0.2 s apart so entrances, wipes and transitions can be judged.
    thumb = 340 if height > width else 380
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "1", "-i", str(OUT / "m%02d.jpg"),
                    "-vf", f"scale={thumb}:-2,tile=4x{(count + 3) // 4}:padding=4:color=black",
                    "-frames:v", "1", "-q:v", "4", str(OUT / "motion.jpg")], check=True)


CHUNK_SECONDS = 2.5  # short chunks so every runner core has a browser to drive (measured 2.1x on 4 CPUs)


def _chunk_worker(job):
    """Render frames [first, last) in its own browser; lossless PNG goes straight into x264. seek(t) is pure,
    so any chunk can start anywhere and the result equals a one-pass render."""
    (html, libs, assets_dir, allowed, width, height, fps, duration, first, last, path, scale, enc, threads) = job
    part = str(path) + ".part.mp4"

    def route(r):
        url = r.request.url.split("?")[0].split("#")[0]
        if url == ORIGIN:
            return r.fulfill(body=html, content_type="text/html; charset=utf-8")
        rel = url[len(ORIGIN):] if url.startswith(ORIGIN) else ""
        if rel in libs:
            return r.fulfill(path=libs[rel], content_type="text/javascript; charset=utf-8")
        if rel.startswith("assets/") and rel[7:] in allowed:
            kind = mimetypes.guess_type(rel)[0] or "application/octet-stream"
            return r.fulfill(path=str(pathlib.Path(assets_dir) / rel[7:]), content_type=kind)
        return r.abort()

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9",
                                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"])
        context = browser.new_context(viewport={"width": width, "height": height},
                                      device_scale_factor=scale, service_workers="block")
        context.route("**/*", route)
        context.route_web_socket("**/*", lambda ws: ws.close())
        page = context.new_page()
        page.goto(ORIGIN, wait_until="load")
        page.add_style_tag(content="[data-render-hide]{display:none!important}")
        page.evaluate("() => document.fonts.ready.then(() => true)")
        ffmpeg = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "png", "-framerate", str(fps), "-i", "-",
             "-vf", f"scale={width}:{height}:flags=lanczos", "-threads", str(threads)] + enc + [part],
            stdin=subprocess.PIPE)
        try:
            for n in range(first, last):
                page.evaluate("t => seek(t)", min(n / fps, duration - 0.001))
                ffmpeg.stdin.write(page.screenshot(type="png"))
        finally:
            ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("FFmpeg failed while encoding a chunk")
        browser.close()
    os.replace(part, path)
    return str(path)


def render_frames(html, libs, assets_dir, allowed, spec, frames, fps, duration, silent, draft, part=None):
    """Split the video into CHUNK_SECONDS chunks, render them in parallel browsers (a failed chunk is retried) and
    join them without re-encoding. Chunks already on disk from the same render are reused."""
    cpus = os.cpu_count() or 2
    workers = max(1, int(os.environ.get("RENDER_WORKERS") or min(4, cpus)))
    threads = max(2, cpus // workers)
    if draft:
        scale, enc = 1, ["-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
    else:  # 2x supersampling, lossless frames, x264 slow crf 18 (measured: ~40% smaller than 15, VMAF within 1)
        scale, enc = 2, ["-c:v", "libx264", "-crf", "18", "-preset", "slow", "-profile:v", "high",
                         "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p"]
    folder = OUT / "chunks"
    folder.mkdir(exist_ok=True)
    tag = hashlib.sha1(f"{html}|{fps}|{spec['width']}|{spec['height']}|{draft}".encode()).hexdigest()[:10]
    size = int(fps * CHUNK_SECONDS)
    chunks = []
    for idx, first in enumerate(range(0, frames, size)):
        chunks.append((idx, folder / f"{tag}_{idx:04d}.mp4", first, min(frames, first + size)))
    if part is not None:  # sharded run: this runner renders chunk i when i % shards == shard, then stops
        chunks = [c for c in chunks if c[0] % part[1] == part[0]]
    pending = [c for c in chunks if not c[1].exists()]
    print(f"Frames: {frames} in {len(chunks)} chunks, {len(chunks) - len(pending)} reused, {workers} workers", flush=True)
    libs_str = {k: str(v) for k, v in libs.items()}
    for attempt in range(3):
        if not pending:
            break
        failed = []
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers,
                                                    mp_context=multiprocessing.get_context("spawn")) as pool:
            futures = {pool.submit(_chunk_worker, (html, libs_str, str(assets_dir), sorted(allowed), spec["width"],
                                                   spec["height"], fps, duration, c[2], c[3], str(c[1]), scale, enc,
                                                   threads)): c for c in pending}
            for future in concurrent.futures.as_completed(futures):
                c = futures[future]
                try:
                    future.result()
                    print(f"Chunk {c[0] + 1}/{len(chunks)} done", flush=True)
                except Exception as error:
                    failed.append(c)
                    print(f"Chunk {c[0] + 1} failed (try {attempt + 1}/3): {str(error)[:200]}", flush=True)
        pending = failed
    if pending:
        sys.exit(f"Chunks failed after 3 tries: {[c[0] + 1 for c in pending]}")
    if part is not None:
        return
    listing = folder / "list.txt"
    listing.write_text("".join(f"file '{c[1].resolve()}'\n" for c in chunks), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(silent)], check=True)


def main():
    spec = load_spec()
    apply_preset(spec)
    OUT.mkdir(exist_ok=True)
    assets = OUT / "assets"
    assets.mkdir(exist_ok=True)
    for asset in spec["assets"]:
        name = asset["name"]
        if pathlib.Path(name).name != name or name.startswith("."):
            sys.exit("Invalid asset name")
        download(asset["url"], assets / name)
        if asset.get("cutout"):
            cut_out(assets / name)
    allowed = {asset["name"] for asset in spec["assets"]}
    libs = {"lib/toolbox.js": pathlib.Path(__file__).with_name("toolbox.js")}
    if os.environ.get("GSAP_JS"):
        libs["lib/gsap.js"] = pathlib.Path(os.environ["GSAP_JS"])
    libs.update(extra_libs())

    # Voice first: the page lays out its animation from these timings.
    # It must also run before Playwright, whose event loop would clash with asyncio.run().
    clips, timings, voice_end = make_voice(spec["voiceover"], spec["voice"], spec.get("rate", 0),
                                          spec.get("engine", "chatterbox"))
    html = inject(spec["html"], timings)
    blocked = []

    def route(r):
        url = r.request.url.split("?")[0].split("#")[0]
        if url == ORIGIN:
            return r.fulfill(body=html, content_type="text/html; charset=utf-8")
        path = url[len(ORIGIN):] if url.startswith(ORIGIN) else ""
        if path in libs:
            return r.fulfill(path=str(libs[path]), content_type="text/javascript; charset=utf-8")
        if path.startswith("assets/") and path[7:] in allowed:
            kind = mimetypes.guess_type(path)[0] or "application/octet-stream"
            return r.fulfill(path=str(assets / path[7:]), content_type=kind)
        blocked.append(url[:120])
        return r.abort()

    draft = bool(spec.get("draft"))  # quick check only: 30 fps, 1x, fast encode
    fps = min(spec["fps"], 30) if draft else spec["fps"]
    preview = bool(spec.get("preview"))
    silent = OUT / "silent.mp4"
    errors = []
    with sync_playwright() as p:
        # The dead proxy blocks any network traffic that request routing does not catch.
        browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9",
                                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"])
        context = browser.new_context(viewport={"width": spec["width"], "height": spec["height"]},
                                      device_scale_factor=2,  # 2x supersampling, scaled down when encoding
                                      service_workers="block")
        context.route("**/*", route)
        context.route_web_socket("**/*", lambda ws: ws.close())
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.goto(ORIGIN, wait_until="load")
        page.add_style_tag(content="[data-render-hide]{display:none!important}")
        page.evaluate("() => document.fonts.ready.then(() => true)")
        info = page.evaluate("""() => ({
            duration: typeof DURATION === 'number' ? DURATION : null,
            seek: typeof seek === 'function' })""")
        if not info["seek"] or not info["duration"] or not 0 < info["duration"] <= MAX_SECONDS:
            sys.exit(f"HTML must define DURATION (0-{MAX_SECONDS}) and seek(t). Page errors: {errors[:3]}")
        duration = info["duration"]
        cues = spec.get("sfx", []) + page.evaluate("() => Array.isArray(window.SFX) ? window.SFX : []")

        total = max(duration, voice_end + 0.3)  # hold the last frame while the voice finishes
        if total > MAX_SECONDS:
            sys.exit("Voice-over makes the video longer than the limit")

        def frame(at, full=False):
            page.evaluate("t => seek(t)", min(at, duration - 0.001))
            if full:  # lossless 2x frame for the video
                return page.screenshot(type="png")
            return page.screenshot(type="jpeg", quality=92, scale="css")

        if preview:
            times = preview_times(spec, timings, duration, total)
            for n, at in enumerate(times):
                try:
                    shot = frame(at)
                except Exception as error:  # report it, still show the frame
                    errors.append(f"seek({at:.2f}): {str(error)[:200]}")
                    shot = page.screenshot(type="jpeg", quality=92, scale="css")
                (OUT / f"p{n:02d}.jpg").write_bytes(shot)
            motion_at = spec.get("motion_at")
            scan_lines, peak_at = motion_scan(frame, total)
            try:
                import layout_scan
                scan_lines += layout_scan.scan(page, lambda at: page.evaluate("t => seek(t)", min(at, duration - 0.001)),
                                               [total * (i + 0.5) / 12 for i in range(12)])
            except Exception as error:
                scan_lines.append(f"layout scan: skipped ({str(error)[:120]})")
            if motion_at is None:
                motion_at = max(0.0, peak_at - 0.4) if peak_at is not None else (max(0.0, timings[1]["start"] - 0.4) if len(timings) > 1 else 0.0)
            for n in range(8):
                at = min(motion_at + n * 0.2, total - 0.001)
                try:
                    shot = frame(at)
                except Exception:
                    shot = page.screenshot(type="jpeg", quality=85, scale="css")
                (OUT / f"m{n:02d}.jpg").write_bytes(shot)
            browser.close()
            contact_sheet(len(times), spec["width"], spec["height"])
            motion_strip(8, spec["width"], spec["height"])
        else:
            browser.close()  # each worker opens its own browser
            frames = round(total * fps)
            total = frames / fps
            render_frames(html, libs, assets, allowed, spec, frames, fps, duration, silent, draft)

    report = [f"duration={total:.2f}s"]
    report.append(f"output: {spec['width']}x{spec['height']} at {fps} fps"
                  + (f" (draft: asked {spec['fps']} fps)" if fps != spec["fps"] else ""))
    report += [f"voice[{i}] {v['start']:.2f}-{v['end']:.2f}s words={len(v['words'])}" for i, v in enumerate(timings)]
    if preview:
        report.append("frames at: " + ", ".join(f"{t:.2f}" for t in times))
        report.append(f"motion strip: 8 frames from {motion_at:.2f}s, every 0.2s (default = biggest change found by the scan; set motion_at to inspect another moment)")
        report += scan_lines
    report += CUT_NOTES
    report += [f"page error: {e}" for e in errors[:5]] + [f"blocked: {u}" for u in blocked[:5]]
    (OUT / "report.txt").write_text("\n".join(report)[:3000], encoding="utf-8")
    print("\n".join(report))
    if preview:
        return

    music = None
    if spec["music"] == "default":
        default_music(total, OUT / "music.wav")
        music = (OUT / "music.wav", "wav")
    elif spec["music"] in ("happy", "sad", "tense", "epic", "calm", "funny", "romantic"):
        mood_music(spec["music"], total, OUT / "music.wav")
        music = (OUT / "music.wav", "wav")
    elif spec["music"] != "none":
        suffix = pathlib.Path(spec["music"].split("?")[0]).suffix.lower()
        if suffix not in AUDIO_FORMATS:
            sys.exit("Music URL must end in .mp3, .wav, .ogg or .m4a")
        path = OUT / f"music{suffix}"
        download(spec["music"], path)
        music = (path, AUDIO_FORMATS[suffix])

    effects = OUT / "sfx.wav" if sfx_track(cues, total, OUT / "sfx.wav") else None
    mux(silent, OUT / "video.mp4", total, clips, music, spec["music_volume"], effects)
    print(f"Done: out/video.mp4 ({total:.2f}s)")
    summary = audio_report(OUT / "video.mp4")
    if summary:
        with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
            handle.write("\n" + summary)
        print(summary)
    import release_notes  # flags REPORT_V2 / MEDIA_CHECK, OFF by default
    extra = release_notes.extra_lines(OUT / "video.mp4", total, os.environ.get("HTML_PAYLOAD", ""), html)
    if extra:
        with open(OUT / "report.txt", "a", encoding="utf-8") as handle:
            handle.write("\n" + extra)
        print(extra)


if __name__ == "__main__":
    main()
