/* FX.transition: GL Transitions (MIT, gl-transitions) as a pure function of t. Load first: <script src="lib/gl-transitions.js"></script> */
(() => {
  const VS = "attribute vec2 _p;varying vec2 _uv;void main(){gl_Position=vec4(_p,0.,1.);_uv=vec2(.5)*(_p+vec2(1.));}";
  const states = new WeakMap();
  const all = () => window.GLTransitions || [];
  const find = (name) => all().find((x) => x.name.toLowerCase() === String(name).toLowerCase());
  const usable = (x) => !(x.textures && x.textures.length);

  function compile(gl, type, src) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error("shader: " + gl.getShaderInfoLog(s));
    return s;
  }
  function program(gl, tr) {
    const fs = "precision highp float;varying vec2 _uv;uniform sampler2D from,to;uniform float progress,ratio;\n" +
      "vec4 getFromColor(vec2 uv){return texture2D(from,uv);}vec4 getToColor(vec2 uv){return texture2D(to,uv);}\n" +
      tr.glsl + "\nvoid main(){gl_FragColor=transition(_uv);}";
    const pr = gl.createProgram();
    gl.attachShader(pr, compile(gl, gl.VERTEX_SHADER, VS));
    gl.attachShader(pr, compile(gl, gl.FRAGMENT_SHADER, fs));
    gl.bindAttribLocation(pr, 0, "_p");
    gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error("link: " + gl.getProgramInfoLog(pr));
    return pr;
  }
  function setUniform(gl, pr, name, type, v) {
    const l = gl.getUniformLocation(pr, name);
    if (!l) return;
    if (type === "float") gl.uniform1f(l, +v);
    else if (type === "int") gl.uniform1i(l, v | 0);
    else if (type === "bool") gl.uniform1i(l, v ? 1 : 0);
    else if (type === "vec2") gl.uniform2fv(l, v);
    else if (type === "vec3") gl.uniform3fv(l, v);
    else if (type === "vec4") gl.uniform4fv(l, v);
    else if (type === "ivec2") gl.uniform2iv(l, v);
  }
  function texture(gl, unit, src) {
    const tex = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return tex;
  }

  // out: a canvas used only for this (it gets a WebGL context). a, b: pictures to blend: canvas, <img> (data: or assets/ url), ImageBitmap.
  // o: name (see FX.transition.list()), at (start s), dur (s, 1), ease (FX.p ease, linear), params (override the transition's own numbers).
  // Before `at` it shows a, after at+dur it shows b. Returns progress 0..1.
  function transition(out, t, a, b, o = {}) {
    const { name = "fade", at = 0, dur = 1, ease = "linear", params = {} } = o;
    const tr = find(name);
    if (!tr) throw new Error('FX.transition: unknown name "' + name + '" (needs <script src="lib/gl-transitions.js"></script>)');
    if (!usable(tr)) throw new Error('FX.transition: "' + name + '" needs extra textures, pick another');
    let st = states.get(out);
    if (!st) {
      const gl = out.getContext("webgl", { preserveDrawingBuffer: true, antialias: false });
      if (!gl) throw new Error("FX.transition: WebGL not available on this canvas");
      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      st = { gl, progs: {}, tex: [null, null] };
      states.set(out, st);
    }
    const gl = st.gl;
    const key = tr.name;
    const pr = st.progs[key] || (st.progs[key] = program(gl, tr));
    for (let i = 0; i < 2; i++) { if (st.tex[i]) gl.deleteTexture(st.tex[i]); st.tex[i] = texture(gl, i, i ? b : a); }
    gl.viewport(0, 0, out.width, out.height);
    gl.useProgram(pr);
    gl.uniform1i(gl.getUniformLocation(pr, "from"), 0);
    gl.uniform1i(gl.getUniformLocation(pr, "to"), 1);
    const k = FX.p(t, at, dur, ease);
    gl.uniform1f(gl.getUniformLocation(pr, "progress"), k);
    gl.uniform1f(gl.getUniformLocation(pr, "ratio"), out.width / out.height);
    const types = tr.paramsTypes || {}, vals = Object.assign({}, tr.defaultParams, params);
    for (const n in types) setUniform(gl, pr, n, types[n], vals[n]);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    return k;
  }
  transition.list = () => all().filter(usable).map((x) => x.name);
  window.FX.transition = transition;
})();
