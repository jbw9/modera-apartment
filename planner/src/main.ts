import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { IN, plan, loadPlan, walkable, route, roomAt, wallRects, fixtureRects, fmt } from './plan';
import { shoppingList, type Item } from './shopping';
import { Tracer, type Lamp } from './trace';
import './style.css';

const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;
const canvas = $<HTMLCanvasElement>('#view');
const QUERY = new URLSearchParams(location.search);
const DEBUG = QUERY.has('debug');
const BASE = 'model/';
// a phone has neither the memory for the large lightmaps nor the pixels to show them
const SMALL = matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: DEBUG });
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.localClippingEnabled = false;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1b1c20);
const walkCam = new THREE.PerspectiveCamera(72, 1, 0.05, 400);
const orbitCam = new THREE.PerspectiveCamera(38, 1, 0.1, 600);
const orbit = new OrbitControls(orbitCam, canvas);
orbit.enableDamping = true;
orbit.maxPolarAngle = Math.PI * 0.49;
orbit.minDistance = 2;
orbit.maxDistance = 40;

type Mode = 'walk' | 'dollhouse';
let mode: Mode = 'walk';
const light = { day: 1, lamp: 1, exposure: 1 };
// Oasis Ambients are baked as passes of their own in real units (500 lm each), so set, brightness and tone are exact here
const oasis = { on: false, kits: 1, level: 1, kelvin: 2700, compare: false, scene: 2, own: false };   // own: the visitor's own layout, traced live
// The phases of Oasis's Light Cycle as their app describes them (gentle mornings, energising days, amber evenings, then
// the Dusk and Pure Red tones). Oasis publishes no figures for them, so each is a tone within the lamp's 1000-4000 K and
// a brightness: `level` as a rule, moved towards `aim` (mean lux on the unit's contents) where the bake says how much
// light this unit holds, so a scene looks the same in a small unit as in a large one.
const OASIS_SCENES = [
  { name: 'Morning', kelvin: 3200, level: 0.7, aim: 10 },
  { name: 'Day', kelvin: 4000, level: 1, aim: 0 },
  { name: 'Evening', kelvin: 2400, level: 0.75, aim: 9 },
  { name: 'Dusk', kelvin: 1800, level: 0.5, aim: 5 },
  { name: 'Pure Red', kelvin: 1000, level: 0.35, aim: 2.5 },
];
function sceneLevel(i: number) {
  const s = OASIS_SCENES[i], full = (oasis.own ? [] : plan.oasis?.mean ?? []).slice(0, oasis.kits).reduce((a, b) => a + b, 0) * (plan.oasis?.lux ?? 0);
  return s.aim && full ? Math.round(THREE.MathUtils.clamp(s.aim / full, s.level * 0.6, Math.min(1, s.level * 1.4)) * 100) / 100 : s.level;
}
const PACK = { n: 4, usd: 160 };   // heyoasis.com, 1 Jan 2027
let withLights = true;   // the Ambients are optional: without them they are neither shown nor counted
let lent = false;   // the list leaves them out, and has them only while the Oasis view is open
/** What is lit right now: Oasis mode is night with the unit's own fixtures off; comparing swaps them back in. */
const lit = () => (oasis.on ? { day: 0, lamp: oasis.compare ? 1 : 0, oasis: oasis.compare ? 0 : oasis.level } : { day: light.day, lamp: light.lamp, oasis: 0 });
/** Black-body colour in linear light (Tanner Helland's fit). */
function kelvinRGB(k: number) {
  const t = k / 100, lin = (c: number) => Math.pow(THREE.MathUtils.clamp(c / 255, 0, 1), 2.2);
  return new THREE.Vector3(
    lin(t <= 66 ? 255 : 329.7 * Math.pow(t - 60, -0.1332)),
    lin(t <= 66 ? 99.47 * Math.log(t) - 161.12 : 288.12 * Math.pow(t - 60, -0.0755)),
    lin(t >= 66 ? 255 : t <= 19 ? 0 : 138.52 * Math.log(t - 10) - 305.04));
}
const AMBER = new THREE.Vector3(1.06, 0.9, 1.1);   // the tone mapping pulls dim warm light towards green; this keeps it amber
const LUMA = new THREE.Vector3(0.2126, 0.7152, 0.0722);
/** Tint of the Ambients at a tone. Eyes and cameras adapt most of the way to warm light, so the screen's white sits
 *  between the lamp's tone and daylight rather than at either. Down to 2000 K the light keeps its lumens; redder than
 *  that it dims, as a bulb's red mode does (Oasis publishes one brightness figure, so that part is an estimate). */
function oasisTint(k: number) {
  // less and less below 1800 K, where the light is meant to look red and the white would have no blue left to divide by
  const on = (t: number) => kelvinRGB(t).divide(kelvinRGB(t + 0.14 * (5200 - t) + 2.4 * Math.max(0, 1800 - t)));
  return on(k).multiply(AMBER).multiplyScalar(1 / on(Math.max(k, 2000)).multiply(AMBER).dot(LUMA));
}
// calibration of the two baked passes against the walkthrough video (bright neutral daylight, warm pools from the cans)
const tune = { exposure: 1.1, dayGain: 3.0, lampGain: 0.55, lampTint: new THREE.Vector3(0.92, 1.0, 1.16) };
let CUT = 87 * IN; // dollhouse section height
const clip = new THREE.Plane(new THREE.Vector3(0, -1, 0), CUT);
const bounds = { u0: 0, u1: 0, v0: 0, v1: 0, cu: 0, cv: 0 }; // of the walls, in inches

// ------------------------------------------------------------------ textures & materials
const tl = new THREE.TextureLoader();
function tex(file: string, repeatU: number, repeatV: number, srgb = true, turned = false) {
  const t = tl.load('tex/' + file);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeatU, repeatV);
  if (turned) t.rotation = Math.PI / 2;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const m = (inches: number) => 1 / (inches * IN);

/** The light's 8 bit steps would show as faint bands on a plain wall: each pixel averages a few points around its own, leaving out
 *  any that differ by more than two steps, which are real shadows. */
const SMOOTH_LIGHT = `vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
  {
    vec3 own = lightMapTexel.rgb;
    float turn = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
    for ( int i = 0; i < 6; i ++ ) {
      float a = 6.2832 * ( turn + float( i ) * 0.382 );
      vec3 near = texture2D( lightMap, vLightMapUv + vec2( cos( a ), sin( a ) ) * 0.0045 * ( float( i ) + turn ) / 6.0 ).rgb;
      lightMapTexel.rgb += all( lessThan( abs( near - own ), own * 0.05 ) ) ? near : own;
    }
    lightMapTexel.rgb /= 7.0;
  }`;
/** Lightmapped surfaces already contain baked diffuse light, so they must not also receive diffuse IBL. */
function bakedOnly(mat: THREE.MeshStandardMaterial) {
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    prev.call(mat, sh, r);
    sh.fragmentShader = sh.fragmentShader.replace(
      '#include <lights_fragment_maps>',
      THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );', '').replace('vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );', SMOOTH_LIGHT),
    );
  };
  return mat;
}

/** Plants and small decor are lit live by the room's probe, which sits mid-room at head height and takes in the dark
 *  floor and glass; things standing on surfaces see more light than that, so their diffuse share is raised to match
 *  the baked surfaces around them (judged against the bake in the living room). */
function liveLit(mat: THREE.MeshStandardMaterial) {
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    prev.call(mat, sh, r);
    sh.fragmentShader = sh.fragmentShader.replace(
      '#include <lights_fragment_maps>',
      THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );', 'iblIrradiance += 1.8 * getIBLIrradiance( geometryNormal );'),
    );
  };
  return mat;
}

const std = (p: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial(p);
/** Brushed steel: the sheet is never quite flat, and the brushing draws every reflection out into an upright band. */
function brushed(mat: THREE.MeshStandardMaterial) {
  mat.onBeforeCompile = (sh) => {
    sh.fragmentShader = sh.fragmentShader.replace(
      '#include <envmap_physical_pars_fragment>',
      THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
        'vec4 envMapColor = textureCubeUV( envMap, envMapRotation * reflectVec, roughness );',
        `vec3 side = normalize( cross( vec3( 0.0, 1.0, 0.0 ), inverseTransformDirection( normal, viewMatrix ) ) + 1e-4 );
        float along = dot( side, ( inverse( viewMatrix ) * vec4( - vViewPosition, 1.0 ) ).xyz );
        reflectVec += side * ( 0.45 * sin( along * 9.0 ) + 0.2 * sin( along * 23.0 + 1.0 ) );
        vec4 envMapColor = vec4( 0.0 );
        for ( int i = -4; i <= 4; i ++ ) envMapColor += textureCubeUV( envMap, envMapRotation * normalize( reflectVec + vec3( 0.0, float( i ) * 0.2, 0.0 ) ), roughness ) / 9.0;`,
      ),
    );
  };
  mat.customProgramCacheKey = () => 'brushed';
  return mat;
}

// Planar reflection for the floor: the vinyl plank picks up the window glare at grazing angles, like the real one.
const floorRefl = new Reflector(new THREE.PlaneGeometry(60, 60), { textureWidth: SMALL ? 512 : 1024, textureHeight: SMALL ? 512 : 1024, clipBias: 0.003 });
floorRefl.rotation.x = -Math.PI / 2;
floorRefl.renderOrder = -10;
floorRefl.getRenderTarget().texture.type = THREE.HalfFloatType;
Object.assign(floorRefl.material, { colorWrite: false, depthWrite: false, depthTest: false });
const reflUniforms = {
  tReflect: { value: floorRefl.getRenderTarget().texture },
  uReflMatrix: (floorRefl.material as THREE.ShaderMaterial).uniforms.textureMatrix,
  uReflStrength: { value: 1.0 },
};
function reflectiveFloor(mat: THREE.MeshStandardMaterial) {
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, reflUniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform mat4 uReflMatrix; varying vec4 vRefl;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvRefl = uReflMatrix * modelMatrix * vec4(transformed, 1.0);');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D tReflect; uniform float uReflStrength; varying vec4 vRefl;')
      .replace('#include <opaque_fragment>', `{
        vec2 ruv = vRefl.xy / vRefl.w + normal.xy * 0.004;
        float spread = 0.0016 + roughnessFactor * 0.006;
        vec3 rc = vec3(0.0);
        for (int i = -3; i <= 3; i++) for (int j = -3; j <= 3; j++) rc += texture2D(tReflect, ruv + vec2(float(i), float(j) * 1.8) * spread).rgb;
        float cosT = saturate(dot(normalize(vViewPosition), normal));
        float fr = 0.035 + 0.965 * pow(1.0 - cosT, 4.0);
        outgoingLight += min(rc / 49.0, vec3(6.0)) * fr * uReflStrength * (1.0 - roughnessFactor * 0.55);
      }
      #include <opaque_fragment>`);
  };
  return mat;
}
const wallN = () => tex('wall_normal.jpg', m(10), m(10), false);
const glass = () => new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0, metalness: 0, transparent: true, opacity: 0.1, depthWrite: false, envMapIntensity: 1.2 });
// Finishes of generated units: plan.json names each material's kind (the kit's vocabulary), colour and plank direction.
type Kit = (c: THREE.Color, turned: boolean) => THREE.Material;
const flat = (roughness: number, metalness = 0): Kit => (c) => std({ color: c, roughness, metalness });
const basic: Kit = (c) => new THREE.MeshBasicMaterial({ color: c });
const KIT: Record<string, Kit> = {
  wall_paint: (c) => std({ color: c, roughness: 0.92, normalMap: wallN(), normalScale: new THREE.Vector2(0.25, 0.25) }),
  ceiling_paint: flat(0.96), trim_paint: flat(0.45), door_paint: flat(0.4),
  floor_wood: (c, t) => reflectiveFloor(std({
    color: c, map: tex('floor_color.jpg', m(112), m(144), true, t), roughnessMap: tex('floor_rough.jpg', m(112), m(144), false, t),
    normalMap: tex('floor_normal.jpg', m(112), m(144), false, t), normalScale: new THREE.Vector2(0.5, 0.5), roughness: 1, envMapIntensity: 0.25,
  })),
  floor_tile: flat(0.3), carpet: flat(1), rug: flat(1),
  wall_tile: (c) => std({ color: c, map: tex('subway.jpg', m(12), m(6)), roughness: 0.14 }),
  stone_tile: (c) => std({ color: c, map: tex('tile_marble.jpg', m(48), m(24)), roughness: 0.18 }),
  ceiling_tile: (c) => std({ color: c, map: tex('ceiling_tile.jpg', m(24), m(48)), roughness: 0.95 }),
  cabinet_paint: flat(0.5), cabinet_wood: (c) => std({ color: c, map: tex('cab_wood.jpg', m(24), m(24)), roughness: 0.55 }),
  counter: flat(0.22),
  stainless: (c) => brushed(std({ color: c.setRGB(0.62, 0.63, 0.64), metalness: 0.9, roughness: 0.15, envMapIntensity: 1.6 })),
  black_metal: flat(0.45, 0.3), chrome: flat(0.07, 1), nickel: flat(0.32, 1), brass: flat(0.3, 1),
  black_glass: flat(0.05), appliance_white: flat(0.3), appliance_black: flat(0.4), porcelain: flat(0.07), mirror: flat(0.02, 1),
  plastic: flat(0.35), vinyl: flat(0.4), blind: flat(0.5), fabric: flat(0.95), leather: flat(0.5), wood: flat(0.55), plant: flat(0.6),
  concrete: flat(0.9), frosted_glass: flat(0.6), screen: flat(0.08),
  emit_oasis: (c) => new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide }),
  glass, smoked_glass: () => new THREE.MeshPhysicalMaterial({ color: 0x6f625a, roughness: 0.02, metalness: 0, transparent: true, opacity: 0.42, depthWrite: false, side: THREE.DoubleSide }),
  emit_warm: basic, emit_cool: basic, emit_shade: basic, emit_display: basic, outside: basic,
};
function material(name: string): THREE.Material {
  const k = plan.materials?.[name];
  if (!k || !KIT[k.key]) return std({ color: 0xff00ff });
  const kit = DETAIL[k.key] ?? KIT[k.key];
  return kit(new THREE.Color().setRGB(k.rgb[0] / 255, k.rgb[1] / 255, k.rgb[2] / 255, THREE.SRGBColorSpace), k.plank === 'v');
}
// Soft furnishings and furniture wood are seen close up: weave, wool, grain. The grey maps' linear means divide the colour out, so each still averages to its own colour.
const detailed = (c: THREE.Color, file: string, inches: number, mean: number, p: THREE.MeshStandardMaterialParameters) => std({
  color: c.multiplyScalar(1 / mean), map: tex(file + '.jpg', m(inches), m(inches)),
  normalMap: tex(file + '_n.jpg', m(inches), m(inches), false), ...p,
});
const DETAIL: Record<string, Kit> = {
  fabric: (c) => detailed(c, 'weave', 2.5, 0.611, { roughness: 0.95, normalScale: new THREE.Vector2(0.6, 0.6) }),
  leather: (c) => detailed(c, 'leather', 10, 0.611, { roughness: 0.42 }),
  rug: (c) => detailed(c, 'wool', 11, 0.608, { roughness: 1, normalScale: new THREE.Vector2(2.2, 2.2) }),
  // oak veneer's grain under the piece's own stain: its mean is (190, 157, 121), linear (0.515, 0.337, 0.191)
  wood: (c, t) => std({ color: c.multiply(new THREE.Color(1 / 0.515, 1 / 0.337, 1 / 0.191)), map: tex('oak_veneer.jpg', m(24), m(48), true, t), roughness: 0.5 }),
};
const kind = (name: string) => plan.materials?.[name]?.key ?? name;
const emitters: { mat: THREE.MeshBasicMaterial; base: THREE.Color; gain: number }[] = [];
const outsides: { mat: THREE.MeshBasicMaterial; base: THREE.Color }[] = [];
const lenses: { mat: THREE.MeshBasicMaterial; kit: number }[] = [];   // the Oasis Ambients' lenses
const metered: THREE.Mesh[] = [];   // lightmapped meshes, for the light meter
// doors, closet panels and cabinet doors: each turns about its hinge or slides, and is lit by the bake made nearer its pose
type Door = { roots: THREE.Object3D[]; pivot: THREE.Vector3; turn: number; slide: THREE.Vector3; t: number; goal: number; mats: THREE.MeshStandardMaterial[]; maps: THREE.Texture[] };
const doors = new Map<number, Door>();
let model: THREE.Object3D;
const UP = new THREE.Vector3(0, 1, 0);
function poseDoor(d: Door) {
  const f = d.t * d.t * (3 - 2 * d.t), q = new THREE.Quaternion().setFromAxisAngle(UP, d.turn * f);
  for (const r of d.roots) {
    r.quaternion.copy(q);
    r.position.copy(d.pivot).sub(d.pivot.clone().applyQuaternion(q)).addScaledVector(d.slide, f);
  }
  for (const m of d.mats) m.lightMap = d.maps[d.t > 0.5 ? 1 : 0];
}
// ------------------------------------------------------------------ baked light mixing (daylight + fixtures)
class LightMix {
  rt: THREE.WebGLRenderTarget;
  private quad: THREE.Mesh;
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private sc = new THREE.Scene();
  user: THREE.Texture | null = null;
  key?: string;   // which traced map is this group's: its own, or the shut doors' for the open doors   // light traced live from the visitor's own Ambients
  constructor(public day: THREE.Texture, public lamp: THREE.Texture, public extra: THREE.Texture[] = []) {
    const size = (day.image as { width: number }).width, full = (t?: THREE.Texture) => ({ value: t?.userData.full ?? 0 });
    this.rt = new THREE.WebGLRenderTarget(size, size, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
    this.rt.texture.channel = 1;
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: {
        tDay: { value: day }, tLamp: { value: lamp }, uDay: { value: 1 }, uLamp: { value: 1 }, uTint: { value: tune.lampTint },
        tO0: { value: extra[0] ?? lamp }, tO1: { value: extra[1] ?? lamp }, uO0: { value: new THREE.Vector3() }, uO1: { value: new THREE.Vector3() },
        tUser: { value: lamp }, uUser: { value: new THREE.Vector3() },
        fDay: full(day), fLamp: full(lamp), fO0: full(extra[0]), fO1: full(extra[1]),
      },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      // the maps are 8 bit, gamma 3.2, each with its own full scale: see scripts/pack_lightmaps.py
      fragmentShader: `uniform sampler2D tDay, tLamp, tO0, tO1, tUser; uniform float uDay, uLamp, fDay, fLamp, fO0, fO1; uniform vec3 uTint, uO0, uO1, uUser; varying vec2 vUv;
        vec3 lm(sampler2D t, vec2 uv, float full){ return pow(texture2D(t, uv).rgb, vec3(3.2)) * full; }
        void main(){ vec2 uv = vec2(vUv.x, 1.0 - vUv.y);
          gl_FragColor = vec4(lm(tDay, uv, fDay) * uDay + lm(tLamp, uv, fLamp) * uTint * uLamp + lm(tO0, uv, fO0) * uO0 + lm(tO1, uv, fO1) * uO1
            + max(texture2D(tUser, vUv).rgb, 0.0) * uUser, 1.0); }`,
      depthTest: false, depthWrite: false, toneMapped: false,
    }));
    this.sc.add(this.quad);
  }
  update() {
    const u = (this.quad.material as THREE.ShaderMaterial).uniforms;
    const L = lit();
    u.uDay.value = L.day * tune.dayGain;
    u.uLamp.value = L.lamp * tune.lampGain;
    // the same gain as the unit's own fixtures: both passes are in the same units, so neither is flattered
    const o = oasisTint(oasis.kelvin).multiplyScalar(L.oasis * tune.lampGain);
    u.uO0.value.copy(o).multiplyScalar(this.extra[0] && !oasis.own ? 1 : 0);
    u.uO1.value.copy(o).multiplyScalar(this.extra[1] && oasis.kits > 1 && !oasis.own ? 1 : 0);
    if (this.user) u.tUser.value = this.user;
    u.uUser.value.copy(o).multiplyScalar(this.user && oasis.own ? 1 : 0);
    const prev = renderer.getRenderTarget();
    renderer.setRenderTarget(this.rt);
    renderer.render(this.sc, this.cam);
    renderer.setRenderTarget(prev);
  }
}
const mixes: LightMix[] = [];

// ------------------------------------------------------------------ outdoors
// the courtyard as the video shows it, modelled apart and seen from the windows (pipeline/units/u242_outside.py)
const sky = new THREE.Mesh(new THREE.SphereGeometry(19, 64, 32), new THREE.MeshBasicMaterial({ side: THREE.BackSide }));
function buildOutdoors() {
  const t = tl.load(BASE + 'outside.jpg', () => applyLight());
  t.colorSpace = THREE.SRGBColorSpace;
  t.repeat.x = 2;   // the picture is the northern half of the sphere
  t.offset.x = -1;
  (sky.material as THREE.MeshBasicMaterial).map = t;
  sky.scale.x = -1;
  sky.position.set(110 * IN, 62 * IN, -10 * IN);
  scene.add(sky);
}

// ------------------------------------------------------------------ dollhouse section caps + room labels
const caps = new THREE.Group();
function buildCaps() {
  const mat = new THREE.MeshBasicMaterial({ color: 0x24262a });
  caps.clear();
  for (const w of wallRects) {
    if (w.z0 * IN > CUT || w.z1 * IN < CUT) continue;
    const g = new THREE.Mesh(new THREE.PlaneGeometry((w.u1 - w.u0) * IN, (w.v1 - w.v0) * IN), mat);
    g.rotation.x = -Math.PI / 2;
    g.position.set(((w.u0 + w.u1) / 2) * IN, CUT - 0.004, ((w.v0 + w.v1) / 2) * IN);
    caps.add(g);
  }
  // from outside, the unit is a plain dark block
  const LOW = -9 * IN;   // under the floor slab
  const side = (u0: number, v0: number, u1: number, v1: number) => {
    const g = new THREE.Mesh(new THREE.PlaneGeometry(Math.hypot(u1 - u0, v1 - v0) * IN, CUT - LOW), mat);
    g.position.set(((u0 + u1) / 2) * IN, (CUT + LOW) / 2, ((v0 + v1) / 2) * IN);
    g.rotation.y = Math.atan2(-(v1 - v0), u1 - u0);
    caps.add(g);
  };
  const u0 = Math.min(...wallRects.map((w) => w.u0)) - 0.5, u1 = Math.max(...wallRects.map((w) => w.u1)) + 0.5;
  const v0 = Math.min(...wallRects.map((w) => w.v0)) - 0.5, v1 = Math.max(...wallRects.map((w) => w.v1)) + 0.5;
  side(u0, v1, u1, v1); side(u1, v1, u1, v0); side(u1, v0, u0, v0); side(u0, v0, u0, v1);
  // the entry's wall is set back from the kitchen's: the gap is filled up to the cut
  const gap = new THREE.Mesh(new THREE.PlaneGeometry((u1 - 98.5) * IN, (v1 - 349) * IN), mat);
  gap.rotation.x = -Math.PI / 2;
  gap.position.set(((98.5 + u1) / 2) * IN, CUT - 0.004, ((349 + v1) / 2) * IN);
  caps.add(gap);
  caps.visible = mode === 'dollhouse';
  scene.add(caps);
}
const roomLabels: { el: HTMLElement; pos: THREE.Vector3 }[] = [];
function buildRoomLabels() {
  // the sizes the floor plan gives; the other rooms are only named
  const given: Record<string, string> = { Living: `11' 8" × 16' 10"`, Bedroom: `10' 8" × 13' 1"` };
  const seen = new Set<string>();
  for (const [key, r] of Object.entries(plan.rooms)) {
    const name = key.split('#')[0];
    if (seen.has(name) || /^(hall|hall closet|entry)$/i.test(name)) continue;
    seen.add(name);
    const el = document.createElement('div');
    el.className = 'room';
    el.innerHTML = `<b>${name}</b><span>${given[name] ?? ''}</span>`;
    $('#labels').appendChild(el);
    const at = ({ Living: [70, 186], Bath: [243, 300], Kitchen: [48, 290] } as Record<string, number[]>)[name] ?? [(r[0] + r[1]) / 2, (r[2] + r[3]) / 2];
    roomLabels.push({ el, pos: new THREE.Vector3(at[0] * IN, 0.05, at[1] * IN) });
  }
}

// ------------------------------------------------------------------ reflection probes (one per room)
const probes = new Map<string, THREE.Texture>();
const pmrem = new THREE.PMREMGenerator(renderer);
const cubeRT = new THREE.WebGLCubeRenderTarget(SMALL ? 128 : 256, { type: THREE.HalfFloatType });
const cubeCam = new THREE.CubeCamera(0.05, 400, cubeRT);
const mirrors: Reflector[] = [];
function captureProbes() {
  const prevClip = renderer.clippingPlanes;
  renderer.clippingPlanes = [];
  const capsVis = caps.visible;
  caps.visible = false;
  scene.environment = null;
  // reflectors re-target the renderer mid-draw, which would corrupt a cube face
  const reflVis = floorRefl.visible;
  floorRefl.visible = false;
  for (const mr of mirrors) mr.visible = false;
  const strength = reflUniforms.uReflStrength.value;
  reflUniforms.uReflStrength.value = 0;
  for (const [name, r] of Object.entries(plan.rooms)) {
    cubeCam.position.set(((r[0] + r[1]) / 2) * IN, 1.45, ((r[2] + r[3]) / 2) * IN);
    cubeCam.update(renderer, scene);
    probes.get(name)?.dispose();
    probes.set(name, pmrem.fromCubemap(cubeRT.texture).texture);
  }
  const here = mode === 'walk' ? walkRoom() : mainRoom;
  scene.environment = probes.get(here) ?? probes.get(mainRoom) ?? null;
  floorRefl.visible = reflVis;
  for (const mr of mirrors) mr.visible = true;
  reflUniforms.uReflStrength.value = strength;
  renderer.clippingPlanes = prevClip;
  caps.visible = capsVis;
}

let probeTimer = 0;
function applyLight() {
  const L = lit();
  for (const mx of mixes) mx.update();
  const warm = oasisTint(oasis.kelvin).multiplyScalar(0.14 * L.oasis);
  for (const e of emitters) {
    if (e.gain > 2) e.mat.color.copy(e.base).multiplyScalar(0.05 + e.gain * L.lamp);
    else {   // a shade that is off still takes the room's light
      const g = 0.45 * L.day + e.gain * L.lamp;
      e.mat.color.setRGB(e.base.r * (g + warm.x), e.base.g * (g + warm.y), e.base.b * (g + warm.z));
    }
  }
  const glow = oasisTint(oasis.kelvin);
  for (const l of lenses) {   // a lit lens is thousands of times brighter than the wall it lights: it simply clips to its colour
    const k = l.kit < oasis.kits && !oasis.own ? L.oasis : 0;
    l.mat.color.setRGB(0.5 + glow.x * 14 * k, 0.5 + glow.y * 14 * k, 0.5 + glow.z * 14 * k);
  }
  ownLens.color.setRGB(0.5 + glow.x * 14 * L.oasis, 0.5 + glow.y * 14 * L.oasis, 0.5 + glow.z * 14 * L.oasis);
  ownBall.emissive.setRGB(glow.x, glow.y, glow.z).multiplyScalar(0.1 * L.oasis);
  for (const o of placed) o.visible = withLights && !(oasis.on && oasis.own);
  for (const a of ambients) a.obj.visible = oasis.on && oasis.own;
  for (const o of outsides) o.mat.color.copy(o.base).multiplyScalar(0.03 + 1.6 * L.day);
  const d = L.day;
  (sky.material as THREE.MeshBasicMaterial).color.setRGB(0.012 + 1.5 * d, 0.014 + 1.5 * d, 0.022 + 1.5 * d);   // moonlit when the day is off
  renderer.toneMappingExposure = light.exposure * tune.exposure;
  clearTimeout(probeTimer);
  probeTimer = window.setTimeout(captureProbes, probes.size ? 120 : 0);
}

// ------------------------------------------------------------------ load
let mainRoom = 'Living';

/** A real planar reflection in front of each mirror the unit lists (the two largest; each one redraws the scene). */
function buildMirrors() {
  const list = plan.mirrors ?? [];
  for (const [u0, u1, v0, v1, z0, z1] of [...list].sort((a, b) => (b[5] - b[4]) * (b[1] - b[0] + b[3] - b[2]) - (a[5] - a[4]) * (a[1] - a[0] + a[3] - a[2])).slice(0, 2)) {
    const alongV = v1 - v0 > u1 - u0, cu = (u0 + u1) / 2, cv = (v0 + v1) / 2;
    // it faces the side whose room is nearer: on a partition, the far side is another room
    const ahead = (d: number) => roomAt(cu + (alongV ? d : 0), cv + (alongV ? 0 : d));
    const near = [1, 2, 4, 8].find((d) => ahead(d) || ahead(-d)) ?? 8, sign = ahead(near) ? 1 : -1;
    const mr = new Reflector(new THREE.PlaneGeometry((alongV ? v1 - v0 : u1 - u0) * IN, (z1 - z0) * IN), { textureWidth: SMALL ? 512 : 1024, textureHeight: SMALL ? 512 : 1024, color: 0xb8bcbc, clipBias: 0.003 });
    mr.rotation.y = alongV ? (sign * Math.PI) / 2 : sign > 0 ? 0 : Math.PI;
    mr.position.set((alongV ? (sign > 0 ? u1 : u0) + sign * 0.15 : cu) * IN, ((z0 + z1) / 2) * IN, (alongV ? cv : (sign > 0 ? v1 : v0) + sign * 0.15) * IN);
    scene.add(mr);
    mirrors.push(mr);
  }
}

async function load() {
  const status = $('#loading span');
  await loadPlan(BASE);
  Object.assign(tune, plan.tune ?? {});
  Object.assign(bounds, plan.bounds ?? {
    u0: Math.min(...wallRects.map((w) => w.u0)) - 6, u1: Math.max(...wallRects.map((w) => w.u1)) + 6,
    v0: Math.min(...wallRects.map((w) => w.v0)) - 6, v1: Math.max(...wallRects.map((w) => w.v1)) + 6,
  });
  bounds.cu = (bounds.u0 + bounds.u1) / 2;
  bounds.cv = (bounds.v0 + bounds.v1) / 2;
  CUT = clip.constant = Math.min(87, plan.ceiling - 20) * IN;
  floorRefl.position.set(bounds.cu * IN, 0, bounds.cv * IN);
  mainRoom = 'Living';
  [walk.u, walk.v] = plan.start!;
  look.yaw = walk.yaw = plan.start![2] ?? 0;
  // the model and its lightmaps download together: one bar over all of them, counted in files
  const got = new Map<string, [number, number]>();
  let files = 1;
  const progress = (url: string) => (e: ProgressEvent | null) => {
    if (e) got.set(url, [e.loaded, e.lengthComputable ? e.total : 0]);
    let done = 0;
    for (const [l, t] of got.values()) done += t ? Math.min(1, l / t) : 0;
    $('#bar i').style.width = Math.min(100, (100 * done) / files) + '%';
  };
  const dir = SMALL ? 'small/' : 'large/';
  const lm = async (n: string) => {
    const t = await tl.loadAsync(`${BASE}${dir}lm_${n}.webp`);
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = false;
    t.userData.full = plan.full![n];
    got.set(n, [1, 1]);
    progress('')(null);
    return t;
  };
  status.textContent = 'Loading baked lighting…';
  const groups = Object.keys(plan.lightmaps ?? { A: 0, B: 0 });
  const passes = ['day', 'lamp', ...(plan.oasis?.kits ?? []).slice(0, 2).map((k) => 'oasis' + k)], np = passes.length;
  files = 1 + groups.length * np;
  const [gltf, ...maps] = await Promise.all([new GLTFLoader().loadAsync(BASE + 'model.glb', progress('model')), ...groups.flatMap((g) => passes.map((p) => lm(g + '_' + p)))]);
  const mixOf = new Map(groups.map((g, i) => [g, new LightMix(maps[np * i], maps[np * i + 1], maps.slice(np * i + 2, np * (i + 1)))]));
  mixes.push(...mixOf.values());
  status.textContent = 'Building scene…';
  $('#bar i').style.width = '100%';

  const cache = new Map<string, THREE.Material>();
  const doorOf = (i: number, maps: THREE.Texture[]) => {
    const m = plan.moves![i];
    const d = doors.get(i) ?? { roots: [], pivot: new THREE.Vector3(m[0], m[1], m[2]), turn: m[3], slide: new THREE.Vector3(m[4], m[5], m[6]), t: m[7], goal: m[7], mats: [], maps };
    doors.set(i, d);
    return d;
  };
  gltf.scene.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    let root: THREE.Object3D = mesh;
    while (root.parent && root.parent !== gltf.scene) root = root.parent;
    const group = root.name;
    const name = (mesh.material as THREE.Material).name;
    const gm = /^GM_(\d+)_/.exec(group);   // a sliding door's glass, which moves with its frame
    if (gm && plan.moves?.[+gm[1]]) { const d = doorOf(+gm[1], []); if (!d.roots.includes(root)) d.roots.push(root); }
    const key = group + '/' + name;
    let mat = cache.get(key);
    if (!mat) {
      mat = material(name);
      mat.name = name;
      // lightmapped groups are named LM_<letter>
      const mix = mixOf.get(group.startsWith('LM_') ? group[3] : '');
      if (mix && mat instanceof THREE.MeshStandardMaterial) {
        mesh.userData.mix = mix;
        mesh.userData.lm = group[3];
        metered.push(mesh);
        mat.lightMap = mix.rt.texture;
        mat.lightMapIntensity = Math.PI;
        bakedOnly(mat);
        const m = group.startsWith('LM_M_') ? plan.moves?.[+group.slice(5)] : null;
        if (m) {
          const d = doorOf(+group.slice(5), [mix.rt.texture, (mixOf.get('O') ?? mix).rt.texture]);
          if (!d.maps.length) d.maps = [mix.rt.texture, (mixOf.get('O') ?? mix).rt.texture];
          if (!d.roots.includes(root)) d.roots.push(root);
          d.mats.push(mat);
        }
      } else if (kind(name) === 'plant' || kind(name) === 'fabric') liveLit(mat as THREE.MeshStandardMaterial);   // and seams too fine for the lightmap
      const k = kind(name);
      if (k === 'emit_warm') { mat.transparent = true; mesh.renderOrder = 6; }   // a bulb shines through its smoked glass
      if (k === 'emit_warm' || k === 'emit_cool' || k === 'emit_shade') {
        emitters.push({ mat: mat as THREE.MeshBasicMaterial, base: (mat as THREE.MeshBasicMaterial).color.clone(), gain: k === 'emit_shade' ? 1.4 : 7 });
      } else if (k === 'emit_oasis') {
        lenses.push({ mat: mat as THREE.MeshBasicMaterial, kit: Math.max(0, (plan.oasis?.kits ?? []).indexOf(group.split('_lens_')[1]?.[0])) });
      } else if (k === 'outside') {
        outsides.push({ mat: mat as THREE.MeshBasicMaterial, base: (mat as THREE.MeshBasicMaterial).color.clone() });
      }
      mat.clippingPlanes = null;
      cache.set(key, mat);
    }
    mesh.material = mat;
    if (kind(name) === 'emit_oasis' || name === 'plastic.f4f4f2') placed.push(mesh);   // the Ambients on the list: their light is baked, they are not
    if (kind(name) === 'mirror') mesh.visible = false;
    if (/glass$/.test(kind(name)) && kind(name) !== 'black_glass') mesh.renderOrder = 5;
  });
  scene.add((model = gltf.scene));
  doors.forEach(poseDoor);
  for (const [u, v, z, deg] of plan.oasis?.lamps ?? []) {
    const c = new THREE.Vector3(u * IN, z * IN, v * IN).addScaledVector(facing((deg * Math.PI) / 180), -(LENS_AT + 0.12 * IN));
    const s = new THREE.Mesh(shadeGeo, shadeMat);
    s.position.set(c.x, c.y - BALL_Z, c.z);
    scene.add(s);
    placed.push(s);
  }

  buildMirrors();
  setupTv();
  scene.add(floorRefl);
  buildOutdoors();
  buildCaps();
  buildRoomLabels();
  mixOf.get('O') && (mixOf.get('O')!.key = 'M');
  for (const [k, m] of mixOf) m.key ??= k;
  setupList();
  setupOasis();
  setupPlaces();
  applyLight();
  captureProbes();
  THREE.DefaultLoadingManager.onLoad = () => applyLight(); // re-capture reflections once every texture is in
  $('#loading').remove();
  setMode('walk');
  renderer.setAnimationLoop(frame);
  if (DEBUG) Object.assign(window, { app: { scene, renderer, walk, look, light, applyLight, setMode, goTo, doors, orbitCam, orbit, frame, tune, oasis, setOasis, meter, walkCam, syncOasis, setOwn, ambients, mixes, rollTv, get tracer() { return tracer; } } });
}

// ------------------------------------------------------------------ Oasis mode
const before = { ...light };
function setOasis(on: boolean) {
  if (on === oasis.on) return;
  if (on) Object.assign(before, light);
  oasis.on = on;
  // night, by lamps this small, is far dimmer than the unit's ceiling lights: the exposure opens up as eyes do
  light.exposure = on ? 3.2 : before.exposure;
  $<HTMLInputElement>('#l-exposure').value = String(light.exposure);
  document.body.classList.toggle('oasis', on);
  if (on) { openSheet('light'); if (!withLights) { lent = true; showLights(true); } }
  else {
    if (lent) { lent = false; showLights(false); }
    if (!SMALL) openSheet('list');
  }
  $('#toggle-oasis').classList.toggle('on', on);
  syncOasis();
}
function syncOasis() {
  const n = oasis.own ? ambients.length : PACK.n;
  if (oasis.scene >= 0) Object.assign(oasis, { kelvin: OASIS_SCENES[oasis.scene].kelvin, level: sceneLevel(oasis.scene) });
  document.querySelectorAll<HTMLElement>('#o-kits button').forEach((b) => b.classList.toggle('on', oasis.own ? b.dataset.k === 'own' : +b.dataset.k! === oasis.kits));
  $('#o-own').hidden = !oasis.own;
  document.querySelectorAll<HTMLElement>('#o-tones button').forEach((b, i) => {
    b.classList.toggle('on', i === oasis.scene);
    b.lastElementChild!.textContent = `${OASIS_SCENES[i].kelvin <= 1000 ? '0% blue' : OASIS_SCENES[i].kelvin + ' K'} · ${Math.round(sceneLevel(i) * 100)}%`;
  });
  $('#o-meta').textContent = `${n * (plan.oasis?.lumens ?? 500)} lm · ${n * 7} W · ${oasis.own ? packs(n) : `${PACK.n}-pack $${PACK.usd}`}`;
  $('#o-kelvin').textContent = oasis.kelvin <= 1000 ? 'Pure red' : oasis.kelvin + ' K';
  $('#o-level').textContent = Math.round(oasis.level * 100) + '%';
  $<HTMLInputElement>('#l-kelvin').value = String(oasis.kelvin);
  $<HTMLInputElement>('#l-level').value = String(oasis.level);
  applyLight();
}
function setupOasis() {
  if (!plan.oasis) return;
  const b = $('#toggle-oasis');
  b.hidden = false;
  b.onclick = () => setOasis(!oasis.on);
  $('#o-kits').innerHTML = `<button data-k="1"><b>${PACK.n} Ambients</b><span>As on your list</span></button><button data-k="own"><b>Your own</b><span>Place them yourself</span></button>`;
  document.querySelectorAll<HTMLElement>('#o-kits button').forEach((k) => (k.onclick = () => {
    if (k.dataset.k !== 'own') oasis.kits = +k.dataset.k!;
    setOwn(k.dataset.k === 'own');
  }));
  $('#o-add').onclick = () => {   // it appears on what the visitor is looking at, ready to be dragged
    const a = addAmbient(walkCam.position.x, 0, walkCam.position.z, walk.yaw, false);
    settle(a, { clientX: canvas.clientWidth / 2, clientY: canvas.clientHeight * 0.62 });
    tracer!.add(a.lamp);
    choose(a);
    saveAmbients();
  };
  $('#o-reset').onclick = startFromPlan;
  $('#o-none').onclick = () => { for (const a of [...ambients]) dropAmbient(a); };
  $('#o-tones').innerHTML = OASIS_SCENES.map((s) => `<button><b>${s.name}</b><span></span></button>`).join('');
  document.querySelectorAll<HTMLElement>('#o-tones button').forEach((k, i) => (k.onclick = () => { oasis.scene = i; syncOasis(); }));
  $<HTMLInputElement>('#l-kelvin').oninput = (e) => { oasis.scene = -1; oasis.kelvin = +(e.target as HTMLInputElement).value; syncOasis(); };
  $<HTMLInputElement>('#l-level').oninput = (e) => { oasis.scene = -1; oasis.level = +(e.target as HTMLInputElement).value; syncOasis(); };
  const cmp = $('#o-compare'), hold = (v: boolean) => { if (oasis.compare !== v) { oasis.compare = v; cmp.classList.toggle('on', v); applyLight(); } };
  cmp.onpointerdown = () => hold(true);
  for (const ev of ['pointerup', 'pointerleave', 'pointercancel'] as const) cmp.addEventListener(ev, () => hold(false));
  if (QUERY.has('oasis')) setOasis(true);
}

/** Illuminance, in lux, of the artificial light on the surface at the centre of the view: read straight from the
 *  baked passes, which are in real units (a texel x pi x lumens per watt). */
const probe = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true })!;
function texel(t: THREE.Texture, uv: THREE.Vector2) {
  const im = t.image as HTMLImageElement;
  const x = Math.min(im.width - 1, Math.max(0, Math.floor(uv.x * im.width))), y = Math.min(im.height - 1, Math.max(0, Math.floor(uv.y * im.height)));
  probe.drawImage(im, x, y, 1, 1, 0, 0, 1, 1);
  const c = probe.getImageData(0, 0, 1, 1).data, lin = (v: number) => Math.pow(v / 255, 3.2) * t.userData.full;
  return lin(c[0]) * LUMA.x + lin(c[1]) * LUMA.y + lin(c[2]) * LUMA.z;
}
const meterRay = new THREE.Raycaster();
function meter(cam: THREE.Camera) {
  meterRay.setFromCamera(new THREE.Vector2(0, 0), cam);
  const hit = meterRay.intersectObjects(metered, false).find((h) => h.uv1);
  if (!hit || !plan.oasis) return null;
  const mix = hit.object.userData.mix as LightMix, uv = hit.uv1!;
  const tint = oasisTint(oasis.kelvin).dot(LUMA);   // 1 down to 2000 K, less in red
  const w = oasis.compare
    ? texel(mix.lamp, uv)
    : (oasis.own ? tracer?.read(mix.key!, uv) ?? 0 : mix.extra.slice(0, oasis.kits).reduce((s, t) => s + texel(t, uv), 0)) * oasis.level * Math.min(1, tint);
  return w * plan.oasis.lux;
}
const LEVELS: [number, string][] = [[3, 'near dark'], [12, 'night-light'], [40, 'low, cosy'], [120, 'a living room in the evening'], [400, 'bright'], [1e9, 'right in the pool by the lamp']];
let meterAt = 0;
function showMeter(cam: THREE.Camera, now: number) {
  if (!oasis.on || now - meterAt < 300) return;
  meterAt = now;
  const lux = mode === 'walk' ? meter(cam) : null;
  $('#o-lux').textContent = lux === null ? '—' : `${lux < 10 ? lux.toFixed(1) : Math.round(lux)} lux`;
  $('#o-lux-word').textContent = lux === null ? '' : LEVELS.find((l) => lux < l[0])![1];
}

// ------------------------------------------------------------------ the visitor's own Ambients
// Each stands on whatever it is dropped on and turns its lens to the nearest wall; its light is traced live (trace.ts).
const BALL = 1.95 * IN, BALL_Z = 1.55 * IN, LENS_AT = 1.115 * IN;   // the ball's radius, its centre above the base, centre to lens
type Ambient = { x: number; y: number; z: number; yaw: number; obj: THREE.Group; lamp: Lamp };
const ambients: Ambient[] = [];
const placed: THREE.Object3D[] = [];   // the baked Ambients' balls and lenses, hidden while the visitor's own are shown
const ownLens = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
const ownBall = new THREE.MeshStandardMaterial({ color: 0xf4f4f2, roughness: 0.35 });
const ballGeo = new THREE.SphereGeometry(BALL, 28, 18, 0, Math.PI * 2, Math.acos(LENS_AT / BALL)).rotateX(Math.PI / 4).translate(0, BALL_Z, 0);
const lensGeo = new THREE.CircleGeometry(1.52 * IN, 28).translate(0, 0, LENS_AT).rotateX(-Math.PI / 4).translate(0, BALL_Z, 0);
// the soft shadow where a lamp stands: drawn live, so it goes when the lamp does
const shadeGeo = new THREE.CircleGeometry(BALL * 1.9, 32).rotateX(-Math.PI / 2).translate(0, 0.0012, 0);
const shadeMat = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
{
  const c = Object.assign(document.createElement('canvas'), { width: 64, height: 64 }), g = c.getContext('2d')!;
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  for (const [at, a] of [[0, 0.5], [0.4, 0.42], [0.62, 0.16], [1, 0]]) r.addColorStop(at, `rgba(0,0,0,${a})`);
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  shadeMat.map = new THREE.CanvasTexture(c);
}
const ring = new THREE.Mesh(new THREE.RingGeometry(BALL * 1.25, BALL * 1.5, 40).rotateX(-Math.PI / 2).translate(0, 0.004, 0), new THREE.MeshBasicMaterial({ color: 0xffb45c, depthTest: false, transparent: true }));
ring.renderOrder = 20;
// the pool a lamp throws on its wall while it is being dragged; the full light is traced when it is let go
const torch = new THREE.SpotLight(0xffffff, 0, 0, 1.3, 0.6, 2);
scene.add(torch, torch.target);
let tracer: Tracer | null = null;
let held: Ambient | null = null, chosen: Ambient | null = null, aimAt: { clientX: number; clientY: number } | null = null;
const STORE = 'apartment.oasis.' + BASE;
const TEX_MEAN: Record<string, number[]> = { floor_wood: [200, 184, 160], wall_tile: [249, 249, 247], stone_tile: [231, 232, 236], ceiling_tile: [244, 245, 240], cabinet_wood: [226, 217, 201] };   // as the kit's
const facing = (yaw: number) => new THREE.Vector3(Math.sin(yaw) * Math.SQRT1_2, Math.SQRT1_2, Math.cos(yaw) * Math.SQRT1_2);
const lampOf = (a: { x: number; y: number; z: number; yaw: number }): Lamp => {
  const n = facing(a.yaw);
  return { pos: new THREE.Vector3(a.x, a.y + BALL_Z, a.z).addScaledVector(n, LENS_AT + 0.12 * IN), normal: n };
};
function seat(a: Ambient) {
  a.obj.position.set(a.x, a.y, a.z);
  a.obj.rotation.y = a.yaw;
  a.lamp = lampOf(a);
  if (a === chosen) ring.position.copy(a.obj.position);
}
function addAmbient(x: number, y: number, z: number, yaw: number, trace = true) {
  const obj = new THREE.Group().add(new THREE.Mesh(ballGeo, ownBall), new THREE.Mesh(lensGeo, ownLens), new THREE.Mesh(shadeGeo, shadeMat));
  const a: Ambient = { x, y, z, yaw, obj, lamp: lampOf({ x, y, z, yaw }) };
  scene.add(obj);
  ambients.push(a);
  seat(a);
  if (trace) tracer?.add(a.lamp);
  return a;
}
function dropAmbient(a: Ambient) {
  tracer?.remove(a.lamp);
  scene.remove(a.obj);
  ambients.splice(ambients.indexOf(a), 1);
  if (chosen === a) choose(null);
  saveAmbients();
}
function choose(a: Ambient | null) {
  chosen = a;
  ring.removeFromParent();
  if (a) { scene.add(ring); ring.position.copy(a.obj.position); }
}
function saveAmbients() {
  try { localStorage.setItem(STORE, JSON.stringify(ambients.map((a) => [a.x, a.y, a.z, a.yaw]))); } catch { /* private window */ }
  syncOasis();
}
/** The cheapest packs Oasis sells that make up n Ambients (1, 2, 4 and 8; heyoasis.com, 1 Jan 2027). */
function packs(n: number) {
  const best: { usd: number; of: number[] }[] = [{ usd: 0, of: [] }];
  for (let i = 1; i <= n; i++) best[i] = [[1, 49], [2, 90], [4, 160], [8, 300]].filter(([k]) => k <= i).map(([k, usd]) => ({ usd: best[i - k].usd + usd, of: [...best[i - k].of, k] })).sort((a, b) => a.usd - b.usd)[0];
  const count = new Map<number, number>();
  for (const k of best[n].of) count.set(k, (count.get(k) ?? 0) + 1);
  return n ? [...count].sort((a, b) => b[0] - a[0]).map(([k, c]) => (c > 1 ? c + ' × ' : '') + (k > 1 ? k + '-pack' : 'single')).join(' + ') + ' $' + best[n].usd : 'none yet';
}
/** Turns the visitor's own layout on: the tracer is made on first use, and the layout starts as the unit's own. */
function setOwn(on: boolean) {
  oasis.own = on;
  if (on && !tracer && plan.oasis) {
    const keys = [...new Set(mixes.map((m) => m.key!))];
    tracer = new Tracer(renderer, scene, keys.map((key) => ({ key, size: Math.min(1024, mixes.find((m) => m.key === key)!.rt.width), meshes: metered.filter((m) => m.userData.lm === key) })),
      plan.oasis.lumens / (plan.oasis.lux / Math.PI), (m) => {
        const mat = m.material as THREE.MeshStandardMaterial, mean = TEX_MEAN[kind(mat.name)];   // a textured surface reflects its texture's mean
        return mean ? new THREE.Color().setRGB(mean[0] / 255, mean[1] / 255, mean[2] / 255, THREE.SRGBColorSpace).multiply(mat.color) : mat.color;
      });
    for (const m of mixes) m.user = tracer.targets.get(m.key!)!.texture;
    let saved: number[][] | null = null;
    try { saved = JSON.parse(localStorage.getItem(STORE) ?? 'null'); } catch { /* private window */ }
    if (saved) for (const [x, y, z, yaw] of saved) addAmbient(x, y, z, yaw);
    else startFromPlan();
  }
  if (!on) choose(null);
  syncOasis();
}
function startFromPlan() {
  for (const a of [...ambients]) dropAmbient(a);
  for (const [u, v, z, deg] of plan.oasis?.lamps ?? []) {   // the plan gives each lens; the base is back down the lens's line
    const yaw = (deg * Math.PI) / 180, c = new THREE.Vector3(u * IN, z * IN, v * IN).addScaledVector(facing(yaw), -(LENS_AT + 0.12 * IN));
    addAmbient(c.x, c.y - BALL_Z, c.z, yaw);
  }
  saveAmbients();
}
/** The ray under the pointer, begun below the cut when the dollhouse has its ceiling off. */
function pointerRay(e: { clientX: number; clientY: number }) {
  const r = canvas.getBoundingClientRect(), cam = mode === 'walk' ? walkCam : orbitCam;
  const dir = new THREE.Vector3(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1, 0.5).unproject(cam).sub(cam.position).normalize();
  const from = cam.position.clone();
  if (mode !== 'walk' && from.y > CUT && dir.y < 0) from.addScaledVector(dir, (CUT - 0.02 - from.y) / dir.y);
  return { from, dir };
}
function ambientAt(e: { clientX: number; clientY: number }) {
  const { from, dir } = pointerRay(e), wall = tracer?.ray(from, dir)?.dist ?? 1e9;
  let best: Ambient | null = null, near = wall + 0.05;
  for (const a of ambients) {
    const c = new THREE.Vector3(a.x, a.y + BALL_Z, a.z).sub(from), along = c.dot(dir);
    if (along > 0 && along < near && c.lengthSq() - along * along < (BALL * 1.5) ** 2) { best = a; near = along; }
  }
  return best;
}
/** Stands the lamp where the pointer is: on the surface there, or at the foot of the wall there, facing the nearest wall. */
function settle(a: Ambient, e: { clientX: number; clientY: number }) {
  const { from, dir } = pointerRay(e), hit = tracer!.ray(from, dir);
  if (!hit || hit.normal.y < -0.6) return;
  let base = hit.pos, yaw = a.yaw;
  if (hit.normal.y < 0.6) {
    const under = tracer!.ray(hit.pos.clone().addScaledVector(hit.normal, 6.5 * IN), new THREE.Vector3(0, -1, 0));
    if (!under) return;
    base = under.pos;
    yaw = Math.atan2(-hit.normal.x, -hit.normal.z);
  } else {
    let wall: ReturnType<Tracer['ray']> = null;
    for (let k = 0; k < 8; k++) {
      const h = tracer!.ray(base.clone().setY(base.y + BALL_Z), new THREE.Vector3(Math.sin((k * Math.PI) / 4), 0, Math.cos((k * Math.PI) / 4)));
      if (h && Math.abs(h.normal.y) < 0.3 && h.dist < 1 && (!wall || h.dist < wall.dist)) wall = h;
    }
    if (wall) {
      yaw = Math.atan2(-wall.normal.x, -wall.normal.z);
      // straight out from the wall it is 6.5 inches clear, as Oasis shows them
      const gap = wall.pos.clone().sub(base).setY(0).dot(wall.normal.clone().negate());
      if (gap < 6.5 * IN) base = base.clone().addScaledVector(wall.normal, 6.5 * IN - gap);
    }
  }
  Object.assign(a, { x: base.x, y: base.y, z: base.z, yaw });
  seat(a);
}
function stepAmbients() {
  if (held && aimAt) { settle(held, aimAt); aimAt = null; }
  torch.intensity = held && plan.oasis ? (plan.oasis.lumens / plan.oasis.lux) * tune.lampGain * oasis.level : 0;
  if (held) {
    torch.color.setRGB(...oasisTint(oasis.kelvin).toArray());
    torch.position.copy(held.lamp.pos);
    torch.target.position.copy(held.lamp.pos).add(held.lamp.normal);
  }
  if (!tracer || !oasis.on || !oasis.own || !tracer.busy) return;
  tracer.step(16);
  for (const m of mixes) m.update();
  if (!tracer.busy) captureProbes();   // plants and metal see the finished light
  $('#o-trace').textContent = tracer.busy ? `Tracing the light… ${Math.round(tracer.progress * 100)}%` : '';
}
canvas.addEventListener('pointerdown', (e) => {
  if (!oasis.on || !oasis.own || !tracer || e.button !== 0) return;
  const a = ambientAt(e);
  choose(a);
  if (!a) return;
  held = a;
  tracer.remove(a.lamp);
  orbit.enabled = false;
  canvas.setPointerCapture(e.pointerId);
  e.stopImmediatePropagation();
}, true);
canvas.addEventListener('pointermove', (e) => {
  if (held) { aimAt = { clientX: e.clientX, clientY: e.clientY }; e.stopImmediatePropagation(); }
  else if (oasis.on && oasis.own && tracer && !e.buttons) canvas.style.cursor = ambientAt(e) ? 'grab' : '';
}, true);
for (const ev of ['pointerup', 'pointercancel']) canvas.addEventListener(ev, () => {
  if (!held) return;
  tracer!.add(held.lamp);
  held = null;
  orbit.enabled = mode === 'dollhouse';
  saveAmbients();
}, true);
window.addEventListener('keydown', (e) => {
  if (!chosen || !oasis.own || (e.target as HTMLElement).closest('input,textarea,select')) return;
  if (e.key === 'Backspace' || e.key === 'Delete') dropAmbient(chosen);
  else if (e.key.toLowerCase() === 'r') {
    tracer?.remove(chosen.lamp);
    chosen.yaw += Math.PI / 4;
    seat(chosen);
    tracer?.add(chosen.lamp);
    saveAmbients();
  }
});

// ------------------------------------------------------------------ walking
const walk = { u: 0, v: 0, yaw: 0, pitch: -0.06, eye: 63 };
const keys = new Set<string>();
let glide: { u: number; v: number }[] = [];   // the corners still ahead on the way to where the visitor pointed
let facingAt: { yaw: number; pitch: number } | null = null;   // where to look on arrival
const walkRoom = () => roomAt(walk.u, walk.v) ?? mainRoom;
// a found route is clear already, so a walk along it is not stopped by brushing a corner
const canStep = (u: number, v: number) => glide.length > 0 || walkable(u, v) || !walkable(walk.u, walk.v);

let dragLook = false;
const look = { yaw: walk.yaw, pitch: walk.pitch };
let finger = -1, last = [0, 0];
canvas.addEventListener('pointerdown', (e) => {
  if (mode !== 'walk' || e.button !== 0 || dragLook) return;
  dragLook = true;
  facingAt = null;
  finger = e.pointerId;
  last = [e.clientX, e.clientY];
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', (e) => {
  if (!dragLook || e.pointerId !== finger) return;
  const k = e.pointerType === 'touch' ? 0.0062 : 0.0045;
  look.yaw -= (e.clientX - last[0]) * k;
  look.pitch = THREE.MathUtils.clamp(look.pitch - (e.clientY - last[1]) * k, -1.2, 1.2);
  last = [e.clientX, e.clientY];
});
for (const ev of ['pointerup', 'pointercancel'] as const) canvas.addEventListener(ev, (e) => { if (e.pointerId === finger) dragLook = false; });
// a tap or click (not a drag): a door or the television moves; on a phone, a tap on the floor walks there
let pressed: [number, number, number] | null = null;
canvas.addEventListener('pointerdown', (e) => (pressed = e.button === 0 && e.isPrimary ? [e.clientX, e.clientY, performance.now()] : null));
function castAt(e: { clientX: number; clientY: number }) {
  const r = canvas.getBoundingClientRect(), ray = new THREE.Raycaster();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), mode === 'walk' ? walkCam : orbitCam);
  return ray.intersectObject(model, true).find((h) => h.object.visible && kind(((h.object as THREE.Mesh).material as THREE.Material).name) !== 'glass' && (mode === 'walk' || h.point.y < CUT));
}
canvas.addEventListener('pointerup', (e) => {
  if (!pressed || Math.hypot(e.clientX - pressed[0], e.clientY - pressed[1]) > 8 || performance.now() - pressed[2] > 500) return;
  const hit = castAt(e);
  if (!hit) return;
  let root: THREE.Object3D = hit.object;
  while (root.parent && root.parent !== model) root = root.parent;
  if (mode !== 'walk' || hit.distance < 160 * IN) {
    if (tv && tv.roots.includes(root)) return rollTv();
    for (const d of doors.values()) if (d.roots.includes(root)) { d.goal = d.goal > 0.5 ? 0 : 1; return; }
  }
  if (e.pointerType === 'touch' && mode === 'walk' && hit.point.y < 0.1) goTo(hit.point.x / IN, hit.point.z / IN);
});
canvas.addEventListener('dblclick', (e) => {
  const hit = mode === 'walk' ? castAt(e) : null;
  if (hit && hit.point.y < 0.1) goTo(hit.point.x / IN, hit.point.z / IN);
});
/** Walks to u,v round the furniture and through the doors, then looks the given way. */
function goTo(u: number, v: number, yaw?: number, pitch = -0.12) {
  if (mode !== 'walk') setMode('walk');
  const way = route(walk.u, walk.v, u, v);
  if (!way) return;
  glide = way.map(([a, b]) => ({ u: a, v: b }));
  facingAt = yaw === undefined ? null : { yaw, pitch };
}
window.addEventListener('keydown', (e) => {
  if ((e.target as HTMLElement).closest('input,textarea,select')) return;
  keys.add(e.key.toLowerCase());
  if (e.key.startsWith('Arrow') || e.key === ' ') e.preventDefault();
});
window.addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
window.addEventListener('blur', () => keys.clear());
// the thumb pad on a phone
const pad = { f: 0, s: 0 }, stick = $('#stick'), knob = $('#stick i');
const padTo = (e: PointerEvent) => {
  const r = stick.getBoundingClientRect(), R = r.width / 2, x = e.clientX - r.left - R, y = e.clientY - r.top - R, d = Math.hypot(x, y) || 1, k = Math.min(1, d / (R * 0.8));
  pad.s = (x / d) * k;
  pad.f = (-y / d) * k;
  knob.style.transform = `translate(${pad.s * R * 0.55}px, ${-pad.f * R * 0.55}px)`;
};
stick.addEventListener('pointerdown', (e) => { stick.setPointerCapture(e.pointerId); padTo(e); });
stick.addEventListener('pointermove', (e) => { if (stick.hasPointerCapture(e.pointerId)) padTo(e); });
for (const ev of ['pointerup', 'pointercancel'] as const) stick.addEventListener(ev, () => { pad.f = pad.s = 0; knob.style.transform = ''; });

const vel = { u: 0, v: 0 };
let stride = 0;
function stepWalk(dt: number) {
  const f = pad.f + (keys.has('w') || keys.has('arrowup') ? 1 : 0) - (keys.has('s') || keys.has('arrowdown') ? 1 : 0);
  const s = pad.s + (keys.has('d') ? 1 : 0) - (keys.has('a') ? 1 : 0);
  const turn = (keys.has('arrowleft') ? 1 : 0) - (keys.has('arrowright') ? 1 : 0);
  look.yaw += turn * dt * 1.8;
  if (facingAt && glide.length < 2) {   // turn the short way, over the last stretch of the walk
    const k = 1 - Math.exp(-dt * 3.2), d = ((facingAt.yaw - look.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    look.yaw += d * k;
    look.pitch += (facingAt.pitch - look.pitch) * k;
    if (!glide.length && Math.abs(d) < 0.01) facingAt = null;
  } else if (glide.length && !dragLook && facingAt) {   // otherwise look where one is going
    const to = Math.atan2(walk.u - glide[0].u, walk.v - glide[0].v), d = ((to - look.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    look.yaw += d * (1 - Math.exp(-dt * 2.6));
  }
  // the head eases toward where the drag points, so the view glides instead of jerking with every mouse sample
  const ease = 1 - Math.exp(-dt * 20);
  walk.yaw += (look.yaw - walk.yaw) * ease;
  walk.pitch += (look.pitch - walk.pitch) * ease;
  let tu = 0, tv = 0;
  if (f || s) {
    glide = [];
    facingAt = null;
    const sp = ((keys.has('shift') ? 110 : 58) * Math.min(1, Math.hypot(f, s))) / Math.hypot(f, s);
    const sin = Math.sin(walk.yaw), cos = Math.cos(walk.yaw);
    tu = (-sin * f + cos * s) * sp;
    tv = (-cos * f - sin * s) * sp;
  } else if (glide.length) {
    const gu = glide[0].u - walk.u, gv = glide[0].v - walk.v, dist = Math.hypot(gu, gv);
    if (dist < (glide.length > 1 ? 7 : 2)) glide.shift();
    else { const sp = glide.length > 1 ? 105 : Math.min(105, dist * 4); tu = (gu / dist) * sp; tv = (gv / dist) * sp; }
    for (const d of doors.values()) if (d !== tvDoor && Math.hypot(d.pivot.x / IN - walk.u, d.pivot.z / IN - walk.v) < 62 && onWay(d)) d.goal = 1;
  }
  // ease toward the wanted velocity so starts and stops have weight instead of snapping
  const k = 1 - Math.exp(-dt * (tu || tv ? 11 : 8));
  vel.u += (tu - vel.u) * k;
  vel.v += (tv - vel.v) * k;
  const du = vel.u * dt, dv = vel.v * dt;
  if (canStep(walk.u + du, walk.v)) walk.u += du; else { vel.u = 0; glide = []; }
  if (canStep(walk.u, walk.v + dv)) walk.v += dv; else { vel.v = 0; glide = []; }
  const speed = Math.hypot(vel.u, vel.v);
  stride += speed * dt;
  const bob = Math.sin(stride * 0.105) * 0.45 * Math.min(1, speed / 58);
  const fov = 72 + 6 * THREE.MathUtils.smoothstep(speed, 62, 105);
  if (Math.abs(walkCam.fov - fov) > 0.01) { walkCam.fov += (fov - walkCam.fov) * Math.min(1, dt * 8); walkCam.updateProjectionMatrix(); }
  walkCam.position.set(walk.u * IN, (walk.eye + bob) * IN, walk.v * IN);
  walkCam.rotation.set(walk.pitch, walk.yaw, 0, 'YXZ');
}

// ------------------------------------------------------------------ modes
function setMode(next: Mode, top = false) {
  mode = next;
  const doll = mode === 'dollhouse';
  renderer.clippingPlanes = doll ? [clip] : [];
  caps.visible = doll;
  sky.visible = floorRefl.visible = !doll;
  reflUniforms.uReflStrength.value = doll ? 0 : 1; // the model floats on a plain studio backdrop
  orbit.enabled = doll;
  document.body.dataset.mode = top ? 'top' : mode;
  if (doll) {
    // far enough back for the whole unit, whatever the screen's shape
    const cx = bounds.cu * IN, cz = bounds.cv * IN, w = (bounds.u1 - bounds.u0) * IN, d = (bounds.v1 - bounds.v0) * IN;
    const half = Math.tan(THREE.MathUtils.degToRad(orbitCam.fov / 2)), a = canvas.clientWidth / canvas.clientHeight;
    const far = Math.max((d * 0.6) / half, ((top ? w * 0.6 : Math.hypot(w, d) * 0.56) / (half * a)));
    orbit.maxDistance = far * 2;
    orbit.target.set(cx, 0.4, cz);
    if (top) orbitCam.position.set(cx, far + 2, cz + 0.01);
    else orbitCam.position.set(cx + far * 0.45, far * 0.86, cz + far * 0.62);
    orbit.update();
  }
  document.querySelectorAll<HTMLElement>('#modes button').forEach((b) => b.classList.toggle('on', b.dataset.mode === document.body.dataset.mode));
}

// ------------------------------------------------------------------ minimap
const mini = $<HTMLCanvasElement>('#minimap');
const B = bounds;
function drawMinimap() {
  const dpr = Math.min(devicePixelRatio, 2);
  const W = mini.clientWidth, H = mini.clientHeight;
  if (mini.width !== W * dpr) { mini.width = W * dpr; mini.height = H * dpr; }
  const g = mini.getContext('2d')!;
  const s = Math.min(W / (B.u1 - B.u0), H / (B.v1 - B.v0)) * dpr;
  const ox = (W * dpr - (B.u1 - B.u0) * s) / 2, oy = (H * dpr - (B.v1 - B.v0) * s) / 2;
  const X = (u: number) => ox + (u - B.u0) * s, Y = (v: number) => oy + (v - B.v0) * s;
  g.clearRect(0, 0, mini.width, mini.height);
  g.fillStyle = '#f4f1ea';
  for (const r of Object.values(plan.rooms)) g.fillRect(X(r[0]), Y(r[2]), (r[1] - r[0]) * s, (r[3] - r[2]) * s);
  g.fillStyle = '#d5d0c6';
  for (const f of fixtureRects) g.fillRect(X(f.u0), Y(f.v0), (f.u1 - f.u0) * s, (f.v1 - f.v0) * s);
  g.fillStyle = '#2b2d31';
  for (const w of wallRects) if (w.z0 < 60) g.fillRect(X(w.u0), Y(w.v0), (w.u1 - w.u0) * s, (w.v1 - w.v0) * s);
  for (const [name, o] of Object.entries(plan.openings)) {
    g.fillStyle = plan.windows!.includes(name) ? '#9fd0ea' : '#f4f1ea';
    g.fillRect(X(o[0]), Y(o[2]), (o[1] - o[0]) * s, (o[3] - o[2]) * s);
  }
  if (tv) {   // the television, edge on
    const [u, v, d] = tvAt(tv.t), [w, , face] = plan.tv!.size;
    g.save();
    g.translate(X(u), Y(v));
    g.rotate((-d * Math.PI) / 180);
    g.fillStyle = '#5f594d';
    g.fillRect((-w / 2) * s, (face - 3) * s, w * s, 3 * s);
    g.restore();
  }
  if (oasis.on && plan.oasis) {
    for (const [u, v, , , kit] of oasis.own ? ambients.map((a) => [a.x / IN, a.z / IN, 0, 0, ''] as const) : plan.oasis.lamps) {
      if (!oasis.own && plan.oasis.kits.indexOf(kit) >= oasis.kits) continue;
      const x = X(u), y = Y(v), glow = g.createRadialGradient(x, y, 0, x, y, 26 * s);
      glow.addColorStop(0, 'rgba(255,170,60,.85)');
      glow.addColorStop(1, 'rgba(255,170,60,0)');
      g.fillStyle = glow;
      g.beginPath(); g.arc(x, y, 26 * s, 0, 7); g.fill();
      g.fillStyle = '#fff';
      g.beginPath(); g.arc(x, y, 2.2 * dpr, 0, 7); g.fill();
    }
  }
  if (mode === 'walk') {
    const x = X(walk.u), y = Y(walk.v);
    const a = -walk.yaw - Math.PI / 2;
    const grad = g.createRadialGradient(x, y, 0, x, y, 60 * s);
    grad.addColorStop(0, 'rgba(46,134,255,.45)');
    grad.addColorStop(1, 'rgba(46,134,255,0)');
    g.fillStyle = grad;
    g.beginPath();
    g.moveTo(x, y);
    g.arc(x, y, 60 * s, a - 0.6, a + 0.6);
    g.fill();
    g.fillStyle = '#fff';
    g.beginPath(); g.arc(x, y, 5.5 * dpr, 0, 7); g.fill();
    g.fillStyle = '#1f7bff';
    g.beginPath(); g.arc(x, y, 4 * dpr, 0, 7); g.fill();
  }
  miniXform = { s: s / dpr, ox: ox / dpr, oy: oy / dpr };
}
let miniXform = { s: 1, ox: 0, oy: 0 };
mini.addEventListener('click', (e) => {
  const r = mini.getBoundingClientRect();
  const u = (e.clientX - r.left - miniXform.ox) / miniXform.s + B.u0, v = (e.clientY - r.top - miniXform.oy) / miniXform.s + B.v0;
  goTo(u, v);
});

// ------------------------------------------------------------------ frame
const clock = new THREE.Clock();
let lastRoom = '', shifted = -1;
function frame() {
  const dt = Math.min(clock.getDelta(), 0.05);
  const w = canvas.clientWidth, h = canvas.clientHeight;
  // a plain monitor is drawn finer than it shows, up to 5 million pixels, or the gaps between cabinet doors break up into dashes
  const ratio = SMALL ? Math.min(devicePixelRatio, 1.75) : Math.min(Math.max(devicePixelRatio, Math.sqrt(5.2e6 / (w * h))), 2);
  if (canvas.width !== Math.floor(w * ratio) || canvas.height !== Math.floor(h * ratio)) {
    renderer.setPixelRatio(ratio);
    renderer.setSize(w, h, false);
    for (const c of [walkCam, orbitCam]) { c.aspect = w / h; c.updateProjectionMatrix(); }
    shifted = -1;
  }
  const shift = !SMALL && w > 900 && document.body.dataset.sheet ? 180 : 0;   // from above, the unit is centred beside the open sheet
  if (shift !== shifted) { shifted = shift; orbitCam.setViewOffset(w, h, shift, 0, w, h); }
  let cam: THREE.PerspectiveCamera;
  if (mode === 'walk') {
    stepWalk(dt);
    cam = walkCam;
    const room = walkRoom();
    if (room !== lastRoom) { lastRoom = room; scene.environment = probes.get(room) ?? scene.environment; $('#where').textContent = room.split('#')[0]; }
  } else {
    orbit.update();
    cam = orbitCam;
    if (lastRoom !== '*') { lastRoom = '*'; scene.environment = probes.get(mainRoom) ?? null; $('#where').textContent = 'From above'; }
  }
  stepTv(dt);
  for (const d of doors.values()) {
    if (d === tv || d.t === d.goal) continue;
    d.t = d.goal > d.t ? Math.min(d.goal, d.t + dt / 0.7) : Math.max(d.goal, d.t - dt / 0.7);
    poseDoor(d);
    if (d.t === d.goal) tracer?.reset(ambients.map((a) => a.lamp));   // light falls differently now
  }
  stepAmbients();
  renderer.render(scene, cam);
  showMeter(cam, performance.now());
  showTag(cam, w, h);
  for (const { el, pos } of roomLabels) {
    const p = pos.clone().project(cam);
    el.style.display = mode === 'dollhouse' && p.z < 1 ? '' : 'none';
    el.style.transform = `translate(-50%,-50%) translate(${((p.x + 1) / 2) * w}px,${((1 - p.y) / 2) * h}px)`;
  }
  drawMinimap();
}

// ------------------------------------------------------------------ the television on its rolling stand
// It is baked where it stands in each room, and rolls between them along a way found clear of walls, furniture and
// doorframes (scripts/tv_route.py).
let tvDoor: Door | null = null;
const shade = (() => {   // its soft shadow on the floor, which travels with it
  const c = Object.assign(document.createElement('canvas'), { width: 128, height: 128 }), g = c.getContext('2d')!;
  const r = g.createRadialGradient(64, 64, 18, 64, 64, 64);
  r.addColorStop(0, 'rgba(0,0,0,.5)');
  r.addColorStop(0.55, 'rgba(0,0,0,.22)');
  r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 128, 128);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
  m.renderOrder = 1;
  return m;
})();
let tv: Door | null = null;
let legs: number[] = [];   // distance along the way at each of its points, turning counted in
function tvAt(t: number) {
  const way = plan.tv!.path, f = t * t * (3 - 2 * t) * legs[legs.length - 1];
  const i = Math.max(1, legs.findIndex((d) => d >= f)), a = way[i - 1], b = way[i], k = legs[i] > legs[i - 1] ? (f - legs[i - 1]) / (legs[i] - legs[i - 1]) : 0;
  return a.map((x, n) => x + (b[n] - x) * k);
}
function poseTv() {
  if (!tv) return;
  const [u, v, deg] = tvAt(tv.t), [u0, v0, deg0] = plan.tv!.path[0];
  const q = new THREE.Quaternion().setFromAxisAngle(UP, ((deg - deg0) * Math.PI) / 180), from = new THREE.Vector3(u0 * IN, 0, v0 * IN);
  for (const r of tv.roots) {
    r.quaternion.copy(q);
    r.position.set(u * IN, 0, v * IN).sub(from.applyQuaternion(q));
    from.set(u0 * IN, 0, v0 * IN);
  }
  for (const m of tv.mats) m.lightMap = tv.maps[tv.t > 0.5 ? 1 : 0];
  shade.position.set(u * IN, 0.006, v * IN);
  shade.rotation.y = (deg * Math.PI) / 180;
}
const tvFoot = { name: 'tv', u0: 0, u1: 0, v0: 0, v1: 0, h: 64, base: 0 };
function parkTv() {   // one cannot walk through it where it stands
  const [u, v] = tvAt(tv!.t), r = plan.tv!.base[0] / 2;
  Object.assign(tvFoot, { u0: u - r, u1: u + r, v0: v - r, v1: v + r });
  if (Math.abs(walk.u - u) > r + 5 || Math.abs(walk.v - v) > r + 5) fixtureRects.push(tvFoot);
}
function setupTv() {
  const p = plan.tv!.path;
  legs = [0];
  for (let i = 1; i < p.length; i++) legs.push(legs[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]) + Math.abs(p[i][2] - p[i - 1][2]) * 0.35);
  tv = tvDoor = doors.get(plan.tv!.move)!;
  shade.scale.set(0.62, 1, 0.58);
  scene.add(shade);
  poseTv();
  parkTv();
  $('#toggle-tv').onclick = rollTv;
}
function rollTv() {
  if (!tv) return;
  tv.goal = tv.goal > 0.5 ? 0 : 1;
  const i = fixtureRects.indexOf(tvFoot);
  if (i >= 0) fixtureRects.splice(i, 1);
  doors.get(plan.tv!.doors.open)!.goal = 1;
  doors.get(plan.tv!.doors.shut)!.goal = 0;
  if (mode === 'walk') setMode('dollhouse', true);   // from above one can follow it the whole way
  if (SMALL) openSheet('');
  $('#toggle-tv').textContent = tv.goal > 0.5 ? 'TV to living room' : 'TV to bedroom';
}
function stepTv(dt: number) {
  if (!tv || tv.t === tv.goal) return;
  const d = doors.get(plan.tv!.doors.open)!;
  if (d.t < 0.9) return;   // wait for the bedroom door
  tv.t = tv.goal > tv.t ? Math.min(tv.goal, tv.t + dt / 7) : Math.max(tv.goal, tv.t - dt / 7);
  poseTv();
  if (tv.t === tv.goal) { parkTv(); tracer?.reset(ambients.map((a) => a.lamp)); }
}
/** Does the way being walked pass close by this door? */
// only a door that stands in a doorway opens for the visitor; cabinet doors wait to be tapped
const inDoorway = (d: Door) => plan.passable.some((k) => { const [u0, u1, v0, v1] = plan.openings[k], u = d.pivot.x / IN, v = d.pivot.z / IN; return u > u0 - 3 && u < u1 + 3 && v > v0 - 3 && v < v1 + 3; });
const onWay = (d: Door) => inDoorway(d) && glide.some((g) => Math.hypot(d.pivot.x / IN - g.u, d.pivot.z / IN - g.v) < 46);

// ------------------------------------------------------------------ UI wiring
document.querySelectorAll<HTMLElement>('#modes button').forEach((b) => (b.onclick = () => setMode(b.dataset.mode === 'walk' ? 'walk' : 'dollhouse', b.dataset.mode === 'top')));
for (const k of ['day', 'lamp', 'exposure'] as const) {
  $<HTMLInputElement>('#l-' + k).oninput = (e) => { light[k] = +(e.target as HTMLInputElement).value; document.querySelectorAll('#presets button').forEach((o) => o.classList.remove('on')); applyLight(); };
}
document.querySelectorAll<HTMLElement>('#presets button').forEach((b) => (b.onclick = () => {
  document.querySelectorAll('#presets button').forEach((o) => o.classList.toggle('on', o === b));
  const [d, l, x] = b.dataset.v!.split(',').map(Number);
  Object.assign(light, { day: d, lamp: l, exposure: x });
  for (const k of ['day', 'lamp', 'exposure'] as const) $<HTMLInputElement>('#l-' + k).value = String(light[k]);
  applyLight();
}));
// one sheet at a time: the shopping list, or the light; on a phone they slide up from the bottom
function openSheet(which: '' | 'list' | 'light') {
  document.body.dataset.sheet = which;
  $('#toggle-panel').classList.toggle('on', which === 'list');
  $('#toggle-light').classList.toggle('on', which === 'light');
}
$('#toggle-panel').onclick = () => openSheet(document.body.dataset.sheet === 'list' ? '' : 'list');
$('#toggle-light').onclick = () => openSheet(document.body.dataset.sheet === 'light' ? '' : 'light');
document.querySelectorAll<HTMLElement>('.shut').forEach((b) => (b.onclick = () => openSheet('')));
if (!SMALL && innerWidth > 1100) openSheet('list'); else openSheet('');

// where the room buttons lead: a good place to stand, and the way to look from it
const PLACES: [string, number, number, number, number][] = [['Living', 118, 196, 0.5, -0.16], ['Kitchen', 104, 250, 2.42, -0.14], ['Bedroom', 166, 142, -0.7, -0.18], ['Bath', 178, 300, -1.8, -0.2],
  ['Desk', 192, 50, -1.24, -0.3], ['Records', 74, 62, -1.31, -0.2]];
const BEDROOM_TV = [236, 138, 1.02, -0.12] as const;   // from beside the nightstand, when the television is in there
function setupPlaces() {
  const nav = $('#places');
  for (const [name, u, v, yaw, pitch] of PLACES) {
    const b = document.createElement('button');
    b.textContent = name;
    b.onclick = () => { if (SMALL) openSheet(''); goTo(...(name === 'Bedroom' && tv && tv.goal > 0.5 ? BEDROOM_TV : [u, v, yaw, pitch] as const)); };
    nav.appendChild(b);
  }
}

// ------------------------------------------------------------------ the shopping list
const tagEl = $('#tag');
let tagged: { pos: THREE.Vector3; until: number } | null = null;
function showTag(cam: THREE.Camera, w: number, h: number) {
  const on = tagged && performance.now() < tagged.until;
  tagEl.hidden = !on;
  if (!on) return;
  const p = tagged!.pos.clone().project(cam);
  tagEl.style.visibility = p.z < 1 ? '' : 'hidden';
  tagEl.style.transform = `translate(-50%,-100%) translate(${((p.x + 1) / 2) * w}px,${((1 - p.y) / 2) * h}px)`;
}
function showItem(it: Item) {
  if (!it.see) return;
  if (SMALL) openSheet('');
  const [u, v, z] = it.at!, [su, sv] = it.see;
  const e = 63, flat = Math.hypot(u - su, v - sv);
  goTo(su, sv, Math.atan2(su - u, sv - v), Math.atan2(z - e, flat));
  tagEl.textContent = it.name;
  tagged = { pos: new THREE.Vector3(u * IN, (z + 6) * IN, v * IN), until: performance.now() + 9000 };
}
let list: ReturnType<typeof shoppingList>;
function showLights(on: boolean) {
  withLights = on;
  list.lights(on);
  applyLight();
}
/** The switch in the list: the only thing that is remembered. */
function setLights(on: boolean) {
  lent = false;
  if (!on) setOasis(false);
  showLights(on);
  try { localStorage.setItem('unit242.lights', on ? '1' : '0'); } catch { /* private window */ }
}
function setupList() {
  let saved = true;
  try { saved = localStorage.getItem('unit242.lights') !== '0'; } catch { /* private window */ }
  withLights = saved;
  list = shoppingList($('#panel-body'), showItem, setLights, saved);
}

load().catch((e) => { $('#loading span').textContent = 'Could not load: ' + e.message; console.error(e); });
