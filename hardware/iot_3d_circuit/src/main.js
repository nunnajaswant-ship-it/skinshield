import * as THREE from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';

// =====================================================================
// SkinShield Sensor Interface Board - 3D reference circuit (three.js) v4
// FINAL topology: ONE 19 V adapter -> SIB J1 -> SW1 -> F1 3 A -> 19 V bus
// -> J7 Jetson J16; U3 5 V buck -> J8 display + U1 3.3 V LDO -> V3V3_SENS
// -> SHT85 (room T/RH) + MLX90614 3V (skin T); U4 12 V buck -> J9 pH meter
// (SevenExcellence + InLab Surface Pro-ISM); MPA 2 + Corneometer CM 825 on
// Jetson USB-A port 1; USB-RS232 on port 2; BLE dongle + WristOx2 3150 on
// port 3; IMX219 camera on CSI J20 CAM0; 7" HDMI display on DisplayPort J8.
// Design values: nodal check (see ../simulink/data/port_map.csv).
// Units: 1 unit = 1 cm. Y is up.
// =====================================================================

const app = document.getElementById('app');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
app.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x070d16);
scene.fog = new THREE.Fog(0x070d16, 70, 140);

const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 400);
camera.position.set(2.0, 36.5, 45.5);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(2.5, 0, 1.6);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.49;
controls.minDistance = 5;
controls.maxDistance = 90;
controls.update();

// ------------------------------- lights ---------------------------------
scene.add(new THREE.HemisphereLight(0xbdd7ff, 0x1a2230, 0.85));
const sun = new THREE.DirectionalLight(0xffffff, 2.4);
sun.position.set(-16, 34, 22);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -34; sun.shadow.camera.right = 34;
sun.shadow.camera.top = 34; sun.shadow.camera.bottom = -34;
sun.shadow.camera.near = 1; sun.shadow.camera.far = 100;
sun.shadow.bias = -0.0004;
scene.add(sun);
const fill = new THREE.DirectionalLight(0x88aaff, 0.55);
fill.position.set(24, 16, -18);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xffd39a, 0.35);
rim.position.set(-8, 10, -24);
scene.add(rim);

// ------------------------------- desk -----------------------------------
{
  const desk = new THREE.Mesh(
    new THREE.PlaneGeometry(160, 110),
    new THREE.MeshStandardMaterial({ color: 0x0a1420, roughness: 0.95, metalness: 0.0 })
  );
  desk.rotation.x = -Math.PI / 2;
  desk.position.set(-2, -0.03, 2);
  desk.receiveShadow = true;
  scene.add(desk);

  const grid = new THREE.GridHelper(110, 110, 0x17314c, 0x0e2338);
  grid.position.set(-2, -0.02, 2);
  grid.material.transparent = true;
  grid.material.opacity = 0.55;
  scene.add(grid);
}

// ------------------------------- materials -------------------------------
const M = {
  sibPcb: new THREE.MeshStandardMaterial({ color: 0x0d2f3a, roughness: 0.55, metalness: 0.25 }),
  jetPcb: new THREE.MeshStandardMaterial({ color: 0x10151b, roughness: 0.6, metalness: 0.2 }),
  senPcb: new THREE.MeshStandardMaterial({ color: 0x2a2252, roughness: 0.55, metalness: 0.2 }),
  metal: new THREE.MeshStandardMaterial({ color: 0xc3cbd5, roughness: 0.28, metalness: 0.92 }),
  metalDark: new THREE.MeshStandardMaterial({ color: 0x6d7681, roughness: 0.4, metalness: 0.8 }),
  gold: new THREE.MeshStandardMaterial({ color: 0xd9a441, roughness: 0.3, metalness: 0.95 }),
  black: new THREE.MeshStandardMaterial({ color: 0x191c21, roughness: 0.7, metalness: 0.1 }),
  chip: new THREE.MeshStandardMaterial({ color: 0x1e2229, roughness: 0.45, metalness: 0.15 }),
  chipTop: new THREE.MeshStandardMaterial({ color: 0x30353f, roughness: 0.5, metalness: 0.1 }),
  white: new THREE.MeshStandardMaterial({ color: 0xe9edf2, roughness: 0.55, metalness: 0.05 }),
  cream: new THREE.MeshStandardMaterial({ color: 0xd9d2c0, roughness: 0.7 }),
  tant: new THREE.MeshStandardMaterial({ color: 0xd8a43a, roughness: 0.5, metalness: 0.15 }),
  orange: new THREE.MeshStandardMaterial({ color: 0xd97f1e, roughness: 0.55 }),
  ceramic: new THREE.MeshStandardMaterial({ color: 0xc9b58f, roughness: 0.7 }),
  dark: new THREE.MeshStandardMaterial({ color: 0x0c1014, roughness: 0.9 }),
  green: new THREE.MeshStandardMaterial({ color: 0x1f6b3a, roughness: 0.6 }),
  brass: new THREE.MeshStandardMaterial({ color: 0xc8a24a, roughness: 0.4, metalness: 0.9 }),
  hole: new THREE.MeshStandardMaterial({ color: 0x05080c, roughness: 0.9 }),
  led: new THREE.MeshStandardMaterial({ color: 0x3bd17f, emissive: 0x1c7a44, emissiveIntensity: 1.5, roughness: 0.4 }),
  screen: new THREE.MeshStandardMaterial({ color: 0x0d2a40, roughness: 0.25, metalness: 0.1, emissive: 0x0b2a3d, emissiveIntensity: 0.75 }),
  lens: new THREE.MeshStandardMaterial({ color: 0x13293f, roughness: 0.15, metalness: 0.55 })
};

// ------------------------------- registry --------------------------------
const PARTS = new Map();
function addPart(id, meta, group, localPins, anchor) {
  PARTS.set(id, Object.assign({ id, group, localPins: localPins || {}, anchorLocal: anchor || new THREE.Vector3(0, 1, 0), pins: {}, anchor: null, prio: 'minor' }, meta));
  group.userData.partId = id;
  group.traverse(o => { if (o.isMesh) o.userData.pick = { kind: 'part', id }; });
}

// ------------------------------- geometry helpers -----------------------
function box(parent, w, h, d, mat, x, y, z) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = true; m.receiveShadow = true;
  parent.add(m);
  return m;
}
function cyl(parent, rTop, rBot, h, mat, x, y, z, seg = 20) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBot, h, seg), mat);
  m.position.set(x, y, z);
  m.castShadow = true; m.receiveShadow = true;
  parent.add(m);
  return m;
}
function grp(parent, x, y, z) {
  const g = new THREE.Group();
  g.position.set(x, y, z);
  parent.add(g);
  return g;
}

// =====================================================================
// PARTS
// =====================================================================

// ------------------------------- SIB board -----------------------------
const sib = new THREE.Group();
sib.position.set(-6.0, 0, 1.0);
scene.add(sib);

const sibBoardMesh = box(sib, 16, 0.16, 11, M.sibPcb, 0, 0.08, 0);
addPart('SIB', {
  name: 'Sensor Interface Board (SIB) - single 19 V input + power distribution',
  type: 'BOARD',
  short: 'Sensor Interface Board (SIB)',
  desc: 'Power-distribution and sensor-interface PCB. ONE 19 V DC input (J1) feeds the whole device: SW1 -> F1 3 A PTC -> 19 V bus -> J7 to the Jetson J16 DC jack, U3 19 V->5 V buck (5 V rail -> J8 to the display, and U1 3.3 V LDO for the sensors) and U4 19 V->12 V buck (J9 to the SevenExcellence pH meter). U2 TXS0108E couples the Jetson I2C1 pins (via J2) to the 3.3 V sensor bus. Sensor VDD pins come from V3V3_SENS only. The Jetson 40-pin header supplies only the U2 A-side 3.3 V logic reference (pin 1) and I2C1 (pins 3/5).',
  specs: [['Size', '160 x 110 mm (prototype)'], ['Layers', '2 (prototype)'], ['Input', 'J1 19 V DC - ONE adapter for the whole device'], ['Rails', '19 V (J7) · 5 V (J8 display / U1) · 12 V (J9 pH meter) · 3V3_SENS'], ['Protection', 'F1 PTC 3 A · D1 TVS SMBJ18A · D2/D3 ESD'], ['Key ICs', 'U3 5 V buck, U4 12 V buck, U1 AMS1117-3.3, U2 TXS0108E'], ['Ground', 'single GND star net']]
}, sibBoardMesh, {}, new THREE.Vector3(0, 0.55, -5.9));
// mounting holes
[[-7.4, -4.9], [7.4, -4.9], [-7.4, 4.9], [7.4, 4.9]].forEach(([hx, hz]) => {
  cyl(sib, 0.22, 0.22, 0.2, M.hole, hx, 0.16, hz, 16);
});
// silk border frame
box(sib, 15.4, 0.012, 0.05, M.white, 0, 0.168, -5.15);
box(sib, 15.4, 0.012, 0.05, M.white, 0, 0.168, 5.15);

// ------------------------------- J1 19 V DC input jack ------------------
{
  const g = grp(sib, -7.35, 0.16, -2.6);
  box(g, 1.1, 0.6, 1.0, M.black, 0, 0.3, 0);
  const ring = cyl(g, 0.3, 0.3, 0.2, M.metal, -0.52, 0.32, 0, 18); ring.rotation.z = Math.PI / 2;
  const bore = cyl(g, 0.16, 0.16, 0.26, M.hole, -0.56, 0.32, 0, 14); bore.rotation.z = Math.PI / 2;
  addPart('J1', {
    name: 'J1 · 19 V DC input jack (single input)', type: 'CONNECTOR',
    short: 'J1 · 19 V DC input jack',
    desc: '5.5 x 2.1 mm DC barrel jack on the SIB - the ONE power input of the whole SkinShield device. It takes the 19 V 65 W adapter (PS1) and passes it through SW1 and F1 to the 19 V bus that feeds the Jetson (J7), the 5 V / 3.3 V sensor + display rails (U3 / U1) and the 12 V pH-meter rail (U4). 0.05 ohm contact is included in the model.',
    specs: [['Type', 'DC barrel jack 5.5 x 2.1 mm'], ['Input', 'PS1 19 V DC - single input'], ['Pin P', '+19 V → SW1 → F1'], ['Pin N', 'GND (0 V)'], ['Contact', '0.05 Ω (model)']]
  }, g, { P: new THREE.Vector3(0.6, 0.36, 0.3), N: new THREE.Vector3(0.6, 0.36, -0.3) }, new THREE.Vector3(0, 1.05, 0));
}

// ------------------------------- SW1 power switch -----------------------
{
  const g = grp(sib, -5.8, 0.16, -4.0);
  box(g, 1.2, 0.34, 0.72, M.black, 0, 0.17, 0);
  box(g, 0.62, 0.26, 0.5, M.orange, 0, 0.45, 0);          // rocker (ON)
  box(g, 0.2, 0.28, 0.52, M.metal, -0.63, 0.2, 0);
  box(g, 0.2, 0.28, 0.52, M.metal, 0.63, 0.2, 0);
  addPart('SW1', {
    name: 'SW1 · power rocker switch (ON/OFF)', type: 'SWITCH',
    short: 'SW1 · power switch',
    desc: 'Rocker switch in the 19 V input line between J1 and F1. It switches the whole device on/off with one press (Jetson, display, sensor rails, pH meter). Rated 19 V DC, 3 A. 0.02 ohm contact resistance is included in the model.',
    specs: [['Rating', '19 V DC · 3 A'], ['Between', 'J1 P (V19_JACK) → F1 pin 1 (V19_SW)'], ['Contact', '0.02 Ω (model)'], ['Use', 'Master ON/OFF for the whole device']]
  }, g, { 1: new THREE.Vector3(-0.7, 0.3, 0), 2: new THREE.Vector3(0.7, 0.3, 0) }, new THREE.Vector3(0, 1.0, 0));
}

// ------------------------------- F1 PTC fuse 3 A -------------------------
{
  const g = grp(sib, -4.35, 0.16, -4.0);
  box(g, 1.0, 0.5, 0.62, M.orange, 0, 0.25, 0);
  box(g, 0.62, 0.02, 0.5, M.cream, 0, 0.51, 0);
  box(g, 0.16, 0.52, 0.64, M.chip, 0, 0.25, 0);
  addPart('F1', {
    name: 'F1 · PTC resettable fuse 3 A (19 V bus)', type: 'FUSE',
    short: 'F1 · PTC fuse 3 A',
    desc: 'PTC resettable fuse, 3 A hold (30 V class), in series with the single 19 V input. Protects the 19 V bus, the buck converters and the wiring if any load or cable shorts. The design input current is 1.80 A at 19 V (34.3 W total), so F1 never trips in normal use. 0.05 ohm cold resistance is modelled.',
    specs: [['Hold current', '3 A (30 V class)'], ['Cold resistance', '0.05 Ω (model)'], ['Between', 'V19_SW → V19_BUS'], ['Design current', '1.804 A @ 19 V (34.3 W total)']]
  }, g, { 1: new THREE.Vector3(-0.55, 0.34, 0), 2: new THREE.Vector3(0.55, 0.34, 0) }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- D1 TVS SMBJ18A --------------------------
{
  const g = grp(sib, -2.85, 0.16, -4.05);
  box(g, 0.55, 0.3, 0.36, M.chip, 0.05, 0.15, 0);
  box(g, 0.12, 0.32, 0.38, M.metal, -0.22, 0.15, 0);       // cathode band
  box(g, 0.08, 0.12, 0.28, M.metal, -0.33, 0.12, 0);
  box(g, 0.08, 0.12, 0.28, M.metal, 0.38, 0.12, 0);
  addPart('D1', {
    name: 'D1 · TVS SMBJ18A clamp (19 V bus)', type: 'TVS DIODE',
    short: 'D1 · TVS SMBJ18A',
    desc: 'Transient voltage suppressor across the 19 V bus and GND (SMBJ18A: 18 V stand-off, clamps above ~20 V). Protects the Jetson J16 input (20 V max), the buck converters and the pH meter from adapter plug-in spikes. Reverse biased in normal operation; modelled as 10 Mohm off-state leakage.',
    specs: [['Stand-off', '18 V'], ['Clamp', 'SMBJ18A (clamps 20-29 V on spikes)'], ['Between', 'V19_BUS → GND'], ['Leakage model', '10 MΩ']]
  }, g, { p: new THREE.Vector3(-0.32, 0.24, 0), n: new THREE.Vector3(0.32, 0.24, 0) }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- 19 V input bulk caps --------------------
{
  const g = grp(sib, -6.25, 0.16, -1.0);
  cyl(g, 0.46, 0.46, 0.9, M.tant, 0, 0.45, 0, 22);
  cyl(g, 0.46, 0.46, 0.04, M.metal, 0, 0.92, 0, 22);
  box(g, 0.1, 0.9, 0.14, M.chip, -0.42, 0.45, 0.15);        // negative stripe
  addPart('C1', {
    name: 'C1 · 100 µF / 35 V electrolytic (19 V input bulk)', type: 'CAPACITOR',
    short: 'C1 · 100 µF 35 V',
    desc: 'Bulk electrolytic capacitor on the 19 V bus right after F1. Supplies the pulsed input currents of the two buck converters (U3 5 V, U4 12 V) and stabilises the 19 V rail. 35 V rating leaves margin over the 19 V input. Documented, not in the DC operating-point model.',
    specs: [['Value', '100 µF'], ['Voltage', '35 V'], ['Net', 'V19_BUS → GND'], ['Placement', '19 V bus, after F1']]
  }, g, { p: new THREE.Vector3(-0.4, 0.3, 0), n: new THREE.Vector3(0.4, 0.3, 0) }, new THREE.Vector3(0, 1.35, 0));
}
{
  const g = grp(sib, -4.9, 0.16, -1.0);
  box(g, 0.36, 0.24, 0.26, M.ceramic, 0, 0.12, 0);
  box(g, 0.36, 0.05, 0.22, M.metal, 0, 0.09, 0);
  addPart('C2', {
    name: 'C2 · 100 nF / 50 V ceramic (19 V HF decoupling)', type: 'CAPACITOR',
    short: 'C2 · 100 nF',
    desc: 'High-frequency ceramic decoupling on the 19 V bus (next to C1). Shunts switching noise from the U3 / U4 buck converters. Documented, not in the DC model.',
    specs: [['Value', '100 nF'], ['Voltage', '50 V'], ['Net', 'V19_BUS → GND'], ['Placement', '19 V bus, after F1']]
  }, g, { p: new THREE.Vector3(-0.22, 0.3, 0), n: new THREE.Vector3(0.22, 0.3, 0) }, new THREE.Vector3(0, 0.8, 0));
}

// ------------------------------- U3 19 V -> 5 V buck ---------------------
{
  const g = grp(sib, -0.9, 0.16, -3.15);
  box(g, 2.6, 0.06, 1.6, M.senPcb, 0, 0.03, 0);             // module PCB
  box(g, 1.1, 0.3, 0.9, M.chip, -0.35, 0.21, 0.1);          // regulator IC
  box(g, 0.55, 0.25, 0.55, M.chip, 0.65, 0.18, -0.35);      // inductor
  box(g, 0.45, 0.2, 0.4, M.chip, 0.7, 0.16, 0.35);
  [[-1.1, -0.5], [1.1, -0.5], [-1.1, 0.5], [1.1, 0.5]].forEach(([hx, hz]) => cyl(g, 0.09, 0.09, 0.5, M.gold, hx, 0.25, hz, 10));
  addPart('U3', {
    name: 'U3 · 19 V → 5 V buck converter (2.5 A)', type: 'REGULATOR',
    short: 'U3 · 5 V buck 2.5 A',
    desc: 'Step-down (buck) regulator module Pololu D24V22F5: 6.5-36 V input, 5 V 2.5 A output. It makes the device 5 V rail V5_SYS from the 19 V bus - the 7-inch display (through J8) and the 3.3 V sensor LDO (U1) run from it. This is why the screen and the sensors need no adapter of their own: one 19 V input feeds everything.',
    specs: [['Input', '19 V bus (6.5-36 V)'], ['Output', '5.0 V · 2.5 A max'], ['Design load', '1.486 A = display 1.469 A + U1 8.5 mA + LED 9 mA'], ['Efficiency', '~90 % (model)'], ['Design V5_SYS', '4.955 V']]
  }, g, { IN: new THREE.Vector3(-1.1, 0.36, -0.5), GND_IN: new THREE.Vector3(-1.1, 0.36, 0.5), OUT: new THREE.Vector3(1.1, 0.36, -0.5), GND_OUT: new THREE.Vector3(1.1, 0.36, 0.5) }, new THREE.Vector3(0, 1.15, 0));
}

// ------------------------------- U4 19 V -> 12 V buck --------------------
{
  const g = grp(sib, 2.1, 0.16, -3.15);
  box(g, 2.6, 0.06, 1.6, M.senPcb, 0, 0.03, 0);             // module PCB
  box(g, 1.1, 0.3, 0.9, M.chip, -0.35, 0.21, 0.1);          // regulator IC
  box(g, 0.55, 0.25, 0.55, M.chip, 0.65, 0.18, -0.35);      // inductor
  box(g, 0.45, 0.2, 0.4, M.chip, 0.7, 0.16, 0.35);
  [[-1.1, -0.5], [1.1, -0.5], [-1.1, 0.5], [1.1, 0.5]].forEach(([hx, hz]) => cyl(g, 0.09, 0.09, 0.5, M.gold, hx, 0.25, hz, 10));
  addPart('U4', {
    name: 'U4 · 19 V → 12 V buck converter (2.3 A)', type: 'REGULATOR',
    short: 'U4 · 12 V buck 2.3 A',
    desc: 'Step-down (buck) regulator module Pololu D36V28F12: 14-50 V input, 12 V 2.3 A output. It makes the 12 V rail V12_SYS from the 19 V bus and feeds the SevenExcellence pH meter through J9 (12 V DC IN, 10 W = 0.828 A design), so the pH meter is powered from the same single 19 V input instead of its own mains adapter.',
    specs: [['Input', '19 V bus (14-50 V)'], ['Output', '12.0 V · 2.3 A max'], ['Design load', '0.828 A = 9.86 W (pH meter)'], ['Efficiency', '~92 % (model)'], ['Design V12_SYS', '11.975 V']]
  }, g, { IN: new THREE.Vector3(-1.1, 0.36, -0.5), GND_IN: new THREE.Vector3(-1.1, 0.36, 0.5), OUT: new THREE.Vector3(1.1, 0.36, -0.5), GND_OUT: new THREE.Vector3(1.1, 0.36, 0.5) }, new THREE.Vector3(0, 1.15, 0));
}

// ------------------------------- U1 AMS1117-3.3 LDO ----------------------
{
  const g = grp(sib, 4.6, 0.16, -3.4);
  box(g, 1.0, 0.4, 0.8, M.chip, 0, 0.2, 0);
  box(g, 0.55, 0.12, 0.3, M.chipTop, 0, 0.44, -0.15);       // top marking
  box(g, 0.55, 0.12, 0.55, M.metal, 0, 0.12, 0.52);         // tab
  [-0.3, 0, 0.3].forEach((lx) => box(g, 0.1, 0.12, 0.28, M.metal, lx, 0.07, -0.52));
  addPart('U1', {
    name: 'U1 · AMS1117-3.3 LDO regulator (sensor rail)', type: 'REGULATOR',
    short: 'U1 · AMS1117-3.3 LDO',
    desc: 'Dedicated 3.3 V low-dropout regulator (AMS1117-3.3, 800 mA). Input V5_SYS from the U3 buck, output the separate sensor rail V3V3_SENS. This is the ONLY supply for the sensor VDD pins - sensors never run from a Jetson 3V3 pin. Design load 3.504 mA (SHT85 1.5 mA + MLX90614 2.0 mA + I2C pull-ups); input current 8.5 mA; dissipation 5.8 mW.',
    specs: [['Output', '3.3 V · 800 mA'], ['Dropout', '~1.1 V @ 1 A'], ['Input', 'V5_SYS 4.955 V (U3 buck)'], ['Design load', '3.504 mA → V3V3_SENS 3.3000 V'], ['Dissipation', '5.8 mW (design)'], ['Decoupling', 'C10 10 µF + C11 100 nF in, C12 22 µF out']]
  }, g, { IN: new THREE.Vector3(-0.65, 0.3, 0), OUT: new THREE.Vector3(0.65, 0.3, 0), GND: new THREE.Vector3(0, 0.3, 0.5) }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- small ceramic caps (rows) ---------------
function smallCap(id, x, z, title, descText, specs) {
  const g = grp(sib, x, 0.16, z);
  box(g, 0.4, 0.24, 0.26, M.ceramic, 0, 0.12, 0);
  box(g, 0.4, 0.05, 0.22, M.metal, 0, 0.09, 0);
  addPart(id, {
    name: id + ' · ' + title, type: 'CAPACITOR', short: id + ' · ' + title,
    desc: descText, specs
  }, g, { p: new THREE.Vector3(-0.24, 0.3, 0), n: new THREE.Vector3(0.24, 0.3, 0) }, new THREE.Vector3(0, 0.78, 0));
}
smallCap('C3', -2.9, -1.3, '10 µF 35 V (U3 in)', 'Input capacitor at the U3 5 V buck module (V19_BUS to GND). Supplies the buck switching current pulses. Documented, not in the DC model.', [['Value', '10 µF'], ['Voltage', '35 V'], ['Net', 'V19_BUS → GND'], ['Placement', 'U3 input']]);
smallCap('C4', -2.0, -1.3, '100 nF (U3 in)', 'High-frequency input decoupling at U3 (V19_BUS to GND). Documented, not in the DC model.', [['Value', '100 nF'], ['Voltage', '50 V'], ['Net', 'V19_BUS → GND'], ['Placement', 'U3 input']]);
smallCap('C5', -1.1, -1.3, '22 µF 16 V (U3 out)', 'Output capacitor on the 5 V rail V5_SYS at U3 (22 µF ceramic). Stabilises the buck loop and the display load step. Documented, not in the DC model.', [['Value', '22 µF'], ['Voltage', '16 V'], ['Net', 'V5_SYS → GND'], ['Placement', 'U3 output']]);
smallCap('C6', -0.2, -1.3, '100 nF (U3 out)', 'High-frequency output decoupling at U3 on V5_SYS. Documented, not in the DC model.', [['Value', '100 nF'], ['Voltage', '16 V'], ['Net', 'V5_SYS → GND'], ['Placement', 'U3 output']]);
smallCap('C7', 0.8, -1.3, '10 µF 35 V (U4 in)', 'Input capacitor at the U4 12 V buck module (V19_BUS to GND). Supplies the buck switching current pulses. Documented, not in the DC model.', [['Value', '10 µF'], ['Voltage', '35 V'], ['Net', 'V19_BUS → GND'], ['Placement', 'U4 input']]);
smallCap('C8', 1.7, -1.3, '100 nF (U4 in)', 'High-frequency input decoupling at U4 (V19_BUS to GND). Documented, not in the DC model.', [['Value', '100 nF'], ['Voltage', '50 V'], ['Net', 'V19_BUS → GND'], ['Placement', 'U4 input']]);
smallCap('C9', 2.6, -1.3, '22 µF 16 V (U4 out)', 'Output capacitor on the 12 V rail V12_SYS at U4 (22 µF ceramic). Stabilises the buck loop for the pH-meter cable. Documented, not in the DC model.', [['Value', '22 µF'], ['Voltage', '16 V'], ['Net', 'V12_SYS → GND'], ['Placement', 'U4 output']]);
smallCap('C10', 3.6, -2.1, '10 µF 10 V (U1 in)', 'Input capacitor on V5_SYS at the U1 3.3 V LDO (10 µF ceramic). Documented, not in the DC model.', [['Value', '10 µF'], ['Voltage', '10 V'], ['Net', 'V5_SYS → GND'], ['Placement', 'U1 input']]);
smallCap('C11', 4.5, -2.1, '100 nF (U1 in)', 'High-frequency input decoupling at U1 on V5_SYS. Documented, not in the DC model.', [['Value', '100 nF'], ['Voltage', '16 V'], ['Net', 'V5_SYS → GND'], ['Placement', 'U1 input']]);
smallCap('C12', 5.5, -2.1, '22 µF 10 V (U1 out)', 'Output capacitor on V3V3_SENS at U1 (22 µF; required by the AMS1117 for stability). Documented, not in the DC model.', [['Value', '22 µF'], ['Voltage', '10 V'], ['Net', 'V3V3_SENS → GND'], ['Placement', 'U1 output']]);

// ------------------------------- 5 V power LED ----------------------------
chipResistor('R_LED', 3.6, 0.0, '330 Ω LED resistor', 'Series resistor for the 5 V power indicator LED, from V5_SYS to LED1 anode. Current ~9 mA at 4.955 V (design).', [['Value', '330 Ω'], ['Net', 'V5_SYS → LED1 anode'], ['Current', '~9 mA (design)']]);
{
  const g = grp(sib, 4.5, 0.16, 0.0);
  box(g, 0.34, 0.24, 0.24, M.led, 0, 0.3, 0);
  box(g, 0.2, 0.1, 0.26, M.white, 0, 0.3, 0);
  addPart('LED1', {
    name: 'LED1 · 5 V power-on indicator LED', type: 'LED',
    short: 'LED1 · 5 V power LED',
    desc: 'Green indicator LED on the 5 V rail V5_SYS (through R_LED 330 Ω). It lights as soon as the single 19 V input is switched on and the U3 5 V buck is running - a quick check that the SIB and the display rail are alive before the Jetson boots.',
    specs: [['Colour', 'green'], ['Net', 'V5_SYS → R_LED → LED1 → GND'], ['Current', '~9 mA (design)'], ['Meaning', '5 V rail present']]
  }, g, { a: new THREE.Vector3(-0.28, 0.3, 0), k: new THREE.Vector3(0.28, 0.3, 0) }, new THREE.Vector3(0, 0.9, 0));
}

// ------------------------------- U2 TXS0108E -----------------------------
{
  const g = grp(sib, 1.0, 0.16, 0.9);
  box(g, 1.7, 0.24, 0.95, M.chip, 0, 0.2, 0);
  box(g, 1.2, 0.04, 0.5, M.chipTop, 0, 0.34, 0);
  for (let i = 0; i < 10; i++) {
    const lz = -0.42 + i * 0.093;
    box(g, 0.16, 0.08, 0.05, M.metal, -0.93, 0.12, lz);
    box(g, 0.16, 0.08, 0.05, M.metal, 0.93, 0.12, lz);
  }
  addPart('U2', {
    name: 'U2 · TXS0108E I²C level translator / bus buffer', type: 'IC',
    short: 'U2 · TXS0108E I²C buffer',
    desc: '8-bit bidirectional level translator (TXS0108E) between the Jetson I2C1 pins and the sensor bus. A side is referenced to VCCA = V3V3_JET (Jetson pin 1, logic reference only). B side is referenced to VCCB = V3V3_SENS. This isolates the Jetson pins from the sensor bus capacitance and protects them.',
    specs: [['VCCA', 'V3V3_JET (3.3000 V)'], ['VCCB', 'V3V3_SENS (3.3000 V)'], ['OE', 'tied high'], ['Decoupling', 'C13 100 nF (VCCB), C14 100 nF (VCCA)'], ['Pass model', '5 Ω per line']]
  }, g, {
    VCCA: new THREE.Vector3(-0.95, 0.2, -0.35), SDA_A: new THREE.Vector3(-0.95, 0.2, 0.05), SCL_A: new THREE.Vector3(-0.95, 0.2, 0.45),
    SDA_B: new THREE.Vector3(0.95, 0.2, -0.15), SCL_B: new THREE.Vector3(0.95, 0.2, 0.25), VCCB: new THREE.Vector3(0.95, 0.2, 0.75),
    GND: new THREE.Vector3(0, 0.2, -0.48)
  }, new THREE.Vector3(0, 0.95, 0));
}
smallCap('C13', 2.1, 1.9, '100 nF (U2 VCCB)', 'Decoupling capacitor on U2 VCCB (V3V3_SENS). Documented, not in the DC model.', [['Value', '100 nF'], ['Net', 'V3V3_SENS → GND']]);
smallCap('C14', -0.7, 1.6, '100 nF (U2 VCCA)', 'Decoupling capacitor on U2 VCCA (V3V3_JET). Documented, not in the DC model.', [['Value', '100 nF'], ['Net', 'V3V3_JET → GND']]);

// ------------------------------- chip resistors --------------------------
function chipResistor(id, x, z, labelText, desc, specs, lvl = 0) {
  const g = grp(sib, x, 0.16, z);
  box(g, 0.62, 0.16, 0.3, M.chip, 0, 0.08, 0);
  box(g, 0.5, 0.03, 0.2, M.chipTop, 0, 0.17, 0);
  box(g, 0.1, 0.14, 0.28, M.metal, -0.33, 0.08, 0);
  box(g, 0.1, 0.14, 0.28, M.metal, 0.33, 0.08, 0);
  addPart(id, {
    name: id + ' · ' + labelText, type: 'RESISTOR', short: id + ' · ' + labelText,
    desc, specs
  }, g, { 1: new THREE.Vector3(-0.42, 0.16, 0), 2: new THREE.Vector3(0.42, 0.16, 0) }, new THREE.Vector3(0, 0.7 + lvl * 1.0, 0));
}
chipResistor('Rpu_SDA_A', 0.0, 2.4, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SDA, Jetson side: SDA_JET pulled to V3V3_JET.', [['Value', '4.7 kΩ'], ['Net', 'V3V3_JET → SDA_JET'], ['Side', 'Jetson (A)']]);
chipResistor('Rpu_SCL_A', 0.0, 2.9, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SCL, Jetson side: SCL_JET pulled to V3V3_JET.', [['Value', '4.7 kΩ'], ['Net', 'V3V3_JET → SCL_JET'], ['Side', 'Jetson (A)']], 1);
chipResistor('Rpu_SDA_B', 2.6, 2.4, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SDA, sensor side: SDA_B pulled to V3V3_SENS. With the 200 pF bus budget the 30-70% rise time is 0.788 us (I2C 100 kHz Standard-mode limit 1.0 us).', [['Value', '4.7 kΩ'], ['Net', 'V3V3_SENS → SDA_B'], ['Side', 'Sensor (B)']]);
chipResistor('Rpu_SCL_B', 2.6, 2.9, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SCL, sensor side: SCL_B pulled to V3V3_SENS.', [['Value', '4.7 kΩ'], ['Net', 'V3V3_SENS → SCL_B'], ['Side', 'Sensor (B)']], 1);
chipResistor('Rs_SDA', 3.8, 2.4, '33 Ω series', '33 Ω series protection resistor in SDA between U2 B side (SDA_B) and the sensor bus (SDA_SENS): limits fault current and damps ringing on the sensor cable.', [['Value', '33 Ω'], ['Net', 'SDA_B → SDA_SENS']]);
chipResistor('Rs_SCL', 3.8, 2.9, '33 Ω series', '33 Ω series protection resistor in SCL between U2 B side (SCL_B) and the sensor bus (SCL_SENS).', [['Value', '33 Ω'], ['Net', 'SCL_B → SCL_SENS']], 1);

// ------------------------------- ESD diodes D2/D3 ------------------------
function esdDiode(id, x, z, net, lvl = 0) {
  const g = grp(sib, x, 0.16, z);
  box(g, 0.42, 0.28, 0.32, M.chip, 0, 0.14, 0);
  box(g, 0.1, 0.3, 0.34, M.metal, -0.21, 0.14, 0);
  box(g, 0.08, 0.12, 0.26, M.metal, 0.27, 0.12, 0);
  addPart(id, {
    name: id + ' · ESD protection diode', type: 'ESD DIODE', short: id + ' · ESD diode',
    desc: 'PESD ESD clamp on the sensor bus line ' + net + ' to GND. Reverse biased in normal operation; 10 Mohm off-state leakage is modelled.',
    specs: [['Net', net + ' → GND'], ['Clamp', 'PESD 5 V class']]
  }, g, { p: new THREE.Vector3(-0.22, 0.24, 0), n: new THREE.Vector3(0.26, 0.24, 0) }, new THREE.Vector3(0, 0.85 + lvl * 0.8, 0));
}
esdDiode('D2', 3.0, 3.8, 'SDA_SENS');
esdDiode('D3', 3.9, 3.8, 'SCL_SENS', 1);

// ------------------------------- J2 harness header (4 pin) --------------
{
  const g = grp(sib, 7.15, 0.16, -4.2);
  box(g, 0.56, 0.5, 1.95, M.black, 0, 0.25, 0);
  const zs = [-0.75, -0.25, 0.25, 0.75];
  const nm = ['3V3', 'SDA1', 'SCL1', 'GND'];
  zs.forEach((pz) => box(g, 0.13, 0.42, 0.13, M.gold, 0, 0.5, pz));
  const pins = {};
  nm.forEach((n, i) => pins[n] = new THREE.Vector3(0, 0.6, zs[i]));
  addPart('J2', {
    name: 'J2 · harness header to Jetson 40-pin (4 pins)', type: 'CONNECTOR',
    short: 'J2 · harness header (4 pins)',
    desc: '4-pin header on the SIB wired to the Jetson Orin Nano 40-pin header. Carries ONLY: 3V3 (Jetson pin 1 -> V3V3_JET, the U2 A-side logic reference, 0.1 A limit), SDA1 (pin 3), SCL1 (pin 5) and GND (pin 6). The Jetson 40-pin 5 V pin is not used: the SIB makes its own 5 V and 3.3 V rails from the single 19 V input.',
    specs: [['Pin 1', '3V3 ← Jetson pin 1 (ref only, 0.1 A max)'], ['Pin 2', 'SDA1 ↔ Jetson pin 3'], ['Pin 3', 'SCL1 ↔ Jetson pin 5'], ['Pin 4', 'GND ↔ Jetson pin 6']]
  }, g, pins, new THREE.Vector3(0, 1.0, 0));
}

// ------------------------------- J3/J4 sensor connectors ----------------
const JX = { J3: -1.2, J4: 1.8 };
const JNN = { J3: 'SHT85', J4: 'MLX90614' };
for (const [jid, zc] of Object.entries(JX)) {
  const g = grp(sib, 7.15, 0.16, zc);
  box(g, 0.56, 0.5, 2.12, M.black, 0, 0.25, 0);
  const zs = [-0.75, -0.25, 0.25, 0.75];
  const nm = ['VDD', 'SDA', 'SCL', 'GND'];
  zs.forEach((pz) => box(g, 0.13, 0.42, 0.13, M.gold, 0, 0.5, pz));
  const pins = {};
  nm.forEach((n, i) => pins[n] = new THREE.Vector3(0, 0.6, zs[i]));
  addPart(jid, {
    name: jid + ' · ' + JNN[jid] + ' connector', type: 'CONNECTOR',
    short: jid + ' · ' + JNN[jid],
    desc: '4-pin connector on the SIB (VDD, SDA, SCL, GND) for the ' + JNN[jid] + ' sensor breakout board. 0.05 ohm per contact is modelled; the sensor-side ground joins the main GND only through this contact.',
    specs: [['Pins', '1 VDD · 2 SDA · 3 SCL · 4 GND'], ['Contact', '0.05 Ω per pin'], ['Bus', 'V3V3_SENS / SDA_SENS / SCL_SENS']]
  }, g, pins, new THREE.Vector3(0, 1.0, 0));
}

// ------------------------------- J7/J8/J9 power output plugs ------------
function outPlug(id, x, title, pinP, pinN, descText, specs) {
  const g = grp(sib, x, 0.16, -4.75);
  box(g, 0.9, 0.5, 0.56, M.black, 0, 0.25, 0);
  box(g, 0.12, 0.44, 0.2, M.gold, -0.25, 0.5, 0);
  box(g, 0.12, 0.44, 0.2, M.gold, 0.25, 0.5, 0);
  const pins = {};
  pins[pinP] = new THREE.Vector3(-0.25, 0.56, 0);
  pins[pinN] = new THREE.Vector3(0.25, 0.56, 0);
  addPart(id, { name: id + ' · ' + title, type: 'CONNECTOR', short: id + ' · ' + title.split(' →')[0], desc: descText, specs }, g, pins, new THREE.Vector3(0, 1.0, 0));
}
outPlug('J7', 3.9, '19 V OUT → Jetson J16 DC jack', '19V', 'GND',
  '2-pin output connector on the SIB 19 V bus. The 19 V cable from J7 goes to the Jetson Orin Nano J16 DC jack (9-20 V, 4.2 A max; design 18.744 V at 0.789 A = 0.8 A board-load model). This is the only supply the Jetson needs.',
  [['Output', '19 V bus (V19_BUS 18.784 V)'], ['Load', 'Jetson J16 · 0.789 A design'], ['Cable', 'J7 → J16 2-wire 19 V cable'], ['Polarity', '19V (+) · GND (-)']]);
outPlug('J8', 4.8, '5 V OUT → 7 in display', '5V', 'GND',
  '2-pin output connector for the 7-inch HDMI monitor power. It taps the U3 buck 5 V rail V5_SYS; the design value at the display is 4.897 V at 1.469 A (1.5 A model) - the display is powered from the same single 19 V input, not from its own adapter and never from the Jetson 40-pin header.',
  [['Output', '5 V rail (V5_SYS 4.955 V)'], ['Load', '7 in display · 1.469 A design (1.5 A model)'], ['Cable', 'J8 → display 5 V lead'], ['Polarity', '5V (+) · GND (-)']]);
outPlug('J9', 5.7, '12 V OUT → SevenExcellence pH meter', '12V', 'GND',
  '2-pin output connector for the SevenExcellence pH meter 12 V DC input. It taps the U4 buck 12 V rail V12_SYS; the design value at the meter is 11.917 V at 0.828 A (9.86 W). The meter runs from the device single 19 V input, so its own mains adapter is not used.',
  [['Output', '12 V rail (V12_SYS 11.975 V)'], ['Load', 'SevenExcellence 12 V DC IN · 0.828 A / 9.86 W'], ['Cable', 'J9 → meter 12 V lead'], ['Polarity', '12V (+) · GND (-)']]);

// ------------------------------- GND star point ---------------------------
{
  const g = grp(sib, 0.5, 0.16, 4.8);
  cyl(g, 0.3, 0.3, 0.14, M.brass, 0, 0.07, 0, 24);
  cyl(g, 0.12, 0.12, 0.34, M.metal, 0, 0.2, 0, 16);
  addPart('GND_REF', {
    name: 'GND star point (0 V reference)', type: 'REFERENCE',
    short: 'GND · 0 V star point',
    desc: 'Single star ground node of the SIB (circuit 0 V). Every GND pin on the board (D1, C1-C14, U1, U2, U3, U4, LED1, J2-J4, J7-J9, D2, D3) returns here - no separate grounds, no ground loops. Sensor grounds return through the connector GND contacts (0.05 ohm).',
    specs: [['Potential', '0 V'], ['Topology', 'single star, separate sensor GND returns'], ['Design shift', '< 0.3 µV']]
  }, g, { g: new THREE.Vector3(0, 0.4, 0) }, new THREE.Vector3(0, 0.9, 0));
}

// =====================================================================
// JETSON ORIN NANO DEV KIT
// =====================================================================
const jetson = new THREE.Group();
jetson.position.set(7.6, 0, -5.0);
scene.add(jetson);
{
  // carrier board
  box(jetson, 10, 0.18, 8, M.jetPcb, 0, 0.09, 0);
  [[-4.7, -3.7], [4.7, -3.7], [-4.7, 3.7], [4.7, 3.7]].forEach(([hx, hz]) => cyl(jetson, 0.16, 0.16, 0.2, M.hole, hx, 0.18, hz, 14));

  // heatsink + fins (over the Orin module, center)
  box(jetson, 4.9, 0.22, 4.1, M.metalDark, 0.5, 0.3, 0.1);
  for (let i = 0; i < 14; i++) {
    const fx = -1.75 + i * 0.33;
    box(jetson, 0.1, 0.72, 3.7, M.metalDark, fx, 0.76, 0.1);
  }
  // module visible edge
  box(jetson, 5.4, 0.12, 4.6, M.black, 0.5, 0.22, 0.1);

  // 40-pin header block
  box(jetson, 1.15, 0.52, 5.45, M.black, -4.55, 0.44, 0);
  // 40 gold pins
  for (let col = 0; col < 20; col++) {
    const pz = 2.47 - col * 0.26;
    box(jetson, 0.12, 0.42, 0.12, M.gold, -4.7, 0.78, pz);
    box(jetson, 0.12, 0.42, 0.12, M.gold, -4.4, 0.78, pz);
  }
  // pin 1 marker
  cyl(jetson, 0.08, 0.08, 0.03, M.white, -3.95, 0.19, 2.47, 12);

  // USB-A host ports (right edge, 4)
  for (let i = 0; i < 4; i++) {
    const uz = -2.35 + i * 1.25;
    box(jetson, 0.82, 0.62, 1.18, M.metal, 4.86, 0.5, uz);
    box(jetson, 0.12, 0.28, 0.85, M.hole, 5.24, 0.52, uz);
  }

  // ---- back edge (z = -4): J16 DC jack, J8 DisplayPort, USB-C (data only), RJ45, microSD
  // J16 DC jack (19 V) - barrel
  box(jetson, 1.0, 0.62, 0.72, M.black, -3.3, 0.4, -3.88);
  {
    const ring = cyl(jetson, 0.36, 0.36, 0.12, M.metal, -3.3, 0.42, -4.26, 20); ring.rotation.x = Math.PI / 2;
    const bore = cyl(jetson, 0.25, 0.25, 0.16, M.hole, -3.3, 0.42, -4.28, 18); bore.rotation.x = Math.PI / 2;
  }
  // J8 DisplayPort (DP 1.2, DP++)
  box(jetson, 1.15, 0.44, 0.55, M.metal, -1.55, 0.34, -3.92);
  box(jetson, 0.92, 0.24, 0.1, M.hole, -1.55, 0.34, -4.21);
  // USB-C (data / device / recovery ONLY - not a power input on the Orin Nano dev kit)
  box(jetson, 0.62, 0.3, 0.5, M.metalDark, -0.45, 0.28, -3.92);
  box(jetson, 0.44, 0.12, 0.1, M.hole, -0.45, 0.28, -4.19);
  // RJ45 gigabit Ethernet
  box(jetson, 1.3, 0.72, 0.78, M.metal, 1.05, 0.5, -3.96);
  box(jetson, 0.95, 0.4, 0.1, M.hole, 1.05, 0.46, -4.36);
  // microSD
  box(jetson, 0.9, 0.14, 0.36, M.metalDark, 2.85, 0.2, -3.96);

  // ---- CSI connectors J20 (CAM0) / J21 (CAM1): 22-pin, 0.5 mm
  for (const [cx, used] of [[-3.85, true], [-2.72, false]]) {
    box(jetson, 0.95, 0.34, 0.66, M.black, cx, 0.34, 3.08);
    box(jetson, 0.78, 0.06, 0.16, M.gold, cx, 0.52, 3.28);   // contact row (front)
    if (used) box(jetson, 0.95, 0.04, 0.08, M.led, cx, 0.52, 2.74); // CAM0 active marker
  }
  // misc IC + status LED
  box(jetson, 1.2, 0.16, 0.8, M.chip, 3.3, 0.24, 2.8);
  cyl(jetson, 0.1, 0.1, 0.06, M.led, 4.25, 0.2, 2.4, 12);

  const pins = {
    P1_3V3: new THREE.Vector3(-4.7, 1.0, 2.47),
    P2_5V: new THREE.Vector3(-4.4, 1.0, 2.47),
    P3_SDA1: new THREE.Vector3(-4.7, 1.0, 2.21),
    P5_SCL1: new THREE.Vector3(-4.7, 1.0, 1.69),
    P6_GND: new THREE.Vector3(-4.4, 1.0, 1.69),
    DC_IN: new THREE.Vector3(-3.3, 0.42, -4.36),
    DP: new THREE.Vector3(-1.55, 0.34, -4.26),
    CAM_3V3: new THREE.Vector3(-4.08, 0.55, 3.08),
    CAM_GND: new THREE.Vector3(-3.62, 0.55, 3.08),
    CSI_CAM0: new THREE.Vector3(-3.85, 0.55, 3.42),
    USB1: new THREE.Vector3(5.33, 0.52, -2.35),
    USB2: new THREE.Vector3(5.33, 0.52, -1.10),
    USB3: new THREE.Vector3(5.33, 0.52, 0.15)
  };
  addPart('JETSON', {
    name: 'Jetson Orin Nano Developer Kit', type: 'BOARD',
    short: 'Jetson Orin Nano Dev Kit',
    desc: 'Main compute board. Power enters ONLY through J16 DC jack (barrel, 9-20 V, 4.2 A max) from the SIB 19 V cable (J7), fed by the single 19 V adapter - the USB-C port is data/device/recovery only and cannot power the board. 40-pin header: pin 1 = 3.3 V logic reference for the SIB U2 (0.1 A budget; 3.6 uA drawn), pin 3 = I2C1 SDA1, pin 5 = I2C1 SCL1, pin 6 = GND; pin 2 (5 V) is NOT used - the SIB makes its own 5 V and 3.3 V rails from the 19 V input. Camera: CSI J20 CAM0 (22-pin) supplies 3.3 V (0.26 A budget) to the IMX219 module. Display: J8 DisplayPort 1.2 (DP++) drives the 7 in HDMI monitor through a DP-to-HDMI adapter. USB-A host ports (0.5 A per stacked connector): port 1 = MPA 2 + Corneometer CM 825, port 2 = USB-RS232 adapter for the SevenExcellence pH meter (stack A); port 3 = BLE dongle for the Nonin WristOx2 3150, port 4 spare (stack B).',
    specs: [['Power input', 'J16 DC jack 9-20 V · 18.744 V @ 0.789 A design · 4.2 A max'], ['Board load (model)', '0.8 A @ 19 V = 15.2 W'], ['40-pin pin 1', '3.3 V out 0.1 A max → U2 logic ref only'], ['40-pin pin 2', '5 V out - NOT USED (SIB makes its own 5 V)'], ['I2C1', 'pin 3 SDA1 · pin 5 SCL1 · pin 6 GND'], ['Camera', 'J20 CAM0 22-pin · 3.3 V 0.26 A · IMX219'], ['Display', 'J8 DisplayPort 1.2 (DP++) · no HDMI port'], ['USB-A', '4x 3.2 Gen2 · 3 used: MPA 2, RS232, BLE · 0.5 A/stack'], ['USB-C', 'data / device / recovery only - not a power input']]
  }, jetson, pins, new THREE.Vector3(0, 2.2, 0.4));
}

// =====================================================================
// SENSOR BREAKOUT BOARDS (I2C, powered from V3V3_SENS)
// =====================================================================
const SENSORS = [
  { id: 'SHT85', x: 15.2, z: -6.0, title: 'SHT85 · room temperature + humidity', short: 'SHT85 sensor board', type: 'SENSOR' },
  { id: 'MLX90614', x: 15.2, z: -1.0, title: 'MLX90614 · IR skin thermometer (3 V medical)', short: 'MLX90614 3V board', type: 'SENSOR' }
];
const sensorDesc = {
  SHT85: {
    desc: 'Sensirion SHT85 temperature + relative humidity sensor on a breakout board - the room temperature and room humidity reading. I2C address 0x44 (fixed). VDD 2.15-5.5 V, max measurement current 1.5 mA (600 µA typ), accuracy ±1.5 %RH / ±0.1 °C typ, 0.01 resolution. Chip pins: 1 SCL, 2 VDD, 3 VSS, 4 SDA. Supplied from V3V3_SENS (3.2999 V design at the pin) via J3.',
    specs: [['Reads', 'Room temperature + room humidity'], ['I2C address', '0x44'], ['VDD limit', '2.15 → 5.5 V'], ['Pin voltage', '3.2999 V (design)'], ['Current', '1.5 mA max'], ['Chip pins', '1 SCL · 2 VDD · 3 VSS · 4 SDA']]
  },
  MLX90614: {
    desc: 'Melexis MLX90614 3 V medical-accuracy (D) infrared thermometer on a breakout board, TO-39 metal can - the non-contact skin temperature reading. One sensor is repositioned over the lesion, the perilesional skin and the contralateral site (three spot readings per cycle). I2C/SMBus address 0x5A. VDD 2.6-3.6 V only (the 3 V medical version; never fit the 5 V "A" version), max supply current 2.0 mA, ±0.2 °C medical accuracy in the body range. TO-39 pins: 1 SCL/Vz, 2 SDA/PWM, 3 VDD, 4 VSS. Supplied from V3V3_SENS (3.2999 V design) via J4.',
    specs: [['Reads', 'Lesion / perilesional / contralateral skin temperature'], ['I2C address', '0x5A'], ['VDD limit', '2.6 → 3.6 V (3 V medical version only)'], ['Pin voltage', '3.2999 V (design)'], ['Current', '2.0 mA max'], ['Chip pins', '1 SCL · 2 SDA · 3 VDD · 4 VSS'], ['Accuracy', '±0.2 °C medical (body range)']]
  }
};

for (const s of SENSORS) {
  const g = new THREE.Group();
  g.position.set(s.x, 0, s.z);
  scene.add(g);
  box(g, 3.2, 0.16, 2.1, M.senPcb, 0, 0.08, 0);
  [[-1.42, -0.88], [1.42, -0.88], [-1.42, 0.88], [1.42, 0.88]].forEach(([hx, hz]) => cyl(g, 0.1, 0.1, 0.18, M.hole, hx, 0.16, hz, 12));
  // 4-pin header on left edge
  box(g, 0.45, 0.45, 2.0, M.black, -1.32, 0.225, 0);
  const pz = [-0.75, -0.25, 0.25, 0.75];
  pz.forEach((z) => box(g, 0.13, 0.4, 0.13, M.gold, -1.32, 0.46, z));
  // decoupling cap
  box(g, 0.28, 0.16, 0.2, M.ceramic, 0.55, 0.24, -0.75);
  // sensor chip per kind
  if (s.id === 'SHT85') {
    box(g, 0.95, 0.5, 0.75, M.white, 0.15, 0.41, 0.05);
    box(g, 0.5, 0.04, 0.36, M.dark, 0.15, 0.67, 0.05);       // sensing opening
    [-0.55, -0.25, 0.05, 0.35].forEach((px) => box(g, 0.08, 0.28, 0.08, M.metal, px, 0.16, 0.55));
  } else {
    cyl(g, 0.48, 0.48, 0.62, M.metal, 0.15, 0.49, 0.05, 24);   // TO-39 can
    cyl(g, 0.3, 0.3, 0.04, M.dark, 0.15, 0.82, 0.05, 20);      // optical window
    [-0.55, -0.25, 0.05, 0.35].forEach((px) => box(g, 0.08, 0.25, 0.08, M.metal, px, 0.18, 0.55));
  }
  const pins = {
    VDD: new THREE.Vector3(-1.32, 0.64, -0.75),
    SDA: new THREE.Vector3(-1.32, 0.64, -0.25),
    SCL: new THREE.Vector3(-1.32, 0.64, 0.25),
    GND: new THREE.Vector3(-1.32, 0.64, 0.75)
  };
  addPart(s.id, { name: s.title, type: 'SENSOR', short: s.short, desc: sensorDesc[s.id].desc, specs: sensorDesc[s.id].specs }, g, pins, new THREE.Vector3(0, 1.25, 0.2));
}

// =====================================================================
// 19 V DC POWER ADAPTER (PS1) - the single input of the whole device
// =====================================================================
const psu = new THREE.Group();
psu.position.set(-22.0, 0, -2.4);
scene.add(psu);
{
  box(psu, 4.8, 2.2, 3.0, M.black, 0, 1.1, 0);
  box(psu, 3.8, 0.05, 2.2, M.cream, 0, 2.23, 0);                 // rating label
  box(psu, 1.7, 0.03, 0.3, M.orange, -0.85, 2.26, 0.62);        // 19 V marker band
  const sr = cyl(psu, 0.18, 0.24, 0.5, M.metalDark, 2.48, 0.78, 0, 16); sr.rotation.z = Math.PI / 2; // strain relief
  addPart('PS1', {
    name: 'PS1 · 19 V 65 W DC adapter (single input)', type: 'POWER SOURCE',
    short: 'PS1 · 19 V DC adapter (single input)',
    desc: 'External 19 V DC power adapter (19 V 3.42 A, 65 W, 5.5 x 2.1 mm barrel) - the ONE power input of the whole SkinShield device. Its barrel plug goes into J1 on the SIB; the SIB then distributes 19 V to the Jetson J16 (through J7), makes 5 V for the display and the sensor LDO (U3) and makes 12 V for the pH meter (U4). The Jetson USB-C port is data/device/recovery only and cannot power the board. Design input 1.804 A at 19 V (34.3 W total).',
    specs: [['Output', '19 V DC · 3.42 A (65 W)'], ['Design input', '1.804 A @ 19 V = 34.3 W total'], ['Connector', '5.5 x 2.1 mm barrel → SIB J1'], ['Loads', 'Jetson 15.2 W + display 7.4 W + pH meter 9.9 W + SIB'], ['Single input', 'YES - feeds screen, sensors and board']]
  }, psu, { out: new THREE.Vector3(2.76, 0.78, 0) }, new THREE.Vector3(0, 2.9, 0));
}

// =====================================================================
// CAMERA - Raspberry Pi Camera Module v2 (IMX219) on CSI J20 CAM0
// =====================================================================
const cameraMod = new THREE.Group();
cameraMod.position.set(-5.2, 0, -12.2);
scene.add(cameraMod);
{
  box(cameraMod, 2.7, 0.16, 2.7, M.senPcb, 0, 0.08, 0);
  [[-1.17, -1.17], [1.17, -1.17], [-1.17, 1.17], [1.17, 1.17]].forEach(([hx, hz]) => cyl(cameraMod, 0.09, 0.09, 0.18, M.hole, hx, 0.16, hz, 12));
  box(cameraMod, 1.05, 0.3, 1.05, M.black, 0, 0.31, 0);                 // lens holder
  cyl(cameraMod, 0.44, 0.46, 0.36, M.black, 0, 0.64, 0, 22);            // lens barrel
  cyl(cameraMod, 0.33, 0.33, 0.05, M.lens, 0, 0.84, 0, 22);             // front glass
  box(cameraMod, 1.1, 0.12, 0.34, M.black, 0.5, 0.22, 1.12);            // FFC connector
  box(cameraMod, 0.9, 0.04, 0.08, M.gold, 0.5, 0.3, 1.27);              // FFC contacts
  addPart('CAM', {
    name: 'CAM · Raspberry Pi Camera Module v2 (IMX219)', type: 'CAMERA',
    short: 'CAM · IMX219 camera (J20 CAM0)',
    desc: 'Raspberry Pi Camera Module v2 (Sony IMX219, 8 MP) for lesion imaging. The module has a 15-pin FFC connector and plugs into the Jetson 22-pin CSI-2 connector J20 (CAM0) through the 15-pin to 22-pin CSI adapter cable (shown as the ribbon). It draws 3.3 V from the J20 camera connector rail CAM_3V3 (camera connector budget 0.26 A; IMX219 ~0.15 A) - the Jetson makes that 3.3 V from the same single 19 V input. JetPack 6.x includes the IMX219 driver; enable CAM0 with jetson-io.py if needed. J21 (CAM1) stays free.',
    specs: [['Sensor', 'Sony IMX219, 8 MP'], ['Link', '15-pin FFC → 22-pin J20 CAM0'], ['Supply', '3.3 V from J20 · 0.26 A budget'], ['Model load', '22 Ω → 0.150 A'], ['Design CAM_3V3', '3.2925 V @ 149.7 mA'], ['Driver', 'in JetPack 6.x (IMX219)']]
  }, cameraMod, {
    VDD: new THREE.Vector3(-1.25, 0.42, 0.95),
    GND: new THREE.Vector3(-1.25, 0.42, 0.5),
    CSI: new THREE.Vector3(0.8, 0.3, 1.3)
  }, new THREE.Vector3(0, 1.25, 0.15));
}

// =====================================================================
// DISPLAY - 7 in 1024x600 HDMI monitor on DisplayPort J8 (DP -> HDMI)
// =====================================================================
const display = new THREE.Group();
display.position.set(23.0, 0, 1.5);
display.rotation.y = -0.30;
display.scale.setScalar(0.75);
scene.add(display);
{
  box(display, 8.6, 0.24, 4.4, M.black, 0, 0.12, 0.5);                  // base
  box(display, 1.5, 3.3, 0.7, M.metalDark, 0, 1.8, 0.05);               // neck
  {
    const hinge = cyl(display, 0.28, 0.28, 3.6, M.metalDark, 0, 3.45, -0.15, 16); hinge.rotation.z = Math.PI / 2;
  }
  const scr = grp(display, 0, 3.45, -0.15);
  scr.rotation.x = -0.10;                                               // slight lean back
  box(scr, 15.6, 8.9, 0.5, M.black, 0, 4.45, 0);                        // bezel / panel
  box(scr, 14.8, 8.1, 0.05, M.screen, 0, 4.5, 0.275);                   // LCD face
  box(scr, 0.3, 0.07, 0.04, M.led, 6.9, 0.25, 0.28);                    // power LED
  box(display, 0.5, 1.4, 0.16, M.black, 0, 2.0, -0.5);                  // rear port housing
  addPart('DISP', {
    name: 'DISP · 7 in HDMI monitor 1024x600', type: 'DISPLAY',
    short: 'DISP · 7" HDMI display (1024x600)',
    desc: '7-inch 1024x600 IPS monitor used to show the SkinShield UI. Video comes from Jetson DisplayPort J8 (DisplayPort 1.2, DP++) through a DP-to-HDMI adapter cable - the Orin Nano dev kit has no native HDMI port. Power comes from the SIB 5 V rail through J8 (net DISP_5V, 4.897 V at 1.469 A design, 1.5 A model): the display is fed from the same single 19 V input as the Jetson and the sensors, never from the Jetson 40-pin header.',
    specs: [['Panel', '7 in · 1024 x 600'], ['Video in', 'HDMI ← DP 1.2 (DP++) adapter'], ['Power', '5 V from SIB J8 (U3 buck) · 1.469 A design'], ['Design DISP_5V', '4.897 V @ 1.469 A'], ['Jetson port', 'J8 DisplayPort 1.2 (no HDMI)'], ['Diagram scale', '0.75× (real panel 15.5 x 8.6 cm)']]
  }, display, {
    V5: new THREE.Vector3(-7.9, 3.8, -0.6),
    GND: new THREE.Vector3(-7.9, 3.1, -0.6),
    DP: new THREE.Vector3(-3.0, 4.2, -0.6)
  }, new THREE.Vector3(0, 12.6, 0));
}

// =====================================================================
// INSTRUMENTS ON THE JETSON USB-A PORTS / SIB 12 V RAIL
// (hydration: Corneometer CM 825 + MPA 2; pH: SevenExcellence + InLab
//  Surface Pro-ISM on SIB 12 V; HR/SpO2: Nonin WristOx2 3150 BLE)
// =====================================================================

// ------------------------------- MPA 2 (Corneometer base) ----------------
const mpa2 = new THREE.Group();
mpa2.position.set(12.6, 0, 7.6);
scene.add(mpa2);
{
  box(mpa2, 4.2, 2.0, 3.4, M.white, 0, 1.0, 0);
  box(mpa2, 3.6, 0.06, 2.6, M.cream, 0, 2.03, 0);
  box(mpa2, 1.3, 0.03, 0.26, M.orange, -1.0, 2.07, 0.8);
  box(mpa2, 0.26, 0.1, 0.06, M.led, 1.55, 1.72, 1.72);
  // two probe sockets on the right face (CM 825 uses the front one)
  {
    const s1 = cyl(mpa2, 0.3, 0.3, 0.22, M.metalDark, 2.14, 0.95, 0.45, 16); s1.rotation.z = Math.PI / 2;
    const s2 = cyl(mpa2, 0.3, 0.3, 0.22, M.metalDark, 2.14, 0.95, -0.55, 16); s2.rotation.z = Math.PI / 2;
    const h1 = cyl(mpa2, 0.2, 0.2, 0.06, M.hole, 2.26, 0.95, 0.45, 14); h1.rotation.z = Math.PI / 2;
  }
  // USB-B socket on the back face (towards the Jetson)
  box(mpa2, 0.78, 0.56, 0.16, M.metalDark, 0, 0.9, -1.74);
  box(mpa2, 0.6, 0.36, 0.08, M.hole, 0, 0.9, -1.8);
  [[-1.6, -1.3], [1.6, -1.3], [-1.6, 1.3], [1.6, 1.3]].forEach(([fx, fz]) => cyl(mpa2, 0.16, 0.16, 0.1, M.dark, fx, 0.05, fz, 10));
  addPart('MPA2', {
    name: 'MPA2 · Multi Probe Adapter (Corneometer CM 825 base)', type: 'ADAPTER',
    short: 'MPA2 · Corneometer adapter (USB)',
    desc: 'Courage + Khazaka Multi Probe Adapter MPA 2 - the USB-powered base unit for the Corneometer CM 825 hydration probe. USB 2.0 type B cable to Jetson USB-A port 1 (stack A); it has no external supply and draws 5 V from the USB port (0.25 A design budget; 4.9875 V / 249.4 mA design value) - that 5 V comes from the Jetson, which is itself fed from the device single 19 V input. The CM 825 plugs into the right-hand probe socket. Software note: C+K MPA CTplus is Windows-only, so on the Linux Jetson the hydration reading is recorded as an optional/secondary channel (operator entry or PC export) until a Linux capture path is validated.',
    specs: [['Function', 'Corneometer base unit (MPA 2)'], ['USB link', 'USB 2.0 type B → Jetson USB-A port 1 (stack A)'], ['Power', 'USB 5 V · 0.25 A budget · 4.9875 V design'], ['Probe socket', 'CM 825 (hydration probe)'], ['Software', 'Windows-only MPA CTplus → optional/manual channel']]
  }, mpa2, { USB: new THREE.Vector3(0, 0.9, -1.88), PROBE: new THREE.Vector3(2.3, 0.95, 0.45) }, new THREE.Vector3(0, 2.7, 0));
}

// ------------------------------- Corneometer CM 825 probe ---------------
const corneometer = new THREE.Group();
corneometer.position.set(18.0, 0.35, 7.4);
scene.add(corneometer);
{
  box(corneometer, 3.2, 0.62, 0.7, M.white, 0.4, 0, 0);
  box(corneometer, 0.24, 0.66, 0.74, M.metalDark, 0.55, 0, 0);
  box(corneometer, 0.24, 0.66, 0.74, M.metalDark, 1.35, 0, 0);
  box(corneometer, 1.15, 0.95, 1.0, M.white, -1.95, 0.05, 0);        // probe head
  box(corneometer, 0.06, 0.8, 0.84, M.lens, -2.53, 0.05, 0);          // measuring face
  {
    const boot = cyl(corneometer, 0.14, 0.2, 0.4, M.black, -2.6, -0.02, 0, 12); boot.rotation.z = Math.PI / 2;
  }
  addPart('CORNEOMETER', {
    name: 'Corneometer CM 825 · skin hydration probe', type: 'HYDRATION PROBE',
    short: 'Corneometer CM 825 probe',
    desc: 'Courage + Khazaka Corneometer CM 825 - the skin hydration probe (the moisture reading). Capacitance measurement of the stratum corneum at 0.9-1.2 MHz, 1 s per reading, 0-120 arbitrary units, ±3%, depth 10-20 µm. Placed on intact perilesional / reference skin; optional/secondary reading. Its 1.3 m cable plugs into the MPA 2 socket; it carries no I2C address - the hydration path is probe -> MPA 2 -> USB -> Jetson.',
    specs: [['Measures', 'Skin surface hydration (stratum corneum)'], ['Principle', 'Capacitance, 0.9-1.2 MHz, 1 s'], ['Range', '0-120 a.u., ±3%'], ['Cable', '1.3 m → MPA 2 probe socket'], ['Reading', 'Optional / secondary']]
  }, corneometer, { PROBE: new THREE.Vector3(-2.62, 0.0, 0) }, new THREE.Vector3(0.2, 1.1, 0));
}

// ------------------------------- SevenExcellence pH meter ----------------
const phMeter = new THREE.Group();
phMeter.position.set(6.6, 0, 11.8);
phMeter.scale.setScalar(0.55);
scene.add(phMeter);
{
  box(phMeter, 10.2, 2.6, 7.4, M.white, 0, 1.3, 0);
  box(phMeter, 4.8, 0.5, 4.0, M.metalDark, -1.8, 2.85, 0.3);         // pH module on top
  box(phMeter, 4.7, 2.35, 0.05, M.black, -1.6, 1.55, 3.70);          // screen bezel
  box(phMeter, 4.2, 1.9, 0.06, M.screen, -1.6, 1.55, 3.73);          // touch screen
  cyl(phMeter, 0.16, 0.16, 0.08, M.led, 4.25, 1.95, 3.72, 12);       // power key (front)
  box(phMeter, 0.55, 0.45, 0.08, M.metalDark, 2.5, 0.85, 3.72);
  box(phMeter, 0.55, 0.45, 0.08, M.metalDark, 3.25, 0.85, 3.72);
  // rear ports: RS232 (DB9), USB-B, LAN, 12 V DC IN
  box(phMeter, 1.0, 0.5, 0.14, M.metal, 4.2, 0.9, -3.74);
  box(phMeter, 0.72, 0.36, 0.08, M.hole, 4.2, 0.9, -3.8);
  box(phMeter, 0.6, 0.5, 0.14, M.metalDark, 3.0, 0.9, -3.74);
  box(phMeter, 0.8, 0.6, 0.14, M.metalDark, 1.7, 0.9, -3.74);
  box(phMeter, 0.5, 0.5, 0.14, M.black, -3.4, 0.6, -3.74);           // 12 V DC input jack
  cyl(phMeter, 0.14, 0.14, 0.14, M.metal, -3.4, 0.6, -3.82, 12);
  [[-4.6, -3.3], [4.6, -3.3], [-4.6, 3.3], [4.6, 3.3]].forEach(([fx, fz]) => cyl(phMeter, 0.2, 0.2, 0.12, M.dark, fx, 0.06, fz, 10));
  addPart('PHMETER', {
    name: 'PHMETER · Mettler Toledo SevenExcellence pH meter', type: 'METER',
    short: 'PHMETER · SevenExcellence (pH)',
    desc: 'Mettler Toledo SevenExcellence pH/mV meter with pH module - reads the skin-surface pH from the InLab Surface Pro-ISM electrode on the lesion and on normal reference skin. POWER: its 12 V DC input is fed from the SIB 12 V rail through J9 (V12_PH, 11.917 V at 0.828 A = 9.86 W design) - the meter runs from the device single 19 V input, so its own wall adapter is not used. DATA: RS232 Data port (9600 baud, 8 data bits, even parity) → USB-RS232 adapter → Jetson USB-A port 2 (stack A). Alternative PC links: USB-B (LabX / EasyDirect pH) or LAN.',
    specs: [['Measures', 'Skin surface pH (lesion + normal reference)'], ['Electrode input', 'ISM MultiPin (InLab Surface Pro-ISM)'], ['Data link', 'RS232 9600 8E1 → USB-RS232 adapter → Jetson port 2'], ['Power', '12 V DC from SIB J9 · 11.917 V @ 0.828 A (design)'], ['Other ports', 'USB-B · LAN · 2x USB-A'], ['Jetson load', 'data only (USB-RS232 adapter 30 mA)']]
  }, phMeter, { RS232: new THREE.Vector3(4.2, 0.9, -3.86), PWR: new THREE.Vector3(-3.4, 0.6, -3.9), IN: new THREE.Vector3(-4.4, 1.1, -3.86) }, new THREE.Vector3(0, 3.6, 0));
}

// ------------------------------- InLab Surface Pro-ISM electrode ---------
const electrode = new THREE.Group();
electrode.position.set(0.6, 0, 10.8);
electrode.scale.setScalar(0.75);
scene.add(electrode);
{
  box(electrode, 1.9, 0.2, 1.9, M.black, 0, 0.1, 0);
  box(electrode, 0.28, 3.4, 0.28, M.metalDark, 0.65, 1.8, -0.55);
  box(electrode, 1.1, 0.2, 0.3, M.metal, 0.15, 2.0, -0.15);
  cyl(electrode, 0.16, 0.16, 0.5, M.metalDark, 0, 2.65, 0, 14);      // electrode cap
  cyl(electrode, 0.23, 0.23, 2.9, M.white, 0, 2.65, 0, 18);          // shaft
  cyl(electrode, 0.14, 0.1, 0.7, M.white, 0, 0.85, 0, 16);           // membrane tip
  cyl(electrode, 0.26, 0.26, 0.25, M.metalDark, 0, 4.2, 0, 18);      // cable connector
  addPart('PH_ELECTRODE', {
    name: 'InLab Surface Pro-ISM · skin pH electrode', type: 'ELECTRODE',
    short: 'InLab Surface Pro-ISM electrode',
    desc: 'Mettler Toledo InLab Surface Pro-ISM flat-surface ISM pH electrode for skin-surface pH (lesion and normal reference skin). Its MultiPin cable connects to the SevenExcellence pH sensor input on the back of the meter.',
    specs: [['Type', 'Flat-surface ISM pH electrode'], ['Use', 'Skin surface pH (lesion + reference)'], ['Connects to', 'SevenExcellence ISM MultiPin input'], ['Cable', 'MultiPin']]
  }, electrode, { CABLE: new THREE.Vector3(0, 4.35, 0) }, new THREE.Vector3(0, 4.9, 0));
}

// ------------------------------- USB-RS232 adapter -----------------------
const usbSerial = new THREE.Group();
usbSerial.position.set(13.6, 0, 12.2);
scene.add(usbSerial);
{
  box(usbSerial, 2.6, 0.8, 1.5, M.metalDark, 0, 0.45, 0);
  box(usbSerial, 1.7, 0.06, 0.9, M.cream, 0.1, 0.88, 0);
  box(usbSerial, 0.36, 0.55, 1.0, M.metal, -1.5, 0.5, 0);            // DB9 shell
  box(usbSerial, 0.1, 0.3, 0.6, M.hole, -1.69, 0.5, 0);
  box(usbSerial, 0.72, 0.34, 0.52, M.metal, 1.75, 0.45, 0);          // USB-A plug
  addPart('USBSERIAL', {
    name: 'USBSERIAL · USB-to-RS232 adapter (pH meter link)', type: 'ADAPTER',
    short: 'USBSERIAL · USB-RS232 adapter',
    desc: 'USB-to-RS232 serial adapter (FTDI class, DB9): converts the SevenExcellence RS232 Data port (9600 baud, 8 data bits, even parity) to a USB virtual COM port on Jetson USB-A port 2 (stack A). Draws about 30 mA from the USB 5 V VBUS (design 29.99 mA at 4.9985 V) - that 5 V comes from the Jetson, fed from the single 19 V input. Matches the 9600 baud UART protocol budget (533 ms worst-case packet latency).',
    specs: [['Role', 'RS232 → USB virtual COM port'], ['Link', 'SevenExcellence Data port → Jetson USB-A port 2'], ['Power', 'USB 5 V · 30 mA (29.99 mA design)'], ['Serial', '9600 baud · 8 data bits · even parity (meter default)']]
  }, usbSerial, { DB9: new THREE.Vector3(-1.74, 0.5, 0), USB: new THREE.Vector3(2.12, 0.45, 0) }, new THREE.Vector3(0, 1.4, 0));
}

// ------------------------------- Nonin WristOx2 3150 BLE ----------------
const wristOx = new THREE.Group();
wristOx.position.set(21.5, 0, 10.2);
scene.add(wristOx);
{
  box(wristOx, 4.4, 1.5, 3.6, M.white, 0, 0.95, 0);                 // wrist unit
  box(wristOx, 2.9, 0.42, 2.1, M.black, 0, 1.72, -0.2);             // display bezel
  box(wristOx, 2.4, 0.08, 1.5, M.screen, 0, 1.95, -0.2);            // LCD
  cyl(wristOx, 0.17, 0.17, 0.1, M.metalDark, 1.6, 1.75, 1.1, 14);   // button
  {
    const l = box(wristOx, 2.0, 0.2, 1.3, M.dark, -3.15, 0.62, 0); l.rotation.z = 0.28;   // strap loop left
    const r = box(wristOx, 2.0, 0.2, 1.3, M.dark, 3.15, 0.62, 0); r.rotation.z = -0.28;  // strap loop right
  }
  box(wristOx, 0.28, 0.24, 1.4, M.dark, 0, 0.55, 2.3);              // sensor lead stub
  box(wristOx, 1.2, 0.6, 1.9, M.black, 0, 0.32, 3.7);               // 8000SM-WO2 finger sensor
  addPart('WRISTOX', {
    name: 'WRISTOX · Nonin WristOx2 3150 BLE pulse oximeter', type: 'OXIMETER',
    short: 'WRISTOX · Nonin 3150 BLE (HR/SpO2)',
    desc: 'Nonin WristOx2 3150 BLE wrist pulse oximeter - heart rate and SpO2 reading (PureSAT, medical grade). Wrist-worn, battery powered (2x AAA, about 44 h with BLE); streams SpO2 and pulse rate over Bluetooth Low Energy to the BLE dongle on Jetson USB-A port 3 (point-to-point, 30 ms connection interval modelled). No cable to the patient and no share of the 19 V power budget. The alternative 3150 USB variant uses the 3150SC USB cable on the same port.',
    specs: [['Measures', 'Heart rate + SpO2'], ['Model', 'WristOx2 3150 BLE'], ['Link', 'BLE → USB BLE dongle (port 3)'], ['Power', '2x AAA battery (~44 h)'], ['Sensor', '8000SM-WO2 soft sensor'], ['Alternative', '3150 USB + 3150SC cable']]
  }, wristOx, { AIR: new THREE.Vector3(2.4, 1.2, 0) }, new THREE.Vector3(0, 2.6, 0));
}

// ------------------------------- USB BLE dongle --------------------------
const bleDongle = new THREE.Group();
bleDongle.position.set(14.7, 0.08, 1.5);
scene.add(bleDongle);
{
  box(bleDongle, 2.0, 0.5, 0.9, M.black, 0.35, 0.35, 0);
  box(bleDongle, 0.72, 0.4, 0.62, M.metal, -0.95, 0.35, 0);
  box(bleDongle, 0.9, 0.03, 0.5, M.cream, 0.55, 0.61, 0);
  box(bleDongle, 0.14, 0.08, 0.14, M.led, 1.05, 0.64, 0.2);
  addPart('BLEDONGLE', {
    name: 'BLEDONGLE · USB Bluetooth LE adapter', type: 'ADAPTER',
    short: 'BLEDONGLE · USB BLE adapter',
    desc: 'USB Bluetooth Low Energy 5.x adapter on Jetson USB-A port 3 (stack B) - the radio link to the Nonin WristOx2 3150 BLE wrist oximeter. Draws about 30 mA from the 5 V USB VBUS (design 29.99 mA at 4.9985 V; the 5 V comes from the Jetson, fed from the single 19 V input). Sits on a short USB-A extension lead at the right edge of the Jetson so it stays clear of the metalwork.',
    specs: [['Role', 'BLE central for WristOx2 3150 BLE'], ['Port', 'Jetson USB-A port 3 (stack B)'], ['Power', 'USB 5 V · 30 mA (29.99 mA design)'], ['Range', '~60 m BLE, point-to-point']]
  }, bleDongle, { USB: new THREE.Vector3(-1.35, 0.35, 0), AIR: new THREE.Vector3(1.45, 0.45, 0) }, new THREE.Vector3(0.3, 1.2, 0));
}

// =====================================================================
// FINALIZE PART WORLD COORDINATES
// =====================================================================
scene.updateMatrixWorld(true);
const MAJOR = new Set(['SIB', 'PS1', 'J1', 'F1', 'U3', 'U4', 'U1', 'U2', 'J2', 'J3', 'J4', 'SHT85', 'MLX90614', 'JETSON', 'CAM', 'DISP', 'MPA2', 'CORNEOMETER', 'PHMETER', 'USBSERIAL', 'WRISTOX', 'BLEDONGLE', 'GND_REF']);
for (const p of PARTS.values()) {
  p.pins = {};
  for (const [k, v] of Object.entries(p.localPins)) p.pins[k] = p.group.localToWorld(v.clone());
  p.anchor = p.group.localToWorld(p.anchorLocal.clone());
  p.prio = MAJOR.has(p.id) ? 'major' : 'minor';
}

// =====================================================================
// WIRES
// =====================================================================
const WIRES = [];
const wireGroup = new THREE.Group();
scene.add(wireGroup);

function netColor(net) {
  if (net === 'V19_JACK' || net === 'V19_SW' || net === 'V19_BUS' || net === 'JET_19V') return 0xff5fa2;
  if (net === 'V5_SYS' || net === 'DISP_5V' || net === 'USB1_5V' || net === 'USB2_5V' || net === 'USB3_5V') return 0xe5484d;
  if (net === 'V12_SYS' || net === 'V12_PH') return 0xe879f9;
  if (net === 'V3V3_SENS' || net === 'CAM_3V3') return 0xf5a524;
  if (net === 'V3V3_JET') return 0xf8c84e;
  if (net === 'GND') return 0x8b98a8;
  if (net === 'CSI') return 0x22d3ee;
  if (net === 'DP') return 0xa78bfa;
  if (net === 'RS232') return 0x7dd3fc;
  if (net === 'ISM_PH') return 0xfda4af;
  if (net === 'CM825') return 0xfb923c;
  if (net === 'BLE') return 0x14b8a6;
  if (net.includes('SDA')) return 0x4ea8ff;
  if (net.includes('SCL')) return 0x3ddc84;
  if (net.endsWith('_VDD')) return 0xf5a524;
  if (net.endsWith('_GND')) return 0x8b98a8;
  return 0xc0c8d4;
}

function w(id, net, from, to, opts = {}) {
  WIRES.push(Object.assign({ id, net, from, to }, opts));
}

// --- single 19 V input: PS1 -> J1 -> SW1 -> F1 -> 19 V bus
w('W_PS1_J1', 'V19_JACK', ['PS1', 'out'], ['J1', 'P'], {
  kind: 'cable', r: 0.11, lift: 1.0, title: '19 V DC adapter lead · PS1 → SIB J1 (the single input)',
  kindName: '19 V DC adapter lead', via: [[-17.4, 0.8, -2.5], [-15.0, 0.65, -1.9]]
});
w('W_J1_SW1', 'V19_JACK', ['J1', 'P'], ['SW1', '1'], { kind: 'trace', r: 0.07 });
w('W_SW1_F1', 'V19_SW', ['SW1', '2'], ['F1', '1'], { kind: 'trace', r: 0.07 });
w('W_F1_D1', 'V19_BUS', ['F1', '2'], ['D1', 'p'], { kind: 'trace', r: 0.06 });
w('W_F1_C1', 'V19_BUS', ['F1', '2'], ['C1', 'p'], { kind: 'trace' });
w('W_F1_C2', 'V19_BUS', ['F1', '2'], ['C2', 'p'], { kind: 'trace' });
w('W_F1_U3', 'V19_BUS', ['F1', '2'], ['U3', 'IN'], { kind: 'trace', r: 0.05 });
w('W_F1_C3', 'V19_BUS', ['F1', '2'], ['C3', 'p'], { kind: 'trace' });
w('W_F1_C4', 'V19_BUS', ['F1', '2'], ['C4', 'p'], { kind: 'trace' });
w('W_F1_U4', 'V19_BUS', ['F1', '2'], ['U4', 'IN'], { kind: 'trace', r: 0.05 });
w('W_F1_C7', 'V19_BUS', ['F1', '2'], ['C7', 'p'], { kind: 'trace' });
w('W_F1_C8', 'V19_BUS', ['F1', '2'], ['C8', 'p'], { kind: 'trace' });
w('W_F1_J7', 'V19_BUS', ['F1', '2'], ['J7', '19V'], { kind: 'trace', r: 0.07 });

// --- 19 V from SIB J7 to the Jetson J16 DC jack
w('W_J7_JET_DC', 'JET_19V', ['J7', '19V'], ['JETSON', 'DC_IN'], {
  kind: 'cable', r: 0.11, lift: 1.6, title: '19 V DC cable · SIB J7 → Jetson J16 DC jack',
  kindName: '19 V DC cable', via: [[-1.3, 0.8, -6.0], [0.9, 0.9, -8.6], [2.9, 0.7, -9.5]]
});

// --- 5 V rail V5_SYS (U3 buck): display (J8) + U1 LDO + power LED
w('W_U3_C5', 'V5_SYS', ['U3', 'OUT'], ['C5', 'p'], { kind: 'trace' });
w('W_U3_C6', 'V5_SYS', ['U3', 'OUT'], ['C6', 'p'], { kind: 'trace' });
w('W_U3_U1', 'V5_SYS', ['U3', 'OUT'], ['U1', 'IN'], { kind: 'trace', r: 0.05 });
w('W_U3_C10', 'V5_SYS', ['U3', 'OUT'], ['C10', 'p'], { kind: 'trace' });
w('W_U3_C11', 'V5_SYS', ['U3', 'OUT'], ['C11', 'p'], { kind: 'trace' });
w('W_U3_RLED', 'V5_SYS', ['U3', 'OUT'], ['R_LED', '1'], { kind: 'trace' });
w('W_U3_J8', 'V5_SYS', ['U3', 'OUT'], ['J8', '5V'], { kind: 'trace', r: 0.07 });
w('W_RLED_LED', 'LED_A', ['R_LED', '2'], ['LED1', 'a'], { kind: 'trace', r: 0.04 });

// --- 5 V from SIB J8 to the 7 in display
w('W_J8_DISP_5V', 'DISP_5V', ['J8', '5V'], ['DISP', 'V5'], {
  kind: 'cable', r: 0.09, lift: 1.2, title: '5 V display power lead · SIB J8 → 7 in monitor',
  kindName: '5 V display power lead', via: [[0.2, 0.4, -5.6], [4.0, 0.35, -9.2], [9.5, 0.4, -10.6], [14.8, 0.6, -9.4], [17.4, 1.6, -4.8]]
});
w('W_J8_DISP_GND', 'GND', ['J8', 'GND'], ['DISP', 'GND'], {
  kind: 'cable', r: 0.085, lift: 1.0, title: '5 V display return lead · SIB J8 GND → monitor GND',
  kindName: '5 V return lead', via: [[0.35, 0.3, -5.6], [4.1, 0.25, -9.45], [9.5, 0.3, -10.85], [14.7, 0.5, -9.65], [17.3, 1.5, -5.0]]
});

// --- 12 V rail V12_SYS (U4 buck) -> J9 -> SevenExcellence pH meter 12 V IN
w('W_U4_C9', 'V12_SYS', ['U4', 'OUT'], ['C9', 'p'], { kind: 'trace' });
w('W_U4_J9', 'V12_SYS', ['U4', 'OUT'], ['J9', '12V'], { kind: 'trace', r: 0.06 });
w('W_J9_PH_12V', 'V12_PH', ['J9', '12V'], ['PHMETER', 'PWR'], {
  kind: 'cable', r: 0.09, lift: 1.0, title: '12 V DC power lead · SIB J9 → SevenExcellence 12 V IN',
  kindName: '12 V DC power lead', via: [[-0.9, 0.4, -1.0], [-1.6, 0.35, 4.0], [-0.2, 0.35, 8.4], [3.6, 0.35, 9.2]]
});

// --- 3V3_SENS rail (U1 LDO)
w('W_U1_C12', 'V3V3_SENS', ['U1', 'OUT'], ['C12', 'p'], { kind: 'trace' });
w('W_U1_C13', 'V3V3_SENS', ['U1', 'OUT'], ['C13', 'p'], { kind: 'trace' });
w('W_U1_RPUB_SDA', 'V3V3_SENS', ['U1', 'OUT'], ['Rpu_SDA_B', '1'], { kind: 'trace' });
w('W_U1_RPUB_SCL', 'V3V3_SENS', ['U1', 'OUT'], ['Rpu_SCL_B', '1'], { kind: 'trace' });
w('W_U1_U2_VCCB', 'V3V3_SENS', ['U1', 'OUT'], ['U2', 'VCCB'], { kind: 'trace' });
w('W_U1_J3_VDD', 'V3V3_SENS', ['U1', 'OUT'], ['J3', 'VDD'], { kind: 'trace', r: 0.035 });
w('W_U1_J4_VDD', 'V3V3_SENS', ['U1', 'OUT'], ['J4', 'VDD'], { kind: 'trace', r: 0.035 });

// --- V3V3_JET logic reference
w('W_J2_U2_VCCA', 'V3V3_JET', ['J2', '3V3'], ['U2', 'VCCA'], { kind: 'trace' });
w('W_J2_RPUA_SDA', 'V3V3_JET', ['J2', '3V3'], ['Rpu_SDA_A', '1'], { kind: 'trace' });
w('W_J2_RPUA_SCL', 'V3V3_JET', ['J2', '3V3'], ['Rpu_SCL_A', '1'], { kind: 'trace' });
w('W_J2_C14', 'V3V3_JET', ['J2', '3V3'], ['C14', 'p'], { kind: 'trace' });

// --- I2C Jetson side
w('W_J2_U2_SDA', 'SDA_JET', ['J2', 'SDA1'], ['U2', 'SDA_A'], { kind: 'trace' });
w('W_U2_RPUA_SDA', 'SDA_JET', ['U2', 'SDA_A'], ['Rpu_SDA_A', '2'], { kind: 'trace' });
w('W_J2_U2_SCL', 'SCL_JET', ['J2', 'SCL1'], ['U2', 'SCL_A'], { kind: 'trace' });
w('W_U2_RPUA_SCL', 'SCL_JET', ['U2', 'SCL_A'], ['Rpu_SCL_A', '2'], { kind: 'trace' });

// --- I2C sensor side (before series resistors)
w('W_U2_RPUB_SDA', 'SDA_B', ['U2', 'SDA_B'], ['Rpu_SDA_B', '2'], { kind: 'trace' });
w('W_U2_RS_SDA', 'SDA_B', ['U2', 'SDA_B'], ['Rs_SDA', '1'], { kind: 'trace' });
w('W_U2_RPUB_SCL', 'SCL_B', ['U2', 'SCL_B'], ['Rpu_SCL_B', '2'], { kind: 'trace' });
w('W_U2_RS_SCL', 'SCL_B', ['U2', 'SCL_B'], ['Rs_SCL', '1'], { kind: 'trace' });

// --- sensor bus SDA_SENS / SCL_SENS
w('W_RS_SDA_D2', 'SDA_SENS', ['Rs_SDA', '2'], ['D2', 'p'], { kind: 'trace' });
w('W_RS_SDA_J3', 'SDA_SENS', ['Rs_SDA', '2'], ['J3', 'SDA'], { kind: 'trace' });
w('W_RS_SDA_J4', 'SDA_SENS', ['Rs_SDA', '2'], ['J4', 'SDA'], { kind: 'trace' });
w('W_RS_SCL_D3', 'SCL_SENS', ['Rs_SCL', '2'], ['D3', 'p'], { kind: 'trace' });
w('W_RS_SCL_J3', 'SCL_SENS', ['Rs_SCL', '2'], ['J3', 'SCL'], { kind: 'trace' });
w('W_RS_SCL_J4', 'SCL_SENS', ['Rs_SCL', '2'], ['J4', 'SCL'], { kind: 'trace' });

// --- GND net (star to GND_REF)
const gndMembers = [
  ['D1', 'n'], ['C1', 'n'], ['C2', 'n'], ['C3', 'n'], ['C4', 'n'], ['C5', 'n'], ['C6', 'n'], ['C7', 'n'], ['C8', 'n'], ['C9', 'n'],
  ['C10', 'n'], ['C11', 'n'], ['C12', 'n'], ['C13', 'n'], ['C14', 'n'],
  ['U1', 'GND'], ['U2', 'GND'], ['U3', 'GND_IN'], ['U3', 'GND_OUT'], ['U4', 'GND_IN'], ['U4', 'GND_OUT'], ['LED1', 'k'],
  ['D2', 'n'], ['D3', 'n'], ['J2', 'GND'], ['J3', 'GND'], ['J4', 'GND'], ['J7', 'GND'], ['J8', 'GND'], ['J9', 'GND']
];
gndMembers.forEach(([pt, pn], i) => {
  w('W_GND_' + pt + '_' + pn, 'GND', [pt, pn], ['GND_REF', 'g'], { kind: 'gnd', r: 0.028 });
});

// --- harness SIB J2 <-> Jetson 40-pin header (4 wires: 3V3 reference, I2C1 SDA/SCL, GND)
const harness = [['3V3', 'P1_3V3', 'V3V3_JET'], ['SDA1', 'P3_SDA1', 'SDA_JET'], ['SCL1', 'P5_SCL1', 'SCL_JET'], ['GND', 'P6_GND', 'GND']];
harness.forEach(([jp, jet, net], i) => {
  w('W_HARNESS_' + jp, net, ['J2', jp], ['JETSON', jet], { kind: 'harness', r: 0.06, idx: i });
});

// --- camera on CSI J20 CAM0 (3.3 V rail + ribbon to J20)
w('W_JET_CAM_3V3', 'CAM_3V3', ['JETSON', 'CAM_3V3'], ['CAM', 'VDD'], { kind: 'trace', r: 0.045 });
w('W_JET_CAM_GND', 'GND', ['JETSON', 'CAM_GND'], ['CAM', 'GND'], { kind: 'gnd', r: 0.028 });
w('W_CAM_CSI', 'CSI', ['JETSON', 'CSI_CAM0'], ['CAM', 'CSI'], { kind: 'cable', r: 0.10, lift: 1.15, title: 'CSI ribbon · 15-pin camera → 22-pin J20 CAM0', kindName: 'CSI-2 ribbon (15-pin → 22-pin)' });

// --- display video: DisplayPort J8 -> HDMI (DP++ adapter cable)
w('W_DP_HDMI', 'DP', ['JETSON', 'DP'], ['DISP', 'DP'], {
  kind: 'cable', r: 0.10, lift: 1.8, title: 'DisplayPort 1.2 (J8, DP++) → HDMI adapter cable', kindName: 'DP → HDMI adapter cable',
  via: [[7.6, 0.9, -11.2], [13.8, 1.1, -11.0], [19.0, 1.7, -6.8], [20.4, 2.4, -2.6]]
});

// --- instruments on the Jetson USB-A ports (data + 5 V from Jetson) and BLE
w('W_USB_MPA', 'USB1_5V', ['JETSON', 'USB1'], ['MPA2', 'USB'], { kind: 'cable', r: 0.09, lift: 1.2, title: 'USB 2.0 cable · Jetson port 1 → MPA 2 (Corneometer CM 825)', kindName: 'USB 2.0 type-B cable' });
w('W_CM825_PROBE', 'CM825', ['CORNEOMETER', 'PROBE'], ['MPA2', 'PROBE'], { kind: 'lead', r: 0.07, lift: 0.35, title: 'CM 825 probe cord → MPA 2 socket', kindName: 'probe cord (1.3 m)' });
w('W_USB_RS232', 'USB2_5V', ['JETSON', 'USB2'], ['USBSERIAL', 'USB'], { kind: 'cable', r: 0.09, lift: 1.3, title: 'USB cable · Jetson port 2 → USB-RS232 adapter (pH meter)', kindName: 'USB cable' });
w('W_RS232_PH', 'RS232', ['USBSERIAL', 'DB9'], ['PHMETER', 'RS232'], { kind: 'lead', r: 0.075, lift: 0.45, title: 'RS232 cable · USB-RS232 adapter → SevenExcellence Data port', kindName: 'RS232 cable (DB9)' });
w('W_PH_ISM', 'ISM_PH', ['PH_ELECTRODE', 'CABLE'], ['PHMETER', 'IN'], { kind: 'lead', r: 0.07, lift: 0.3, title: 'ISM MultiPin cable · InLab Surface Pro-ISM → SevenExcellence', kindName: 'ISM MultiPin electrode cable' });
w('W_USB_BLE', 'USB3_5V', ['JETSON', 'USB3'], ['BLEDONGLE', 'USB'], { kind: 'cable', r: 0.085, lift: 1.0, title: 'USB extension lead · Jetson port 3 → BLE dongle', kindName: 'USB-A extension lead', via: [[13.3, 0.9, -3.6], [13.0, 0.9, -0.5], [13.2, 0.6, 0.9]] });
w('W_BLE_AIR', 'BLE', ['BLEDONGLE', 'AIR'], ['WRISTOX', 'AIR'], { kind: 'wireless', r: 0.05, title: 'Bluetooth LE wireless link · WristOx2 3150 ↔ BLE dongle', kindName: 'Bluetooth LE wireless (no cable)', via: [[18.5, 1.6, 4.0], [22.0, 1.8, 7.6]] });

// --- sensor cables J3/J4 -> sensor boards
const cableMap = [['J3', 'SHT85', 'SHT'], ['J4', 'MLX90614', 'MLX']];
cableMap.forEach(([jid, sid, pre]) => {
  const pins = ['VDD', 'SDA', 'SCL', 'GND'];
  pins.forEach((pn, i) => {
    const net = pre + '_' + pn;
    w('W_CABLE_' + sid + '_' + pn, net, [jid, pn], [sid, pn], { kind: 'sensorcable', r: 0.05, idx: i });
  });
});

// ---- build wire meshes
function getPin(ref) {
  const p = PARTS.get(ref[0]);
  if (!p || !p.pins[ref[1]]) { console.warn('missing pin', ref); return new THREE.Vector3(0, 0, 0); }
  return p.pins[ref[1]];
}

for (const wd of WIRES) {
  const a = getPin(wd.from).clone();
  const b = getPin(wd.to).clone();
  const colorHex = netColor(wd.net);
  const color = new THREE.Color(wd.color || colorHex);
  const kind = wd.kind || 'trace';
  let radius = wd.r || (kind === 'trace' ? 0.022 : (kind === 'gnd' ? 0.018 : 0.06));
  const pts = [];
  if (kind === 'trace') {
    pts.push(a.clone());
    const mid = a.clone().lerp(b, 0.5);
    mid.y = Math.max(a.y, b.y) + 0.09;
    pts.push(mid);
    pts.push(b.clone());
  } else if (kind === 'gnd') {
    // curved thin ground return to the star point
    const mid = a.clone().lerp(b, 0.5);
    mid.y = Math.max(a.y, b.y) + 0.06;
    pts.push(a.clone(), mid, b.clone());
  } else if (kind === 'cable') {
    const h = wd.lift || 1.6;
    pts.push(a.clone());
    if (wd.via && wd.via.length) {
      for (const v of wd.via) pts.push(new THREE.Vector3(v[0], v[1], v[2]));
    } else {
      pts.push(new THREE.Vector3(a.x + 1.2, a.y + h * 0.7, a.z));
      pts.push(new THREE.Vector3((a.x + b.x) / 2, a.y + h, (a.z + b.z) / 2));
      pts.push(new THREE.Vector3(b.x - 1.2, b.y + h * 0.7, b.z));
    }
    pts.push(b.clone());
  } else if (kind === 'lead') {
    const h = wd.lift || 0.35;
    const mid = a.clone().lerp(b, 0.5);
    mid.y = Math.max(a.y, b.y) + h;
    pts.push(a.clone(), mid, b.clone());
  } else if (kind === 'wireless') {
    pts.push(a.clone());
    if (wd.via) for (const v of wd.via) pts.push(new THREE.Vector3(v[0], v[1], v[2]));
    pts.push(b.clone());
  } else if (kind === 'harness') {
    const lift = 0.9 + wd.idx * 0.16;
    pts.push(a.clone());
    pts.push(new THREE.Vector3(a.x, a.y + lift, a.z));
    pts.push(new THREE.Vector3((a.x + b.x) / 2, Math.max(a.y, b.y) + lift, (a.z + b.z) / 2 + 0.4));
    pts.push(new THREE.Vector3(b.x, b.y + lift, b.z));
    pts.push(b.clone());
  } else if (kind === 'sensorcable') {
    const lift = 1.1 + wd.idx * 0.12;
    pts.push(a.clone());
    pts.push(new THREE.Vector3(a.x + 1.4, a.y + lift, a.z));
    pts.push(new THREE.Vector3((a.x + b.x) / 2, Math.max(a.y, b.y) + lift + 0.2, (a.z + b.z) / 2));
    pts.push(new THREE.Vector3(b.x - 1.4, b.y + lift, b.z));
    pts.push(b.clone());
  }
  const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.35);
  const len = curve.getLength();
  const tubSeg = Math.max(10, Math.round(len * (kind === 'trace' ? 5 : 4)));
  const geo = new THREE.TubeGeometry(curve, tubSeg, radius, kind === 'trace' ? 5 : 6, false);
  const mat = new THREE.MeshStandardMaterial({
    color, roughness: 0.5, metalness: 0.25, emissive: color,
    emissiveIntensity: kind === 'trace' ? 0.05 : (kind === 'gnd' ? 0.03 : 0.16),
    transparent: true, opacity: 1
  });
  if (kind === 'wireless') { mat.opacity = 0.45; mat.depthWrite = false; mat.emissiveIntensity = 0.6; }
  const mesh = new THREE.Mesh(geo, mat);
  mesh.castShadow = kind !== 'trace' && kind !== 'wireless';
  mesh.userData.pick = { kind: 'wire', id: wd.id };
  wireGroup.add(mesh);

  // endpoint spheres for visual clarity (not for wireless links)
  const endpoints = [];
  if (kind !== 'wireless') {
    [a, b].forEach((p) => {
      const s = new THREE.Mesh(new THREE.SphereGeometry(Math.max(radius * 1.7, 0.055), 10, 8), new THREE.MeshStandardMaterial({ color, roughness: 0.4, metalness: 0.6 }));
      s.position.copy(p);
      s.userData.pick = { kind: 'wire', id: wd.id };
      wireGroup.add(s);
      endpoints.push(s);
    });
  }

  WIRES.find(x => x.id === wd.id).mesh = mesh;
  WIRES.find(x => x.id === wd.id).endpoints = endpoints;
  WIRES.find(x => x.id === wd.id).curve = curve;
  // mark this as a wire object handled separately
  wd._built = true;
}

// map wire id -> info
const WIRE_MAP = new Map(WIRES.map(x => [x.id, x]));

// animated flow dots along the selected wire
const dotGroup = new THREE.Group();
scene.add(dotGroup);
let activeDots = [];
const dotGeo = new THREE.SphereGeometry(0.09, 10, 8);
function clearDots() {
  for (const d of activeDots) dotGroup.remove(d.mesh);
  activeDots = [];
}
function spawnDots(curve, colorHex) {
  clearDots();
  if (!curve) return;
  for (let i = 0; i < 3; i++) {
    const m = new THREE.Mesh(dotGeo, new THREE.MeshBasicMaterial({ color: colorHex }));
    dotGroup.add(m);
    activeDots.push({ mesh: m, curve, t: i / 3 });
  }
}

// =====================================================================
// UI / LABELS / INTERACTION
// =====================================================================
const labelsDiv = document.getElementById('labels');
const labelEls = new Map();
for (const p of PARTS.values()) {
  const el = document.createElement('div');
  el.className = 'lab' + (p.type === 'PROBE' ? ' small' : '');
  el.textContent = p.short || p.name;
  labelsDiv.appendChild(el);
  labelEls.set(p.id, el);
}
let labelsOn = true;

const panel = (() => {
  const d = document.createElement('div');
  d.id = 'panel';
  d.className = 'ui glass';
  document.body.appendChild(d);
  return d;
})();

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let hoverPick = null;
let selection = null;
let highlightHelpers = [];

function clearHighlight() {
  highlightHelpers.forEach((h) => { scene.remove(h); if (h.geometry) h.geometry.dispose(); });
  highlightHelpers = [];
  clearDots();
  for (const w of WIRES) {
    if (!w.mesh) continue;
    w.mesh.material.color.set(netColor(w.net));
    w.mesh.material.emissive.set(netColor(w.net));
    w.mesh.material.emissiveIntensity = w.kind === 'wireless' ? 0.6 : 0.12;
    w.mesh.material.opacity = w.kind === 'wireless' ? 0.45 : 1;
    w.mesh.material.depthWrite = w.kind !== 'wireless';
    w.mesh.material.transparent = true;
    w.endpoints.forEach(s => { s.visible = true; s.material.opacity = 1; s.material.transparent = false; });
  }
  for (const [id, el] of labelEls) el.classList.remove('hl');
}

function highlightPart(id) {
  const p = PARTS.get(id);
  if (!p) return;
  const hb = new THREE.BoxHelper(p.group, 0xffe066);
  hb.material.depthTest = false;
  hb.material.transparent = true;
  hb.material.opacity = 0.95;
  scene.add(hb);
  highlightHelpers.push(hb);
  const el = labelEls.get(id); if (el) el.classList.add('hl');
  // boost connected wires + dim others
  for (const w of WIRES) {
    if (!w.mesh) continue;
    const connected = w.from[0] === id || w.to[0] === id;
    if (connected) {
      w.mesh.material.emissive.set(netColor(w.net));
      w.mesh.material.emissiveIntensity = 0.55;
      w.mesh.material.opacity = w.kind === 'wireless' ? 0.85 : 1;
    } else {
      w.mesh.material.opacity = 0.16;
      w.endpoints.forEach(s => { s.visible = false; });
    }
  }
  // highlight other labels of peer parts slightly? no
}

function highlightWire(wd) {
  if (!wd.mesh) return;
  wd.mesh.material.color.set(0xfff59d);
  wd.mesh.material.emissive.set(0xffe066);
  wd.mesh.material.emissiveIntensity = 0.9;
  wd.mesh.material.opacity = 1;
  wd.mesh.material.depthWrite = true;
  wd.endpoints.forEach(s => { s.material.color.set(0xfff59d); s.material.transparent = true; s.material.opacity = 1; });
  spawnDots(wd.curve, 0xfff59d);
  // dim other wires
  for (const w of WIRES) {
    if (!w.mesh || w === wd) continue;
    w.mesh.material.opacity = 0.16;
    w.endpoints.forEach(s => { s.visible = false; });
  }
  // box highlights around endpoint parts
  const ids = new Set([wd.from[0], wd.to[0]]);
  for (const id of ids) {
    const p = PARTS.get(id); if (!p) continue;
    const hb = new THREE.BoxHelper(p.group, 0xffe066);
    hb.material.depthTest = false; hb.material.transparent = true; hb.material.opacity = 0.9;
    scene.add(hb); highlightHelpers.push(hb);
    const el = labelEls.get(id); if (el) el.classList.add('hl');
  }
}

function esc(s) { return String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }

function pinTableFor(part) {
  // aggregate by pin + net -> list of peers
  const map = new Map();
  for (const wd of WIRES) {
    let self = null, other = null;
    if (wd.from[0] === part.id) { self = wd.from[1]; other = wd.to; }
    else if (wd.to[0] === part.id) { self = wd.to[1]; other = wd.from; }
    if (!self) continue;
    const key = self + '|' + wd.net;
    if (!map.has(key)) map.set(key, { pin: self, net: wd.net, peers: new Set() });
    map.get(key).peers.add(other[0] + '.' + other[1]);
  }
  return Array.from(map.values()).map(r => ({ pin: r.pin, net: r.net, peer: Array.from(r.peers).join(', ') }));
}

function showPartPanel(id) {
  const p = PARTS.get(id); if (!p) return;
  const rows = pinTableFor(p);
  let html = '<button class="close" id="panelClose">✕</button>';
  html += '<span class="badge">' + esc(p.type || 'PART') + '</span>';
  html += '<h2>' + esc(p.name) + '</h2>';
  html += '<p class="desc">' + esc(p.desc) + '</p>';
  if (p.specs && p.specs.length) {
    html += '<table><tr><th>Property</th><th>Value</th></tr>';
    for (const [k, v] of p.specs) html += '<tr><td class="k">' + esc(k) + '</td><td>' + esc(v) + '</td></tr>';
    html += '</table>';
  }
  if (rows.length) {
    html += '<table><tr><th>Pin</th><th>Net</th><th>Connects to</th></tr>';
    for (const r of rows) html += '<tr><td class="k">' + esc(r.pin) + '</td><td><span class="net-pill">' + esc(r.net) + '</span></td><td>' + esc(r.peer) + '</td></tr>';
    html += '</table>';
  }
  panel.innerHTML = html;
  panel.classList.add('open');
  document.getElementById('panelClose').onclick = () => deselect();
}

function showWirePanel(id) {
  const wd = WIRE_MAP.get(id); if (!wd) return;
  const pf = PARTS.get(wd.from[0]); const pt = PARTS.get(wd.to[0]);
  const nm = (p, pin) => p ? ((p.short || p.name) + ' · ' + pin) : pin;
  let html = '<button class="close" id="panelClose">✕</button>';
  html += '<span class="badge wire">WIRE · ' + esc(wd.net) + '</span>';
  html += '<h2>' + esc((wd.title || (wd.net + ' connection'))) + '</h2>';
  html += '<p class="wire-end">FROM <b>' + esc(nm(pf, wd.from[1])) + '</b></p>';
  html += '<p class="wire-end">TO <b>' + esc(nm(pt, wd.to[1])) + '</b></p>';
  const meta = wireMeta(wd);
  html += '<table><tr><th>Property</th><th>Value</th></tr>';
  for (const [k, v] of meta) html += '<tr><td class="k">' + esc(k) + '</td><td>' + esc(v) + '</td></tr>';
  html += '</table>';
  html += '<p class="desc" style="margin-top:10px;color:#9fb2c8;font-size:11.5px">This wire belongs to net <span class="net-pill">' + esc(wd.net) + '</span>. Highlighted: the wire and both endpoint parts.</p>';
  panel.innerHTML = html;
  panel.classList.add('open');
  document.getElementById('panelClose').onclick = () => deselect();
}

function wireMeta(wd) {
  const m = [];
  m.push(['Net', wd.net]);
  const nm = {
    V19_JACK: '19 V from the adapter through J1 (before SW1) - the single input',
    V19_SW: '19 V after the power switch SW1 (before F1)',
    V19_BUS: 'protected 19 V bus after F1 3 A PTC (feeds J7, U3, U4)',
    JET_19V: '19 V from SIB J7 to the Jetson J16 DC jack',
    V5_SYS: '5 V system rail from U3 buck (display J8, U1 LDO, power LED)',
    DISP_5V: '5 V display power from SIB J8 (U3 buck) to the 7 in monitor',
    V12_SYS: '12 V rail from U4 buck (feeds J9)',
    V12_PH: '12 V from SIB J9 to the SevenExcellence pH meter 12 V DC IN',
    V3V3_JET: 'Jetson 3.3 V pin 1 → U2 A-side logic reference only',
    V3V3_SENS: 'dedicated 3.3 V sensor rail from U1 LDO (SHT85, MLX90614)',
    CAM_3V3: '3.3 V camera rail from Jetson J20 CAM0 (0.26 A budget)',
    CSI: 'MIPI CSI-2 camera ribbon (J20 CAM0, 15-pin → 22-pin)',
    DP: 'DisplayPort 1.2 (J8, DP++) → HDMI adapter cable',
    GND: 'common star ground (0 V)',
    USB1_5V: '5 V from Jetson USB-A port 1 (stack A) to MPA 2 (Corneometer CM 825)',
    USB2_5V: '5 V from Jetson USB-A port 2 (stack A) to USB-RS232 adapter (pH meter)',
    USB3_5V: '5 V from Jetson USB-A port 3 (stack B) to BLE dongle (WristOx2 3150)',
    CM825: 'CM 825 probe cord → MPA 2 probe socket (capacitance probe)',
    RS232: 'SevenExcellence RS232 Data port → USB-RS232 adapter (9600 baud)',
    ISM_PH: 'InLab Surface Pro-ISM electrode → SevenExcellence ISM input',
    BLE: 'Bluetooth LE wireless link (no cable): WristOx2 3150 ↔ BLE dongle',
    SDA_JET: 'Jetson I2C1 SDA (A side)', SCL_JET: 'Jetson I2C1 SCL (A side)', SDA_B: 'translator B side SDA', SCL_B: 'translator B side SCL',
    SDA_SENS: 'sensor bus SDA', SCL_SENS: 'sensor bus SCL'
  };
  m.push(['Meaning', nm[wd.net] || ('sensor connection ' + wd.net)]);
  const volt = {
    V19_JACK: '18.910 V (single input, 1.804 A total)', V19_SW: '18.874 V', V19_BUS: '18.784 V',
    JET_19V: '18.744 V · 0.789 A (9-20 V, 4.2 A max)', V5_SYS: '4.955 V · 1.486 A', DISP_5V: '4.897 V · 1.469 A',
    V12_SYS: '11.975 V · 0.828 A', V12_PH: '11.917 V · 0.828 A (9.86 W)',
    V3V3_SENS: '3.3000 V', V3V3_JET: '3.3000 V', CAM_3V3: '3.2925 V · 149.7 mA (0.26 A budget)',
    GND: '0 V', SDA_JET: '3.299 V idle', SCL_JET: '3.299 V idle', SDA_SENS: '3.299 V idle', SCL_SENS: '3.299 V idle',
    CSI: 'J20 CAM0 · 22-pin', DP: 'J8 DisplayPort 1.2 (DP++)',
    USB1_5V: '4.9875 V · 249.4 mA (0.25 A budget)', USB2_5V: '4.9985 V · 30.0 mA', USB3_5V: '4.9985 V · 30.0 mA',
    CM825: 'probe signal (to MPA 2)', RS232: 'RS232 9600 baud · 8E1', ISM_PH: 'pH electrode signal', BLE: '2.4 GHz BLE · 30 ms interval'
  };
  if (volt[wd.net]) m.push(['Design value', volt[wd.net]]);
  if (wd.kind === 'harness') m.push(['Cable', 'harness wire ' + (wd.idx + 1) + ' of 4 (J2 → Jetson 40-pin)']);
  if (wd.kind === 'sensorcable') m.push(['Cable', 'sensor cable wire ' + (wd.idx + 1) + ' of 4 (J3/J4 → sensor board)']);
  if (wd.kind === 'trace') m.push(['Type', 'SIB PCB trace']);
  if (wd.kind === 'gnd') m.push(['Type', 'GND return to star point (0 V)']);
  if (wd.kind === 'cable' || wd.kind === 'lead' || wd.kind === 'wireless') m.push(['Type', wd.kindName || wd.kind]);
  return m;
}

function deselect() {
  selection = null;
  clearHighlight();
  panel.classList.remove('open');
}

function selectPart(id) {
  selection = { kind: 'part', id };
  clearHighlight();
  highlightPart(id);
  showPartPanel(id);
}
function selectWire(id) {
  const wd = WIRE_MAP.get(id); if (!wd) return;
  selection = { kind: 'wire', id };
  clearHighlight();
  highlightWire(wd);
  showWirePanel(id);
}

// raycast helpers
function updatePointer(ev) {
  const r = renderer.domElement.getBoundingClientRect();
  pointer.x = ((ev.clientX - r.left) / r.width) * 2 - 1;
  pointer.y = -((ev.clientY - r.top) / r.height) * 2 + 1;
}

const pickables = [];
scene.traverse(o => { if (o.isMesh && o.userData.pick) pickables.push(o); });

function pickAt(ev) {
  updatePointer(ev);
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, false);
  if (!hits.length) return null;
  return hits[0].object.userData.pick;
}

renderer.domElement.addEventListener('pointermove', (ev) => {
  const p = pickAt(ev);
  hoverPick = p;
  renderer.domElement.style.cursor = p ? 'pointer' : 'grab';
});

let downPos = null;
renderer.domElement.addEventListener('pointerdown', (ev) => { downPos = { x: ev.clientX, y: ev.clientY, t: Date.now() }; });
renderer.domElement.addEventListener('pointerup', (ev) => {
  if (!downPos) return;
  const moved = Math.hypot(ev.clientX - downPos.x, ev.clientY - downPos.y);
  const dt = Date.now() - downPos.t;
  downPos = null;
  if (moved > 5 || dt > 600) return; // drag, not click
  const p = pickAt(ev);
  if (!p) { deselect(); return; }
  if (p.kind === 'part') selectPart(p.id);
  else if (p.kind === 'wire') selectWire(p.id);
});

// view buttons
const VIEWS = {
  overview: { pos: [2.0, 36.5, 45.5], tgt: [2.5, 0, 1.6] },
  power: { pos: [-16.0, 19, 13.5], tgt: [-9.0, 0, -2.0] },
  i2c: { pos: [-1, 13, 15], tgt: [-0.8, 0, 1.0] },
  sensors: { pos: [16, 12, 19], tgt: [11, 0, 2.2] },
  jetson: { pos: [5.0, 17, 7.5], tgt: [7.0, 0, -5.2] },
  media: { pos: [11.5, 30, 37], tgt: [10.0, 0, -3.5] },
  periph: { pos: [10.0, 30, 38], tgt: [9.5, 0, 6.5] }
};
document.querySelectorAll('[data-view]').forEach((b) => {
  b.addEventListener('click', () => {
    const v = VIEWS[b.dataset.view]; if (!v) return;
    camera.position.set(...v.pos);
    controls.target.set(...v.tgt);
    controls.update();
  });
});
document.getElementById('btnLabels').addEventListener('click', (e) => {
  labelsOn = !labelsOn;
  e.target.classList.toggle('active', labelsOn);
  labelsDiv.style.display = labelsOn ? '' : 'none';
});
document.getElementById('btnVerify').addEventListener('click', (e) => {
  document.getElementById('verifyCard').classList.toggle('open');
  e.target.classList.toggle('active');
});
window.addEventListener('keydown', (e) => { if (e.key === 'Escape') deselect(); });

// =====================================================================
// RENDER LOOP
// =====================================================================
const tmpV = new THREE.Vector3();
function updateLabels() {
  if (!labelsOn) return;
  const w = window.innerWidth, h = window.innerHeight;
  const near = camera.position.distanceTo(controls.target) < 24;
  const selWire = selection && selection.kind === 'wire' ? WIRE_MAP.get(selection.id) : null;
  const cands = [];
  for (const p of PARTS.values()) {
    const el = labelEls.get(p.id); if (!el) continue;
    const isHover = hoverPick && hoverPick.kind === 'part' && hoverPick.id === p.id;
    const isSel = (selection && selection.kind === 'part' && selection.id === p.id) ||
      (selWire && (selWire.from[0] === p.id || selWire.to[0] === p.id));
    const showMinor = near || isHover || isSel;
    if (p.prio !== 'major' && !showMinor) { el.classList.add('hidden'); el.classList.remove('hl'); continue; }
    tmpV.copy(p.anchor).project(camera);
    if (tmpV.z > 1 || tmpV.z < -1) { el.classList.add('hidden'); el.classList.remove('hl'); continue; }
    const x = (tmpV.x * 0.5 + 0.5) * w;
    const y = (-tmpV.y * 0.5 + 0.5) * h;
    const lw = (el.textContent || '').length * 6.6 + 18;
    const lh = 19;
    cands.push({ el, x, y, lw, lh, prio: (isSel || isHover) ? 0 : (p.prio === 'major' ? 1 : 2), force: !!(isSel || isHover) });
  }
  cands.sort((a, b) => a.prio - b.prio);
  const placed = [];
  for (const c of cands) {
    const left = c.x - c.lw / 2, top = c.y - c.lh;
    const hit = placed.some(r => !(left > r.right || left + c.lw < r.left || top > r.bottom || top + c.lh < r.top));
    if (hit && !c.force) { c.el.classList.add('hidden'); c.el.classList.remove('hl'); continue; }
    placed.push({ left, right: left + c.lw, top, bottom: top + c.lh });
    c.el.classList.remove('hidden');
    c.el.classList.toggle('hl', !!c.force);
    c.el.style.transform = 'translate(-50%,-100%) translate(' + c.x.toFixed(1) + 'px,' + c.y.toFixed(1) + 'px)';
  }
}

let frames = 0;
function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
  updateLabels();
  for (const d of activeDots) {
    d.t = (d.t + 0.008) % 1;
    d.mesh.position.copy(d.curve.getPointAt(d.t));
  }
  frames++;
  if (frames === 3) { window.__APP_READY = true; }
}
animate();

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// expose for debugging / automated checks
window.__SKIN3D = {
  parts: () => Array.from(PARTS.keys()),
  wires: () => WIRES.map(w => ({ id: w.id, net: w.net, from: w.from, to: w.to })),
  selectPart, selectWire, deselect,
  camera, controls,
  screenOf: (id) => {
    const p = PARTS.get(id); if (!p) return null;
    const c = new THREE.Box3().setFromObject(p.group).getCenter(new THREE.Vector3());
    const v = c.clone().project(camera);
    return { x: (v.x * 0.5 + 0.5) * window.innerWidth, y: (-v.y * 0.5 + 0.5) * window.innerHeight };
  }
};

