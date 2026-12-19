# Engine explainer: script v2 (user said start, 2026-12-13)

## NEW AGENT: START HERE
1. `project_resume` name `engine-explainer-video`. Never restart or delete the project before the video is delivered.
2. This file is the only source of the script. Each `-` line under VO is one voiceover line, in order.
3. Page: `videos/engine-explainer/video.html` (one file, scenes added step by step). A scene starts at the VOICE line whose text begins with its `key`, so a part can be tested with only that scene's lines.
4. Tests: `render_html` with `html_path`, `engine:"edge"`, `preview:true`. Final only: engine chatterbox, 1920x1080, 60 fps.

Visual language (recurring): cinematic (hook), node map (architecture), industrial (processing), data view (timeline, sound, checks), spectacle (final reel). A `JOB 7` chip follows the request through all scenes. Few effects per scene; all powers together only in scene 10. Show only spoken words. No keys, tokens or worker URL on screen.

## Script

### S1 hook (cinematic: 3D phone, camera push, one impact)
VO:
- You type one sentence on your phone.
- A few minutes later, a finished video comes back.
- No studio, no editing app, no powerful computer.
- So who is doing the work? Let's follow one request. Call it job seven.

### S2 map (node map, routes draw, traveller)
VO:
- This is the whole journey.
- Your phone. Claude, the brain. Cloudflare, the doorway. GitHub, the factory.
- And one big idea holds it together. The video begins life as a web page.

### S3 claude + worker (3D flip to page, gate, lock)
VO:
- Claude reads your idea, writes the script, and builds that page, with every scene inside it.
- Then it calls a tool, using a standard called M C P.
- The tool lives on a Cloudflare Worker, a tiny program on Cloudflare's network.
- Every request needs a secret key. A wrong key gets nothing back.
- The Worker never renders video. It checks job seven, packs it, and passes it on.

### S4 factory (server blocks, job id, lanes)
VO:
- GitHub Actions receives job seven, and lends it fresh Linux machines.
- They do the work, then disappear. For this public project, they are free.
- Longer videos are split across many machines, working side by side.

### S5 voice (waveform, ear, cache, fallback)
VO:
- First, the voice. A model called Chatterbox speaks the script.
- A second model, Whisper, listens back. Bad takes are recorded again.
- If the main voice fails, a backup voice takes over, and the job keeps moving.
- Finished lines are saved, so the same sentence is not spoken twice.

### S6 timeline + frames (data view; web page beside picture)
VO:
- Next comes the clock. Every word gets a timestamp.
- Animations, sounds and captions are tied to those timestamps.
- Then a real browser opens the page, and asks one question again and again.
- What do you look like at this exact moment?
- It takes sixty pictures for every second, drawn at double size for sharp edges.
- Here is the web page, and here is the picture it became.

### S7 mix + return (chunks snap, audio ducking, route back)
VO:
- The pieces are joined without encoding them again.
- Voice, effects and music are mixed. The music steps back when someone speaks.
- The finished file is published as a GitHub Release.
- The Worker checks, finds it, and sends the link back through Claude, to your phone.

### S8 helpers + second route (stations, licence card)
VO:
- The factory has helpers. Cloudflare's A I can paint a picture.
- Open libraries offer icons, photos and three D models, each with a source and a licence.
- There is also a second route. Stock footage from Pixabay, a voice called Kokoro, and a tool called Remotion.
- And Kaggle stands by for heavy experiments.

### S9 check + self-improvement (HUD, charts, git route)
VO:
- A finished video can be inspected. Loudness and pauses are measured.
- A model writes down the words, and they are compared with the script.
- Sounds like music or applause get a possible label. Doubtful results are marked unsure.
- The engine also grows. New code is written on a development branch.
- Only after the tests pass does it move to the main branch and go live.
- And saved progress lets a new chat continue where the last one stopped.

### S10 power reel (all effects, then map zoom out)
VO:
- Everything you just watched was made by this engine.
- Three D worlds. Moving cameras. Charts. Explosions.
- Rain, snow, fire, smoke and lightning.
- From a single idea to a finished video. One connected production system.
- You bring the vision. The engine builds the experience. And this is only the beginning.

## Verified call map (read from dev, 2026-12-13)
- Claude -> Worker `/mcp` (`cloudflare/worker.ts`, key checked, wrong key 404) -> GitHub REST (workflow_dispatch, releases, repo).
- render_html -> `render-html-sharded.yml`: image, plan, voice <=8, timeline, frames <=8, join+mix, Release. Preview uses `render-html.yml`.
- Voice: Chatterbox checked by faster-whisper, cached; edge-tts for non-English and as fallback.
- Frames: Playwright Chromium seek(t), 2x, x264 CRF 18. Audio: ducking, loudnorm.
- make_video -> `render-video.yml`: Pixabay, Kokoro, Remotion. make_image -> Workers AI -> Durable Object (7 days).
- analyze_media -> `analyze-media.yml`, Cloudflare Whisper (faster-whisper fallback), YAMNet.
- kaggle -> `kaggle.yml`. run_command/check -> `claude-exec.yml`. Progress on `claude-state` branch. dev -> CI -> ship -> main -> Cloudflare deploy.

## Risks
- analyze_media takes at most 400 MB; a 5 min 1080p60 file may be bigger. Check a smaller copy or render in two parts.
- Render time for this length is not measured. Engine limit 600 s.
