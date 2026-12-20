"""Browser test for the toolbox libraries (batch 1): GSAP plugins, FX.lottie, FX.transition.
Run on a runner: npm install from docker/render/libs/package.json into $LIBS_DIR/.. first, then
  pip install playwright && playwright install chromium && python scripts/test_toolbox_libs.py
Checks: files load, no page errors, and seek purity (same t twice gives the same result).
"""
import json, os, pathlib, shutil, sys, tempfile
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
NM = pathlib.Path(os.environ.get("LIBS_DIR", "/tmp/l/node_modules"))
results = []


def check(name, ok, info=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(info)) if info != "" else ""))


LOTTIE = {"v": "5.7.0", "fr": 30, "ip": 0, "op": 60, "w": 200, "h": 200, "nm": "box", "ddd": 0, "assets": [], "layers": [{
    "ddd": 0, "ind": 1, "ty": 4, "nm": "sq", "sr": 1, "ao": 0, "ip": 0, "op": 60, "st": 0, "bm": 0,
    "ks": {"o": {"a": 0, "k": 100},
           "r": {"a": 1, "k": [{"t": 0, "s": [0], "i": {"x": [0.5], "y": [1]}, "o": {"x": [0.5], "y": [0]}}, {"t": 60, "s": [360]}]},
           "p": {"a": 1, "k": [{"t": 0, "s": [40, 100, 0], "i": {"x": 0.5, "y": 1}, "o": {"x": 0.5, "y": 0}}, {"t": 60, "s": [160, 100, 0]}]},
           "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}},
    "shapes": [{"ty": "gr", "nm": "g", "it": [
        {"ty": "rc", "d": 1, "nm": "r", "s": {"a": 0, "k": [50, 50]}, "p": {"a": 0, "k": [0, 0]}, "r": {"a": 0, "k": 0}},
        {"ty": "fl", "nm": "f", "c": {"a": 0, "k": [0.9, 0.3, 0.3, 1]}, "o": {"a": 0, "k": 100}, "r": 1},
        {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}}]}]}]}

SCRIPTS = lambda *n: "".join(f'<script src="lib/{x}.js"></script>' for x in n)
PAGES = {
    "lottie": '<body style="margin:0"><div id="box" style="width:400px;height:400px"></div>' + SCRIPTS("toolbox", "lottie", "fx-lottie") +
              '<script>const DATA=' + json.dumps(LOTTIE) + ';window.seek=(t)=>{FX.lottie(document.getElementById("box"),t,DATA,{at:0})};'
              'window.snap=()=>document.getElementById("box").innerHTML;</script>',
    "gsap": '<body><h1 id="h">Hello world</h1><svg width="200" height="100"><path id="pth" d="M10 80 Q95 10 180 80" stroke="#000" fill="none" stroke-width="4"/></svg><div id="sc">xxxxxxxx</div><div id="tx"></div>' +
            SCRIPTS("gsap", "gsap-splittext", "gsap-drawsvg", "gsap-customease", "gsap-text", "gsap-morphsvg", "gsap-motionpath", "gsap-flip") +
            '<script>gsap.registerPlugin(SplitText,DrawSVGPlugin,CustomEase,TextPlugin,MorphSVGPlugin,MotionPathPlugin,Flip);'
            'const sp=SplitText.create("#h",{type:"chars"});const tl=gsap.timeline({paused:true});'
            'tl.from(sp.chars,{opacity:0,y:40,stagger:0.05,duration:0.4},0).from("#pth",{drawSVG:0,duration:1},0)'
            '.to("#tx",{duration:1,text:"typed text"},0);'
            'window.seek=(t)=>{tl.time(t,false)};'
            'window.snapA=()=>document.getElementById("h").innerHTML+document.getElementById("pth").style.strokeDasharray+document.getElementById("pth").style.strokeDashoffset+document.getElementById("tx").textContent;'
            'window.snapS=()=>document.getElementById("sc").textContent;'
            'window.plugins=()=>["SplitText","DrawSVGPlugin","CustomEase","TextPlugin","MorphSVGPlugin","MotionPathPlugin","Flip"].filter(n=>typeof window[n]==="undefined");</script>',
    "trans": '<body style="margin:0"><canvas id="a" width="320" height="180"></canvas><canvas id="b" width="320" height="180"></canvas><canvas id="out" width="320" height="180"></canvas>' +
             SCRIPTS("toolbox", "gl-transitions", "fx-transitions") +
             '<script>const a=document.getElementById("a"),b=document.getElementById("b"),out=document.getElementById("out");'
             'let g=a.getContext("2d");g.fillStyle="#ff0000";g.fillRect(0,0,320,180);g=b.getContext("2d");g.fillStyle="#0000ff";g.fillRect(0,0,320,180);'
             'window.run=(name,t)=>FX.transition(out,t,a,b,{name,at:0,dur:1});'
             'window.px=(x,y)=>{const c=document.createElement("canvas");c.width=320;c.height=180;const q=c.getContext("2d");q.drawImage(out,0,0);return Array.from(q.getImageData(x,y,1,1).data)};'
             'window.compileAll=()=>{const bad=[];const names=FX.transition.list();for(const n of names){try{FX.transition(out,0.5,a,b,{name:n})}catch(e){bad.push(n+": "+String(e.message).slice(0,120))}}return {count:names.length,total:GLTransitions.length,bad}};</script>',
}


def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    (tmp / "lib").mkdir()
    manifest = json.loads((HERE / "libs.json").read_text(encoding="utf-8"))
    shutil.copy(NM / "gsap/dist/gsap.min.js", tmp / "lib/gsap.js")
    for n, rel in manifest.items():
        shutil.copy(NM / rel, tmp / f"lib/{n}.js")
    shutil.copy(HERE / "toolbox.js", tmp / "lib/toolbox.js")
    for f in HERE.glob("fx-*.js"):
        shutil.copy(f, tmp / f"lib/{f.name}")
    for n, html in PAGES.items():
        (tmp / f"{n}.html").write_text("<!doctype html><html>" + html + "</body></html>", encoding="utf-8")

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        def open_page(n):
            pg = br.new_page(viewport={"width": 640, "height": 480})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(f"file://{tmp}/{n}.html")
            return pg, errs

        # Lottie
        pg, errs = open_page("lottie")
        pg.evaluate("seek(0.5)"); s1 = pg.evaluate("snap()")
        pg.evaluate("seek(1.5)"); s2 = pg.evaluate("snap()")
        pg.evaluate("seek(0.5)"); s3 = pg.evaluate("snap()")
        pg.evaluate("seek(99)"); s4 = pg.evaluate("snap()")
        check("lottie: no page errors", not errs, errs)
        check("lottie: svg drawn", "<svg" in s1 and "<path" in s1, len(s1))
        inside = pg.evaluate("(()=>{const b=document.getElementById('box').getBoundingClientRect(),p=document.querySelector('#box path').getBoundingClientRect();return p.width>0&&p.left>=b.left-1&&p.right<=b.right+1&&p.top>=b.top-1&&p.bottom<=b.bottom+1})()")
        rects = pg.evaluate("(()=>{const b=document.getElementById('box').getBoundingClientRect(),p=document.querySelector('#box path').getBoundingClientRect();return [b.left,b.top,b.right,b.bottom,p.left,p.top,p.right,p.bottom,p.width].map(v=>Math.round(v*10)/10)})()")
        check("lottie: shape is visible inside its box", inside, rects)
        check("lottie: frames differ over time", s1 != s2)
        check("lottie: seek purity (t=0.5 twice)", s1 == s3)
        check("lottie: hold after end (t=99 is last frame, no error)", "<svg" in s4)
        pg.close()

        # GSAP plugins
        pg, errs = open_page("gsap")
        check("gsap: all 7 plugins defined", pg.evaluate("plugins()") == [], pg.evaluate("plugins()"))
        pg.evaluate("seek(0.3)"); a1 = pg.evaluate("snapA()");
        pg.evaluate("seek(0.9)"); a2 = pg.evaluate("snapA()")
        pg.evaluate("seek(0.3)"); a3 = pg.evaluate("snapA()");
        check("gsap: no page errors", not errs, errs)
        check("gsap: SplitText+DrawSVG+TextPlugin change over time", a1 != a2)
        check("gsap: SplitText+DrawSVG+TextPlugin seek purity", a1 == a3)
        pg.close()

        # Transitions
        pg, errs = open_page("trans")
        pg.evaluate("run('fade',0)"); p0 = pg.evaluate("px(160,90)")
        pg.evaluate("run('fade',0.5)"); p5 = pg.evaluate("px(160,90)")
        pg.evaluate("run('fade',1)"); p1 = pg.evaluate("px(160,90)")
        pg.evaluate("run('fade',0.5)"); p5b = pg.evaluate("px(160,90)")
        check("transition fade: t=0 shows A (red)", p0[0] > 240 and p0[2] < 15, p0)
        check("transition fade: t=1 shows B (blue)", p1[2] > 240 and p1[0] < 15, p1)
        check("transition fade: t=0.5 is a mix", 100 < p5[0] < 155 and 100 < p5[2] < 155, p5)
        check("transition fade: seek purity", p5 == p5b, [p5, p5b])
        res = pg.evaluate("compileAll()")
        check("transition: all usable shaders compile", not res["bad"], f"{res['count']} of {res['total']} usable; bad={res['bad'][:5]}")
        check("transition: no page errors", not errs, errs)
        pg.close()
        br.close()

    ok = all(results)
    print(f"\n{sum(results)}/{len(results)} passed")
    sys.exit(0 if ok else 1)


main()
