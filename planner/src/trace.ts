// Light from lamps the visitor places, traced in the browser. The unit's own light is baked ahead of time by a path
// tracer; a lamp that can be dragged about cannot be, so its light is traced here into textures laid out like the
// baked lightmaps and mixed in beside them, in the same units (a texel is irradiance / pi, in the bake's watts).
//
// Each lamp is a matte disc. For every one of PATHS samples a point on the disc lights the unit directly, and a ray
// from it is followed for a few bounces; each surface it lands on becomes a small matte light of its own carrying the
// reflected share (instant radiosity). Every such light is shadowed by a depth cube drawn from where it sits.
import * as THREE from 'three';

export type Lamp = { pos: THREE.Vector3; normal: THREE.Vector3 };   // lens centre and the way it faces
type Light = { pos: THREE.Vector3; nor: THREE.Vector3; flux: THREE.Vector3; near: number };
type Path = { from: THREE.Vector3; nor: THREE.Vector3; flux: THREE.Vector3; depth: number };   // a ray about to leave `from`
type Job = { lamp: Lamp; lights: Light[]; todo: Path[]; done: number; sign: number };
export type Hit = { pos: THREE.Vector3; normal: THREE.Vector3; dist: number; albedo: THREE.Vector3 };

const PATHS = 64, BOUNCES = 4, LENS = 0.0386, ROW = 16;   // LENS: lens radius, metres; ROW: rays cast at a time
const BLOCK = 1;                                  // the layer of everything that stops light
const VERT = `attribute vec2 uv1; varying vec3 vW; varying vec3 vN; uniform float uAtlas;
  void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = mat3(modelMatrix) * normal;
    gl_Position = uAtlas > 0.0 ? vec4(uv1 * 2.0 - 1.0, uAtlas - 1.0, 1.0) : projectionMatrix * viewMatrix * w; }`;

/** A direction about n, more often near it, as a matte surface sends and receives light. */
function cosine(n: THREE.Vector3) {
  const a = 2 * Math.PI * Math.random(), r = Math.sqrt(Math.random());
  const t = new THREE.Vector3(Math.abs(n.y) < 0.9 ? 0 : 1, Math.abs(n.y) < 0.9 ? 1 : 0, 0).cross(n).normalize(), b = n.clone().cross(t);
  return t.multiplyScalar(r * Math.cos(a)).addScaledVector(b, r * Math.sin(a)).addScaledVector(n, Math.sqrt(1 - r * r));
}

export class Tracer {
  targets = new Map<string, THREE.WebGLRenderTarget>();
  private jobs: Job[] = [];
  private traced = new Map<Lamp, Light[]>();
  private cube = new THREE.WebGLCubeRenderTarget(256, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false });
  private cubeCam = new THREE.CubeCamera(0.004, 80, this.cube);
  private eye = new THREE.PerspectiveCamera(1, 1, 0.004, 80);
  private one = new THREE.WebGLRenderTarget(ROW, 1, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  private all = new THREE.OrthographicCamera(-500, 500, 500, -500, -500, 500);
  private px = new Float32Array(4 * ROW);
  private most = 0;
  private picking = false;   // only a ray needs a surface's colour, and handing it over for every mesh is slow
  private type: THREE.TextureDataType = THREE.FloatType;
  private seen = new THREE.ShaderMaterial({   // what a ray or a light sees: how far, the surface's normal and colour
    uniforms: { uFrom: { value: new THREE.Vector3() }, uAlbedo: { value: 0 }, uAtlas: { value: 0 } }, side: THREE.DoubleSide, vertexShader: VERT,
    fragmentShader: `uniform vec3 uFrom; uniform float uAlbedo; varying vec3 vW; varying vec3 vN;
      void main(){ vec3 n = normalize(vN); if (dot(n, vW - uFrom) > 0.0) n = -n;
        gl_FragColor = vec4(length(vW - uFrom), n.y, atan(n.z, n.x), uAlbedo); }`,
  });
  private lit: THREE.ShaderMaterial[];   // one light's share added to a lightmap: faces, then their outlines for the edge texels

  /** albedo: the share of light a mesh's surface reflects, per colour. */
  constructor(private renderer: THREE.WebGLRenderer, private scene: THREE.Scene, groups: { key: string; size: number; meshes: THREE.Mesh[] }[], private watts: number,
    albedo: (m: THREE.Mesh) => THREE.Color) {
    // adding into full floats needs an extension most desktops have; without it half floats do, a little less exactly
    this.type = renderer.extensions.has('EXT_float_blend') ? THREE.FloatType : THREE.HalfFloatType;
    const smooth = this.type === THREE.HalfFloatType || renderer.extensions.has('OES_texture_float_linear') ? THREE.LinearFilter : THREE.NearestFilter;
    for (const cam of [...this.cubeCam.children, this.eye]) (cam as THREE.Camera).layers.set(BLOCK);
    groups.forEach((g, i) => {
      this.targets.set(g.key, new THREE.WebGLRenderTarget(g.size, g.size, { type: this.type, minFilter: smooth, magFilter: smooth, depthBuffer: true }));
      for (const m of g.meshes) {
        m.layers.enable(BLOCK);
        m.layers.enable(2 + i);
        const [r, g, b] = albedo(m).toArray().map((v) => Math.round(Math.min(v, 0.92) * 255));   // nothing reflects more, and above 1 the packing spills over
        const packed = r * 65536 + g * 256 + b;
        m.onBeforeRender = (_r, _s, _c, _g, mat) => {
          if (mat === this.seen && this.picking) { this.seen.uniforms.uAlbedo.value = packed; this.seen.uniformsNeedUpdate = true; }
        };
      }
    });
    this.lit = [0.5, 1.5].map((z, i) => new THREE.ShaderMaterial({
      uniforms: { uPos: { value: new THREE.Vector3() }, uNor: { value: new THREE.Vector3() }, uFlux: { value: new THREE.Vector3() }, uNear: { value: 0 }, uCube: { value: this.cube.texture }, uAtlas: { value: z } },
      side: THREE.DoubleSide, wireframe: i === 1, depthFunc: i ? THREE.LessDepth : THREE.AlwaysDepth,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, vertexShader: VERT,
      fragmentShader: `uniform vec3 uPos, uNor, uFlux; uniform float uNear; uniform samplerCube uCube; varying vec3 vW; varying vec3 vN;
        void main(){ vec3 n = normalize(vN), p = vW + n * 0.012, L = uPos - p; float r2 = dot(L, L), r = sqrt(r2); L /= r;
          float d = textureCube(uCube, -L).r, open = d == 0.0 || d > r * 0.985 - 0.01 ? 1.0 : 0.0;
          gl_FragColor = vec4(uFlux * (max(dot(n, L), 0.0) * max(dot(uNor, -L), 0.0) * open / (9.8696 * max(r2, uNear))), 0.0); }`,
    }));
    this.clear();
  }

  get busy() { return this.jobs.length > 0; }
  /** How far along the tracing is, 0..1. */
  get progress() {
    const left = this.jobs.reduce((n, j) => n + j.lights.length - j.done + j.todo.length * 2, 0);
    this.most = this.jobs.length ? Math.max(this.most, left) : 0;
    return this.most ? 1 - left / this.most : 1;
  }
  add(lamp: Lamp) {
    const n = lamp.normal, t = new THREE.Vector3(0, 1, 0).cross(n).normalize(), b = n.clone().cross(t);
    const todo = Array.from({ length: PATHS }, () => {   // each sample leaves a point of its own on the lens
      const a = 2 * Math.PI * Math.random(), r = LENS * Math.sqrt(Math.random());
      return { from: lamp.pos.clone().addScaledVector(t, r * Math.cos(a)).addScaledVector(b, r * Math.sin(a)), nor: n, flux: new THREE.Vector3(1, 1, 1).multiplyScalar(this.watts / PATHS), depth: 0 };
    });
    this.jobs.push({ lamp, lights: [], todo, done: 0, sign: 1 });
  }
  /** Takes a lamp's light back out: the very lights that put it in, with their sign turned. */
  remove(lamp: Lamp) {
    const i = this.jobs.findIndex((j) => j.lamp === lamp && j.sign > 0), lights = this.traced.get(lamp);
    this.traced.delete(lamp);
    if (i >= 0) {   // still being traced: undo only what has been drawn
      const j = this.jobs.splice(i, 1)[0];
      if (j.done) this.jobs.push({ lamp, lights: j.lights.slice(0, j.done), todo: [], done: 0, sign: -1 });
    } else if (lights) this.jobs.push({ lamp, lights, todo: [], done: 0, sign: -1 });
  }
  /** Starts again from darkness, when the unit itself has changed (a door opened). */
  reset(lamps: Lamp[]) {
    this.jobs = [];
    this.traced.clear();
    this.clear();
    lamps.forEach((l) => this.add(l));
  }
  private clear() {
    const prev = this.renderer.getRenderTarget(), color = this.renderer.getClearColor(new THREE.Color()), alpha = this.renderer.getClearAlpha();
    this.renderer.setClearColor(0, 0);
    for (const t of this.targets.values()) { this.renderer.setRenderTarget(t); this.renderer.clear(); }
    this.renderer.setClearColor(color, alpha);
    this.renderer.setRenderTarget(prev);
  }

  /** What a ray from `from` along `dir` lands on, among the surfaces that stop light. */
  ray(from: THREE.Vector3, dir: THREE.Vector3): Hit | null {
    return this.within(() => this.look([[from, dir]])[0]);
  }
  /** Several rays at once: each is drawn into a texel of its own, and all are read back together. */
  private look(rays: [THREE.Vector3, THREE.Vector3][]): (Hit | null)[] {
    const r = this.renderer;
    this.scene.overrideMaterial = this.seen;
    this.picking = true;
    this.one.scissorTest = false;
    this.one.viewport.set(0, 0, ROW, 1);
    r.setRenderTarget(this.one);
    r.clear();
    this.one.scissorTest = true;
    r.autoClear = false;
    rays.forEach(([from, dir], i) => {
      this.eye.position.copy(from);
      this.eye.up.set(Math.abs(dir.y) > 0.9 ? 1 : 0, Math.abs(dir.y) > 0.9 ? 0 : 1, 0);
      this.eye.lookAt(from.clone().add(dir));
      this.seen.uniforms.uFrom.value.copy(from);
      this.one.viewport.set(i, 0, 1, 1);
      this.one.scissor.set(i, 0, 1, 1);
      r.setRenderTarget(this.one);
      r.render(this.scene, this.eye);
    });
    this.picking = false;
    r.readRenderTargetPixels(this.one, 0, 0, ROW, 1, this.px);
    return rays.map(([from, dir], i) => {
      const [d, ny, az, a] = this.px.subarray(4 * i, 4 * i + 4), s = Math.sqrt(Math.max(0, 1 - ny * ny));
      if (!(d > 0)) return null;
      return { dist: d, pos: from.clone().addScaledVector(dir, d), normal: s > 1e-4 ? new THREE.Vector3(s * Math.cos(az), ny, s * Math.sin(az)) : new THREE.Vector3(0, Math.sign(ny), 0),
        albedo: new THREE.Vector3(Math.floor(a / 65536), Math.floor(a / 256) % 256, a % 256).divideScalar(255) };
    });
  }
  /** Runs `work` with the renderer set up for tracing, and puts it back as it was. */
  private within<T>(work: () => T): T {
    const r = this.renderer, s = this.scene;
    const keep = { target: r.getRenderTarget(), auto: r.autoClear, over: s.overrideMaterial, back: s.background, color: r.getClearColor(new THREE.Color()), alpha: r.getClearAlpha() };
    s.overrideMaterial = this.seen;
    s.background = null;
    r.setClearColor(0, 0);
    try { return work(); } finally {
      s.overrideMaterial = keep.over;
      s.background = keep.back;
      r.autoClear = keep.auto;
      r.setClearColor(keep.color, keep.alpha);
      r.setRenderTarget(keep.target);
    }
  }

  /** Follows a lamp's next few rays one step: a ray leaving the lens lights the unit from there, and wherever a ray
   *  lands becomes a small matte light carrying what that surface reflects. */
  private grow(j: Job) {
    const paths = j.todo.splice(0, ROW), dirs = paths.map((p) => cosine(p.nor));
    for (const p of paths) if (!p.depth) j.lights.push({ pos: p.from, nor: p.nor, flux: p.flux.clone(), near: 1e-4 });
    this.look(paths.map((p, i) => [p.from, dirs[i]])).forEach((hit, i) => {
      if (!hit) return;
      const p = paths[i], flux = p.flux.clone().multiply(hit.albedo), from = hit.pos.clone().addScaledVector(hit.normal, 0.01);
      // a reflecting patch stands in for a small area: close to, it is taken as no nearer than nine inches
      j.lights.push({ pos: from, nor: hit.normal, flux: flux.clone(), near: 0.05 });
      const q = Math.min(0.95, Math.max(hit.albedo.x, hit.albedo.y, hit.albedo.z));   // darker surfaces end the path sooner
      if (p.depth + 1 < BOUNCES && Math.random() < q) j.todo.push({ from, nor: hit.normal, flux: flux.divideScalar(q), depth: p.depth + 1 });
    });
  }
  private shine(l: Light, sign: number) {
    const r = this.renderer, s = this.scene;
    s.overrideMaterial = this.seen;
    this.seen.uniforms.uFrom.value.copy(l.pos);
    this.cubeCam.position.copy(l.pos);
    r.autoClear = true;
    this.cubeCam.update(r, s);
    r.autoClear = false;
    let i = 0;
    for (const t of this.targets.values()) {
      r.setRenderTarget(t);
      r.clearDepth();
      this.all.layers.set(2 + i++);
      for (const m of this.lit) {
        m.uniforms.uPos.value.copy(l.pos);
        m.uniforms.uNor.value.copy(l.nor);
        m.uniforms.uFlux.value.copy(l.flux).multiplyScalar(sign);
        m.uniforms.uNear.value = l.near;
        s.overrideMaterial = m;
        r.render(s, this.all);
      }
    }
  }
  /** Traces more lights for about `ms` milliseconds; call every frame while `busy`. */
  step(ms: number) {
    if (!this.jobs.length) return;
    const until = performance.now() + ms;
    this.within(() => {
      do {
        // the lamp with the least drawn so far goes first, so several come up together
        const j = this.jobs.reduce((a, b) => (b.done < a.done ? b : a));
        if (j.done >= j.lights.length && j.todo.length) this.grow(j);
        if (j.done < j.lights.length) this.shine(j.lights[j.done++], j.sign);
        if (j.done >= j.lights.length && !j.todo.length) {
          this.jobs.splice(this.jobs.indexOf(j), 1);
          if (j.sign > 0) this.traced.set(j.lamp, j.lights);
        }
      } while (this.jobs.length && performance.now() < until);
    });
  }
  /** The traced light at a lightmap point, as one texel's brightness. */
  read(key: string, uv: THREE.Vector2) {
    const t = this.targets.get(key);
    if (!t) return 0;
    const half = new Uint16Array(4), px = this.type === THREE.FloatType ? this.px : half;
    this.renderer.readRenderTargetPixels(t, Math.min(t.width - 1, Math.floor(uv.x * t.width)), Math.min(t.height - 1, Math.floor(uv.y * t.height)), 1, 1, px);
    const [r, g, b] = px === half ? [...half].map(THREE.DataUtils.fromHalfFloat) : px;
    return Math.max(0, 0.2126 * r + 0.7152 * g + 0.0722 * b);
  }
}
