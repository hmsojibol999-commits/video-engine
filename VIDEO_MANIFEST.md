# VIDEO_MANIFEST (task B1, project av-intelligence-engine, 2026-12-18)

Design only (no code yet). The manifest is Claude's PLAN for one video. After the render, the REAL numbers are compared with it.
It is NOT a second render spec: render_html keeps its own input (cloudflare/htmlspec.ts) and its token budget. The manifest lives in the project repo as video_manifest.json and is read only by the checker (task B2/B3).

## Facts it builds on (read from code, not re-run)
- render_html computes voice BEFORE the frames. scripts/render_stages.py stage_timeline writes timeline.json: timings (per line start, end, text, words[{text,start,end}]), cues (spec.sfx + window.SFX), duration, total, fps, report.
- The same timings are put into the page as window.VOICE (scripts/render_html.py inject). So the page can already read exact word times, and the page can push sfx into window.SFX from those times (stage_timeline reads window.SFX after load).
- Voice lines: start omitted = previous end + pause; a line may be sped up to 1.35x to fit the next fixed start.

## Schema (v1)
{
  "version": 1,
  "title": "...",
  "size": [1080, 1920], "fps": 30, "language": "en|bn|mixed",
  "planned_total": 42.0,
  "voice": [ {"i": 0, "text": "...", "style": "hook", "expect_start": 0.35, "expect_end": 3.1 } ],
  "scenes": [ {
    "id": "s1", "start": 0.0, "end": 6.0,
    "intent": "one line: what the viewer should see and feel",
    "voice": [0, 1],
    "text": [ {"text": "...", "at": 0.4, "until": 5.5, "anchor": {"voice": 0, "word": 2} } ],
    "motion": [ {"at": 1.2, "what": "push in", "fx": "FX.cut", "anchor": {"voice": 0, "word": 4} } ],
    "sfx": [ {"at": 1.0, "name": "whoosh", "anchor": {"voice": 0, "word": 4}, "lead": 0.18 } ]
  } ],
  "music": {"mood": "calm", "volume": 0.35},
  "look": {"palette": ["#..."], "fonts": ["..."], "brand": "BRAND.md or none"}
}

## Rules
- anchor = {voice line index, word index}. The resolved time is the word start from timeline.json; "at" is only the first guess and is overwritten by the resolved time in the report.
- lead = seconds a sound is started early so its loudest part lands on the word (whoosh peaks 0.18 s in; see skill:sound-direction).
- Every scene has an intent line; every time is in seconds from the start of the video.
- Unknown fields are ignored; missing optional fields mean 'not planned', never 'zero'.

## Plan vs real (checker output, one line per item)
- voice[i]: planned start/end vs timeline.json timings[i] (MEASURED). Differences over 0.3 s are listed.
- total: planned_total vs timeline.json total.
- sfx and motion with an anchor: planned time vs the resolved word time vs the cue time in timeline.json.
- text and scenes: checked later from frames (task A2), labelled UNSURE until a frame was looked at.

## Where it is written
Claude writes video_manifest.json in the project repo (for example projects/<name>/video_manifest.json) before the HTML, as part of skill:director's storyboard. It is not sent to render_html. After a render, scripts/manifest_check.py (task B2) reads it with the job's timeline.json.

## Not verified
- Whether timeline.json is easy to fetch after a render through the current tools (check_render shows the report lines; the file itself is in the run artifacts). Test in B2.
