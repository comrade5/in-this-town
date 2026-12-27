// Offline renderer: every frame is the average of many passes with a shifted lens (blur), sun (soft shadow), sky direction (ambient occlusion) and time (motion blur).
import * as THREE from 'three';
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/';
const say = s => fetch('/log', { method: 'POST', body: String(s) }); const save = (n, b) => fetch('/save?name=' + n, { method: 'POST', body: b });
let over = false; const finish = async () => { if (!over) { over = true; await fetch('/done', { method: 'POST' }); } };
const clean = e => String(e && e.stack || e).replace(/http:\/\/localhost:\d+\//g, '').slice(0, 1500);
const fatal = async e => { await say('ERROR ' + clean(e)); await finish(); };
addEventListener('error', e => fatal(e.error || e.message)); addEventListener('unhandledrejection', e => fatal(e.reason));
const cerr = console.error; let shaderErrs = 0; console.error = (...a) => { if (shaderErrs++ < 3) say('console: ' + a.map(String).join(' ').slice(0, 1200)); cerr(...a); };

const job = await (await fetch('/job.json')).json(), W = Math.round(1080 * job.scale), H = Math.round(1920 * job.scale), FPS = 30, N = job.samples;
const { GLTFLoader } = await import(CDN + 'loaders/GLTFLoader.js'), { RoundedBoxGeometry } = await import(CDN + 'geometries/RoundedBoxGeometry.js');
const R = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
R.setPixelRatio(1); R.setSize(W, H, false); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; R.toneMapping = THREE.NoToneMapping;
const gl = R.getContext(), dbg = gl.getExtension('WEBGL_debug_renderer_info'); await say('GPU ' + (dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : '?'));
const lib = await import('/lib.js'), { shots } = await import('/shots.js');
const kit = await lib.makeKit({ THREE, R, GLTFLoader, RoundedBoxGeometry, models: job.models, say });

// ---- post chain
const rt = (w, h, type = THREE.HalfFloatType) => new THREE.WebGLRenderTarget(w, h, { type, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const one = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 0 }), acc = rt(W, H, THREE.FloatType); gl.getExtension('OES_texture_float_linear'); gl.getExtension('EXT_float_blend');
const mips = [2, 4, 8, 16, 32].map(k => [rt(Math.ceil(W / k), Math.ceil(H / k)), rt(Math.ceil(W / k), Math.ceil(H / k))]);
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(); quad.frustumCulled = false; qs.add(quad);
const pass = (frag, uniforms, extra = {}) => new THREE.ShaderMaterial({ uniforms, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'varying vec2 v; ' + frag, depthTest: false, depthWrite: false, ...extra });
const add = pass('uniform sampler2D a; uniform float w; void main(){ vec3 c = min(texture2D(a, v).rgb, vec3(12.)); gl_FragColor = vec4(c * w, w); }', { a: { value: one.texture }, w: { value: 1 } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, transparent: true });
const blur = pass('uniform sampler2D a; uniform vec2 d; uniform float th; void main(){ vec3 s = vec3(0.); float n = 0.; for (int i = -5; i <= 5; i++) { float w = exp(-float(i * i) / 10.); vec3 c = texture2D(a, v + d * float(i)).rgb; if (th > 0.) c *= smoothstep(th, th * 2.2, max(c.r, max(c.g, c.b))); s += c * w; n += w; } gl_FragColor = vec4(s / n, 1.); }', { a: { value: null }, d: { value: new THREE.Vector2() }, th: { value: 0 } });
const final = pass(`uniform sampler2D a, b0, b1, b2, b3, b4; uniform float expo, bloom, sat, vig, contrast, seed, fade; uniform vec3 tint, lift;
  vec3 tone(vec3 c){ float s = .76, x = min(c.r, min(c.g, c.b)); float o = x < .08 ? x - 6.25 * x * x : .04; c -= o; float p = max(c.r, max(c.g, c.b)); if (p < s) return c; float d = 1. - s; float np = 1. - d * d / (p + d - s); c *= np / p; float g = 1. - 1. / (.15 * (p - np) + 1.); return mix(c, vec3(np), g); }
  float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + seed) * 43758.5453); }
  void main(){ vec3 c = texture2D(a, v).rgb; vec3 b = (texture2D(b0, v).rgb + texture2D(b1, v).rgb + texture2D(b2, v).rgb + texture2D(b3, v).rgb + texture2D(b4, v).rgb) * .2;
    c = (c + b * bloom) * expo * tint; c = tone(c); c = clamp(c, 0., 1.); c = mix(c, c * c * (3. - 2. * c), contrast);
    float l = dot(c, vec3(.2126, .7152, .0722)); c = mix(vec3(l), c, sat); c += lift * (1. - l) * (1. - l);
    vec2 q = (v - .5) * vec2(.8, 1.); c *= 1. - vig * smoothstep(.25, .75, length(q)); c *= fade;
    c = mix(c * 12.92, 1.055 * pow(max(c, vec3(.0031308)), vec3(1. / 2.4)) - .055, step(.0031308, c)); c += (hash(gl_FragCoord.xy) - .5) * .012; gl_FragColor = vec4(c, 1.); }`,
  { a: { value: acc.texture }, ...Object.fromEntries(mips.map((m, i) => ['b' + i, { value: m[1].texture }])), expo: { value: 1 }, bloom: { value: .35 }, sat: { value: 1.08 }, vig: { value: .22 }, contrast: { value: .16 }, seed: { value: 0 }, fade: { value: 1 }, tint: { value: new THREE.Vector3(1, 1, 1) }, lift: { value: new THREE.Vector3(0, 0, 0) } });
const draw = (m, target) => { quad.material = m; R.setRenderTarget(target); R.render(qs, quadCam); };

// ---- sample pattern: low-discrepancy, the same for every frame so nothing flickers
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const P = Array.from({ length: N }, (_, i) => { const k = i + 1, disc = (u, v) => { const r = Math.sqrt(u), a = 6.28318 * v; return [r * Math.cos(a), r * Math.sin(a)]; }; return { aa: [halton(k, 2) - .5, halton(k, 3) - .5], lens: disc(halton(k, 5), halton(k, 7)), sun: disc(halton(k, 3), halton(k, 2)), sky: disc((i + .5) / N, (i * .61803399) % 1), t: halton(k, 2), r: (i + .5) / N }; });
const cam = new THREE.PerspectiveCamera(30, W / H, .05, 220), v3 = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3();

function renderFrame(S, t, frame) {
  R.setRenderTarget(acc); R.setClearColor(0, 0); R.clear(); R.autoClear = true;
  for (let i = 0; i < N; i++) {
    const p = P[i], ts = Math.max(0, t + (p.t - .5) * .5 / FPS); kit.U.rand.value = p.r; kit.U.time.value = ts; kit.first = i === 0;
    S.update(ts, t); const c = S.camera(ts); const L = S.light(ts);
    cam.position.set(...c.pos); cam.up.set(Math.sin(c.roll || 0), Math.cos(c.roll || 0), 0); cam.lookAt(...c.at); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    const F = c.focus || v3.set(...c.at).distanceTo(cam.position), ap = c.lens || 0; right.setFromMatrixColumn(cam.matrixWorld, 0); up.setFromMatrixColumn(cam.matrixWorld, 1);
    const dx = p.lens[0] * ap, dy = p.lens[1] * ap, e = cam.projectionMatrix.elements; cam.position.addScaledVector(right, dx).addScaledVector(up, dy); cam.updateMatrixWorld();
    e[8] += -e[0] * dx / F + p.aa[0] * 2.2 / W; e[9] += -e[5] * dy / F + p.aa[1] * 2.2 / H; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    kit.placeLights(S.scene, L, p); R.setRenderTarget(one); R.setClearColor(0, 1); R.render(S.scene, cam);
    add.uniforms.w.value = 1 / N; R.autoClear = false; draw(add, acc); R.autoClear = true;
  }
  let src = acc; for (let i = 0; i < mips.length; i++) { const [x, y] = mips[i]; blur.uniforms.th.value = i ? 0 : .85; blur.uniforms.a.value = src.texture; blur.uniforms.d.value.set(1 / x.width, 0); draw(blur, x); blur.uniforms.th.value = 0; blur.uniforms.a.value = x.texture; blur.uniforms.d.value.set(0, 1 / x.height); draw(blur, y); src = y; }
  const G = { expo: 1, bloom: .35, sat: 1.08, vig: .22, contrast: .16, fade: 1, tint: [1, 1, 1], lift: [0, 0, 0], ...(S.grade ? S.grade(t) : {}) }, f = final.uniforms;
  for (const k of ['expo', 'bloom', 'sat', 'vig', 'contrast', 'fade']) f[k].value = G[k]; f.tint.value.set(...G.tint); f.lift.value.set(...G.lift); f.seed.value = frame % 97; draw(final, null);
}

try {
  let enc = null, mux = null, target = null, audio = null, base = 0, failed = false;
  if (job.video) {
    const { Muxer, ArrayBufferTarget } = await import('https://cdn.jsdelivr.net/npm/mp4-muxer@5.1.3/build/mp4-muxer.mjs'); target = new ArrayBufferTarget();
    const wav = await (await fetch('/mix.wav')).arrayBuffer(); audio = await new OfflineAudioContext(2, 48000, 48000).decodeAudioData(wav);
    mux = new Muxer({ target, video: { codec: 'avc', width: W, height: H, frameRate: FPS }, audio: { codec: 'aac', numberOfChannels: 2, sampleRate: 48000 }, fastStart: 'in-memory' });
    enc = new VideoEncoder({ output: (k, m) => mux.addVideoChunk(k, m), error: fatal }); enc.configure({ codec: 'avc1.640033', width: W, height: H, bitrate: 16e6, framerate: FPS });
  }
  for (const s of job.scenes) {
    const t0 = performance.now(); let stage = 'build';
    try {
      const S = shots[s.id](kit, { seconds: s.frames / FPS, lines: s.lines || [] }); let n = 0;
      const stills = job.stills.filter(q => q.startsWith(s.id + ':')).map(q => +q.split(':')[1]);
      if (stills.length) for (const f of stills) { stage = 'frame ' + f; renderFrame(S, f / FPS, f); await save(`still-${s.id}_${f}.jpg`, await new Promise(r => R.domElement.toBlob(r, 'image/jpeg', .92))); n++; }
      else if (job.video) for (let f = 0; f < s.frames; f++) {
        stage = 'frame ' + f; renderFrame(S, f / FPS, base + f); n++;
        const v = new VideoFrame(R.domElement, { timestamp: Math.round((base + f) * 1e6 / FPS), duration: 33333 }); enc.encode(v, { keyFrame: (base + f) % 60 === 0 }); v.close(); while (enc.encodeQueueSize > 4) await new Promise(r => setTimeout(r, 4));
      } else {
        const K = 8, w = 405, h = 720, sheet = new OffscreenCanvas(w * 4, h * 2), g = sheet.getContext('2d');
        for (let i = 0; i < K; i++) { const f = Math.round((i + .15) * s.frames / (K - .7)); stage = 'frame ' + f; renderFrame(S, Math.min(f, s.frames - 1) / FPS, f); n++; g.drawImage(R.domElement, i % 4 * w, (i >> 2) * h, w, h); g.fillStyle = '#fff'; g.font = '22px sans-serif'; g.fillText((f / FPS).toFixed(2), i % 4 * w + 8, (i >> 2) * h + 26); }
        await save(`sheet-${s.id}.jpg`, await sheet.convertToBlob({ type: 'image/jpeg', quality: .88 }));
      }
      gl.finish(); await say(`${s.id}: ${n} frames, ${((performance.now() - t0) / n).toFixed(0)} ms each, ${R.info.render.triangles} tris in last pass, ${R.info.memory.geometries} geometries`);
      S.scene.traverse(o => { if (o.isInstancedMesh) o.dispose(); if (o.isLight && o.shadow && o.shadow.map) { o.shadow.map.dispose(); o.shadow.map = null; } });
    } catch (e) { failed = true; await say(`ERROR ${s.id} ${stage}: ${clean(e)}`); }
    base += s.frames;
  }
  if (job.video && !failed) {
    await enc.flush(); const ae = new AudioEncoder({ output: (k, m) => mux.addAudioChunk(k, m), error: fatal }); ae.configure({ codec: 'mp4a.40.2', sampleRate: 48000, numberOfChannels: 2, bitrate: 192000 });
    const total = Math.round(base / FPS * 48000), ch = [0, 1].map(c => audio.getChannelData(Math.min(c, audio.numberOfChannels - 1)));
    for (let i = 0; i < total; i += 4800) { const n = Math.min(4800, total - i), d = new Float32Array(n * 2); for (let c = 0; c < 2; c++) for (let j = 0; j < n; j++) d[c * n + j] = ch[c][i + j] || 0; const a = new AudioData({ format: 'f32-planar', sampleRate: 48000, numberOfFrames: n, numberOfChannels: 2, timestamp: Math.round(i / .048), data: d }); ae.encode(a); a.close(); }
    await ae.flush(); mux.finalize(); await save('rosies-cloud-claude.mp4', new Blob([target.buffer])); await say(`film ${(base / FPS).toFixed(2)} s, ${(target.buffer.byteLength / 1e6).toFixed(1)} MB`);
  }
  await finish();
} catch (e) { await fatal(e); }
