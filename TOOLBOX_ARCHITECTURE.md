# TOOLBOX_ARCHITECTURE (টুলবক্স স্থাপত্য)

How new libraries get into the render page without making Claude read more every video. Written 2026-12-13 (project `all-in-one-toolbox`, task 5). Read `GOAL.md` first.

## What the code does today (read from `dev`, 2026-12-13)

- The render page has no internet. `scripts/render_html.py` answers every request itself: the page HTML at `http://render.local/`, files from a `libs` dict, and `assets/<name>`. Anything else is aborted (`route()` in `main()` and in `_chunk_worker`).
- `libs` is built in `main()`: `lib/toolbox.js` (our `FX` helpers) and, when env `GSAP_JS` is set, `lib/gsap.js`. Chunk workers get the same dict, so one place to extend.
- `inject()` puts `VOICE`, `toolbox.js` and `gsap.js` before the page scripts, always.
- GSAP is installed in two places: `docker/render/Dockerfile` (`npm install --prefix /opt/libs gsap@3`, env `GSAP_JS`) and `.github/actions/setup-render/action.yml` (the fallback when the image is missing).
- Claude reads the whole `TOOLBOX_DOC` (`cloudflare/toolbox-doc.ts`, about 16 KB) through `list_toolbox` before each video. `budget.test.ts` limits tool text (19,500 chars) and server INSTRUCTIONS (3,900 chars), but not the size of `TOOLBOX_DOC` itself. It also checks that every sound name appears in `toolbox-doc.ts`.

## Problem

50 more libraries documented in `TOOLBOX_DOC` would make every video start with a much bigger read. That breaks the token-saving goal.

## Design

### 1. One manifest, served on demand (no cost when unused)

- New `docker/render/libs/package.json` with exact pinned versions of every library (single source of truth).
- Dockerfile and `setup-render/action.yml` both run `npm install --prefix <dir>` from that file (replace the two `gsap@3` lines).
- New `scripts/libs.json`: `{ "lottie": "lottie-web/build/player/lottie.min.js", ... }`: library name to the file inside `node_modules`.
- `render_html.py` adds every manifest entry to `libs` as `lib/<name>.js`. Serving is free: nothing loads unless the page asks. A page that wants Lottie writes `<script src="lib/lottie.js"></script>`. This is the lazy loading. `inject()` stays as it is (toolbox + GSAP).
- Env `LIBS_DIR` points at the `node_modules` folder; `GSAP_JS` stays for compatibility.
- Supply chain: exact versions only, no ranges; choose versions at least 14 days old; read the license in the installed package, not from memory.

### 2. Token-cheap docs: core + topics

- `list_toolbox` with no argument returns only the CORE: the page contract, the hard rules, one-line index of topics. Target: smaller than today.
- `list_toolbox({topic})` returns one topic. Topics: today's long parts (motion mode, engine v4 helpers, 3D, sound names, design guide) plus one topic per new library.
- Cost to Claude: a new optional `topic` parameter (about 100 chars of tool text). Check headroom with `check` before relying on it (budget 19,500; current size NOT VERIFIED).
- Test changes: the sound-names test must read the topic file where the names live.
- Each library topic is short: the call signature, one example line, the license note, one `seek(t)` note.
- Claude only pulls a topic when the video needs it. Creativity stays free: a topic is a menu, not a template.

### 3. Wrapper rule

- A library that is not already seekable gets a thin `FX.<name>` wrapper inside a small `scripts/fx-<name>.js` file served as `lib/fx-<name>.js`, so the big `toolbox.js` stays as it is.
- Pure function of t. No CSS animation, `setTimeout`, `requestAnimationFrame`.

### 4. Tests for every library (before it counts as working)

1. `check` passes (typecheck, build, tests).
2. A `render_html` preview (`preview:true`) of a tiny page that uses it: the contact sheet shows it and `check_render` reports no page errors.
3. Seek purity: the same `t` twice gives the same frame (compare two `seek(t)` screenshots in one `run_command`).
4. Then the line goes into `CAPABILITIES.md` section A with how and when it was tested.

## Exact files to change in batch 1

| File | Change |
|---|---|
| `docker/render/libs/package.json` (new) | pinned `gsap`, `lottie-web`, `gl-transitions` |
| `docker/render/Dockerfile` | `COPY` + `npm install` from it; env `LIBS_DIR` |
| `.github/actions/setup-render/action.yml` | same install in the fallback; write `LIBS_DIR` to `GITHUB_ENV` |
| `scripts/libs.json` (new) | name to dist file map |
| `scripts/render_html.py` | add manifest entries to `libs` in `main()` |
| `scripts/fx-lottie.js`, `scripts/fx-transitions.js` (new) | seekable wrappers |
| `cloudflare/toolbox-doc.ts` (+ `list_toolbox` in `cloudflare/worker.ts`) | core + topics; new topics |
| `src/__tests__/budget.test.ts` | sound-name test follows the doc split |
| `CAPABILITIES.md`, `HANDOFF.md`, `LIBRARY_MAP.md` | update after real tests |

The render image `:dev` is rebuilt when `docker/render/**` changes on `dev`; until it is rebuilt the fallback install path is used. Dev renders need `engine_ref: dev`.

## Not verified yet

- That `build-render-image.yml` can `COPY` a file from `docker/render/libs/` (its build context was not read).
- The exact dist file names inside each npm package (to be checked by installing them in `run_command`).
- Current size of the tool text against its budget.
