// Returned by list_toolbox with topic "skills" (index) or "skill:<name>" (one skill). Short notes on what Claude cannot know alone about this engine.
// Helpers, never templates. Written from our own verified docs (toolbox-doc.ts, CAPABILITIES.md, GAPS.md); nothing copied from outside sources.
// Rules checked by src/__tests__/skills.test.ts: body 2200 chars max, when 140 max, no backticks inside a body.
// Keep the exact layout of each entry (the test reads it).
import { DIGESTS } from "./skill-digests.js";

export const SKILLS: Record<string, { when: string; body: string }> = {
  "seek-pure-animation": {
    when: "Writing or debugging seek(t): why the same time must give the same frame, banned APIs, wrapper conflicts.",
    body: `SEEK-PURE ANIMATION. The render may call seek(t) in any order and renders the video in separate chunks (2.5 s each). So the same t must always give the same picture, whatever ran before. Nothing may carry over between frames.
Never use: CSS animation or transition, setTimeout, setInterval, requestAnimationFrame, Date.now, performance.now, Math.random (use FX.rand(n)), gsap play(), delayedCall, onComplete timers, ScrollTrigger, GSAP ScrambleText (random letters; not seek-pure).
Do: build ONE paused gsap timeline at load and use seek = (t) => tl.time(t, false). Compute everything else from t with FX helpers or your own pure math, for example FX.p(t, at, dur, ease).
State on the page: set it from t on every call (el.style.opacity = f(t)). Never toggle with a flag or counter.
Conflicts: several helpers write the same CSS property. transform: FX.push, FX.quake, FX.show, FX.parallax. filter: FX.focus, FX.grade, FX.chroma, FX.motionBlur. Give each helper its own wrapper div; never two on one element. Canvas effects (particles, charts, background, grain, vignette) each need their own FX.canvas.
Call FX.sfx once at load, never inside seek.
Libraries: tested seek-pure: SplitText, DrawSVG, TextPlugin, Lottie, GL transition fade. Only load-tested, NOT verified pure: MorphSVG, MotionPath, Flip, CustomEase. Look at a preview before relying on them.
If a frame differs between two previews at the same time, something random or time-based is hidden in the page.`,
  },
  "video-workflow": {
    when: "Steps from brief to delivery: preview, final render, render times, analyze_media before delivering.",
    body: `VIDEO WORKFLOW (render_html).
1. Read list_toolbox once. Write a 4-line brief: mood, colors, fonts, layout and motion.
1b. Story, people or feeling: read skill:script-direction first (per-line table: emotion, pace, pause, face, music, camera, sfx, colour), then skill:emotion-craft for the peak line and a genre skill (genres-story, genres-info, english-shorts). Build the HTML from the table.
2. Voice drives timing: use VOICE word times for every animation and sound, never guessed seconds.
3. Preview: render_html with preview:true and preview_times (6 or fewer). check_render shows a contact sheet and a motion strip. Fix clipped text, overlap, frames that look alike. draft:true is a quick 30 fps check, never the final.
4. Final render: preview:false. Times seen in tests (one run each, so only a guide): about 115 s for a 6 s voice video when its lines are cached, 250-290 s with a new line, about 540 s for a 17 s 1080p video. For a render of 2-3 minutes or more: start render_html once, do not poll in a loop, give the user the job_id.
5. Before delivering any audio or video: run analyze_media with the full 32-character job_id. Report only what it measured. An UNSURE stays unsure. Fix real faults and render again.
Limits: page max 500 KB; no internet in the page (use assets, make_image, find_asset); html_path is read from branch ref; engine_ref picks the render engine (default main); edits patches the file in memory without saving it.
Voices: English can use edge or chatterbox (natural, slower); other languages always use edge. music is on by default; music:'none' turns it off.`,
  },
  "bangla-video": {
    when: "Any video with Bangla text or a bn-BD voice: font, voices, word reveal, layout checks.",
    body: `BANGLA VIDEO.
Font: "Noto Sans Bengali" (the only installed Bangla font). Set it on every Bangla element. Suggestion: make Bangla about 10% larger than Latin text of the same role and use line-height about 1.5 (check in the preview).
Voices: bn-BD-NabanitaNeural and bn-BD-PradeepNeural (Edge). Non-English lines always use the edge engine; set voice to one of these in render_html.
Text reveal: FX.reveal with by:'word', not 'char'. Splitting by character may break joined letters (not verified in a render). With SplitText use type 'words'.
Only spoken text is shown: write the Bangla in the page exactly as in the voiceover line (same words, same spelling) so captions and word timing match.
Mixed Bangla and English: put English words in their own span with an English font (Inter or Montserrat) so letters stay consistent.
Check in the preview: no clipped joined letters, no overlapping lines (Bangla lines are taller), headline 2 lines at most.
Not verified: how the Bangla voice reads English words or digits inside a line; check the analyze_media transcript and mark it unsure if it is unsure.
License of Edge voices for videos that are sold: not verified.`,
  },
  "video-qa": {
    when: "Judging a preview or finished video: frame checklist and how far to trust analyze_media.",
    body: `VIDEO QA (after the preview and after the final render).
Look: contact-sheet frames must not look alike (colors, layout); the motion strip shows no overlap, clipped text or jumps; headline 64 px or more on a 1080 px wide video and 2 lines at most; 80 px safe margin; captions in the lower third, not over key content.
Rules: every visible word is spoken at that moment; every motion has its own FX.sfx at its start; all timing comes from VOICE words.
Emotion check (videos with feeling): each peak line has voice emotion, face, look, music and camera set from the same tag (skill:emotion-craft); calm lines around it; at most one peak per 10 s; music about 0.2 under voice; slow-mo moves scene time only (voice and captions keep real t). analyze_media gives pitch range and pace per line (little pitch change = flat), but it cannot judge feeling: say so and look at the frames.
Sound (analyze_media with the full 32-character job_id): script match (every script word heard); loudness and peak (seen in two tests: about -15 to -16 LUFS, true peak about -1.6 to -2.4 dB); speech speed and pauses; the faults list. A static-text video is reported as 'picture does not change': expected.
Trust: words heard over music, applause or noise are marked UNSURE (Whisper can invent words there). Music detection was not proven live. Laughter detection is weak: do not rely on it. When the tool says unsure, say unsure.
Fix loop: change one cause at a time, re-preview, then render. Do not call a video good without looking at the frames and reading the report.`,
  },
  "timing-pass": {
    when: "Checking that text, motion and sound sit on their spoken words: manifest, draft render, manifest_check, fix, retry 2.",
    body: `TIMING PASS (build, look, fix). Needs video_manifest.json (format: VIDEO_MANIFEST.md).
1. Write the manifest with the storyboard: per voice line expect_start and expect_end, planned_total, and an anchor {voice, word} on every text, motion and sfx that belongs to a word (sfx may have lead in seconds).
2. Draft render (render_html draft:true or a preview). The voice is made before the frames, so word times are real.
3. Run: python scripts/manifest_check.py video_manifest.json timeline.json. If timeline.json cannot be fetched (see GAPS.md): python scripts/manifest_check.py video_manifest.json --lines report.txt. That checks voice and total only, not sound cues.
4. Fix only what the list names: move each sfx to its should_start, move text or motion to its word start. Take times from VOICE words, never guess seconds.
5. Look at the frames at the cue times (skill:video-qa), then render the final.
6. At most 2 loops. After that deliver and say what is still off.
Not verified: this loop on a real render; manifest_check on real render files.`,
  },
  "creative-craft": {
    when: "When a video looks generic: ideas for its own look using existing blocks. Helper, not rules.",
    body: `CREATIVE CRAFT (ideas, never rules; the user's request and your better idea always win).
Goal: every video looks like its own thing. Before writing, pick ONE signature idea you did not use in the last video and build around it. Examples: a 3D object with FX.d3 and HTML text pinned to it; a colour look with FX.grade (warm cool noir vintage cinema neon dream); FX.splitScreen; a paper or grid background with marker strokes; a Lottie accent; a GL transition (topic libs) between two scenes; a lower third; a slow FX.push on a still.
Contrast: one dominant colour, one accent, one warning colour; big type next to small; empty space next to dense areas.
Rhythm: something changes every 1.5-3 s on a VOICE word; alternate loud and quiet scenes; leave a short pause before an important word.
Sound: layer two sounds for a big moment; keep ambience quiet.
Avoid sameness: centered text on a gradient in every scene, one font for every video, the palette of the last video.
No templates: mix blocks. If an idea is not in the toolbox, custom HTML is always allowed.`,
  },
  "motion-design": {
    when: "Motion graphics, promo, showreel or ad: act as creative director, plan shots, transitions, pacing and sound. Read before the HTML.",
    body: `MOTION DESIGN (director method, not a template; the user's wish wins). Do not ask the user to explain craft: decide it yourself.
1. Read topic skill:motion-styles. Think of 3 concepts in 3 different styles. Pick the one that fits the topic and is least like the last videos (look in project session notes; after delivery note concept, palette, font, main transition there).
2. Write a shot list first: time, picture, one idea per shot, movement, the way into the next shot, sound.
3. Join shots, avoid plain cuts and plain fades. Options: fly or zoom through an object; scene bursts into particles that form the next; a small thing (cursor, dot, input box) stays on screen and opens the next world; same subject in the same place while its art style changes; wireframe turns solid; a mask wipe shaped like something in the shot.
4. Movement: camera never fully still (slow push, drift, orbit); ease in and out, overshoot for small UI, stagger groups; layers move at different speeds. Speed up into a transition, settle after it.
5. Pacing: calm open, build, a breathing moment (near empty screen, one line of text), faster chapters, biggest moment last. Hold text long enough to read. A typed prompt can tell the story instead of captions.
6. Look: few colors per chapter, a clear color change between chapters, little text, thin data lines and labels as detail on top of big pictures.
7. Sound: a continuous bed under everything; FX.sfx on transitions and reveals (rise before, hit on arrival, soft ticks for typing); swell at the big moments, drop before them. Keep true peak under -1 dB.
8. Preview frames inside transitions too, not only shot middles. Fix weak ones before the final render.
Limits: photoreal 3D (animals, cars, water) is not realistic here; keep the movement idea and use graphic, particle or simple 3D forms. Do not copy a reference shot for shot or use its brand.`,
  },
  "motion-styles": {
    when: "Choosing the look of a motion video: a wide pool of styles, how to pick a fresh one, and the professional finish bar.",
    body: `MOTION STYLES. A starting pool, not a limit: mix two, or invent one that suits the topic.
- Swiss grid: strict columns, huge sans, one accent.
- Kinetic type: words are the picture.
- Brutalist: raw blocks, hard colors, heavy type.
- Editorial: serif, paper, calm reveals.
- Retro print: halftone, off-register color, grain.
- Flat collage: cut shapes, stickers, patterns.
- Line art: thin strokes drawing themselves.
- Blueprint: technical grid, wireframe, labels.
- Data story: charts that grow and morph.
- UI story: typed prompt, cards, cursor.
- Particle field: dots forming shapes.
- Liquid: soft blobs, gradients, morphing.
- Glass: frosted panels, depth, soft light.
- Neon night: dark, glow, light trails.
- Isometric world: tiny city or machine.
- Paper cut: layers, shadows, parallax.
- Chalk or marker: hand-drawn, boiling lines.
- Pixel game: sprites, HUD, stepped motion.
- Cinematic minimal: black, one object, slow camera.
PICK: the topic and mood come first. Skip styles used in the last 3 videos (project session notes). Among those left that fit, do not default to your first idea. Then set palette, fonts, motion character and transitions that belong to that style; each style moves differently.
FINISH BAR (every style): clear hierarchy, consistent margins and grid, 2 fonts at most, limited palette, eased motion with overlap, small secondary details (labels, lines, grain, shadows) that never compete with the main thing, sound matched to the style, no clipped or colliding text.`,
  },
  "reference-breakdown": {
    when: "User gives a reference video and wants one like it: analyze it first. Then read skill:reference-build.",
    body: `REFERENCE BREAKDOWN. Analyze before writing anything. An uploaded file is in your chat code sandbox, not on the render runner: use ffmpeg there.
1. ffprobe: duration, size, ratio, fps.
2. Look at frames: 1 frame per second contact sheets with timestamps (all of them), then 4-8 fps strips around every change. Scene detection misses soft transitions, so trust your eyes.
3. Sound: loudness, spectrogram, onset times, tempo (an estimate; mark unsure). You cannot hear it: say what is measured and what is guessed. Speech words only if a tool transcribed them, else ask the user.
4. Shot table, one row per shot: in and out time; what is on screen; positions as percent of frame; colors as hex sampled from frames; type (class, weight, size as percent of height, case); motion (what moves, direction, distance, easing seen in dense frames); camera; transition in and out; sound event.
5. Global rules: palette, fonts, margins, cut rate, motion character, recurring details (grain, labels, shadows), story arc (hook, build, pause, payoff).
6. Why it works: 3 lines. These are what must survive.
Long reference: analyze all of it, but agree on the length to build with the user. Mark every guess. Then go to skill:reference-build.`,
  },
  "reference-build": {
    when: "After reference-breakdown: agree the script, map shot to shot, build, compare with the reference, fix.",
    body: `REFERENCE BUILD. Goal: the same structure, pacing, layout, motion feel, transitions and sound roles, with the user's own content.
1. Ask for the topic if unknown. Write the script on the reference's beats: same order of roles, similar words per shot. Show it and WAIT for the user's OK before any code.
2. Shot map: reference shot -> new shot. Keep timing, placement, movement, transition type, density. Swap words, pictures, brand. Same ratio and length unless asked.
3. Copy the craft, not the work: never reuse its footage, music, logos, characters, exact artwork or slogans. The user's own brand or assets are fine.
4. Before building, list what this engine cannot match (photoreal 3D, live action, a specific song or font) and the substitute. Do not promise a perfect match.
5. Build with seek-pure rules. Blocks: skill:motion-design. Skip its new-concept step and style rotation here.
6. Preview at the same times as key reference frames and compare: layout, size, color, motion stage. Fix the biggest difference first. Repeat up to 3 rounds, then check transitions.
7. Render, run analyze_media, and report what matches, what differs and what you did not verify.`,
  },
  "video-editing": {
    when: "Editing the user's own photos or videos: upload, probe, transcript, edit plan, preview, delivery. Tool edit_media.",
    body: `VIDEO EDITING (the user's own media, tool edit_media). You cannot watch video: use measurements, frame sheets, transcript.
1. UPLOAD: the user puts the video on Google Drive (Anyone with the link) and sends the link; action import, payload {url,name} gives a media_id (private draft). Repo and Actions logs are public: never commit or log his media or words. Offer delete when done.
2. LOOK: mode probe, then result (about 2 min): size, length, loudness, silence, cuts, frame sheets.
3. WORDS: mode transcribe, payload {file, lang auto, model small, src a}. Bangla comes as Devanagari: keep times, rewrite in Bangla script, mark unsure.
4. EDIT: mode render, payload {pre, plan, preview true, name edit1}. Preview is half size: check frames and summary, change only what was asked. Final: preview false.
PLAN: v 1, size [1080,1920], fps 30, media {key: file}, clips [{src,in,out,speed .25-4,zoom [1,1.2],focus [x,y],fit cover|contain,vol,mute,trans {type,dur}}] (photo: dur, motion kenburns), trans, grade {brightness,contrast,saturation,gamma}, texts [{at,dur,text,pos bottom|center|top,size,color,bg}], subs {lines [{src,s,e,text}]}, music {src,vol,duck}, fx [{type punch|shake|glitch,at,dur,power: punch .01-.5 zoom (.12), shake 1-80 px (18), glitch 1-40 px}], overlays [{src,at}]. in/out/s/e are SOURCE seconds; at/dur OUTPUT seconds. trans: fade dissolve wipeleft wiperight slideleft slideright circleopen circleclose fadeblack pixelize radial smoothleft smoothright.
PRE (optional, in order, each makes a new file): {type parallax,photo,out .mp4,dur,size,focus '0.5,0.4'}; {type edit,out,plan}; {type join,a,b,out,name crosswarp,dur} (same size and fps); {type words,out .json,plan without overlays,transcript result-<job>-transcript.json,src}; {type overlay,out .webm,size,html,words}: transparent seek(t) page with lib/toolbox.js and window.DURATION; captions: const W=__WORDS__; FX.kinetic(el,t,W,{per:3}).
CHECK A RESULT: analyze_media takes no private draft. A render stores <name>-<kind>-summary.txt + frames (loudness, silence, cuts): read via edit_media result. No sound tags, no words.
5. DELIVER: final mp4 stays in the private draft. Ask the user, then mode share, payload {file:'result-<job>-<name>.mp4'}; result gives a PUBLIC tap link. Remove: action delete, media_id share-...
Not verified: real phone footage, files over 100 MB.`,
  },
  "capcut-powers": {
    when: "Edit plan extras: reverse, freeze, ramp, crop, filters, stabilize, denoise, layers (PiP, chroma, mask), sfx, autocut, beatsync, rmbg.",
    body: `CAPCUT POWERS of the edit plan. Tested on made-up media only (19 of 19 passed); real phone clips are NOT verified, so always look at preview frames.
CLIP fields (inside clips): reverse true; freeze {at, dur} (at = seconds inside the clip, hold 0.1-10 s); rotate 90, 180 or 270; flip h, v or hv; crop [x0,y0,x1,y1] as fractions; fit blur (blurred copy fills the frame); filter warm, cool, bw, vintage, cinema, vivid, fade, sharp, blur, vignette; lut = media key of a .cube file; denoise true; stabilize true (deshake, mild); ramp [2-8 speeds, each .25-4] = speed curve spread over the clip.
LAYERS (top level, at most 8): {src picture or video key, at, dur, in, opacity 0-1, vol 0-4 (layer sound, default 0)}. Place it with box [x,y,w,h] fractions (split screen) OR scale .05-2 (default .4) with pos [x,y] centre fractions. Extras: chroma {color #00ff00, similarity .15, blend .05}; mask circle or rounded; blend screen, multiply, addition, darken, lighten or difference (full frame); keys [{t,x,y,scale,opacity}] in time order, t = seconds from the layer start. A .webm with alpha works (use the rmbg output).
SFX: sfx [{src sound key, at, vol 0-4}], at most 30.
TEXT: texts and subs take style box, clean, outline, yellow or title.
AUTO (pre steps, each writes a new file): autocut {video, out, db -35 (-60 to -10), min .5 (.2-5)} removes silence; beatsync {music, sources 1-20 pictures or videos, out, every 2, dur 30} cuts on the beat; rmbg {video, out .webm} removes the background, 10 s max, slow on CPU.
Measured: sharp is subtle (+0.7 on the test), stabilize cut frame change 36.8 to 26.3, denoise picture noise 12.9 to 8.1. Not verified: real footage, 1080x1920 speed, real music beats, rmbg on a moving person.`,
  },
  "english-shorts": {
    when: "English-learning short (1080x1920, about 55 s, one mistake per episode): scene order, colours, text sizes, voice timing, sounds.",
    body: `ENGLISH SHORTS. Reference: examples/en-short-ep01-discuss-about.html (v1, job c4de836d387b4782ab2b5ca149bacf0a). Copy the method, not the look: change colours, backgrounds and layout per episode.
FORMAT: 1080x1920, about 54 s, 15 voice lines, 7 scenes: 1 hook (big STOP, wrong sentence in a bubble, warning chip), 2 the mistake (example sentence, INCORRECT stamp), 3 the correction (light paper background, CORRECT badge, green card, rule board with pills), 4 the other way, 5 quiz (option A, option B), 6 answer, 7 follow outro. Render: chatterbox, rate -5, music_volume 0.2, pause 2.3 before the answer line (countdown), 1.4 before the outro, DURATION = last line end + 1.8.
COLOURS used: ink #0d0f14, paper #f3efe6, red #ff4d5e = mistake, green #2fe08a / #0f9d58 = correct, amber #ffc23d = small labels, blue #4c8dff = second highlight. Fonts: Space Grotesk for headings, Inter for body.
TEXT SIZES used (px): STOP 280 weight 900; hook bubble words 170; example sentence 80; correct card 96; pills 80; labels 54-68 with letter-spacing 6-12; chip 58.
TIMING: scene starts = voice line starts. Every word appears at its own VOICE word time (find the word in the line by text; fallback: line start + 0.3 s per word): 0.3 s, back ease, rise 40 px, scale .9 to 1. Never guess seconds.
SOUNDS used in Ep01: whoosh, whoosh_fast, slide, swoosh_up, pop, riser (0.45 s before STOP), impact, wrong, strike, highlight; volumes 0.14-0.4.
VOICE AND SOUND per line: skill:voice-direction and skill:sound-direction. Start: hook hook, mistake serious, correction happy:0.8, quiz teach, answer excited, outro cta (not verified by ear).
BACKGROUNDS: one FX.canvas per scene (aurora, grid, paper, bokeh); the correction scene is light on purpose.
PEOPLE: use skill:characters (SVG people and speech bubbles) instead of the old square AI picture.
Check: preview 6 frames per scene change, look at clipped text and bubbles. Not verified: a full remake with characters (project english-shorts-style-upgrade).`,
  },
  "characters": {
    when: "People in a video: FX.character (SVG boy, girl, man, woman, poses, expressions) and FX.bubble (typed speech bubble, X and tick).",
    body: `CHARACTERS (scripts/fx-characters.js and fx-bubble.js, test page examples/characters-test.html). Load after toolbox: script src lib/fx-characters.js and lib/fx-bubble.js. Both are pure functions of t (seek-pure), vector, sharp at any size.
FX.character(el, t, opts): el = empty absolute box (tested 500x760); the person stands on its bottom edge. opts: who boy|girl|man|woman, colors {skin,hair,shirt,pants,shoes}, hair short|long|bun, at (appear time), pop 0.4, flip true (face left), look -1..1, talk [[start,end],...] mouth moves in those windows, keys [{t,pose,expr,look}] in time order (blend 0.35 s).
POSES: idle talk explain point wave cheer hips shrug think. EXPRS: neutral happy surprised sad angry. Blink and breathing are automatic.
WHEN: talk or explain for the speaker, point for the example, think for the quiz, cheer for the right answer, shrug plus sad for confusion, hips plus angry for the stubborn mistake-maker, wave for hello and outro. Give talk windows from VOICE line start and end.
FX.bubble(el, t, text, opts): el = absolute box with a width; the bubble sits on the BOTTOM edge and grows UPWARD (three lines at size 56 need about 270 px; leave 70 px free above the box and 40 px for the badge). opts: at, wps 3.2 or times [one start per word from VOICE], side left|right (tail), size, color, ink, hi, text with [[word]] in the hi colour, mark x or tick, markAt (X turns it red, strikes the words 0.25 s later; tick turns it green).
One element per person and per bubble; never two helpers on one element.
AI pictures (make_image) do NOT keep the same face between images (2 samples, no seed), so use these for anyone who appears more than once.
Not verified: Bangla text in bubbles, lip movement at full speed, a full-speed render with people.`,
  },
  "world": {
    when: "Places and weather behind people: FX.world (SVG room, classroom, street, office, park; day, night, sunrise, rain, snow).",
    body: `WORLD (scripts/fx-world.js, test page examples/world-test.html). Load after toolbox: script src lib/fx-world.js. Pure function of t, vector.
FX.world(el, t, opts): el = absolute 9:16 box (full screen 1080x1920 or a small one); the scene fills it. opts: place room|classroom|street|office|park (rebuilt only when it changes), time day|night|sunrise|sunset|0..1, at + dur (seconds, default 6) = when sunrise or sunset moves, weather none|rain|storm|snow, weatherAt (fades in over 1 s), cars false (hide the street car), seed.
Sunrise and sunset move the sun, sky colours, stars, clouds, lit windows and lamps together. Rain and snow fall over everything and turn the sky grey.
STAND PEOPLE: the floor or ground line is at 68% of the box height (y 1300 of 1920). Put the FX.character boxes later in the DOM, feet on that line.
CAMERA: script src lib/fx-camera.js, FX.cam(target,t,{moments,hand,breathe,pan,depths}): wrap world + people in ONE element (or an array of layers back to front). Emotional beat = moments:[{at,dur:2.5,to:1.3,x:50,y:40}]; hand 0.3 calm .. 1 nervous; hold:false returns after the beat. Not with FX.camera/push/shake on the same element (examples/camera-test.html).
Not verified: full size look, 60 fps speed with weather, characters standing on the line, other aspect ratios.`,
  },
  "script-direction": {
    when: "Any video from a plain script: decide emotion, pace, pause, pose, music, camera, sfx and colour for every line BEFORE writing HTML.",
    body: `SCRIPT-DIRECTION. Turn the raw script into a direction table first, then build the HTML from the table. Decide yourself; do not ask the user.
STEP 1, read it all: who speaks (voice per person: male, female, child, old), the arc (setup, turn, end) and the 1-2 PEAK lines. Only a peak gets slow-mo, a push-in or a sting.
STEP 2, one row per spoken line:
emotion = voiceover style: happy excited sad tender angry scared whisper serious funny tired (or hook teach example calm cta). Intensity as sad:1.2 (0.3-1.5, default 1): quiet lines 0.6-0.8, peak 1.2-1.4.
pace = voiceover rate percent. Start points: sad or tired -10 to -20, excited or angry +8 to +15, teaching -5 to -10.
pause = seconds before the next line: normal 0.35, after a sad or peak line 0.8-1.2, before a surprise 0.6, fast comedy 0.15.
face and pose = FX.character emo:[[start,end,emotion]] with the same tag. Poses: sad think or idle, happy cheer clap jump, angry hips, love hug, scared idle, doubt shrug.
music = one mood per scene (happy sad tense epic calm funny romantic), change only at a turn, music_volume about 0.2 under voice.
camera = FX.cam: moments push to 1.3 on the peak line; hand 0.5-0.8 for fear or tension, 0 for calm.
sfx = sigh, gasp, sad_sting, tense_sting, heartbeat at the line start; room_tone or crickets as ambience.
colour = FX.grade look: sad or faded for loss and memory, tense, happy, romantic; ramp 1 s before the line, return at the turn.
slow = FX.timewarp at the peak only: rate 0.25 for 1.5-2 s or a 0.5-1 s freeze; only scene time uses it, voice and captions keep real t.
STEP 3, write the table as short text lines in your plan, for example: 3 | sad:1.2 | -15 | 1.0 | think + cry | sad music | push 1.3 | sad_sting | sad look. Then build.
RULES: not every effect on every line; calm lines around a peak make it bigger; at most one peak per 10 s; Chatterbox has no laugh or sigh voice, so use the sigh sfx; Bangla lines use edge voices, where emotion is only rate and pitch.
Not verified: the start numbers by ear, a full script-to-video run with this table (task 19).`,
  },
  "emotion-craft": {
    when: "Showing a feeling (happy, sad, cry, fear, anger, love, humor, suspense) with voice, face, colour, music, camera and sfx together.",
    body: `EMOTION-CRAFT. Show a feeling, do not only say it. Use ONE tag in every layer (voice emotion, FX.character emo, FX.grade look, mood music). Only the PEAK line gets the full set; other lines get 1-2 layers. Numbers are start points. Table first: skill:script-direction.
HAPPY: voice happy or excited, rate +8 to +15, short pauses | face happy, pose cheer, clap or jump | look happy | music happy | camera small push, hand 0 | sfx pop.
SAD: voice sad 1.0-1.2, rate -10 to -20, pause 0.8-1.2 after | face sad, pose think or idle, keep still | look sad or faded | music sad | camera slow push to 1.2 | sfx sigh or sad_sting.
CRY: only at the peak, after a sad build-up | voice sad 1.3 or whisper, rate -20, 1 s silence after | face cry | look faded | FX.timewarp rate 0.4 for 1.5 s | music sad, quiet | sfx room_tone.
FEAR: voice scared or whisper, rate +5, short breaks | face scared | look tense | music tense | camera hand 0.7-1, push 1.3 on the reveal | sfx heartbeat, gasp, tense_sting, crickets under.
ANGER: voice angry, rate +10, no pause | face angry, pose hips or point | look tense | music tense or epic | camera quick push 1.25, hand 0.5 | sfx impact.
LOVE: voice tender, rate -10 | face love, pose hug | look romantic | music romantic | camera slow push 1.15, hand 0 | no sfx, let the music carry.
HUMOR: voice funny, rate +10, pause 0.15, then a 0.5 s beat before the punchline | face surprised or shy, pose shrug or facepalm | look happy | music funny | quick push on the punchline | sfx pop, wrong.
SUSPENSE: voice whisper or serious, rate -5, pauses 1 s or more | look tense | music tense | hand rising | sfx heartbeat | 0.5-1 s freeze before the reveal, then tense_sting.
RULES: contrast makes a feeling, so put a calm or silent beat right before the peak. Change one layer at a turn, not all at once. Return to neutral after the peak (grade ramp back, cam hold:false). Chatterbox cannot laugh or sigh: use sfx. Bangla edge voices carry emotion only as rate and pitch, so lean on face, colour and music.
Not verified: by ear, by eye at full size, a full video with these sets (task 19).`,
  },
  "genres-story": {
    when: "Story genres: kids story, comedy skit, motivational video. Format, arc, voice, characters, colours, sound. Pair with script-direction.",
    body: `GENRES (story). Decide the genre from the script, then use skill:script-direction for the table and skill:emotion-craft for the peak. Numbers are start points, not verified by ear.
KIDS STORY: 40-60 s, 5-7 scenes. Arc: meet, problem, try (twice), solve, lesson. Voice happy or tender, rate -5, simple words, repeat the key word. FX.character boy or girl (age child), FX.world park, classroom or room, time day, bright primary colours. Text 70 px or more, few words. Music happy or calm, volume about 0.2. Fear stays mild: tense music short, no sting. Sounds: pop, whoosh. One clear lesson in the last line.
COMEDY SKIT: 20-40 s, two characters with distinct voices (skill:characters). Arc: setup, expectation, twist, punchline in the last 2 s. Pause 0.15 between lines, then a 0.5 s beat right before the punchline. Faces surprised or shy, poses shrug or facepalm. Hard cuts, one quick camera push on the punchline. Music funny, low, drop it under the punchline. Sounds: pop, wrong. Never explain the joke.
MOTIVATIONAL: 25-45 s. Voice serious or tender, rate -8, long pauses (0.8-1.2). Key words as FX.kinetic in big type. Dark to light: FX.world time sunrise and FX.grade faded changing to happy at the turn line. Music calm or epic, rising at the turn. Camera slow push 1.15. One person or silhouette is enough. Peak = the turn line; last line = a call to act. Do not attach quotes to real people unless the user gives the source.
All: one peak per 10 s, calm lines around it, 1080x1920 unless asked.
Not verified: a full video of each genre (task 19), numbers by ear.`,
  },
  "genres-info": {
    when: "Info genres: explainer or documentary, ad, news. Structure, facts rule, visuals, voice, sound. Pair with script-direction.",
    body: `GENRES (info). Facts first: numbers, names and claims come from the user or a source you checked; never invent them. Say the source on screen. Use skill:script-direction for the table.
EXPLAINER or DOCUMENTARY: 40-60 s. Hook as a question in 3 s, then 3-5 points, one idea per scene, summary line at the end. Voice serious or teach, rate -5. Numbers as FX.lineChart, FX.pie, FX.donut or FX.bars; pictures from find_asset (CC0, name the source) or FX.parallax; FX.world for places. Text hierarchy: one big line, one small line. Music calm, volume 0.15. Camera slow pan. FX.transition between topics. No strong emotion effects.
AD: 15-30 s. Hook with the problem in 2 s, product reveal at about 40 %, 2-3 benefits as big words with icons (find_asset), proof if the user has it, call to action in the last 3 s. Voice excited or serious, rate +5. Music happy or epic. Sounds: whoosh, pop, impact on reveals. Use the user's brand colours and logo only if supplied. No claims the user did not give (no best, no prices, no numbers). Keep text inside the safe area.
NEWS: 30-60 s. Headline in the first 3 s, lower third with place and date. Voice serious, neutral, rate 0. Music none or calm and very low; no sting, no slow-mo. Chart or map with FX helpers. Generic SVG people only, no real faces, no invented quotes. Mark anything unverified as unverified. Last line = source and date.
Not verified: a full video of each genre (task 19), numbers by ear.`,
  },
  "genres-explain": {
    when: "Explain pack A: documentary, news explainer, data visualization, science or tech explainer. Adds detail to genres-info.",
    body: `GENRES (explain, pack A). Adds to skill:genres-info; its facts rule stays: numbers and claims only from the user or a source you checked, source on screen. Numbers are start points, not verified by ear.
DOCUMENTARY: 45-75 s. Cold open: one striking picture and one line in 3 s. Chapters of 8-12 s, each with a place or period label (lower third). Voice serious, rate -5, pause 0.6 between chapters. Pictures: find_asset CC0 with FX.parallax, FX.world for places. FX.grade faded for the past, warm for now. Music calm, 0.15, one swell. End: what changed or the open question, then the source line.
NEWS EXPLAINER: 40-60 s. Order: what happened (one line), why it matters, 2-3 facts, what is next or unknown. Date and place in scene 1. Each claim carries its source; say unverified when it is. Timeline with FX.lineChart or FX.bars; a map is a schematic SVG, label it schematic. Voice serious, rate 0, music none or very low. No real faces, no quotes unless supplied.
DATA VISUALIZATION: one chart, one message. The title states the finding (Sales doubled since 2020), not the topic. Order: title, axes, data draws in, then highlight the key point (accent colour, rest dimmed). Max 5 series, text 48 px or more on 1080 wide. Bars start at zero. Show unit and period. Numbers count up with FX.counter. Hold the final state 1.5 s after the voice line. FX.lineChart = trend, FX.bars = compare, FX.pie or FX.donut only for parts of a whole, up to 5 parts. Never crop or round to change the message.
SCIENCE or TECH EXPLAINER: 45-60 s. Hook = a surprising question. Then an everyday analogy, then the real mechanism in 2-3 steps, one diagram scene per step (arrows, labels; FX.morph from the analogy shape to the real one). Show scale with one comparison. Voice teach, rate -5. Say how sure it is (scientists think), never invent certainty. One accent colour per concept, kept across scenes. End: one summary sentence and one thing to wonder about.
All: one idea per scene, text inside the safe area, skill:director for the checklist, skill:video-qa before delivery.
Not verified: a full video of each genre (task 19); FX names checked in toolbox.js by name only.`,
  },
  "genres-promo": {
    when: "Promo pack B: product ad, tech commercial, movie-trailer montage, reels or shorts. Adds to genres-info AD and motion-design.",
    body: `GENRES (promo, pack B). Adds to skill:genres-info (AD) and skill:motion-design. Claims, prices, names and logos only if the user gave them. Numbers are start points, not verified by ear.
PRODUCT AD: 15-30 s. Hook = the problem in 2 s. Reveal at about 40 % with a hit (sfx impact) and a camera push. Then 2-3 benefits, one per scene, one big word plus one icon (find_asset). Proof only if supplied. Last 3 s: call to act, brand colour, logo if supplied. Voice excited, rate +5. Music happy, 0.2. No real faces; use FX.character or the product drawn as simple SVG shapes.
TECH COMMERCIAL: 20-35 s. Clean look: dark or white background, one accent colour, thin lines, big spare type. The device or screen is a simple SVG or CSS mock; the UI is shown by a cursor, a typed line, a toggle. Features appear one by one with FX.stagger, each 3-4 s. Voice serious, rate 0, music epic or calm. Never invent specs. End on the name and one line.
TRAILER MONTAGE: 30-45 s. Cold start, then a slow build: short lines of text on black, voice low and slow (rate -10, pauses 1.0). Cuts get faster toward the end (scenes 4 s, 3 s, 2 s, 1 s), then a silent beat 0.8 s, then the title with the biggest hit. FX.grade cold or faded, FX.cam push, riser sfx before each cut group. Music tense then epic. No footage of real films or real actors; graphic, world and character scenes only.
REELS or SHORTS: 15-45 s, 1080x1920. A hook in the first 1.5 s that is visible AND spoken. A new visual every 2-3 s (zoom, swap, text pop). Captions in big words, 2-4 words at a time (FX.kinetic), inside the safe area (keep the lower 20 % and the top 10 % free). One idea only. Loop idea: last frame matches the first. Voice excited, rate +5. Music 0.15, so the voice stays clear. End with one small call to act, no long outro.
All: one peak per 10 s, no two scenes with the same layout, then skill:video-qa.
Not verified: a full video of each genre (task 19); safe-area numbers are rules of thumb.`,
  },
  "genres-creative": {
    when: "Pack C: gaming, anime or fantasy, motivational variants, business or finance, tutorial, kinetic typography. Adds to genres-story.",
    body: `GENRES (creative, pack C). Adds to skill:genres-story and skill:genres-explain. Claims, prices, names and logos only if the user gave them.
GAMING, ANIME or FANTASY: 30-45 s. Original characters and worlds only: no real game, anime or film characters, logos or music. Dark background, strong colour, glow. Arc: calm, threat, power-up, clash, win or cliffhanger. FX.character with big poses (cheer, point, hips), FX.world night or sunrise with weather. Voice excited or serious, rate +8, pause 0.2 in action, 1.0 before the reveal. Camera push 1.3 on the power-up, hand 0.6 in the clash. Slow-mo 0.3 s on the hit only. Sounds: whoosh_fast, impact, riser. Music epic or tense. Stats as FX.bars; a HUD is simple HTML boxes.
MOTIVATIONAL (variants): base is genres-story. Sport or study: one concrete picture per scene, one number as proof, the turn line is the peak. Never a quote without a source.
BUSINESS or FINANCE: 30-50 s. Calm look: white or deep blue, one accent, thin lines. Hook = the question the viewer has about money or work. 3 points, one chart or icon each (FX.bars, FX.lineChart; bars start at zero). Numbers with unit, period and source. No promises of profit, no prediction as a fact. Last line: general information, not advice. Voice serious, rate 0, music calm 0.12.
TUTORIAL: 40-90 s. Goal in the first 3 s, 3-6 steps, one step per scene, big step number, one action each. Show it: SVG mock screen with a cursor, or a typed command in a monospace box; accent ring on the target, rest dimmed. Voice teach, rate -5, pause 0.5 after each step. Recap list at the end. Sounds: tick on a new step, pop when done. Music none or 0.1.
KINETIC TYPOGRAPHY: 20-40 s. Words are the picture: FX.kinetic on VOICE word times, 2-4 words at a time, key word 200 px or more weight 900, the rest smaller. One font pair, two colours, background changes per chapter. Motion follows meaning (falls for down, grows for more). The next word pushes the old one out. Sounds: tick on each hit, impact on the key word. Keep inside the safe area.
All: one peak per 10 s, then skill:director and skill:video-qa.
Not verified: a full video of each genre (task 19).`,
  },
  "director": {
    when: "Any video from a plain script: classify the type, plan scenes, assets, transitions and the end as a storyboard checklist BEFORE the HTML.",
    body: `DIRECTOR. Plain script in, storyboard checklist out, then build. Decide alone; do not ask the user.
1. TYPE: story (kids, comedy, drama), motivational, explainer or documentary, ad, news, lesson, trailer or montage, tutorial. Read the matching skill: genres-story, genres-info, english-shorts, motion-design (ads, trailers, promos). Mixed script: pick the main type, borrow one idea from the other.
2. LENGTH: about 2.5-3 spoken words per second plus pauses; DURATION = last line end + 1.8 s. Default 1080x1920 unless asked. One idea per scene, a scene lasts 3-8 s.
3. STORYBOARD, one row per scene: scene | start-end | on screen | mood tag | assets | camera | transition in | music | sfx | text. Emotion per line: skill:script-direction.
4. ASSETS: say where each comes from: FX.character, FX.world, charts, find_asset (CC0, note the licence), make_image (as many as the scenes need; mix with HTML/FX graphics per scene, see skill:best-video). Name what the engine cannot do (photoreal people, generated video, real footage) and the substitute.
5. TRANSITIONS by content: same subject = FX.cut push; focus on a detail = FX.cut circle; time jump = FX.grade change or fade; new topic = FX.transition or FX.cut zoom; shock = FX.cut flash or glitch. One FX.cut at a time per element. Never the same transition three times in a row.
6. OPEN AND END: hook in the first 3 s (question, problem, striking picture). End with one clear line: lesson, summary, call to act or source. Ad needs a call to act, news needs a source line.
7. VARIETY: no two scenes with the same layout; the palette changes per chapter; one signature idea (skill:creative-craft). Check: python scripts/design_check.py variety|tokens.
8. Write the checklist as short lines in your plan, build from it, then run skill:video-qa.
9. Optional: rows as JSON, then run_command python scripts/storyboard_validate.py file.json (order, gaps, overlaps, DURATION). Planning check only.
Not verified: a full script-to-video run with this list (task 19).`,
  },
  "best-video": {
    when: "ANY video from a script: read this FIRST, unasked. Quality bar; it names the other skills to read.",
    body: `BEST-VIDEO. The quality bar for any video from a script. The user does not repeat it; apply it every time.
0. READ FIRST, no asking: skill:make-video:full, video-direction, director, script-direction, the matching genre skill (genres-story, genres-info, genres-explain, genres-promo, genres-creative, english-shorts, motion-design), voice-direction, sound-direction, camera-shots, creative-craft. Skip only what the video truly lacks (a silent video skips the voice ones). Say in one line which you read.
1. EVERY scene gets a visual decision: HTML/FX graphic, chart, icon, picture (make_image or find_asset), user clip, or a mix inside the scene. Pictures and HTML can be combined in one video and in one scene with no limit. Write the choice and the reason in the storyboard row.
2. DETAIL per 10 s (starting numbers, not verified by eye): at least 2 visual events (entrance, move, reveal, camera push, transition); at least 1 layered detail (label, particle, grain, shadow, secondary motion); every motion gets an FX.sfx; music mood follows the arc; every line has an emotion from skill:script-direction.
3. No static hold longer than 2 s unless it is a planned quiet beat before a loud one.
4. Hook in 3 s, one peak in the last third, one clear end line.
5. BEFORE the preview, check each scene: is this the best I can do for this line? Upgrade the 2 weakest scenes and say what you changed.
6. AFTER the render: analyze_media with the full job_id and ear:basic (ear:models if voice emotion matters). Report only what was measured; unsure stays unsure. The user's eye and ear decide quality.
7. Do not ask the user for detail, style or permission: decide. Ask only if the script itself is missing.
Not verified: the numbers in 2, and that a fresh chat follows this without a reminder (task 5 of project script-to-best-video).`,
  },
  "make-video": {
    when: "One-command flow: plain script to finished video. Ordered stages, progress lines, QC, retry limit 2. Uses render_html only.",
    body: `MAKE-VIDEO. User gives a script (and maybe a style). Run the stages in order, no questions, print one line per stage: [1/8 understand] done: ...
0. FIRST, before any stage and without asking the user: read skill:best-video:full and every skill it names. The user never has to name skills.
1. UNDERSTAND: language (Bangla = edge voice), type, mood arc, length. Skills: director, script-direction.
2. PLAN: storyboard rows (skill:director). Check the spec: python scripts/storyboard_validate.py file.json (optional).
3. ASSETS: list each one with source, licence and a fallback. Mix is the default: HTML/FX graphics, charts, icons, pictures (make_image, find_asset) and user clips, together in one video or one scene as each line needs; procedural FX is the fallback if a picture fails. Check: python scripts/asset_manifest.py manifest.json. No photoreal people, no generated video.
4. VOICE: per-line emotion, voices per speaker; words feed captions (FX.words). Bangla and English mixed lines: see video-editing notes.
5. BUILD: one HTML file, committed to dev at once (repo_commit). Palette and safe area: python scripts/design_check.py.
6. PREVIEW: render_html preview:true, width 1080 height 1920. Read the report: motion scan, layout scan (OFF SCREEN, CUT TEXT, outside safe area), placeholder text. Fix, then preview again.
7. RENDER: draft:true first; the final render only when the preview is clean. A render of 2-3 min or more: start once, give the job_id, do not poll.
8. QC: analyze_media with the full 32-hex job_id and the script: words 100 percent, no black, frozen, clipping, jump, long silence. Optional: python scripts/script_check.py script.txt narration.txt.
RETRY: if a stage fails, fix the cause and rerun that stage only. Maximum 2 retries per stage. Then stop and report: what failed, what was tried, what is left. Never loop.
FALLBACK: size, fps or a voice not possible = say so in one line and use the nearest (1080x1920 at 30 fps, edge voice). Never claim a result no tool measured.
Checkpoint after stage 5 and after stage 7. Not verified: the whole flow end to end (task 19).`,
  },
  "think-first": {
    when: "Before any non-trivial change, design or decision in a project.",
    body: `THINK FIRST.
1. Say what done means in one line, in terms you can check.
2. Look for existing work: repo_search the name, read CAPABILITIES section A. Never redo tested work.
3. Read the real code before changing it. A plan or an old chat is not proof.
4. Compare the simplest way with one other. Add a new tool, service or dependency only for a named need.
5. Ask what could break behind the change, and how you would see it.
6. Free and open only. Money, deleting data, public links, GPU or ship: ask first.
Act in small steps. Stay inside what was asked; report other problems, do not fix them unasked.`,
  },
  "camera-shots": {
    when: "Planning shots and camera moves for a video: which move says what, and how long to hold.",
    body: `CAMERA AND SHOTS. Pick the move by what the viewer should feel. Numbers are starting points.
- Slow push in: please look. 3 s or more.
- Snap zoom (about 0.2 s, ease in, small overshoot or short shake): THIS one. Show the wide view first, then hold to read.
- Depth slide: 3 layers moving at different speeds (far blurred, middle sharp, near fast). End on the subject and lift it.
- Freeze and orbit: stop the content, keep the camera moving. For the one peak number.
- Pull back while the rest dims: ending, only this matters.
RULES: one move per shot; one trick is the star only once per video; keep dense information facing front, tilt only for mood; no handheld shake by default; full screen beat hits 3 at most; opening has one hero and one complete arc; speed comes from easing and stagger, never linear motion.
Hold at least 1 s after key text or a logo lands.
Ideas from video-shotcraft (Apache-2.0), rewritten.`,
  },
  "shot-review": {
    when: "Directing and reviewing before delivery: feature coverage, phone readability, rework habits.",
    body: `SHOT REVIEW.
PLAN: list what must be shown and give each a shot. Cut shots that repeat information. From a reference, list its techniques first, then choose what fits this video.
READABILITY (short side 1080 px): narration text letter height 56 px or more, other text to be read 32 px or more. Text in zoomed shots must stay sharp: make the source large and scale down.
HONEST SCREENS: a real product page is shown from a real screenshot; mock content is full and believable, with no private data.
SOUND: lock the picture first, then place effects on frames; any timing change means placing them again.
CHECK: look at rendered frames yourself for layout, shake, blur and overlap before the user sees them.
FEEDBACK: if it is unclear which part is meant, ask first; undo a wrong change instead of patching over it.
Ideas from video-shotcraft (Apache-2.0), rewritten.`,
  },
  "agent-efficiency": {
    when: "Saving tokens and surviving the usage limit during long work.",
    body: `AGENT EFFICIENCY.
Read less: repo_outline and repo_search first, then line ranges. Batch up to 10 files in one repo_read.
Call less: repo_commit with check:true. Put render, checks and frame sheet in ONE run_command (the runner is fresh each time).
Wait less: a long render or job is started once; keep the id, do not poll in a loop.
Survive the limit: checkpoint before a long run and after each meaningful chunk, with exact files, job ids and the next step. Commit code the moment it is written.
Reply short: answer first, only what the user needs.`,
  },
  "weak-points-guard": {
    when: "Before editing, testing or running a job: guards against mistakes already made here.",
    body: `GUARDS (from WEAK_POINTS.md; read that file for new lines).
- Job id: take the full 32-hex id from the reply or actions list. Never pad or invent one.
- Edit: copy the exact old text from a fresh read; keep the anchor line and newline in the new text; read the diff.
- Test: after adding a test file, list it in package.json test and see the test count go up.
- Script: python -m py_compile or bash -n before a real run; check imports first with set -e.
- Pass rule: measure the baseline before writing it.
- Page: pass width and height; confirm it has DURATION and seek; check the last item is inside the frame.`,
  },
  "debug-verify": {
    when: "A failure or odd result, or before saying that something works.",
    body: `DEBUG AND VERIFY.
Debug: read the whole error and reproduce it. Check what changed (git log, diff). Trace the bad value to where it starts. Compare with a similar thing that works. One cause guess, one small change, test. After 3 failed fixes, question the design.
Test: for a bug, first write a test that fails for that reason when practical, then fix.
Verify: run the command that proves the claim, read the output, report exactly that. A partial check proves only that part; compiling is not testing. Not run = say not verified.`,
  },
  "script-sound": {
    when: "Writing a video script or hook, or fixing voice, music, sfx or loudness.",
    body: `SCRIPT AND SOUND. Numbers are starting points.
Script: one viewer, one message, one feeling. Setup, but, therefore. Hook in the first 3 s, readable muted. Cut lines the picture already says. About 2.5 words per second, slower for learners. No invented facts or quotes.
Voice: decide emotion, pace and pause per line first. Spell out numbers and names the voice may misread.
Sound: the voice is the clock; keep music 8 to 15 dB under it. Align a sound effect by its peak. About -14 LUFS social, -16 long talk, true peak under -1 dBTP, measured on the final file. CC0 or own sound; note the licence.
analyze_media checks words and levels, not emotion: ask the user to listen.`,
  },
  "voice-direction": {
    when: "Setting voiceover fields: engine, style and intensity, speaker, rate, pause. Which line sounds how.",
    body: `VOICE DIRECTION (render_html voiceover fields). Choose the feeling with skill:script-direction, then set it here.
ENGINE: chatterbox (default) is English only; other languages always use edge (set voice).
STYLE per line: happy excited sad tender angry scared whisper serious funny tired, or hook teach example calm cta. Intensity sad:0.5 to sad:1.5. Omit and the engine picks.
SPEAKER: man woman boy girl old_man old_woman. Chatterbox has one voice; a speaker is that voice pitch-shifted, so check two speakers sound different.
PACE: rate in percent (learners -5 to -15). pause = seconds before the line (default 0.35). Omit start.
KNOWN LIMITS (measured): the ear model heard 26 of 27 Chatterbox style lines as neutral, and all 18 edge lines as neutral. The mix narrows level gaps (whisper -4.8 dB raw, -2.5 mixed). So never rely on voice alone for a feeling: add face, colour, music, sfx.
Ask the user to listen; analyze_media cannot judge emotion.`,
  },
  "sound-direction": {
    when: "Planning music, sound effects and levels for a whole video: what plays where and how loud.",
    body: `SOUND DIRECTION (render_html music, music_volume, sfx). General loudness advice: skill:script-sound.
ENGINE MIX: voice is set to -16 LUFS; music_volume 0.35 puts music about 10 LU under it, 0.2 about 15 LU under; music and effects duck under speech.
MUSIC: one track per video: happy sad tense epic calm funny romantic, default, none or an https URL.
CUE MAP before building, one row per moment: time, event, sfx, volume. One-shots 0.15-0.4, ambience 0.08-0.2 repeated about every 2.6 s, at most 3 sounds at once, short silence before a big hit.
JOBS: transition = whoosh or slide; word or icon lands = pop; wrong = wrong or strike; right = correct or ding; build-up = riser then impact; feeling = sigh, gasp, sad_sting, heartbeat.
TIMING: time cues from VOICE words. A sound peaks after its start (whoosh peaks 0.18 s in), so start it that much early.
Sound names: list_toolbox. Unknown names are skipped and listed in the render report.
Not verified: the mix by ear.`,
  },
  "video-direction": {
    when: "Before a video with voice: which skills to read in what order, and the whole-video check across picture, voice and sound.",
    body: `VIDEO DIRECTION (the order; details live in the named skills).
1. skill:director = type, length, storyboard rows.
2. skill:script-direction = per line emotion, pace, pause.
3. skill:voice-direction, then skill:sound-direction.
4. skill:camera-shots for moves.
WHOLE-VIDEO CHECK on the storyboard, before HTML:
- One main idea; the viewer can say it in one line.
- One peak, in the last third unless the hook is the point.
- Picture, voice and sound say the same thing at the same word.
- Contrast: a quiet beat before the loud one; scene lengths vary.
- Same character, colour and font meaning from start to end.
AFTER preview: skill:shot-review and skill:video-qa.
Read only the skills the video needs; a silent or motion-only video skips the voice ones.`,
  },
  "mcp-tools": {
    when: "Adding or changing a tool of this MCP server.",
    body: `MCP TOOLS.
Add a tool only if it replaces two or more calls. Tool text costs tokens in chats: keep names clear and descriptions short; put long guidance in list_toolbox or a doc. budget.test.ts must stay green.
Inputs: a zod schema with limits and safe defaults. Outputs: short summary and ids, details on request.
Errors: say what failed and what to do next.
Safety: never return or log secrets; keep main locked and destructive actions explicit.
This server uses @modelcontextprotocol/sdk v1: do not migrate unasked.
After the change: check, then ship only with the user's yes; he refreshes the connector.`,
  },
  "multi-format": {
    when: "One video wanted in 9:16, 16:9 and 1:1 (YouTube, Reels, post): sizes, layout, safe areas, one render per ratio.",
    body: `MULTI-FORMAT (one story, several ratios).
SIZES: 1080x1920 (Reels, Shorts), 1920x1080 (YouTube), 1080x1080 (posts). render_html draws all three exactly (checked in the dev image); width and height must be even, 240-1920.
Never crop or stretch one render. Make one page per ratio from the same script and the same voice settings; only the layout changes.
TRAP: a page built for portrait only sits in a narrow left column in 16:9 and loses its bottom in 1:1 (seen on test-short.html). Size the layout from the viewport, not from fixed 1080x1920 numbers.
PER RATIO: 16:9 = text on one side, picture on the other, headline still 64 px or more. 1:1 = headline in the top half, captions in the middle third. 9:16 = captions clear of the bottom strip.
CHECK each ratio: scripts/design_check.py safe W H boxes.json (boxes outside the safe area, small text, low contrast), then skill:shot-review.
Each ratio costs its own render: do portrait first, the others when the user asks.
Not verified: platform UI strip heights; trust the design_check numbers.`,
  },
  "thumbnail-cover": {
    when: "A cover image or thumbnail for a finished video: one idea, short bold title, contrast and small-size check.",
    body: `COVER OR THUMBNAIL.
One idea: the one thing the viewer gets, as one picture plus at most 4 words. No sentence, no small print.
Frame: the hook or the biggest moment, not a title card. A face or one strong object fills about half the frame; keep empty space for the title.
Title: 3-4 words, bold, 2 colours at most. Check with scripts/design_check.py contrast FG BG large (aim for 4.5 or more, 3 at the very least for big type).
Small-size test: look at it about 160 px wide. If the title or the subject cannot be read, cut words or enlarge.
Match the video: same palette and font. For a series use the same layout every time (skill:series-plan).
Sizes: 1280x720 for YouTube, 1080x1920 for reels or shorts. Keep the title off the edges (safe area).
Text must be written in the page exactly as drawn; Bangla uses Noto Sans Bengali (skill:bangla-video).
Not verified: a still from a seek(t) page at a chosen time. Test it once before promising it to the user.`,
  },
  "accessible-video": {
    when: "Making a video readable for everyone: muted viewing, caption size and contrast, flashes, colour-only meaning, key facts.",
    body: `ACCESSIBLE VIDEO (quick checks, not extra work for every video).
MUTED: many people watch without sound. Every spoken line also shows as captions (FX.words) or big text, so the point survives with sound off.
CONTRAST: normal text 4.5 to 1 or better, large text 3 to 1 (WCAG 2.1 AA). Check with scripts/design_check.py contrast FG BG [large]. Captions on a busy picture need a dark band or an outline.
SIZE: headline 64 px or more on 1080 wide (skill:video-qa); captions 2-4 words at a time, held long enough to read.
FLASHES: at most 3 flashes in any one second (WCAG 2.3.1). FX.cut flash and glitch, strobe light and fast white cuts all count: use one, short, never in a row.
COLOUR ONLY: never mark right or wrong by colour alone; add a tick, a cross, an icon or a word (FX.bubble has X and tick).
SOUND: speech clearly above music (music about 0.2 under voice). Put key facts in words or captions, never in sfx only.
Report only what was measured; an eye check of frames is not a full audit.`,
  },
  "brand-kit": {
    when: "User wants one consistent brand or channel look across videos: palette, fonts, logo spot, intro and outro, voice.",
    body: `BRAND KIT (only when the user wants one look across videos).
It overrides 'every video gets its own look' from the design brief, for that user and that brand only. Otherwise keep the fresh look.
Fix it ONCE with the user's OK and save it in the project repo as BRAND.md (under 40 lines, never secrets): name; 3-4 hex colours (main, accent, warning, background); one font pair (Bangla: Noto Sans Bengali); logo and where it sits (corner, size, inside the safe area); intro and outro length (intro 2 s or less); voice engine, speaker, rate and style; music mood; words to use and to avoid.
First draft: scripts/design_check.py tokens gives palettes and font pairs. Pick, then lock.
Every new video: read BRAND.md first, say in one line what stays fixed (colours, font, logo, voice) and what may change (scene look, camera, story).
Logos and pictures: only the user's own, or find_asset with a free licence. Never copy another brand.
Ad claims: no invented numbers, awards or quotes; proof only if the user supplied it.
CHECK on the preview: colours, font, logo place and voice match BRAND.md.`,
  },
  "series-plan": {
    when: "Planning several videos as a series or launch: goal, audience, episode list, repeat format, calendar, what to measure.",
    body: `SERIES PLAN (before episode 1).
Ask only what is missing, in one short message: goal (views, followers, sales, learning), audience (who, language), length and ratio, how often, how many episodes.
Save a short plan file in the repo with: one-line promise of the series; ONE repeating format (same structure, hook style, colours, voice, end card) so episode 2 is cheap; 4-8 episodes, each with one idea, one hook line and one call to action; order (easy win first, strongest idea second, the rest by interest); a calendar with the render day before the post day.
Make episode 1 first and show it. Then reuse its format: change the content, not the look. Brand: skill:brand-kit. Covers: skill:thumbnail-cover. Other ratios: skill:multi-format, one at a time.
Each episode is one project step: checkpoint after it, with the job_id.
For the strongest episode write 2 hook lines and let the user pick.
Measure only what the platform shows (watched to the end, shares, follows). Never promise results or numbers.
Not verified: how any platform ranks videos.`,
  },
};

// Skill types: core = every project; video = video work. The index shows one type; the others only as a count, so they cost nothing when unused.
const CORE = new Set(["think-first", "agent-efficiency", "weak-points-guard", "debug-verify", "mcp-tools"]);
export function skillType(name: string): string {
  return CORE.has(name) ? "core" : "video";
}

function index(type = "core"): string {
  const all = Object.entries(SKILLS);
  const lines = all.filter(([name]) => skillType(name) === type).map(([name, s]) => `- ${name}: ${s.when}`);
  const more = [...new Set(all.map(([name]) => skillType(name)))].filter((t) => t !== type).map((t) => `${t} (${all.filter(([name]) => skillType(name) === t).length})`);
  if (more.length) lines.push(`Other skill types: ${more.join(", ")}. List one with list_toolbox topic "skills:<type>". Any skill can still be read by name.`);
  return `SKILLS (read one with list_toolbox topic "skill:<name>" = short digest, or "skill:<name>:full" = full text; only when it fits the task):\n${lines.join("\n")}`;
}

// undefined = not a skills topic (list_toolbox falls back to its other topics).
export function skillsText(topic?: string): string | undefined {
  if (topic === "skills") return index();
  if (typeof topic === "string" && topic.startsWith("skills:")) {
    const t = topic.slice(7).trim();
    return Object.keys(SKILLS).some((n) => skillType(n) === t) ? index(t) : `No skills of type "${t}" yet. ${index()}`;
  }
  if (typeof topic === "string" && topic.startsWith("skill:")) {
    const raw = topic.slice(6).trim();
    const full = raw.endsWith(":full");
    const name = full ? raw.slice(0, -5).trim() : raw;
    const s = Object.prototype.hasOwnProperty.call(SKILLS, name) ? SKILLS[name] : undefined;
    if (!s) return `Unknown skill. ${index()}`;
    if (full) return s.body;
    return Object.prototype.hasOwnProperty.call(DIGESTS, name) ? DIGESTS[name] : s.body;
  }
  return undefined;
}
