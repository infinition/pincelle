import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

export async function makeView(root, move) {
  const [data, bin] = await Promise.all([
    fetch("/model").then((r) => r.json()),
    fetch("/mesh").then((r) => r.arrayBuffer()),
  ]);
  const renderer = new T.WebGLRenderer({ antialias: true });
  const canvas = renderer.domElement;
  root.prepend(canvas);
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(33, 1, 0.005, 5);
  scene.background = new T.Color(0x171e27);
  scene.fog = new T.FogExp2(0x141b23, 0.45);
  camera.up.set(0, 0, 1);
  const orbit = new OrbitControls(camera, canvas);
  orbit.maxPolarAngle = 1.5;
  orbit.minDistance = 0.19;
  orbit.maxDistance = 1.4;
  orbit.enablePan = false;
  let placing = false;
  function reset() {
    orbit.target.set(0.105, 0, 0.115);
    if (placing) {
      orbit.target.set(0.134, 0, 0.081);
      camera.position.set(0.602, -0.382, 0.56);
    } else camera.position.set(0.387, -0.7, 0.42);
    orbit.update();
  }
  reset();
  const draw = () => renderer.render(scene, camera);
  orbit.addEventListener("change", draw);
  new ResizeObserver(() => {
    const w = root.clientWidth,
      h = root.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = Math.max(33, 36 / camera.aspect);
    camera.updateProjectionMatrix();
    draw();
  }).observe(root);
  const key = new T.DirectionalLight(0xfff3dd, 3.2);
  key.position.set(0.45, -0.5, 0.9);
  key.castShadow = true;
  key.shadow.mapSize.set(1536, 1536);
  Object.assign(key.shadow.camera, {
    left: -0.53,
    right: 0.53,
    top: 0.53,
    bottom: -0.53,
    near: 0.01,
    far: 2,
  });
  key.shadow.normalBias = 0.00045;
  key.shadow.radius = 3;
  const rim = new T.DirectionalLight(0xc9dfff, 2.4);
  rim.position.set(-0.3, 0.5, 0.5);
  const hemi = new T.HemisphereLight(0xfafaff, 0xb7bed3, 1.35);
  hemi.position.set(0, 0, 1);
  scene.add(key, hemi, rim);
  function mesh(g, m, parent = scene) {
    const o = new T.Mesh(g, m);
    parent.add(o);
    return o;
  }
  const floor = mesh(
    new T.PlaneGeometry(6, 6),
    new T.MeshStandardMaterial({ color: 0x242c37, roughness: 0.88 }),
  );
  floor.position.z = -0.0002;
  floor.receiveShadow = true;
  const grid = new T.GridHelper(4, 100, 0x596572, 0x495969);
  grid.rotation.x = Math.PI / 2;
  grid.material.transparent = true;
  grid.material.opacity = 0.52;
  scene.add(grid);
  function ring(r, t, c) {
    const o = mesh(
      new T.RingGeometry(r, r + t, 96),
      new T.MeshBasicMaterial({ color: c }),
    );
    o.position.z = 0.00015;
    return o;
  }
  const pad = ring(0.0335, 0.0015, 0x55ffb4);
  const disk = ring(0, 0.0335, 0x4affad);
  disk.material.transparent = true;
  disk.material.opacity = 0.22;
  const marker = ring(0.029, 0.0011, 0xff894f);
  const arc = new T.Line(
    new T.BufferGeometry().setFromPoints(
      Array.from(
        { length: 101 },
        (_, i) =>
          new T.Vector3(
            0.0388353 + 0.2 * Math.cos(i * 0.016 - 0.8),
            0.2 * Math.sin(i * 0.016 - 0.8),
            0.0001,
          ),
      ),
    ),
    new T.LineDashedMaterial({
      color: 0x70849a,
      dashSize: 0.005,
      gapSize: 0.005,
    }),
  );
  arc.computeLineDistances();
  scene.add(arc);
  const geos = data.meshes.map(([o, v, f]) => {
    const g = new T.BufferGeometry();
    g.setAttribute(
      "position",
      new T.BufferAttribute(new Float32Array(bin, o, v), 3),
    );
    g.setIndex(new T.BufferAttribute(new Uint32Array(bin, o + v * 4, f), 1));
    g.computeVertexNormals();
    return g;
  });
  const orange = new T.MeshStandardMaterial({
    color: 0xff791c,
    roughness: 0.51,
    metalness: 0.18,
  });
  const servo = new T.MeshStandardMaterial({
    color: 0x20232b,
    roughness: 0.57,
    metalness: 0.22,
  });
  const cyan = new T.MeshBasicMaterial({
    color: 0x5cdafa,
    transparent: true,
    opacity: 0.32,
    depthWrite: true,
  });
  function arm(ghost) {
    const nodes = Array.from({ length: 8 }, () => new T.Group());
    scene.add(...nodes);
    for (const [id, index, pos, [w, x, y, z], black] of data.parts) {
      const part = mesh(
        geos[index],
        ghost ? cyan : black ? servo : orange,
        nodes[id],
      );
      part.position.fromArray(pos);
      part.quaternion.set(x, y, z, w);
      part.castShadow = part.receiveShadow = !ghost;
    }
    const ball = mesh(
      new T.SphereGeometry(1, 48, 32),
      ghost ? cyan : new T.MeshStandardMaterial({ roughness: 0.32 }),
      nodes[7],
    );
    ball.castShadow = !ghost;
    return { nodes, ball };
  }
  const active = arm(false),
    fixed = arm(true);
  function put(obj, f, i) {
    const k = i * 7;
    obj.position.fromArray(f, k);
    obj.quaternion.set(f[k + 4], f[k + 5], f[k + 6], f[k + 3]);
  }
  function show(a, b, c, ghost) {
    if (placing !== (c.gr !== undefined)) {
      placing = c.gr !== undefined;
      reset();
    }
    pad.visible = disk.visible = placing;
    if (pad.visible) {
      const gr = c.gr - 0.0388353;
      pad.position.set(
        0.0388353 + gr * Math.cos(c.gp),
        -gr * Math.sin(c.gp),
        0.00022,
      );
      disk.position.copy(pad.position);
    }
    const r = c.r - 0.0388353;
    marker.position.set(
      0.0388353 + r * Math.cos(c.p),
      -r * Math.sin(c.p),
      0.00015,
    );
    marker.scale.setScalar((c.size + 10) / 29);
    if (!a) {
      a = data.home.slice();
      a.splice(49, 3, marker.position.x, marker.position.y, c.size / 1000);
    }
    active.ball.material.color.set(c.color === "blue" ? 0x2674ff : 0xf01420);
    for (const arm of [active, fixed]) arm.ball.scale.setScalar(c.size / 1000);
    for (let i = 0; i < 8; i++) {
      put(active.nodes[i], a, i);
      fixed.nodes[i].visible = !!(
        b &&
        ghost &&
        a
          .slice(i * 7, i * 7 + 7)
          .some((v, j) => Math.abs(v - b[i * 7 + j]) > 0.0003)
      );
      if (fixed.nodes[i].visible) put(fixed.nodes[i], b, i);
    }
    draw();
  }
  const ray = new T.Raycaster(),
    plane = new T.Plane(new T.Vector3(0, 0, 1), 0);
  function point(e) {
    const rect = canvas.getBoundingClientRect();
    ray.setFromCamera(
      {
        x: (2 * (e.clientX - rect.left)) / rect.width - 1,
        y: 1 - (2 * (e.clientY - rect.top)) / rect.height,
      },
      camera,
    );
  }
  let drag = null;
  canvas.addEventListener(
    "pointerdown",
    (e) => {
      point(e);
      if (ray.intersectObject(active.ball).length) {
        drag = e.pointerId;
        canvas.setPointerCapture(drag);
        orbit.enabled = false;
      }
    },
    true,
  );
  canvas.addEventListener("pointermove", (e) => {
    if (drag !== e.pointerId) return;
    point(e);
    const v = ray.ray.intersectPlane(plane, new T.Vector3());
    if (v)
      move(
        Math.hypot(v.x - 0.0388353, v.y) + 0.0388353,
        -Math.atan2(v.y, v.x - 0.0388353),
      );
  });
  canvas.addEventListener("lostpointercapture", () => {
    drag = null;
    orbit.enabled = true;
  });
  return { show, reset };
}
