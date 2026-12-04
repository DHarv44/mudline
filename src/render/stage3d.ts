import * as THREE from 'three';
import { VIEW_H, VIEW_W } from '../core/config';
import type { VehicleModel } from './model3d';
import type { Screen } from './screen';

/** How far a point's height shifts it up the screen in a race: enough to show wheels and suspension side-on. */
const SHEAR = 0.75;
const CAM_H = 1000;

/**
 * The 3D renderer for vehicle models. It draws to its own hidden canvas, which the game then lays into
 * the picture where it belongs: between the track and the bridge decks in a race, on the lift in the garage.
 */
export class Stage3D {
  private static inst: Stage3D | null | undefined;

  static get(): Stage3D | null {
    if (Stage3D.inst !== undefined) return Stage3D.inst;
    try {
      Stage3D.inst = new Stage3D();
    } catch {
      Stage3D.inst = null;
    }
    return Stage3D.inst;
  }

  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private sun = new THREE.DirectionalLight(0xfff4e0, 2.6);
  private ground: THREE.Mesh;
  private ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 3000);
  private persp = new THREE.PerspectiveCamera(26, 1, 0.1, 100);
  private shear = new THREE.Matrix4();

  private constructor() {
    this.renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, canvas: document.createElement('canvas') });
    this.renderer.setClearColor(0x000000, 0);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x6a5a4a, 1.5));
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun, this.sun.target);
    // Invisible ground that only shows the shadows falling on it.
    this.ground = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({ opacity: 0.42 }));
    this.ground.rotation.x = -Math.PI / 2;
    this.ground.receiveShadow = true;
    this.scene.add(this.ground);
    this.shear.set(1, 0, 0, 0, 0, 1, SHEAR, SHEAR * CAM_H, 0, 0, 1, 0, 0, 0, 0, 1);
  }

  private show(models: VehicleModel[]): void {
    for (const c of [...this.scene.children]) if (c.userData.vehicle) this.scene.remove(c);
    for (const m of models) {
      m.root.userData.vehicle = true;
      this.scene.add(m.root);
    }
  }

  private light(x: number, z: number, reach: number): void {
    const s = this.sun;
    s.position.set(x - reach * 0.45, reach * 0.9, z - reach * 0.6);
    s.target.position.set(x, 0, z);
    const c = s.shadow.camera;
    c.left = -reach;
    c.right = reach;
    c.top = reach;
    c.bottom = -reach;
    c.near = 0.1;
    c.far = reach * 4;
    c.updateProjectionMatrix();
    this.ground.position.set(x, 0, z);
    this.ground.scale.setScalar(reach * 6);
  }

  /**
   * Draws vehicles for a race, matching the 2D camera exactly. The view looks straight down, then leans:
   * anything with height is pushed up the screen, so a truck shows its near side, wheels and all.
   */
  race(models: VehicleModel[], s: Screen, cx: number, cy: number, zoom: number): HTMLCanvasElement {
    const r = this.renderer;
    const w = s.canvas.width;
    const h = s.canvas.height;
    if (r.domElement.width !== w || r.domElement.height !== h) r.setSize(w, h, false);
    this.show(models);
    const cam = this.ortho;
    cam.left = -VIEW_W / 2 / zoom;
    cam.right = VIEW_W / 2 / zoom;
    cam.top = VIEW_H / 2 / zoom;
    cam.bottom = -VIEW_H / 2 / zoom;
    cam.position.set(cx, CAM_H, cy);
    cam.up.set(0, 0, -1);
    cam.lookAt(cx, 0, cy);
    cam.updateMatrixWorld();
    cam.updateProjectionMatrix();
    cam.projectionMatrix.multiply(this.shear);
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    this.light(cx, cy, 260 / zoom);
    const vw = VIEW_W * s.scale;
    const vh = VIEW_H * s.scale;
    r.setViewport(s.ox, h - s.oy - vh, vw, vh);
    r.setScissor(s.ox, h - s.oy - vh, vw, vh);
    r.setScissorTest(true);
    r.clear();
    r.render(this.scene, cam);
    return r.domElement;
  }

  /** Draws one vehicle turning on the spot, for the garage. Sizes are in device pixels. */
  garage(model: VehicleModel, w: number, h: number, angle: number): HTMLCanvasElement {
    const r = this.renderer;
    if (r.domElement.width !== w || r.domElement.height !== h) r.setSize(w, h, false);
    this.show([model]);
    model.root.position.set(0, 0, 0);
    model.root.rotation.set(0, angle, 0);
    const cam = this.persp;
    cam.aspect = w / h;
    cam.position.set(9.5, 4.6, 0);
    cam.lookAt(0, 1.05, 0);
    cam.updateProjectionMatrix();
    this.light(0, 0, 6);
    r.setScissorTest(false);
    r.setViewport(0, 0, w, h);
    r.clear();
    r.render(this.scene, cam);
    return r.domElement;
  }
}
