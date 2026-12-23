import * as THREE from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';

// =====================================================================
// SkinShield Sensor Interface Board - 3D reference circuit (three.js)
// Data source: Simulink model results/summary.md + data/port_map.csv
// Units: 1 unit = 1 cm. Y is up. Board tops at y ~ 0.16-0.2.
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
camera.position.set(-5.0, 29, 34);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(-5.0, 0, 1.0);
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
  led: new THREE.MeshStandardMaterial({ color: 0x3bd17f, emissive: 0x1c7a44, emissiveIntensity: 1.5, roughness: 0.4 })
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
  name: 'Sensor Interface Board (SIB)',
  type: 'BOARD',
  short: 'Sensor Interface Board (SIB)',
  desc: 'The interface PCB between the 5 V supply, the Jetson 40-pin header and the four I2C sensor boards. Holds the 3.3 V LDO (U1), the TXS0108E I2C buffer (U2), pull-ups, series resistors, ESD diodes, the fuse/TVS and connectors J1-J6. All sensor supply pins come from V3V3_SENS on this board - never directly from a Jetson pin.',
  specs: [['Size', '160 x 110 mm (prototype)'], ['Layers', '2 (prototype)'], ['Ground', 'single GND star net'], ['Key ICs', 'U1 AMS1117-3.3, U2 TXS0108E']]
}, sibBoardMesh, {}, new THREE.Vector3(0, 0.55, -5.9));
// board belongs to the sib group for clicks only on its mesh -> clear group tagging side effects
// mounting holes
[[-7.4, -4.9], [7.4, -4.9], [-7.4, 4.9], [7.4, 4.9]].forEach(([hx, hz]) => {
  cyl(sib, 0.22, 0.22, 0.2, M.hole, hx, 0.16, hz, 16);
});
// silk border frame
box(sib, 15.4, 0.012, 0.05, M.white, 0, 0.168, -5.15);
box(sib, 15.4, 0.012, 0.05, M.white, 0, 0.168, 5.15);

// ------------------------------- J1 USB-C input -------------------------
{
  const g = grp(sib, -7.35, 0.16, -0.6);
  box(g, 1.25, 0.55, 0.95, M.metalDark, 0, 0.275, 0);
  box(g, 1.0, 0.3, 0.55, M.hole, -0.1, 0.3, 0);          // opening
  box(g, 0.12, 0.5, 1.0, M.metal, -0.52, 0.28, 0);         // flange
  addPart('J1', {
    name: 'J1 · USB-C 5 V input', type: 'CONNECTOR',
    short: 'J1 · USB-C 5 V input',
    desc: 'USB-C receptacle on the SIB. Brings the 5 V 4 A adapter supply onto the board; 0.02 ohm contact resistance is included in the model.',
    specs: [['Contact', '0.02 Ω'], ['In net', 'V5_ADAPTER (5.000 V)'], ['Out net', 'V5_RAW → F1'], ['Current', '1.983 A total']]
  }, g, { A: new THREE.Vector3(-0.7, 0.22, 0), B: new THREE.Vector3(0.7, 0.22, 0) }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- F1 PTC fuse ---------------------------
{
  const g = grp(sib, -5.0, 0.16, -2.45);
  box(g, 1.0, 0.5, 0.62, M.orange, 0, 0.25, 0);
  box(g, 0.62, 0.02, 0.5, M.cream, 0, 0.51, 0);
  box(g, 0.16, 0.52, 0.64, M.chip, 0, 0.25, 0);
  addPart('F1', {
    name: 'F1 · PTC resettable fuse', type: 'FUSE',
    short: 'F1 · PTC fuse 1.5 A',
    desc: 'PTC resettable fuse, 1.5 A hold, in series with the 5 V input. Protects the SIB and downstream wiring from a short circuit. Modelled as 0.05 ohm cold resistance.',
    specs: [['Hold current', '1.5 A'], ['Cold resistance', '0.05 Ω (model)'], ['Between', 'V5_RAW → VBUS_5V']]
  }, g, { 1: new THREE.Vector3(-0.55, 0.34, 0), 2: new THREE.Vector3(0.55, 0.34, 0) }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- D1 TVS --------------------------------
{
  const g = grp(sib, -3.0, 0.16, -2.65);
  box(g, 0.55, 0.3, 0.36, M.chip, 0.05, 0.15, 0);
  box(g, 0.12, 0.32, 0.38, M.metal, -0.22, 0.15, 0);       // cathode band
  box(g, 0.08, 0.12, 0.28, M.metal, -0.33, 0.12, 0);
  box(g, 0.08, 0.12, 0.28, M.metal, 0.38, 0.12, 0);
  addPart('D1', {
    name: 'D1 · TVS SMBJ5.0A clamp', type: 'TVS DIODE',
    short: 'D1 · TVS SMBJ5.0A',
    desc: 'Transient voltage suppressor across VBUS_5V and GND. Clamps over-voltage spikes on the 5 V bus. Reverse biased in normal operation; modelled as 10 Mohm leakage (off-state).',
    specs: [['Stand-off', '5.0 V'], ['Clamp', 'SMBJ5.0A'], ['Between', 'VBUS_5V → GND']]
  }, g, { p: new THREE.Vector3(-0.32, 0.24, 0), n: new THREE.Vector3(0.32, 0.24, 0) }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- 5 V loads (camera, USB) ---------------
{
  const g = grp(sib, -5.0, 0.16, -1.35);
  box(g, 0.55, 0.42, 0.36, M.tant, 0, 0.21, 0);
  box(g, 0.09, 0.44, 0.38, M.chip, -0.24, 0.21, 0);
  addPart('C1', {
    name: 'C1 · 10 µF tantalum (U1 input)', type: 'CAPACITOR',
    short: 'C1 · 10 µF', desc: 'Bulk input capacitor on VBUS_5V at U1 (10 µF tantalum). Documented, not in the DC operating-point model.',
    specs: [['Value', '10 µF'], ['Net', 'VBUS_5V → GND'], ['Placement', 'U1 input']]
  }, g, { p: new THREE.Vector3(-0.3, 0.25, 0), n: new THREE.Vector3(0.3, 0.25, 0) }, new THREE.Vector3(0, 0.95, 0));
}
{
  const g = grp(sib, -4.15, 0.16, -1.35);
  box(g, 0.34, 0.22, 0.24, M.ceramic, 0, 0.11, 0);
  box(g, 0.34, 0.05, 0.2, M.metal, 0, 0.08, 0);
  addPart('C2', {
    name: 'C2 · 100 nF ceramic (U1 input)', type: 'CAPACITOR',
    short: 'C2 · 100 nF', desc: 'High-frequency decoupling on VBUS_5V at U1 (100 nF MLCC). Documented, not in the DC model.',
    specs: [['Value', '100 nF'], ['Net', 'VBUS_5V → GND'], ['Placement', 'U1 input']]
  }, g, { p: new THREE.Vector3(-0.2, 0.18, 0), n: new THREE.Vector3(0.2, 0.18, 0) }, new THREE.Vector3(0, 0.75, 0));
}

// ------------------------------- U1 AMS1117 LDO ------------------------
{
  const g = grp(sib, -1.7, 0.16, -2.4);
  box(g, 1.0, 0.4, 0.8, M.chip, 0, 0.2, 0);
  box(g, 0.55, 0.12, 0.3, M.chipTop, 0, 0.44, -0.15);       // top marking
  box(g, 0.55, 0.12, 0.55, M.metal, 0, 0.12, 0.52);         // tab
  [-0.3, 0, 0.3].forEach((lx) => box(g, 0.1, 0.12, 0.28, M.metal, lx, 0.07, -0.52));
  addPart('U1', {
    name: 'U1 · AMS1117-3.3 LDO regulator', type: 'REGULATOR',
    short: 'U1 · AMS1117-3.3 LDO',
    desc: 'Dedicated 3.3 V low-dropout regulator (AMS1117-3.3, 800 mA). Input VBUS_5V, output the separate sensor rail V3V3_SENS. This is the ONLY supply for the sensor VDD pins - sensors never run from a Jetson 3V3 pin.',
    specs: [['Output', '3.3 V, 800 mA'], ['Dropout', '~1.1 V @ 1 A'], ['Quiescent', '5 mA (model 1000 Ω)'], ['Dissipation', '6.41 mW measured'], ['Decoupling', 'C1 10 µF + C2 100 nF in, C3 22 µF out']]
  }, g, { IN: new THREE.Vector3(-0.65, 0.3, 0), OUT: new THREE.Vector3(0.65, 0.3, 0), GND: new THREE.Vector3(0, 0.3, 0.5) }, new THREE.Vector3(0, 0.95, 0));
}
{
  const g = grp(sib, -0.2, 0.16, -2.4);
  box(g, 0.55, 0.42, 0.42, M.tant, 0, 0.21, 0);
  box(g, 0.09, 0.44, 0.44, M.chip, -0.24, 0.21, 0);
  addPart('C3', {
    name: 'C3 · 22 µF tantalum (U1 output)', type: 'CAPACITOR',
    short: 'C3 · 22 µF', desc: 'Output capacitor on V3V3_SENS at U1 (22 µF tantalum; required by AMS1117 for stability). Documented, not in the DC model.',
    specs: [['Value', '22 µF'], ['Net', 'V3V3_SENS → GND'], ['Placement', 'U1 output']]
  }, g, { p: new THREE.Vector3(-0.3, 0.25, 0), n: new THREE.Vector3(0.3, 0.25, 0) }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- U2 TXS0108E ---------------------------
{
  const g = grp(sib, 2.55, 0.16, -0.5);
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
    specs: [['VCCA', 'V3V3_JET (3.300 V)'], ['VCCB', 'V3V3_SENS (3.300 V)'], ['OE', 'tied high'], ['Decoupling', 'C4 100 nF (VCCB), C5 100 nF (VCCA)'], ['Pass model', '5 Ω per line']]
  }, g, {
    VCCA: new THREE.Vector3(-0.95, 0.2, -0.35), SDA_A: new THREE.Vector3(-0.95, 0.2, 0.05), SCL_A: new THREE.Vector3(-0.95, 0.2, 0.45),
    SDA_B: new THREE.Vector3(0.95, 0.2, -0.15), SCL_B: new THREE.Vector3(0.95, 0.2, 0.25), VCCB: new THREE.Vector3(0.95, 0.2, 0.75),
    GND: new THREE.Vector3(0, 0.2, -0.48)
  }, new THREE.Vector3(0, 0.95, 0));
}

// ------------------------------- decoupling C4 / C5 --------------------
{
  const g = grp(sib, 4.2, 0.16, 0.9);
  box(g, 0.34, 0.22, 0.24, M.ceramic, 0, 0.11, 0);
  box(g, 0.34, 0.05, 0.2, M.metal, 0, 0.08, 0);
  addPart('C4', {
    name: 'C4 · 100 nF (U2 VCCB)', type: 'CAPACITOR', short: 'C4 · 100 nF',
    desc: 'Decoupling capacitor on U2 VCCB (V3V3_SENS). Documented, not in the DC model.',
    specs: [['Value', '100 nF'], ['Net', 'V3V3_SENS → GND']]
  }, g, { p: new THREE.Vector3(-0.2, 0.18, 0), n: new THREE.Vector3(0.2, 0.18, 0) }, new THREE.Vector3(0, 0.72, 0));
}
{
  const g = grp(sib, 0.7, 0.16, 0.9);
  box(g, 0.34, 0.22, 0.24, M.ceramic, 0, 0.11, 0);
  box(g, 0.34, 0.05, 0.2, M.metal, 0, 0.08, 0);
  addPart('C5', {
    name: 'C5 · 100 nF (U2 VCCA)', type: 'CAPACITOR', short: 'C5 · 100 nF',
    desc: 'Decoupling capacitor on U2 VCCA (V3V3_JET). Documented, not in the DC model.',
    specs: [['Value', '100 nF'], ['Net', 'V3V3_JET → GND']]
  }, g, { p: new THREE.Vector3(-0.2, 0.18, 0), n: new THREE.Vector3(0.2, 0.18, 0) }, new THREE.Vector3(0, 0.72, 0));
}

// ------------------------------- assembled 5 V loads (camera / USB) -----
function loadBlock(id, x, z, title, descText, specs) {
  const g = grp(sib, x, 0.16, z);
  box(g, 0.95, 0.55, 0.8, M.green, 0, 0.275, 0);          // terminal block
  box(g, 0.5, 0.14, 0.42, M.chip, 0, 0.62, 0);            // load resistor on top
  box(g, 0.14, 0.14, 0.14, M.metal, -0.36, 0.62, 0.28);
  box(g, 0.14, 0.14, 0.14, M.metal, 0.36, 0.62, 0.28);
  cyl(g, 0.1, 0.1, 0.06, M.metal, -0.28, 0.58, -0.25, 12);
  cyl(g, 0.1, 0.1, 0.06, M.metal, 0.28, 0.58, -0.25, 12);
  addPart(id, { name: id + ' · ' + title, type: 'LOAD', short: id + ' · ' + title, desc: descText, specs }, g, { 1: new THREE.Vector3(-0.6, 0.42, 0), 2: new THREE.Vector3(0.6, 0.42, 0) }, new THREE.Vector3(0, 1.1, 0));
}
loadBlock('R_CAM', -5.3, 1.2, 'USB camera load (0.5 A)', '5 V load modelling the assembled USB camera on VBUS: 0.5 A at 5 V = 10 Ω equivalent. Connects VBUS_5V to GND.', [['Load', '0.5 A @ 5 V'], ['Equivalent', '10 Ω'], ['Net', 'VBUS_5V → GND']]);
loadBlock('R_USB', -5.3, 2.6, 'USB peripheral load (30 mA)', '5 V load modelling the assembled USB peripheral (serial link) on VBUS: 30 mA at 5 V = 166.7 Ω equivalent.', [['Load', '30 mA @ 5 V'], ['Equivalent', '166.7 Ω'], ['Net', 'VBUS_5V → GND']]);

// ------------------------------- chip resistors ------------------------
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
chipResistor('Rpu_SDA_A', 0.3, 1.8, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SDA, Jetson side: SDA_JET pulled to V3V3_JET.', [['Value', '4.7 kΩ'], ['Net', 'V3V3_JET → SDA_JET'], ['Side', 'Jetson (A)']]);
chipResistor('Rpu_SCL_A', 0.3, 2.3, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SCL, Jetson side: SCL_JET pulled to V3V3_JET.', [['Value', '4.7 kΩ'], ['Net', 'V3V3_JET → SCL_JET'], ['Side', 'Jetson (A)']], 1);
chipResistor('Rpu_SDA_B', 4.5, 1.8, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SDA, sensor side: SDA_B pulled to V3V3_SENS.', [['Value', '4.7 kΩ'], ['Net', 'V3V3_SENS → SDA_B'], ['Side', 'Sensor (B)']]);
chipResistor('Rpu_SCL_B', 4.5, 2.3, '4.7 kΩ pull-up', 'I2C pull-up resistor (4.7 kΩ) on SCL, sensor side: SCL_B pulled to V3V3_SENS.', [['Value', '4.7 kΩ'], ['Net', 'V3V3_SENS → SCL_B'], ['Side', 'Sensor (B)']], 1);
chipResistor('Rs_SDA', 6.0, 1.8, '33 Ω series', '33 Ω series protection resistor in SDA between U2 B side (SDA_B) and the sensor bus (SDA_SENS).', [['Value', '33 Ω'], ['Net', 'SDA_B → SDA_SENS']]);
chipResistor('Rs_SCL', 6.0, 2.3, '33 Ω series', '33 Ω series protection resistor in SCL between U2 B side (SCL_B) and the sensor bus (SCL_SENS).', [['Value', '33 Ω'], ['Net', 'SCL_B → SCL_SENS']], 1);

// ------------------------------- ESD diodes D2/D3 ----------------------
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
esdDiode('D2', 4.9, 3.2, 'SDA_SENS');
esdDiode('D3', 5.8, 3.2, 'SCL_SENS', 1);

// ------------------------------- J2 harness header (5 pin) ------------
{
  const g = grp(sib, 4.8, 0.16, -4.4);
  box(g, 3.2, 0.5, 0.66, M.black, 0, 0.25, 0);
  const xs = [-1.2, -0.6, 0, 0.6, 1.2];
  const nm = ['5V', '3V3', 'SDA1', 'SCL1', 'GND'];
  xs.forEach((px) => box(g, 0.13, 0.42, 0.13, M.gold, px, 0.5, 0));
  const pins = {};
  nm.forEach((n, i) => pins[n] = new THREE.Vector3(xs[i], 0.6, 0));
  addPart('J2', {
    name: 'J2 · harness header to Jetson 40-pin', type: 'CONNECTOR',
    short: 'J2 · harness header (5 pins)',
    desc: '5-pin header on the SIB carrying 5V, 3V3, SDA1, SCL1 and GND between the SIB and the Jetson Orin Nano 40-pin header. Pin map: 5V → Jetson pin 2, 3V3 → pin 1, SDA1 → pin 3, SCL1 → pin 5, GND → pin 6.',
    specs: [['Pin 1', '5V → Jetson pin 2'], ['Pin 2', '3V3 → Jetson pin 1'], ['Pin 3', 'SDA1 → Jetson pin 3'], ['Pin 4', 'SCL1 → Jetson pin 5'], ['Pin 5', 'GND → Jetson pin 6']]
  }, g, pins, new THREE.Vector3(0, 1.0, 0));
}

// ------------------------------- J3-J6 sensor connectors ----------------
const JX = { J3: -3.3, J4: -1.1, J5: 1.1, J6: 3.3 };
const JNN = { J3: 'SHT85', J4: 'MLX90614', J5: 'TMP117', J6: 'MAX30205' };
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

// ------------------------------- GND star point -------------------------
{
  const g = grp(sib, 0.5, 0.16, 4.8);
  cyl(g, 0.3, 0.3, 0.14, M.brass, 0, 0.07, 0, 24);
  cyl(g, 0.12, 0.12, 0.34, M.metal, 0, 0.2, 0, 16);
  addPart('GND_REF', {
    name: 'GND star point (0 V reference)', type: 'REFERENCE',
    short: 'GND · 0 V star point',
    desc: 'Single star ground node of the SIB (circuit 0 V). Every GND pin (D1, C1-C5, U1, U2, J2, J3-J6, D2, D3, loads) returns here - no separate grounds, no ground loops. Sensor grounds return through the connector GND contacts (0.05 ohm).',
    specs: [['Potential', '0 V'], ['Topology', 'single star, separate sensor GND returns'], ['Measured shift', '< 0.3 µV']]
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
  // 40 gold pins, pins 1..6 near +z side
  for (let col = 0; col < 20; col++) {
    const pz = 2.47 - col * 0.26;
    const odd = 2 * col + 1, even = 2 * col + 2;
    // row A (outer): odd pins, row B (inner): even pins
    box(jetson, 0.12, 0.42, 0.12, M.gold, -4.7, 0.78, pz);
    box(jetson, 0.12, 0.42, 0.12, M.gold, -4.4, 0.78, pz);
    void odd; void even;
  }
  // pin 1 marker
  cyl(jetson, 0.08, 0.08, 0.03, M.white, -3.95, 0.19, 2.47, 12);

  // USB-A ports (right edge, 4)
  for (let i = 0; i < 4; i++) {
    const uz = -2.35 + i * 1.25;
    box(jetson, 0.82, 0.62, 1.18, M.metal, 4.86, 0.5, uz);
    box(jetson, 0.12, 0.28, 0.85, M.hole, 5.24, 0.52, uz);
  }
  // back edge ports: HDMI, USB-C power, RJ45, microSD
  box(jetson, 0.9, 0.36, 0.5, M.metal, -2.6, 0.33, -3.9);     // HDMI
  box(jetson, 0.9, 0.36, 0.5, M.metal, -1.2, 0.33, -3.9);     // USB-C (power)
  box(jetson, 1.25, 0.7, 0.75, M.metal, 1.0, 0.5, -3.95);     // RJ45
  box(jetson, 0.75, 0.12, 0.35, M.metal, 2.6, 0.22, -3.95);   // microSD
  // small periph ICs / inductors decorative
  box(jetson, 1.2, 0.16, 0.8, M.chip, 3.3, 0.24, 2.8);
  box(jetson, 0.9, 0.25, 0.9, M.chip, -3.4, 0.295, 3.1);
  // status LED
  cyl(jetson, 0.1, 0.1, 0.06, M.led, -3.1, 0.2, 2.9, 12);

  const pins = {
    P1_3V3: new THREE.Vector3(-4.7, 1.0, 2.47),
    P2_5V: new THREE.Vector3(-4.4, 1.0, 2.47),
    P3_SDA1: new THREE.Vector3(-4.7, 1.0, 2.21),
    P5_SCL1: new THREE.Vector3(-4.7, 1.0, 1.69),
    P6_GND: new THREE.Vector3(-4.4, 1.0, 1.69)
  };
  addPart('JETSON', {
    name: 'Jetson Orin Nano Developer Kit', type: 'BOARD',
    short: 'Jetson Orin Nano Dev Kit',
    desc: 'The main compute board (40-pin header). Connections used: pin 1 = 3.3 V logic reference (to SIB 3V3), pin 2 = 5 V supply (to SIB J2 5V), pin 3 = I2C1 SDA1, pin 5 = I2C1 SCL1, pin 6 = GND. The 1.5 A board load is on the 5 V rail. Only five header pins are used by the SIB harness.',
    specs: [['Header', '40-pin (2x20), 2.54 mm'], ['Pin 1', '3.3 V ref (V3V3_JET)'], ['Pin 2', '5 V (VBUS_5V)'], ['Pin 3', 'I2C1 SDA1'], ['Pin 5', 'I2C1 SCL1'], ['Pin 6', 'GND'], ['Board load', '1.5 A @ 5 V']]
  }, jetson, pins, new THREE.Vector3(0, 2.2, 0.4));
}

// =====================================================================
// SENSOR BREAKOUT BOARDS
// =====================================================================
const SENSORS = [
  { id: 'SHT85', x: 15.2, z: -6.0, title: 'SHT85 · temperature + humidity', short: 'SHT85 sensor board', type: 'SENSOR' },
  { id: 'MLX90614', x: 15.2, z: -1.0, title: 'MLX90614 · IR thermometer (3 V medical)', short: 'MLX90614 3V board', type: 'SENSOR' },
  { id: 'TMP117', x: 15.2, z: 4.0, title: 'TMP117 · contact temperature (optional)', short: 'TMP117 board', type: 'SENSOR' },
  { id: 'MAX30205', x: 15.2, z: 9.0, title: 'MAX30205 · contact temperature (optional)', short: 'MAX30205 board', type: 'SENSOR' }
];
const sensorDesc = {
  SHT85: {
    desc: 'Sensirion SHT85 temperature + relative humidity sensor on a breakout board. I2C address 0x44 (fixed). VDD 2.15-5.5 V, max measurement current 1.5 mA (600 µA typ), accuracy ±1.5 %RH / ±0.1 °C typ, 0.01 resolution. Chip pins: 1 SCL, 2 VDD, 3 VSS, 4 SDA. Supplied from V3V3_SENS (3.2999 V measured at the pin).',
    specs: [['I2C address', '0x44'], ['VDD limit', '2.15 → 5.5 V'], ['Pin voltage', '3.2999 V (measured)'], ['Current', '1.5 mA max'], ['Chip pins', '1 SCL · 2 VDD · 3 VSS · 4 SDA'], ['Board pins', 'VDD / SDA / SCL / GND']]
  },
  MLX90614: {
    desc: 'Melexis MLX90614 3 V medical-accuracy (D) infrared thermometer on a breakout board, TO-39 metal can. I2C/SMBus address 0x5A. VDD 2.6-3.6 V only (the 3 V version; never fit the 5 V "A" version), max supply current 2.0 mA. Measures lesion / perilesional / contralateral spot temperatures. TO-39 pins: 1 SCL/Vz, 2 SDA/PWM, 3 VDD, 4 VSS.',
    specs: [['I2C address', '0x5A'], ['VDD limit', '2.6 → 3.6 V (3 V version!)'], ['Pin voltage', '3.2999 V (measured)'], ['Current', '2.0 mA max'], ['Chip pins', '1 SCL · 2 SDA · 3 VDD · 4 VSS'], ['Accuracy', '±0.2 °C medical (body range)']]
  },
  TMP117: {
    desc: 'TI TMP117 high-accuracy contact temperature sensor on a breakout board (optional). I2C address 0x48 (ADD0=GND). VDD 1.7-5.5 V, 3.5 µA average at 1 Hz conversion. WSON-6 pins: 1 SCL, 2 GND, 5 V+, 6 SDA. Optional - if both TMP117 and MAX30205 are fitted they conflict on 0x48 (re-strap TMP117 or fit one).',
    specs: [['I2C address', '0x48 (optional)'], ['VDD limit', '1.7 → 5.5 V'], ['Pin voltage', '3.3000 V (measured)'], ['Current', '3.5 µA avg @ 1 Hz'], ['Chip pins', '1 SCL · 2 GND · 5 V+ · 6 SDA'], ['Accuracy', '±0.1 °C max (-20..50 °C)']]
  },
  MAX30205: {
    desc: 'Maxim MAX30205 contact temperature sensor on a breakout board (optional). I2C address 0x48. VDD 2.7-3.3 V, 0.6 mA budget allocation. Optional: do NOT fit it together with TMP117 at default address 0x48 - fit only one.',
    specs: [['I2C address', '0x48 (optional)'], ['VDD limit', '2.7 → 3.3 V'], ['Pin voltage', '3.3000 V (measured)'], ['Current', '0.6 mA budget'], ['Note', 'do not fit with TMP117 (0x48)']]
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
  } else if (s.id === 'MLX90614') {
    cyl(g, 0.48, 0.48, 0.62, M.metal, 0.15, 0.49, 0.05, 24);   // TO-39 can
    cyl(g, 0.3, 0.3, 0.04, M.dark, 0.15, 0.82, 0.05, 20);      // optical window
    [-0.55, -0.25, 0.05, 0.35].forEach((px) => box(g, 0.08, 0.25, 0.08, M.metal, px, 0.18, 0.55));
  } else if (s.id === 'TMP117') {
    box(g, 0.42, 0.16, 0.42, M.chip, 0.15, 0.26, 0.05);
    box(g, 0.2, 0.02, 0.2, M.chipTop, 0.15, 0.35, 0.05);
    [-0.15, 0.45].forEach((px) => box(g, 0.08, 0.18, 0.08, M.metal, px, 0.16, 0.05));
  } else {
    box(g, 0.5, 0.16, 0.42, M.chip, 0.15, 0.26, 0.05);
    box(g, 0.26, 0.02, 0.2, M.chipTop, 0.15, 0.35, 0.05);
    [-0.15, 0.45].forEach((px) => box(g, 0.08, 0.18, 0.08, M.metal, px, 0.16, 0.05));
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
// 5 V ADAPTER (V1)
// =====================================================================
const adapter = new THREE.Group();
adapter.position.set(-23.0, 0, 0.2);
scene.add(adapter);
{
  box(adapter, 4.2, 2.4, 2.6, M.white, 0, 1.2, 0);
  box(adapter, 3.9, 0.25, 2.3, M.cream, 0.05, 2.45, 0);
  box(adapter, 0.6, 0.9, 1.1, M.metalDark, 2.35, 0.9, 0);       // USB-C socket face
  box(adapter, 0.12, 0.36, 0.6, M.hole, 2.66, 0.9, 0);
  addPart('V1', {
    name: 'V1 · 5 V 4 A USB-C adapter', type: 'POWER SOURCE',
    short: 'V1 · 5 V 4 A USB-C adapter',
    desc: 'External 5 V 4 A USB-C wall adapter, the only power source in the system. Its USB-C cable plugs into J1 on the SIB. Output 5.000 V measured at the adapter; VBUS after the cable/connector/fuse is 4.861 V at 1.983 A.',
    specs: [['Output', '5.0 V, 4 A'], ['Measured I', '1.983 A'], ['Connects to', 'J1 USB-C on SIB'], ['Cable model', '0.02 + 0.05 Ω']]
  }, adapter, { out: new THREE.Vector3(2.7, 0.9, 0) }, new THREE.Vector3(0, 3.0, 0));
}

// =====================================================================
// FINALIZE PART WORLD COORDINATES
// =====================================================================
scene.updateMatrixWorld(true);
const MAJOR = new Set(['SIB', 'J1', 'U1', 'U2', 'J2', 'J3', 'J4', 'J5', 'J6', 'SHT85', 'MLX90614', 'TMP117', 'MAX30205', 'JETSON', 'V1', 'GND_REF']);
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
  if (net === 'V5_ADAPTER' || net === 'V5_RAW' || net === 'VBUS_5V') return 0xe5484d;
  if (net === 'V3V3_SENS') return 0xf5a524;
  if (net === 'V3V3_JET') return 0xf8c84e;
  if (net === 'GND') return 0x8b98a8;
  if (net.includes('SDA')) return 0x4ea8ff;
  if (net.includes('SCL')) return 0x3ddc84;
  if (net.endsWith('_VDD')) return 0xf5a524;
  if (net.endsWith('_GND')) return 0x8b98a8;
  return 0xc0c8d4;
}

function w(id, net, from, to, opts = {}) {
  WIRES.push(Object.assign({ id, net, from, to }, opts));
}

// --- 5 V input chain
w('W_ADAPTER_CABLE', 'V5_ADAPTER', ['V1', 'out'], ['J1', 'A'], { kind: 'cable', r: 0.13, title: 'USB-C cable 5 V 4 A' });
w('W_J1_F1', 'V5_RAW', ['J1', 'B'], ['F1', '1'], { kind: 'trace' });
w('W_F1_D1', 'VBUS_5V', ['F1', '2'], ['D1', 'p'], { kind: 'trace' });
w('W_F1_C1', 'VBUS_5V', ['F1', '2'], ['C1', 'p'], { kind: 'trace' });
w('W_F1_C2', 'VBUS_5V', ['F1', '2'], ['C2', 'p'], { kind: 'trace' });
w('W_F1_U1', 'VBUS_5V', ['F1', '2'], ['U1', 'IN'], { kind: 'trace', r: 0.04 });
w('W_F1_RCAM', 'VBUS_5V', ['F1', '2'], ['R_CAM', '1'], { kind: 'trace' });
w('W_F1_RUSB', 'VBUS_5V', ['F1', '2'], ['R_USB', '1'], { kind: 'trace' });
w('W_F1_J2_5V', 'VBUS_5V', ['F1', '2'], ['J2', '5V'], { kind: 'trace', r: 0.04 });

// --- 3V3_SENS rail
w('W_U1_C3', 'V3V3_SENS', ['U1', 'OUT'], ['C3', 'p'], { kind: 'trace' });
w('W_U1_C4', 'V3V3_SENS', ['U1', 'OUT'], ['C4', 'p'], { kind: 'trace' });
w('W_U1_C5', 'V3V3_SENS', ['U1', 'OUT'], ['C5', 'p'], { kind: 'trace' });
w('W_U1_RPUB_SDA', 'V3V3_SENS', ['U1', 'OUT'], ['Rpu_SDA_B', '1'], { kind: 'trace' });
w('W_U1_RPUB_SCL', 'V3V3_SENS', ['U1', 'OUT'], ['Rpu_SCL_B', '1'], { kind: 'trace' });
w('W_U1_U2_VCCB', 'V3V3_SENS', ['U1', 'OUT'], ['U2', 'VCCB'], { kind: 'trace' });
w('W_U1_J3_VDD', 'V3V3_SENS', ['U1', 'OUT'], ['J3', 'VDD'], { kind: 'trace', r: 0.035 });
w('W_U1_J4_VDD', 'V3V3_SENS', ['U1', 'OUT'], ['J4', 'VDD'], { kind: 'trace', r: 0.035 });
w('W_U1_J5_VDD', 'V3V3_SENS', ['U1', 'OUT'], ['J5', 'VDD'], { kind: 'trace', r: 0.035 });
w('W_U1_J6_VDD', 'V3V3_SENS', ['U1', 'OUT'], ['J6', 'VDD'], { kind: 'trace', r: 0.035 });

// --- V3V3_JET logic reference
w('W_J2_U2_VCCA', 'V3V3_JET', ['J2', '3V3'], ['U2', 'VCCA'], { kind: 'trace' });
w('W_J2_RPUA_SDA', 'V3V3_JET', ['J2', '3V3'], ['Rpu_SDA_A', '1'], { kind: 'trace' });
w('W_J2_RPUA_SCL', 'V3V3_JET', ['J2', '3V3'], ['Rpu_SCL_A', '1'], { kind: 'trace' });
w('W_J2_C5', 'V3V3_JET', ['J2', '3V3'], ['C5', 'p'], { kind: 'trace' });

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
w('W_RS_SDA_J5', 'SDA_SENS', ['Rs_SDA', '2'], ['J5', 'SDA'], { kind: 'trace' });
w('W_RS_SDA_J6', 'SDA_SENS', ['Rs_SDA', '2'], ['J6', 'SDA'], { kind: 'trace' });
w('W_RS_SCL_D3', 'SCL_SENS', ['Rs_SCL', '2'], ['D3', 'p'], { kind: 'trace' });
w('W_RS_SCL_J3', 'SCL_SENS', ['Rs_SCL', '2'], ['J3', 'SCL'], { kind: 'trace' });
w('W_RS_SCL_J4', 'SCL_SENS', ['Rs_SCL', '2'], ['J4', 'SCL'], { kind: 'trace' });
w('W_RS_SCL_J5', 'SCL_SENS', ['Rs_SCL', '2'], ['J5', 'SCL'], { kind: 'trace' });
w('W_RS_SCL_J6', 'SCL_SENS', ['Rs_SCL', '2'], ['J6', 'SCL'], { kind: 'trace' });

// --- GND net (star to GND_REF)
const gndMembers = [
  ['D1', 'n'], ['C1', 'n'], ['C2', 'n'], ['U1', 'GND'], ['C3', 'n'], ['C4', 'n'], ['C5', 'n'],
  ['J2', 'GND'], ['U2', 'GND'], ['D2', 'n'], ['D3', 'n'], ['J3', 'GND'], ['J4', 'GND'], ['J5', 'GND'], ['J6', 'GND'],
  ['R_CAM', '2'], ['R_USB', '2']
];
gndMembers.forEach(([pt, pn], i) => {
  w('W_GND_' + pt + '_' + pn, 'GND', [pt, pn], ['GND_REF', 'g'], { kind: 'gnd', r: 0.028 });
});

// --- harness SIB J2 <-> Jetson 40-pin header
const harness = [['5V', 'P2_5V'], ['3V3', 'P1_3V3'], ['SDA1', 'P3_SDA1'], ['SCL1', 'P5_SCL1'], ['GND', 'P6_GND']];
harness.forEach(([jp, jet], i) => {
  w('W_HARNESS_' + jp, jp === '5V' ? 'VBUS_5V' : (jp === '3V3' ? 'V3V3_JET' : (jp === 'SDA1' ? 'SDA_JET' : (jp === 'SCL1' ? 'SCL_JET' : 'GND'))),
    ['J2', jp], ['JETSON', jet], { kind: 'harness', r: 0.06, idx: i });
});

// --- sensor cables J3..J6 -> sensor boards
const cableMap = [['J3', 'SHT85', 'SHT'], ['J4', 'MLX90614', 'MLX'], ['J5', 'TMP117', 'TMP'], ['J6', 'MAX30205', 'MAX']];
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
    const h = 1.6;
    pts.push(a.clone());
    pts.push(new THREE.Vector3(a.x + 1.2, a.y + h * 0.7, a.z));
    pts.push(new THREE.Vector3((a.x + b.x) / 2, a.y + h, (a.z + b.z) / 2));
    pts.push(new THREE.Vector3(b.x - 1.2, b.y + h * 0.7, b.z));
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
  const mesh = new THREE.Mesh(geo, mat);
  mesh.castShadow = kind !== 'trace';
  mesh.userData.pick = { kind: 'wire', id: wd.id };
  wireGroup.add(mesh);

  // endpoint spheres for visual clarity
  const endpoints = [];
  [a, b].forEach((p) => {
    const s = new THREE.Mesh(new THREE.SphereGeometry(Math.max(radius * 1.7, 0.055), 10, 8), new THREE.MeshStandardMaterial({ color, roughness: 0.4, metalness: 0.6 }));
    s.position.copy(p);
    s.userData.pick = { kind: 'wire', id: wd.id };
    wireGroup.add(s);
    endpoints.push(s);
  });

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
    w.mesh.material.emissiveIntensity = 0.12;
    w.mesh.material.opacity = 1;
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
      w.mesh.material.opacity = 1;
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
  const nm = { V5_ADAPTER: '5 V adapter output (before connector)', V5_RAW: 'after J1 connector', VBUS_5V: 'protected 5 V bus after F1', GND: 'common star ground (0 V)', V3V3_JET: 'Jetson 3.3 V pin 1 → logic reference only', V3V3_SENS: 'dedicated 3.3 V sensor rail from U1 LDO', SDA_JET: 'Jetson I2C1 SDA (A side)', SCL_JET: 'Jetson I2C1 SCL (A side)', SDA_B: 'translator B side SDA', SCL_B: 'translator B side SCL', SDA_SENS: 'sensor bus SDA', SCL_SENS: 'sensor bus SCL' };
  m.push(['Meaning', nm[wd.net] || ('sensor connection ' + wd.net)]);
  const volt = { V5_ADAPTER: '5.000 V', VBUS_5V: '4.861 V @ 1.983 A', V3V3_SENS: '3.3000 V', V3V3_JET: '3.3000 V', GND: '0 V', SDA_JET: '3.299 V idle', SCL_JET: '3.299 V idle', SDA_SENS: '3.299 V idle', SCL_SENS: '3.299 V idle' };
  if (volt[wd.net]) m.push(['Measured', volt[wd.net]]);
  if (wd.kind === 'harness') m.push(['Cable', 'harness wire ' + (wd.idx + 1) + ' of 5 (J2 → Jetson 40-pin)']);
  if (wd.kind === 'sensorcable') m.push(['Cable', 'sensor cable wire ' + (wd.idx + 1) + ' of 4 (J3→J6 → sensor board)']);
  if (wd.kind === 'trace') m.push(['Type', 'SIB PCB trace']);
  if (wd.kind === 'gnd') m.push(['Type', 'GND return to star point (0 V)']);
  if (wd.kind === 'cable') m.push(['Type', 'USB-C power cable']);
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
  overview: { pos: [-5.0, 29, 34], tgt: [-5.0, 0, 1.0] },
  power: { pos: [-17, 10, 14], tgt: [-8.5, 0, 0.2] },
  i2c: { pos: [-1, 13, 15], tgt: [-0.8, 0, 1.0] },
  sensors: { pos: [16, 12, 19], tgt: [11, 0, 2.2] },
  jetson: { pos: [8, 11, 12], tgt: [6.5, 0, -4.2] }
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

