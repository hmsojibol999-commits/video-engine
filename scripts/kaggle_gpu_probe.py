"""Kaggle probe: can headless Chromium draw frames on the GPU, and is it faster than the CPU? Ends by itself.

Runs the same animated 1080p page (2x supersampling, like our renders) with a few Chromium GL setups and
writes the renderer name and seconds per frame of each to result.json and the log.
"""
import json
import subprocess
import sys
import time

began = time.time()


def sh(command):
    done = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=900)
    return (done.stdout + done.stderr).strip()


out = {"gpu": sh("nvidia-smi --query-gpu=name,driver_version --format=csv,noheader"),
       "gl_libs": sh("ldconfig -p | grep -Ei 'libEGL_nvidia|libGLX_nvidia|libvulkan' | head; ls /usr/share/vulkan/icd.d /usr/share/glvnd/egl_vendor.d 2>&1")}
print(out, flush=True)
sh(f"{sys.executable} -m pip install -q 'playwright>=1.48'")
print(sh(f"{sys.executable} -m playwright install --with-deps chromium | tail -3"), flush=True)
from playwright.sync_api import sync_playwright  # noqa: E402

out["setup_s"] = round(time.time() - began)
PAGE = """<body style="margin:0;width:1920px;height:1080px;overflow:hidden;background:#101a30">
<canvas id=c width=3840 height=2160 style="width:1920px;height:1080px"></canvas>
<div id=d style="position:absolute;top:200px;left:200px;width:900px;height:600px;border-radius:60px;
background:linear-gradient(120deg,#f4508f,#4fc3f7);filter:blur(14px);box-shadow:0 0 120px #fff8"></div>
<div id=t style="position:absolute;top:460px;left:300px;color:#fff;font:700 120px sans-serif;text-shadow:0 0 30px #000">GPU probe</div>
<script>const g=document.getElementById('c').getContext('2d');function seek(t){g.fillStyle='#101a30';g.fillRect(0,0,3840,2160);
for(let i=0;i<600;i++){g.beginPath();g.fillStyle='hsla('+i*7%360+',80%,60%,.6)';g.arc((i*97+t*300)%3840,(i*53+t*120)%2160,20+i%60,0,7);g.fill()}
d.style.transform='rotate('+t*40+'deg)';t_.style.transform='translateX('+t*200+'px)'}const t_=document.getElementById('t')</script>"""
MODES = {"cpu_swiftshader": ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
         "gpu_egl": ["--use-gl=angle", "--use-angle=gl-egl", "--enable-gpu-rasterization"],
         "gpu_vulkan": ["--use-gl=angle", "--use-angle=vulkan", "--enable-features=Vulkan", "--enable-gpu-rasterization"]}
FRAMES = 30
with sync_playwright() as p:
    for name, flags in MODES.items():
        try:
            browser = p.chromium.launch(channel="chromium", args=["--no-sandbox", "--ignore-gpu-blocklist", *flags])
            page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
            page.set_content(PAGE)
            renderer = page.evaluate("""() => { const g = document.createElement('canvas').getContext('webgl'); if (!g) return 'no webgl';
                const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown' }""")
            start = time.time()
            for n in range(FRAMES):
                page.evaluate(f"seek({n / 60})")
                page.screenshot(type="png")
            out[name] = {"renderer": renderer, "s_per_frame": round((time.time() - start) / FRAMES, 3)}
            browser.close()
        except Exception as error:
            out[name] = {"error": str(error)[:300]}
        print(name, out[name], flush=True)
out["total_s"] = round(time.time() - began)
json.dump(out, open("result.json", "w"), indent=1)
print(json.dumps(out), flush=True)
