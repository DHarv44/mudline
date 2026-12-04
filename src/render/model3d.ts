import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { RGB } from '../content/themes';

/** What the fitted parts do to a model; see modelFit in the registry. */
export interface Fit { show: Set<string>; lift: number; tire: number; wheel: number; travel: number }

const loaded = new Map<string, THREE.Group | null>();

/** Returns a loaded model file, or null while it is still on its way (the first call starts the download). */
export function modelFile(file: string): THREE.Group | null {
  if (!loaded.has(file)) {
    loaded.set(file, null);
    new GLTFLoader().load(`${import.meta.env.BASE_URL}models/${file}`, (g) => loaded.set(file, g.scene), undefined, () => loaded.delete(file));
  }
  return loaded.get(file) ?? null;
}

const PAINT_ZONES = ['paint_body', 'paint_accent', 'paint_frame', 'paint_wheel'];
const TIRES = ['tire_0', 'tire_1', 'tire_2'];

interface Wheel { hub: THREE.Group; spin: THREE.Group; tires: THREE.Object3D[]; shock: THREE.Object3D | null; base: THREE.Vector3; front: boolean }

/**
 * One vehicle put together from a Blender model's named parts: a sprung body carrying its bolt-ons,
 * two axles, four wheels that spin and steer, and shocks that stretch between them. Paint, fitted
 * parts, suspension movement and mud are all set on it from outside.
 */
export class VehicleModel {
  root = new THREE.Group();
  /** Everything hangs off this, so a two-wheeler can lean over as one piece. */
  private tilt = new THREE.Group();
  private twoWheel = false;
  private body: THREE.Object3D;
  private bodyBase: number;
  private axles: THREE.Object3D[] = [];
  private wheels: Wheel[] = [];
  private radius = 0.5;
  private mats = new Map<string, THREE.MeshStandardMaterial>();
  private mud = { value: 0 };
  private wheelY = 0.5;
  private bodyY = 0;

  constructor(src: THREE.Group, scale = 1) {
    const part = (name: string): THREE.Object3D => {
      const o = src.getObjectByName(name);
      if (!o) throw new Error(`model has no part "${name}"`);
      const c = o.clone(true);
      c.traverse((m) => {
        if (m instanceof THREE.Mesh) {
          m.material = this.material(m.material as THREE.MeshStandardMaterial);
          m.castShadow = true;
        }
      });
      return c;
    };
    this.body = part('body_root');
    this.bodyBase = this.body.position.y;
    this.root.add(this.tilt);
    this.tilt.add(this.body);
    for (const name of ['axle_f', 'axle_r']) {
      if (!src.getObjectByName(name)) continue;
      const a = part(name);
      this.axles.push(a);
      this.tilt.add(a);
    }
    // Four hubs for anything with axles, two (front and rear) for a bike.
    const hubs = src.children.filter((c) => c.name.startsWith('hub_'));
    this.twoWheel = hubs.length === 2;
    const hasShock = !!src.getObjectByName('shock');
    for (const node of hubs) {
      const at = node.position;
      this.radius = at.y;
      const hub = new THREE.Group();
      const spin = new THREE.Group();
      hub.position.copy(at);
      hub.add(spin);
      const tires = TIRES.map((t) => {
        const o = part(t);
        o.position.set(0, 0, 0);
        spin.add(o);
        return o;
      });
      const rim = part('rim');
      rim.position.set(0, 0, 0);
      spin.add(rim);
      const shock = hasShock ? part('shock') : null;
      this.tilt.add(hub);
      if (shock) this.tilt.add(shock);
      this.wheels.push({ hub, spin, tires, shock, base: at.clone(), front: at.x > 0 });
    }
    this.root.scale.setScalar(scale);
  }

  /** Scales the whole vehicle so it is `length` long, for showing a small bike as large as a truck. */
  fitLength(length: number): void {
    this.root.scale.setScalar(1);
    this.root.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(this.root);
    // A bike with its rider is taller than it is long for this purpose, so height counts too.
    this.root.scale.setScalar(length / Math.max(0.1, b.max.x - b.min.x, (b.max.y - b.min.y) * 1.75));
  }

  /** Each instance owns its materials, so paint and mud differ from truck to truck. */
  private material(m: THREE.MeshStandardMaterial): THREE.MeshStandardMaterial {
    let own = this.mats.get(m.name);
    if (own) return own;
    own = m.clone();
    const mud = this.mud;
    // Mud climbs from the sills up as it builds, in splatters rather than an even coat.
    own.onBeforeCompile = (sh) => {
      sh.uniforms.uMud = mud;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vMudL;\nvarying float vMudY;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMudL = position;\nvMudY = (modelMatrix * vec4(position, 1.)).y / length(modelMatrix[0].xyz);');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uMud;\nvarying vec3 vMudL;\nvarying float vMudY;\nfloat mudM;')
        .replace('#include <color_fragment>', `#include <color_fragment>
          float mudN = fract(sin(dot(floor(vMudL * 11.), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
          float mudLine = uMud * 2.1;
          mudM = uMud > .002 ? smoothstep(mudLine, mudLine * .3, vMudY + (mudN - .5) * .6) * min(1., uMud * 3.) : 0.;
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.2, .13, .08) * (.75 + .5 * mudN), mudM * .93);`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, .95, mudM);');
    };
    own.customProgramCacheKey = () => 'mud';
    this.mats.set(m.name, own);
    return own;
  }

  /** Paints the four zones and fits the parts. */
  apply(paints: RGB[], fit: Fit): void {
    PAINT_ZONES.forEach((zone, i) => {
      const c = paints[i];
      if (c) this.mats.get(zone)?.color.setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);
    });
    for (const child of this.body.children) {
      if (child.name.startsWith('opt_')) child.visible = fit.show.has(child.name);
    }
    this.wheelY = this.radius * fit.wheel;
    this.bodyY = this.bodyBase + this.radius * (fit.wheel - 1) + fit.lift;
    for (const w of this.wheels) {
      w.tires.forEach((t, i) => (t.visible = i === fit.tire));
      w.spin.scale.setScalar(fit.wheel);
      w.hub.position.y = this.wheelY;
    }
    for (const a of this.axles) a.position.y = this.wheelY;
  }

  /** Moves the body on its springs, turns and spins the wheels, and sets how muddy it is. */
  pose(steer: number, spin: number, heave: number, pitch: number, roll: number, mud: number): void {
    this.body.position.y = this.bodyY + heave;
    this.body.rotation.z = pitch;
    // A bike leans over whole, wheels and all, and much further than a truck's body rolls.
    this.body.rotation.x = this.twoWheel ? 0 : roll;
    this.tilt.rotation.x = this.twoWheel ? Math.max(-0.6, Math.min(0.6, roll * 3.4 + steer * 0.12)) : 0;
    this.mud.value = mud;
    for (const w of this.wheels) {
      w.hub.rotation.y = w.front ? -steer * 0.45 : 0;
      w.spin.rotation.z = -spin;
      // Each shock runs from the axle up to the frame, so it visibly stretches and squashes.
      if (!w.shock) continue;
      const top = this.body.position.y + this.radius * 1.5 + pitch * w.base.x + roll * w.base.z;
      w.shock.position.set(w.base.x - this.radius * 0.42, this.wheelY, w.base.z * 0.55);
      w.shock.scale.set(this.radius * 1.9, Math.max(0.1, top - this.wheelY), this.radius * 1.9);
    }
  }
}
