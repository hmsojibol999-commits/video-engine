# Prebuilt render tools so render jobs do not install them every time.
# Built and pushed by .github/workflows/build-render-image.yml (ghcr.io/<owner>/docuvideo-render).
# The voice stack (torch, chatterbox) is NOT here: it is large and only the voice shards need it.
# A separate voice image was tried (2026-12-13): container start 29 -> 64 s, setup 96 -> 56 s, no net gain.
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_BREAK_SYSTEM_PACKAGES=1 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    LIBS_DIR=/opt/libs/node_modules \
    GSAP_JS=/opt/libs/node_modules/gsap/dist/gsap.min.js

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git sudo xz-utils unzip libatomic1 \
      python3 python3-pip python-is-python3 nodejs npm \
      ffmpeg \
      fonts-noto-core fonts-noto-color-emoji fonts-inter fonts-montserrat fonts-open-sans fonts-lato fonts-roboto \
      fonts-quicksand fonts-comfortaa fonts-bebas-neue fonts-lobster fonts-space-grotesk fonts-sora fonts-manrope \
      fonts-ibm-plex fonts-jetbrains-mono \
    && rm -rf /var/lib/apt/lists/*

RUN pip install "playwright>=1.48" numpy pillow "edge-tts>=7.2" \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/* \
    && chmod -R a+rX /ms-playwright

COPY libs/package.json /opt/libs/package.json
RUN npm install --prefix /opt/libs --no-audit --no-fund --ignore-scripts
