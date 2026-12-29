import * as THREE from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';

// =====================================================================
// SkinShield POC v1 - 3D reference circuit for the bench proof of concept
// Parts in hand: Jetson Nano Dev Kit (own 5 V 4 A adapter, J48 fitted) ->
// breadboard 3V3 rail from 40-pin pin 1, GND pin 6 -> DHT11 (pin 7, room T/RH),
// MAX30100 (I2C bus 1 pins 3/5, 0x57, HR + SpO2), DS18B20 (1-Wire pin 11, skin T),
// 4 pull-ups (R_DHT 10k, R_SDA / R_SCL / R_DQ 4.7k), 4 caps (C1 100 uF, C2-C4 100 nF),
// college PC monitor on HDMI (own mains power).
// Measured values: MATLAB R2026a run_all_poc 2026-12-29, 35/35 checks
// (see ../simulink/results/results.json and ../simulink/data/port_map.csv).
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
scene.fog = new THREE.Fog(0x070d16, 80, 160);

const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 400);
camera.position.set(2.5, 29.0, 37.0);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(6.5, 0, 0.8);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.49;
controls.minDistance = 4;
controls.maxDistance = 110;
controls.update();

// ------------------------------- lights ---------------------------------
scene.add(new THREE.HemisphereLight(0xbdd7ff, 0x1a2230, 0.85));
const sun = new THREE.DirectionalLight(0xffffff, 2.4);
sun.position.set(-16, 34, 22);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -40; sun.shadow.camera.right = 40;
sun.shadow.camera.top = 40; sun.shadow.camera.bottom = -40;
sun.shadow.camera.near = 1; sun.shadow.camera.far = 110;
sun.shadow.bias = -0.0004;
scene.add(sun);
const fill = new THREE.DirectionalLight(0x88aaff, 0.55);
fill.position.set(26, 16, -18);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xffd39a, 0.35);
rim.position.set(-8, 10, -24);
scene.add(rim);

// ------------------------------- desk -----------------------------------
{
  const desk = new THREE.Mesh(
    new THREE.PlaneGeometry(180, 120),
    new THREE.MeshStandardMaterial({ color: 0x0a1420, roughness: 0.95, metalness: 0.0 })
  );
  desk.rotation.x = -Math.PI / 2;
  desk.position.set(4, -0.03, -1);
  desk.receiveShadow = true;
  scene.add(desk);

  const grid = new THREE.GridHelper(130, 130, 0x17314c, 0x0e2338);
  grid.position.set(4, -0.02, -1);
  grid.material.transparent = true;
  grid.material.opacity = 0.5;
  scene.add(grid);
}

// ------------------------------- materials -------------------------------
const M = {
  bbBody: new THREE.MeshStandardMaterial({ color: 0xe4ddcb, roughness: 0.82, metalness: 0.02 }),
  bbGroove: new THREE.MeshStandardMaterial({ color: 0xc4bca8, roughness: 0.85 }),
  hole: new THREE.MeshStandardMaterial({ color: 0x15181c, roughness: 0.9 }),
  railRed: new THREE.MeshStandardMaterial({ color: 0xd13c33, roughness: 0.6 }),
  railBlue: new THREE.MeshStandardMaterial({ color: 0x2f6fd0, roughness: 0.6 }),
  jetPcb: new THREE.MeshStandardMaterial({ color: 0x10151b, roughness: 0.6, metalness: 0.2 }),
  dhtPcb: new THREE.MeshStandardMaterial({ color: 0x1f4e8c, roughness: 0.55, metalness: 0.2 }),
  dhtBlue: new THREE.MeshStandardMaterial({ color: 0x2f7fd6, roughness: 0.55, metalness: 0.05 }),
  maxPcb: new THREE.MeshStandardMaterial({ color: 0x4a2f8a, roughness: 0.55, metalness: 0.2 }),
  metal: new THREE.MeshStandardMaterial({ color: 0xc3cbd5, roughness: 0.28, metalness: 0.92 }),
  metalDark: new THREE.MeshStandardMaterial({ color: 0x6d7681, roughness: 0.4, metalness: 0.8 }),
  gold: new THREE.MeshStandardMaterial({ color: 0xd9a441, roughness: 0.3, metalness: 0.95 }),
  black: new THREE.MeshStandardMaterial({ color: 0x191c21, roughness: 0.7, metalness: 0.1 }),
  chip: new THREE.MeshStandardMaterial({ color: 0x1e2229, roughness: 0.45, metalness: 0.15 }),
  white: new THREE.MeshStandardMaterial({ color: 0xe9edf2, roughness: 0.55, metalness: 0.05 }),
  resBody: new THREE.MeshStandardMaterial({ color: 0xd9c38c, roughness: 0.6 }),
  bandYel: new THREE.MeshStandardMaterial({ color: 0xe8c93a, roughness: 0.5 }),
  bandVio: new THREE.MeshStandardMaterial({ color: 0x7b4fc9, roughness: 0.5 }),
  bandRed: new THREE.MeshStandardMaterial({ color: 0xd23b30, roughness: 0.5 }),
  bandGold: new THREE.MeshStandardMaterial({ color: 0xc9a23a, roughness: 0.4, metalness: 0.6 }),
  bandBrn: new THREE.MeshStandardMaterial({ color: 0x6b4423, roughness: 0.5 }),
  bandBlk: new THREE.MeshStandardMaterial({ color: 0x121214, roughness: 0.5 }),
  bandOrg: new THREE.MeshStandardMaterial({ color: 0xe07b1a, roughness: 0.5 }),
  capCan: new THREE.MeshStandardMaterial({ color: 0x1b2a6b, roughness: 0.45, metalness: 0.3 }),
  ceramic: new THREE.MeshStandardMaterial({ color: 0xd9a441, roughness: 0.6 }),
  ledRed: new THREE.MeshStandardMaterial({ color: 0xff4030, emissive: 0x8a1a10, emissiveIntensity: 1.2, roughness: 0.4 }),
  dark: new THREE.MeshStandardMaterial({ color: 0x0c1014, roughness: 0.9 }),
  green: new THREE.MeshStandardMaterial({ color: 0x1f6b3a, roughness: 0.6 }),
  hole2: new THREE.MeshStandardMaterial({ color: 0x05080c, roughness: 0.9 }),
  led: new THREE.MeshStandardMaterial({ color: 0x3bd17f, emissive: 0x1c7a44, emissiveIntensity: 1.5, roughness: 0.4 }),
  screen: new THREE.MeshStandardMaterial({ color: 0x0d2a40, roughness: 0.25, metalness: 0.1, emissive: 0x0b2a3d, emissiveIntensity: 0.75 })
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
// BREADBOARD (830 tie points) + rail coordinates
// =====================================================================
const BBX = -2.5, BBZ = 1.2;
const colX = (c) => (c - 32) * 0.254;
const ROWZ = { A: -1.85, B: -1.596, C: -1.342, D: -1.088, E: -0.834, F: 0.834, G: 1.088, H: 1.342, I: 1.596, J: 1.85 };
const RAIL_P = -2.35, RAIL_N = -2.10;
const Y_TOP = 0.86;

const bb = new THREE.Group();
bb.position.set(BBX, 0, BBZ);
scene.add(bb);
{
  box(bb, 16.5, 0.85, 5.5, M.bbBody, 0, 0.425, 0);
  box(bb, 15.7, 0.012, 1.28, M.bbGroove, 0, 0.846, 0);           // centre channel (DIP groove)
  // rail colour lines: top + rail red (outer), top - rail blue (inner), mirrored at the bottom
  box(bb, 16.2, 0.014, 0.05, M.railRed, 0, 0.855, -2.52);
  box(bb, 16.2, 0.014, 0.05, M.railBlue, 0, 0.855, -1.97);
  box(bb, 16.2, 0.014, 0.05, M.railBlue, 0, 0.855, 1.97);
  box(bb, 16.2, 0.014, 0.05, M.railRed, 0, 0.855, 2.52);
  // tie-point holes: 63 columns x 10 rows + 4 rail strips x 63 holes
  const holeGeo = new THREE.CylinderGeometry(0.055, 0.055, 0.02, 8);
  const cells = [];
  for (let c = 1; c <= 63; c++) for (const r of Object.keys(ROWZ)) cells.push([colX(c), ROWZ[r]]);
  for (let c = 1; c <= 63; c++) for (const z of [RAIL_P, RAIL_N, -RAIL_N, -RAIL_P]) cells.push([colX(c), z]);
  const im = new THREE.InstancedMesh(holeGeo, M.hole, cells.length);
  const m4 = new THREE.Matrix4();
  cells.forEach(([x, z], i) => { m4.makeTranslation(x, 0.855, z); im.setMatrixAt(i, m4); });
  im.instanceMatrix.needsUpdate = true;
  bb.add(im);
}
const bbPinCols = {
  P: [3, 6, 9, 10, 25, 30, 31, 32, 33, 34, 41, 43, 45, 50],
  N: [3, 8, 10, 26, 31, 33, 34, 39, 45, 50]
};
const bbPins = {};
bbPinCols.P.forEach(c => { bbPins['P' + c] = new THREE.Vector3(colX(c), Y_TOP, RAIL_P); });
bbPinCols.N.forEach(c => { bbPins['N' + c] = new THREE.Vector3(colX(c), Y_TOP, RAIL_N); });
addPart('BB', {
  name: 'BB · solderless breadboard 830 tie points (top + rail = 3V3, top - rail = GND)',
  type: 'BREADBOARD',
  short: 'Breadboard (830)',
  desc: 'Solderless breadboard. Top + rail (red line) = 3V3 from Jetson pin 1; top - rail (blue line) = GND from pin 6. Each column strip (rows A-E on the top half) joins 5 holes. Rail bridge jumpers at columns 31-33 keep the two rail halves joined. Columns 1-63 left to right; used columns: DHT11 6-8, R_DHT 7/9, C3 10, MAX30100 25-29, R_SCL 27/32, R_SDA 28/30, C2 34, DS18B20 39-41, R_DQ 40/43, C4 45, C1 50.',
  specs: [['Tie points', '830 (63 columns x 10 rows + 4 rails)'], ['3V3 rail', 'top + rail (red line)'], ['GND rail', 'top - rail (blue line)'], ['Columns used', '1-50 (feed at col 3, bridge 31-33)'], ['Rail pins', 'P## = + rail col ##, N## = - rail col ##']]
}, bb, bbPins, new THREE.Vector3(-7.0, 1.05, 2.45));

// =====================================================================
// DHT11 module (VCC col 6, DATA col 7, GND col 8 - row E)
// =====================================================================
{
  const g = new THREE.Group();
  g.position.set(BBX + colX(7), 0, BBZ + ROWZ.E);
  scene.add(g);
  [-0.254, 0, 0.254].forEach(lx => box(g, 0.055, 0.5, 0.055, M.gold, lx, 1.08, 0));
  box(g, 3.1, 0.12, 1.15, M.dhtPcb, 0.05, 1.37, -0.25);
  box(g, 1.55, 0.95, 1.55, M.dhtBlue, 0.05, 1.92, -0.35);
  for (let i = 0; i < 5; i++) for (let j = 0; j < 4; j++) {
    box(g, 0.14, 0.14, 0.03, M.dark, -0.52 + i * 0.29, 1.6 + j * 0.21, 0.435);
  }
  addPart('DHT11', {
    name: 'DHT11 · room temperature + humidity module (3-pin: VCC, DATA, GND)',
    type: 'SENSOR',
    short: 'DHT11 (room T/RH)',
    desc: 'DHT11 digital temperature and humidity module - the room temperature + room humidity reading. VCC to the 3V3 rail (col 6), DATA to Jetson 40-pin pin 7 (GPIO9, tegra-gpio line 216) with R_DHT 10k pull-up, GND to the - rail (col 8). Single-wire protocol, 1 Hz max sampling, 1 C / 1 %RH resolution, +-2 C / +-5 %RH accuracy. VDD 3.0-5.5 V, 2.5 mA max while measuring. 3-pin module: VCC(+), DATA(out), GND(-).',
    specs: [['Reads', 'Room temperature + room humidity'], ['Interface', 'single-wire data (Jetson pin 7, gpio line 216)'], ['Supply', '3.0-5.5 V, 2.5 mA max (measured pin 3.2994 V, 2.50 mA)'], ['Resolution / accuracy', '1 C, 1 %RH / +-2 C, +-5 %RH'], ['Sampling', '1 Hz max (1 s period), 25 ms frame'], ['Pins', '1 VCC (col 6) · 2 DATA (col 7) · 3 GND (col 8)']]
  }, g, { VCC: new THREE.Vector3(-0.254, Y_TOP, 0), DATA: new THREE.Vector3(0, Y_TOP, 0), GND: new THREE.Vector3(0.254, Y_TOP, 0) }, new THREE.Vector3(0.05, 2.55, -0.35));
}

// =====================================================================
// MAX30100 module (VIN 25, GND 26, SCL 27, SDA 28, INT 29 - row E)
// =====================================================================
{
  const g = new THREE.Group();
  g.position.set(BBX + colX(27), 0, BBZ + ROWZ.E);
  scene.add(g);
  [-0.508, -0.254, 0, 0.254, 0.508].forEach(lx => box(g, 0.055, 0.5, 0.055, M.gold, lx, 1.08, 0));
  box(g, 2.9, 0.12, 1.55, M.maxPcb, 0, 1.37, -0.22);
  box(g, 1.35, 0.16, 1.0, M.chip, 0.02, 1.51, -0.22);
  cyl(g, 0.1, 0.1, 0.04, M.ledRed, 0.33, 1.6, -0.22, 14);
  cyl(g, 0.1, 0.1, 0.04, M.dark, -0.14, 1.6, -0.22, 14);
  addPart('MAX30100', {
    name: 'MAX30100 · pulse oximeter + heart-rate module (I2C 0x57)',
    type: 'SENSOR',
    short: 'MAX30100 (HR + SpO2)',
    desc: 'MAX30100 pulse oximeter and heart-rate module (GY-MAX30100 class: two on-board regulators, 3.3 V for the LEDs and 1.8 V for the chip). VIN to the 3V3 rail (col 25), GND to the - rail (col 26), SCL to Jetson pin 5, SDA to Jetson pin 3 (I2C bus 1, /dev/i2c-1, address 0x57). Internal red 660 nm + IR 880 nm LEDs and photodetector give raw PPG; the Jetson computes HR and SpO2 (ratio-of-ratios). INT (col 29) is left unconnected: the Jetson polls the FIFO at 10 Hz (50 sps). The other two extra pins some MAX30100 modules bring out - IRD (IR LED driver) and RD (red LED driver, sometimes printed small and read as "IRO" / "AO") - are LED-driver pins: leave them unconnected too (the on-board LEDs are already wired). R_SDA / R_SCL 4.7k pull-ups to 3V3 are fitted because GY-MAX30100 boards pull SDA/SCL to their internal 1.8 V rail.',
    specs: [['Reads', 'Heart rate + SpO2 (raw red/IR PPG)'], ['Interface', 'I2C bus 1 (/dev/i2c-1), address 0x57'], ['Supply', 'VIN 3.3 V (measured 3.2993 V), 5.0 mA avg (1.0 mA quiescent + 4.0 mA LED avg)'], ['LED pulse', 'up to 50 mA, 1.6 ms - droop 5.0 mV on the 3V3 rail'], ['Pins', '1 VIN (25) · 2 GND (26) · 3 SCL (27) · 4 SDA (28) · 5 INT (29, nc)'], ['Extra pins', 'INT, IRD, RD -> all left unconnected (NC)'], ['Note', 'raw optical front end - prototype, not a certified oximeter']]
  }, g, {
    VIN: new THREE.Vector3(-0.508, Y_TOP, 0), GND: new THREE.Vector3(-0.254, Y_TOP, 0),
    SCL: new THREE.Vector3(0, Y_TOP, 0), SDA: new THREE.Vector3(0.254, Y_TOP, 0), INT: new THREE.Vector3(0.508, Y_TOP, 0)
  }, new THREE.Vector3(0, 1.85, -0.22));
}

// =====================================================================
// DS18B20 (GND col 39, DQ col 40, VDD col 41 - row E)
// =====================================================================
{
  const g = new THREE.Group();
  g.position.set(BBX + colX(40), 0, BBZ + ROWZ.E);
  scene.add(g);
  [-0.254, 0, 0.254].forEach(lx => box(g, 0.055, 0.47, 0.055, M.gold, lx, 1.085, 0));
  box(g, 0.5, 0.42, 0.34, M.chip, 0, 1.55, -0.02);
  const back = cyl(g, 0.17, 0.17, 0.42, M.chip, 0, 1.55, -0.19, 14);
  box(g, 0.36, 0.26, 0.02, M.white, 0, 1.56, 0.16);
  addPart('DS18B20', {
    name: 'DS18B20 · 1-Wire digital thermometer (skin temperature probe)',
    type: 'SENSOR',
    short: 'DS18B20 (skin T)',
    desc: 'DS18B20 1-Wire digital thermometer (TO-92 shown; a waterproof probe version has the same 3 wires: GND, DQ, VDD). Used as the skin-temperature contact probe: flat side on the lesion, then the perilesional and contralateral skin (one probe moved over the 3 spots). GND to the - rail (col 39), DQ to Jetson pin 11 (tegra-gpio line 50) with R_DQ 4.7k pull-up, VDD to the + rail (col 41). 12-bit resolution 0.0625 C, +-0.5 C accuracy, 750 ms conversion, 3.0-5.5 V, 1.5 mA max. TO-92 pins (flat side to you, legs down): 1 GND, 2 DQ, 3 VDD.',
    specs: [['Reads', 'Skin temperature - lesion / perilesional / contralateral'], ['Interface', '1-Wire (Jetson pin 11, gpio line 50), 4.7k pull-up'], ['Supply', '3.0-5.5 V (measured pin 3.2995 V, 1.50 mA)'], ['Resolution / accuracy', '12-bit 0.0625 C / +-0.5 C'], ['Conversion', '750 ms (12-bit)'], ['Pins', '1 GND (col 39) · 2 DQ (col 40) · 3 VDD (col 41)']]
  }, g, { GND: new THREE.Vector3(-0.254, Y_TOP, 0), DQ: new THREE.Vector3(0, Y_TOP, 0), VDD: new THREE.Vector3(0.254, Y_TOP, 0) }, new THREE.Vector3(0, 1.98, -0.02));
}

// =====================================================================
// RESISTORS (axial, legs into the breadboard)
// =====================================================================
function axialResistor(id, colA, rowA, colB, zB, bands, labelText, desc, specs) {
  const x1 = BBX + colX(colA), z1 = BBZ + ROWZ[rowA];
  const x2 = BBX + colX(colB), z2 = BBZ + zB;
  const mx = (x1 + x2) / 2, mz = (z1 + z2) / 2;
  const g = new THREE.Group();
  g.position.set(mx, 0, mz);
  scene.add(g);
  const yb = 1.08;
  [[x1, z1], [x2, z2]].forEach(([hx, hz]) => {
    box(g, 0.05, yb - Y_TOP + 0.04, 0.05, M.metal, hx - mx, (Y_TOP + yb) / 2, hz - mz);
  });
  const dx = x2 - x1, dz = z2 - z1;
  const axis = new THREE.Vector3(dx, 0, dz).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), axis);
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.115, 0.115, 0.62, 14), M.resBody);
  body.position.set(0, yb, 0); body.quaternion.copy(q);
  body.castShadow = true; body.receiveShadow = true;
  g.add(body);
  [-0.22, -0.12, -0.02, 0.07].forEach((off, i) => {
    const b = new THREE.Mesh(new THREE.CylinderGeometry(0.122, 0.122, 0.045, 14), bands[i]);
    b.position.copy(axis.clone().multiplyScalar(off)); b.position.y = yb;
    b.quaternion.copy(q);
    g.add(b);
  });
  addPart(id, {
    name: id + ' · ' + labelText, type: 'RESISTOR', short: id + ' · ' + labelText,
    desc, specs
  }, g, { '1': new THREE.Vector3(x1 - mx, Y_TOP, z1 - mz), '2': new THREE.Vector3(x2 - mx, Y_TOP, z2 - mz) }, new THREE.Vector3(0, 1.35, 0));
}
axialResistor('R_DHT', 7, 'D', 9, RAIL_P, [M.bandBrn, M.bandBlk, M.bandOrg, M.bandGold], '10 kΩ pull-up (DHT11 DATA)',
  'R_DHT 10 kΩ pull-up for the DHT11 DATA line. Leg 1 in column 7 row D (DHT11 DATA strip), leg 2 in the + rail hole column 9 (3V3). Keeps the single-wire data line high (idle 3.2995 V) when the DHT11 and the Jetson pin are not driving it. If the DHT11 module already carries a 10 k on-board, this one is simply in parallel (5 k - still fine). 1/2 W resistors are fine here (worst case 2.3 mW vs 500 mW rating) - the bigger body just needs its leads bent to the same holes; if 10 k is missing anything 4.7 k-47 k works.',
  [['Value', '10 kΩ'], ['Wattage', '1/4 W or 1/2 W (either works)'], ['Net', 'V3V3 → DHT_DATA'], ['Legs', 'col 7 row D → + rail col 9'], ['Bands', 'brown-black-orange-gold']]);
axialResistor('R_SDA', 28, 'D', 30, RAIL_P, [M.bandYel, M.bandVio, M.bandRed, M.bandGold], '4.7 kΩ pull-up (I²C SDA)',
  'R_SDA 4.7 kΩ I²C pull-up on SDA. Leg 1 in column 28 row D (MAX30100 SDA strip), leg 2 in the + rail hole column 30 (3V3). Needed because GY-MAX30100 boards pull SDA to their internal 1.8 V rail; with this 4.7 k to 3V3 the idle level is 2.558 V (Jetson VIH = 2.31 V). With a 4.7 k on-board pull-up the idle level rises to 3.3 V.',
  [['Value', '4.7 kΩ'], ['Wattage', '1/4 W or 1/2 W (either works)'], ['Net', 'V3V3 → SDA'], ['Legs', 'col 28 row D → + rail col 30'], ['Bands', 'yellow-violet-red-gold'], ['Substitute', '2.2 k - 5.6 k at 100 kHz']]);
axialResistor('R_SCL', 27, 'D', 32, RAIL_P, [M.bandYel, M.bandVio, M.bandRed, M.bandGold], '4.7 kΩ pull-up (I²C SCL)',
  'R_SCL 4.7 kΩ I²C pull-up on SCL. Leg 1 in column 27 row D (MAX30100 SCL strip), leg 2 in the + rail hole column 32 (3V3). Same worst-case idle level 2.558 V as SDA.',
  [['Value', '4.7 kΩ'], ['Wattage', '1/4 W or 1/2 W (either works)'], ['Net', 'V3V3 → SCL'], ['Legs', 'col 27 row D → + rail col 32'], ['Bands', 'yellow-violet-red-gold'], ['Substitute', '2.2 k - 5.6 k at 100 kHz']]);
axialResistor('R_DQ', 40, 'D', 43, RAIL_P, [M.bandYel, M.bandVio, M.bandRed, M.bandGold], '4.7 kΩ pull-up (DQ 1-Wire)',
  'R_DQ 4.7 kΩ 1-Wire pull-up for the DS18B20 DQ line. Leg 1 in column 40 row D (DS18B20 DQ strip), leg 2 in the + rail hole column 43 (3V3). Required by 1-Wire: idle 3.2995 V; when the bus is low the pull-up sinks 0.70 mA.',
  [['Value', '4.7 kΩ'], ['Wattage', '1/4 W or 1/2 W (either works)'], ['Net', 'V3V3 → DQ'], ['Legs', 'col 40 row D → + rail col 43'], ['Bands', 'yellow-violet-red-gold'], ['Substitute', '1 k - 10 k']]);

// =====================================================================
// CAPACITORS (across the two rails at one column)
// =====================================================================
function railCap(id, col, kind, labelText, desc, specs) {
  const midZ = (RAIL_P + RAIL_N) / 2;
  const g = new THREE.Group();
  g.position.set(BBX + colX(col), 0, BBZ + midZ);
  scene.add(g);
  const zP = RAIL_P - midZ, zN = RAIL_N - midZ;
  if (kind === 'elec') {
    box(g, 0.055, 0.34, 0.055, M.metal, 0, Y_TOP + 0.17, zP);
    box(g, 0.055, 0.34, 0.055, M.metal, 0, Y_TOP + 0.17, zN);
    cyl(g, 0.27, 0.27, 0.62, M.capCan, 0, 1.21, 0, 20);
    cyl(g, 0.27, 0.27, 0.02, M.metal, 0, 1.53, 0, 20);
    box(g, 0.1, 0.5, 0.08, M.white, 0.2, 1.21, 0.15);
  } else if (kind === 'elec47') {
    box(g, 0.055, 0.24, 0.055, M.metal, 0, Y_TOP + 0.12, zP);
    box(g, 0.055, 0.24, 0.055, M.metal, 0, Y_TOP + 0.12, zN);
    cyl(g, 0.22, 0.22, 0.68, M.capCan, 0, 1.44, 0, 20);
    cyl(g, 0.22, 0.22, 0.02, M.metal, 0, 1.79, 0, 20);
    box(g, 0.07, 0.56, 0.06, M.white, 0.18, 1.44, 0.16);
  } else {
    box(g, 0.05, 0.24, 0.05, M.metal, 0, Y_TOP + 0.12, zP);
    box(g, 0.05, 0.24, 0.05, M.metal, 0, Y_TOP + 0.12, zN);
    box(g, 0.46, 0.34, 0.26, M.ceramic, 0, 1.07, 0);
  }
  addPart(id, {
    name: id + ' · ' + labelText, type: 'CAPACITOR', short: id + ' · ' + labelText,
    desc, specs
  }, g, { p: new THREE.Vector3(0, Y_TOP, zP), n: new THREE.Vector3(0, Y_TOP, zN) }, new THREE.Vector3(0, kind === 'elec47' ? 2.05 : 1.75, 0));
}
railCap('C1', 50, 'elec', '100 µF electrolytic (bulk on 3V3)',
  'C1 100 µF electrolytic bulk capacitor across the 3V3 rail, as built from the bench stock: + leg (longer lead) in the + rail hole col 50, - leg (striped side) in the - rail hole col 50. Covers the MAX30100 LED pulses and steadies the rail when the sensors switch. Polarity matters: the white stripe marks the - leg (to GND). Any electrolytic 47-470 µF (6.3 V or more) is an equivalent substitute (the 470 µF spare is fine); 1000 µF is not needed; omit only if you have none - the 50 mA LED pulse droop is 5 mV even without a bulk cap.',
  [['Value', '100 µF'], ['Voltage', '10 V or more'], ['Polarity', '+ leg (long) to + rail; striped - leg to - rail'], ['Substitute', '47-470 µF electrolytic, or omit'], ['Net', 'V3V3 (+) → GND (-)'], ['Legs', '+ rail col 50 / - rail col 50'], ['Decoupling model', 'not in the DC model - sized for 50 mA x 1.6 ms pulses']]);
railCap('C2', 34, 'elec47', '47 µF electrolytic (MAX30100 VIN)',
  'C2 47 µF electrolytic decoupling across the 3V3 rail at column 34, next to the MAX30100 supply entry - as built from the bench stock (47 µF is the part in hand; the 100 nF ceramic / 10 µF nominal are not required - anything 4.7-47 µF electrolytic or 10 nF-1 µF ceramic is equivalent here). + leg (longer lead) in the + rail hole col 34, - leg (striped side) in the - rail hole col 34. Shunts the fast LED-switching edges at the module VIN pin.',
  [['Value', '47 µF electrolytic'], ['Voltage', '>= 6.3 V (10-16 V typical)'], ['Polarity', '+ leg (long) to + rail; striped - leg to - rail'], ['Substitute', 'any 4.7-47 µF electrolytic (no 10 µF in stock) or 10 nF-1 µF ceramic'], ['Net', 'V3V3 → GND'], ['Legs', '+ rail col 34 / - rail col 34'], ['Decoupling model', 'not in the DC model']]);
railCap('C3', 10, 'elec47', '47 µF electrolytic (DHT11 VCC)',
  'C3 47 µF electrolytic decoupling across the 3V3 rail at column 10, next to the DHT11 supply jumper - as built from the bench stock (4.7-47 µF electrolytic or 10 nF-1 µF ceramic are equivalent). + leg (longer lead) in the + rail hole col 10, - leg (striped side) in the - rail hole col 10. Keeps the DHT11 supply clean during its 2.5 mA measurement bursts.',
  [['Value', '47 µF electrolytic'], ['Voltage', '>= 6.3 V (10-16 V typical)'], ['Polarity', '+ leg (long) to + rail; striped - leg to - rail'], ['Substitute', 'any 4.7-47 µF electrolytic (no 10 µF in stock) or 10 nF-1 µF ceramic'], ['Net', 'V3V3 → GND'], ['Legs', '+ rail col 10 / - rail col 10'], ['Decoupling model', 'not in the DC model']]);
railCap('C4', 45, 'elec47', '47 µF electrolytic (DS18B20 VDD)',
  'C4 47 µF electrolytic decoupling across the 3V3 rail at column 45, next to the DS18B20 supply jumper - as built from the bench stock (4.7-47 µF electrolytic or 10 nF-1 µF ceramic are equivalent). + leg (longer lead) in the + rail hole col 45, - leg (striped side) in the - rail hole col 45.',
  [['Value', '47 µF electrolytic'], ['Voltage', '>= 6.3 V (10-16 V typical)'], ['Polarity', '+ leg (long) to + rail; striped - leg to - rail'], ['Substitute', 'any 4.7-47 µF electrolytic (no 10 µF in stock) or 10 nF-1 µF ceramic'], ['Net', 'V3V3 → GND'], ['Legs', '+ rail col 45 / - rail col 45'], ['Decoupling model', 'not in the DC model']]);

// =====================================================================
// JETSON NANO DEVELOPER KIT (carrier board + module heatsink + 40-pin header)
// =====================================================================
const jetson = new THREE.Group();
jetson.position.set(11.8, 0, 0.2);
scene.add(jetson);
{
  box(jetson, 10, 0.18, 8, M.jetPcb, 0, 0.09, 0);
  [[-4.6, -3.6], [4.6, -3.6], [-4.6, 3.6], [4.6, 3.6]].forEach(([hx, hz]) => cyl(jetson, 0.16, 0.16, 0.2, M.hole2, hx, 0.18, hz, 14));

  // module + heatsink (over the centre)
  box(jetson, 5.2, 0.12, 4.4, M.black, 0.2, 0.22, 0.3);
  box(jetson, 4.6, 0.2, 3.9, M.metalDark, 0.2, 0.34, 0.3);
  for (let i = 0; i < 12; i++) {
    const fx = -1.55 + i * 0.32;
    box(jetson, 0.1, 0.62, 3.5, M.metalDark, fx, 0.72, 0.3);
  }

  // 40-pin header block (left edge, pins toward the breadboard)
  box(jetson, 1.15, 0.5, 5.45, M.black, -4.55, 0.43, 0);
  for (let col = 0; col < 20; col++) {
    const pz = 2.47 - col * 0.26;
    box(jetson, 0.12, 0.42, 0.12, M.gold, -4.7, 0.78, pz);
    box(jetson, 0.12, 0.42, 0.12, M.gold, -4.4, 0.78, pz);
  }
  cyl(jetson, 0.09, 0.09, 0.03, M.white, -3.95, 0.19, 2.47, 12);   // pin 1 marker

  // back edge: DC jack, HDMI, micro-USB, RJ45, microSD
  box(jetson, 1.0, 0.62, 0.72, M.black, -3.3, 0.4, -3.88);
  {
    const ring = cyl(jetson, 0.36, 0.36, 0.12, M.metal, -3.3, 0.42, -4.26, 20); ring.rotation.x = Math.PI / 2;
    const bore = cyl(jetson, 0.25, 0.25, 0.16, M.hole2, -3.3, 0.42, -4.28, 18); bore.rotation.x = Math.PI / 2;
  }
  box(jetson, 1.15, 0.34, 0.55, M.metal, 0.6, 0.32, -3.92);
  box(jetson, 0.92, 0.18, 0.1, M.hole2, 0.6, 0.32, -4.21);
  box(jetson, 0.62, 0.3, 0.5, M.metalDark, 1.9, 0.28, -3.92);
  box(jetson, 0.44, 0.12, 0.1, M.hole2, 1.9, 0.28, -4.19);
  box(jetson, 1.3, 0.72, 0.78, M.metal, 3.3, 0.5, -3.96);
  box(jetson, 0.95, 0.4, 0.1, M.hole2, 3.3, 0.46, -4.36);

  // USB-A x4 (two stacked pairs, right edge) + micro-USB (left front)
  for (let i = 0; i < 4; i++) {
    const uz = -2.2 + i * 1.2;
    box(jetson, 0.82, 0.62, 1.18, M.metal, 4.86, 0.5, uz);
    box(jetson, 0.12, 0.28, 0.85, M.hole2, 5.24, 0.52, uz);
  }
  // J48 power-select jumper (fitted = barrel jack)
  box(jetson, 0.06, 0.3, 0.06, M.gold, -2.14, 0.3, -3.25);
  box(jetson, 0.06, 0.3, 0.06, M.gold, -1.82, 0.3, -3.25);
  box(jetson, 0.56, 0.34, 0.24, M.black, -1.98, 0.5, -3.25);
  // CSI camera connector (front edge, unused in the POC)
  box(jetson, 1.0, 0.32, 0.62, M.black, -2.9, 0.34, 3.15);
  box(jetson, 0.8, 0.06, 0.14, M.gold, -2.9, 0.52, 3.33);
  // status LED
  cyl(jetson, 0.1, 0.1, 0.06, M.led, 3.9, 0.21, 2.9, 12);

  const pins = {
    P1: new THREE.Vector3(-4.7, 1.0, 2.47),
    P3: new THREE.Vector3(-4.7, 1.0, 2.21),
    P5: new THREE.Vector3(-4.7, 1.0, 1.95),
    P6: new THREE.Vector3(-4.4, 1.0, 1.95),
    P7: new THREE.Vector3(-4.7, 1.0, 1.69),
    P11: new THREE.Vector3(-4.7, 1.0, 1.17),
    DC_IN: new THREE.Vector3(-3.3, 0.42, -4.36),
    HDMI: new THREE.Vector3(0.6, 0.32, -4.25)
  };
  addPart('JETSON', {
    name: 'Jetson Nano Developer Kit (carrier board + module, 40-pin header J41)',
    type: 'BOARD',
    short: 'Jetson Nano Dev Kit',
    desc: 'NVIDIA Jetson Nano Developer Kit (4 GB, B01/A02 carrier, 40-pin header J41). Powered ONLY through its DC barrel jack by the 5 V 4 A adapter (W_PS5V_DC); the J48 jumper is fitted so the barrel jack is selected (micro-USB power is not used and cannot be connected at the same time). 40-pin header (3.3 V logic, not 5 V tolerant): pin 1 = 3.3 V out -> breadboard + rail; pin 6 = GND -> - rail; pin 3 = I2C1 SDA and pin 5 = I2C1 SCL (bus /dev/i2c-1, enabled at boot) -> MAX30100; pin 7 = GPIO9 (tegra-gpio line 216) -> DHT11 DATA; pin 11 = GPIO (tegra-gpio line 50) -> DS18B20 DQ. Video: HDMI cable to the college PC monitor. Pin 2/4 (5 V) not used; pins 27/28 (I2C bus 0), UART, SPI, CSI, USB not used.',
    specs: [['Power', '5 V 4 A DC barrel jack (J48 fitted) - own adapter'], ['40-pin pin 1', '3V3 out -> + rail (measured 3.2995 V, 9.31 mA)'], ['40-pin pin 6', 'GND -> - rail'], ['40-pin pin 3 / 5', 'I2C bus 1 SDA / SCL, /dev/i2c-1, 100 kHz'], ['40-pin pin 7', 'GPIO9, tegra-gpio line 216 -> DHT11 DATA'], ['40-pin pin 11', 'GPIO (UART1_RTS alt), line 50 -> DS18B20 DQ'], ['Video', 'HDMI 2.0 -> college PC monitor'], ['Logic level', '3.3 V - not 5 V tolerant']]
  }, jetson, pins, new THREE.Vector3(0.2, 2.3, 0.3));
}

// =====================================================================
// 5 V 4 A ADAPTER (Jetson Nano supply, barrel plug)
// =====================================================================
{
  const g = new THREE.Group();
  g.position.set(5.8, 0, -8.8);
  scene.add(g);
  box(g, 5.2, 2.0, 3.0, M.black, 0, 1.0, 0);
  box(g, 2.4, 0.06, 0.9, M.white, -0.6, 2.03, 0.3);
  box(g, 1.4, 0.5, 0.4, M.metalDark, 1.8, 0.8, 1.62);
  addPart('PS5V', {
    name: 'PS5V · 5 V 4 A DC adapter (Jetson Nano supply)',
    type: 'POWER',
    short: '5 V 4 A adapter',
    desc: '5 V 4 A DC power adapter of the Jetson Nano (barrel plug, center positive). It plugs into the Jetson DC barrel jack (J48 jumper fitted) and powers the whole POC: the Jetson itself plus the 3.3 V breadboard rail (sensors draw 9.31 mA from pin 1). The sensors are NOT powered from a separate supply and the Jetson USB-C / micro-USB port is not used for power.',
    specs: [['Output', '5 V 4 A (DC barrel, center positive)'], ['Feeds', 'Jetson Nano DC jack -> 40-pin pin 1 3V3 -> sensors'], ['J48', 'fitted (barrel jack selected)'], ['Sensors load', '9.31 mA at 3.3 V through pin 1']]
  }, g, { out: new THREE.Vector3(1.6, 0.8, 1.52) }, new THREE.Vector3(0, 2.4, 0));
}

// =====================================================================
// COLLEGE PC MONITOR (HDMI, own mains power)
// =====================================================================
const mon = new THREE.Group();
mon.position.set(24.0, 0, 2.0);
mon.rotation.y = -0.28;
mon.scale.setScalar(0.78);
scene.add(mon);
{
  box(mon, 8.6, 0.24, 4.4, M.black, 0, 0.12, 0.5);
  box(mon, 1.5, 3.3, 0.7, M.metalDark, 0, 1.8, 0.05);
  {
    const hinge = cyl(mon, 0.28, 0.28, 3.6, M.metalDark, 0, 3.45, -0.15, 16); hinge.rotation.z = Math.PI / 2;
  }
  const scr = grp(mon, 0, 3.45, -0.15);
  scr.rotation.x = -0.10;
  box(scr, 15.6, 8.9, 0.5, M.black, 0, 4.45, 0);
  box(scr, 14.8, 8.1, 0.05, M.screen, 0, 4.5, 0.275);
  box(scr, 0.3, 0.07, 0.04, M.led, 6.9, 0.25, 0.28);
  box(mon, 0.62, 0.5, 0.14, M.black, 0.9, 2.4, -0.56);   // HDMI port block (rear)
  box(mon, 0.62, 0.62, 0.14, M.black, 0, 1.2, -0.56);    // AC inlet block (rear)
  addPart('MON', {
    name: 'MON · college PC monitor 1024x600+ (HDMI; own mains power)',
    type: 'DISPLAY',
    short: 'College PC monitor (HDMI)',
    desc: 'The college PC monitor used as the SkinShield POC screen. Video comes from the Jetson Nano HDMI port through an HDMI cable; the monitor keeps its OWN mains power cord (W_MON_MAINS) - it is not powered from the Jetson or the breadboard. Unplug the monitor from the college PC and connect it to the Jetson HDMI port. The Jetson desktop + SkinShield POC UI are shown on it.',
    specs: [['Video in', 'HDMI <- Jetson Nano HDMI 2.0'], ['Power', 'own mains cord (not from the circuit)'], ['Role', 'SkinShield POC UI / results screen'], ['Note', 'unplug the college PC video cable first']]
  }, mon, { HDMI: new THREE.Vector3(0.9, 2.4, -0.64), AC: new THREE.Vector3(0, 1.2, -0.64) }, new THREE.Vector3(0, 2.9, 0.9));
}

// =====================================================================
// MAINS SOCKET (monitor power)
// =====================================================================
{
  const g = new THREE.Group();
  g.position.set(28.2, 0, 6.4);
  scene.add(g);
  box(g, 2.4, 0.28, 3.2, M.white, 0, 0.14, 0);
  box(g, 0.5, 0.04, 0.1, M.dark, 0, 0.29, 0.5);
  box(g, 0.5, 0.04, 0.1, M.dark, 0, 0.29, 0.25);
  addPart('SOCKET', {
    name: 'SOCKET · mains socket for the monitor (230 V, not part of the circuit)',
    type: 'REFERENCE',
    short: 'Mains socket (230 V)',
    desc: 'Wall socket that feeds the college PC monitor mains cord. It is NOT part of the 5 V / 3.3 V circuit and is not simulated; it is shown so the monitor power source is explicit (the monitor is never powered from the Jetson or the breadboard).',
    specs: [['Supply', 'mains 230 V (monitor only)'], ['Circuit role', 'none - shown for clarity']]
  }, g, { AC: new THREE.Vector3(0, 0.32, 0.6) }, new THREE.Vector3(0, 0.75, 0));
}

// =====================================================================
// FINALIZE PART WORLD COORDINATES
// =====================================================================
scene.updateMatrixWorld(true);
const MAJOR = new Set(['BB', 'DHT11', 'MAX30100', 'DS18B20', 'JETSON', 'PS5V', 'MON', 'SOCKET', 'C1']);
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
  if (net === 'V3V3') return 0xff5a4d;
  if (net === 'GND') return 0x8b98a8;
  if (net === 'SDA') return 0x4ea8ff;
  if (net === 'SCL') return 0x3ddc84;
  if (net === 'DHT_DATA') return 0x22d3ee;
  if (net === 'DQ') return 0xf8c84e;
  if (net === 'JET_5V') return 0xff5fa2;
  if (net === 'HDMI') return 0xa78bfa;
  if (net === 'MAINS') return 0x64748b;
  return 0xc0c8d4;
}

function w(id, net, from, to, opts = {}) {
  WIRES.push(Object.assign({ id, net, from, to }, opts));
}

// --- power / video / mains
w('W_PS5V_DC', 'JET_5V', ['PS5V', 'out'], ['JETSON', 'DC_IN'], {
  kind: 'cable', r: 0.09, lift: 0.6, title: '5 V 4 A adapter cord · PS5V → Jetson DC barrel jack',
  kindName: '5 V adapter cord (barrel plug)', via: [[7.6, 0.42, -6.6], [8.2, 0.4, -5.3]]
});
w('W_HDMI', 'HDMI', ['JETSON', 'HDMI'], ['MON', 'HDMI'], {
  kind: 'cable', r: 0.09, lift: 1.6, title: 'HDMI cable · Jetson HDMI → college PC monitor',
  kindName: 'HDMI cable', via: [[13.2, 0.6, -8.6], [19.0, 2.2, -7.2], [22.8, 2.3, -2.4]]
});
w('W_MON_MAINS', 'MAINS', ['MON', 'AC'], ['SOCKET', 'AC'], {
  kind: 'cable', r: 0.075, lift: 0.8, title: 'monitor mains cord · monitor AC inlet → mains socket (own power)',
  kindName: 'mains cord (230 V, monitor only)', via: [[24.0, 0.5, 0.1], [26.6, 0.42, 2.6], [28.1, 0.36, 5.5]]
});

// --- 3V3 feed from Jetson pin 1 + GND from pin 6
w('W_JET_3V3', 'V3V3', ['JETSON', 'P1'], ['BB', 'P3'], { kind: 'jumper', r: 0.065, lift: 2.8, title: '3V3 feed · Jetson pin 1 → breadboard + rail (col 3)' });
w('W_JET_GND', 'GND', ['JETSON', 'P6'], ['BB', 'N3'], { kind: 'jumper', r: 0.06, lift: 2.4, title: 'GND feed · Jetson pin 6 → breadboard - rail (col 3)' });
w('W_RAIL_3V3', 'V3V3', ['BB', 'P31'], ['BB', 'P33'], { kind: 'jumper', r: 0.04, lift: 0.55, title: '+ rail bridge · col 31 → col 33' });
w('W_RAIL_GND', 'GND', ['BB', 'N31'], ['BB', 'N33'], { kind: 'jumper', r: 0.04, lift: 0.55, title: '- rail bridge · col 31 → col 33' });

// --- DHT11 (cols 6/7/8) + R_DHT (col 7 row D -> + rail col 9) + C3 (col 10)
w('W_DHT_VCC', 'V3V3', ['DHT11', 'VCC'], ['BB', 'P6'], { kind: 'jumper', r: 0.045, lift: 1.0, title: 'jumper · DHT11 VCC (col 6) → + rail col 6' });
w('W_DHT_GND', 'GND', ['DHT11', 'GND'], ['BB', 'N8'], { kind: 'jumper', r: 0.045, lift: 1.0, title: 'jumper · DHT11 GND (col 8) → - rail col 8' });
w('W_JET_DHT', 'DHT_DATA', ['JETSON', 'P7'], ['DHT11', 'DATA'], { kind: 'jumper', r: 0.05, lift: 3.1, title: 'jumper · Jetson pin 7 → DHT11 DATA (col 7)' });
w('W_RDHT_D', 'DHT_DATA', ['R_DHT', '1'], ['DHT11', 'DATA'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_DHT leg 1 · col 7 row D → DHT11 DATA (col 7, same strip)' });
w('W_RDHT_P', 'V3V3', ['R_DHT', '2'], ['BB', 'P9'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_DHT leg 2 → + rail col 9' });
w('W_C3_P', 'V3V3', ['C3', 'p'], ['BB', 'P10'], { kind: 'jumper', r: 0.03, lift: 0.3, title: 'C3 + leg → + rail col 10' });
w('W_C3_N', 'GND', ['C3', 'n'], ['BB', 'N10'], { kind: 'jumper', r: 0.03, lift: 0.3, title: 'C3 - leg → - rail col 10' });

// --- MAX30100 (cols 25-29) + R_SDA (28 -> 30) + R_SCL (27 -> 32) + C2 (col 34)
w('W_MAX_VIN', 'V3V3', ['MAX30100', 'VIN'], ['BB', 'P25'], { kind: 'jumper', r: 0.045, lift: 1.0, title: 'jumper · MAX30100 VIN (col 25) → + rail col 25' });
w('W_MAX_GND', 'GND', ['MAX30100', 'GND'], ['BB', 'N26'], { kind: 'jumper', r: 0.045, lift: 1.0, title: 'jumper · MAX30100 GND (col 26) → - rail col 26' });
w('W_JET_SDA', 'SDA', ['JETSON', 'P3'], ['MAX30100', 'SDA'], { kind: 'jumper', r: 0.05, lift: 2.4, title: 'jumper · Jetson pin 3 (I2C1 SDA) → MAX30100 SDA (col 28)' });
w('W_JET_SCL', 'SCL', ['JETSON', 'P5'], ['MAX30100', 'SCL'], { kind: 'jumper', r: 0.05, lift: 2.1, title: 'jumper · Jetson pin 5 (I2C1 SCL) → MAX30100 SCL (col 27)' });
w('W_RSDA_1', 'SDA', ['R_SDA', '1'], ['MAX30100', 'SDA'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_SDA leg 1 · col 28 row D → MAX30100 SDA (col 28, same strip)' });
w('W_RSDA_2', 'V3V3', ['R_SDA', '2'], ['BB', 'P30'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_SDA leg 2 → + rail col 30' });
w('W_RSCL_1', 'SCL', ['R_SCL', '1'], ['MAX30100', 'SCL'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_SCL leg 1 · col 27 row D → MAX30100 SCL (col 27, same strip)' });
w('W_RSCL_2', 'V3V3', ['R_SCL', '2'], ['BB', 'P32'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_SCL leg 2 → + rail col 32' });
w('W_C2_P', 'V3V3', ['C2', 'p'], ['BB', 'P34'], { kind: 'jumper', r: 0.03, lift: 0.3, title: 'C2 + leg → + rail col 34' });
w('W_C2_N', 'GND', ['C2', 'n'], ['BB', 'N34'], { kind: 'jumper', r: 0.03, lift: 0.3, title: 'C2 - leg → - rail col 34' });

// --- DS18B20 (cols 39-41) + R_DQ (40 -> 43) + C4 (col 45)
w('W_DS_GND', 'GND', ['DS18B20', 'GND'], ['BB', 'N39'], { kind: 'jumper', r: 0.045, lift: 1.0, title: 'jumper · DS18B20 GND (col 39) → - rail col 39' });
w('W_DS_VDD', 'V3V3', ['DS18B20', 'VDD'], ['BB', 'P41'], { kind: 'jumper', r: 0.045, lift: 1.0, title: 'jumper · DS18B20 VDD (col 41) → + rail col 41' });
w('W_JET_DS', 'DQ', ['JETSON', 'P11'], ['DS18B20', 'DQ'], { kind: 'jumper', r: 0.05, lift: 2.9, title: 'jumper · Jetson pin 11 → DS18B20 DQ (col 40)' });
w('W_RDQ_1', 'DQ', ['R_DQ', '1'], ['DS18B20', 'DQ'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_DQ leg 1 · col 40 row D → DS18B20 DQ (col 40, same strip)' });
w('W_RDQ_2', 'V3V3', ['R_DQ', '2'], ['BB', 'P43'], { kind: 'jumper', r: 0.035, lift: 0.42, title: 'R_DQ leg 2 → + rail col 43' });
w('W_C4_P', 'V3V3', ['C4', 'p'], ['BB', 'P45'], { kind: 'jumper', r: 0.03, lift: 0.3, title: 'C4 + leg → + rail col 45' });
w('W_C4_N', 'GND', ['C4', 'n'], ['BB', 'N45'], { kind: 'jumper', r: 0.03, lift: 0.3, title: 'C4 - leg → - rail col 45' });

// --- C1 bulk (col 50)
w('W_C1_P', 'V3V3', ['C1', 'p'], ['BB', 'P50'], { kind: 'jumper', r: 0.035, lift: 0.3, title: 'C1 + leg → + rail col 50' });
w('W_C1_N', 'GND', ['C1', 'n'], ['BB', 'N50'], { kind: 'jumper', r: 0.035, lift: 0.3, title: 'C1 - leg → - rail col 50' });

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
  const kind = wd.kind || 'jumper';
  const radius = wd.r || (kind === 'jumper' ? 0.045 : 0.08);
  const pts = [];
  if (kind === 'jumper') {
    const lift = wd.lift || 1.2;
    pts.push(a.clone());
    pts.push(new THREE.Vector3(a.x, a.y + lift * 0.85, a.z));
    pts.push(new THREE.Vector3((a.x + b.x) / 2, Math.max(a.y, b.y) + lift, (a.z + b.z) / 2));
    pts.push(new THREE.Vector3(b.x, b.y + lift * 0.85, b.z));
    pts.push(b.clone());
  } else {
    pts.push(a.clone());
    if (wd.via && wd.via.length) {
      for (const v of wd.via) pts.push(new THREE.Vector3(v[0], v[1], v[2]));
    } else {
      const h = wd.lift || 1.2;
      pts.push(new THREE.Vector3(a.x + 1.0, a.y + h * 0.7, a.z));
      pts.push(new THREE.Vector3((a.x + b.x) / 2, a.y + h, (a.z + b.z) / 2));
      pts.push(new THREE.Vector3(b.x - 1.0, b.y + h * 0.7, b.z));
    }
    pts.push(b.clone());
  }
  const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.4);
  const len = curve.getLength();
  const tubSeg = Math.max(8, Math.round(len * 5));
  const geo = new THREE.TubeGeometry(curve, tubSeg, radius, 6, false);
  const mat = new THREE.MeshStandardMaterial({
    color, roughness: 0.5, metalness: 0.2, emissive: color,
    emissiveIntensity: kind === 'jumper' ? 0.14 : 0.18,
    transparent: true, opacity: 1
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.castShadow = true;
  mesh.userData.pick = { kind: 'wire', id: wd.id };
  wireGroup.add(mesh);

  const endpoints = [];
  [a, b].forEach((p) => {
    const s = new THREE.Mesh(new THREE.SphereGeometry(Math.max(radius * 1.7, 0.055), 10, 8), new THREE.MeshStandardMaterial({ color, roughness: 0.4, metalness: 0.6 }));
    s.position.copy(p);
    s.userData.pick = { kind: 'wire', id: wd.id };
    wireGroup.add(s);
    endpoints.push(s);
  });

  wd.mesh = mesh;
  wd.endpoints = endpoints;
  wd.curve = curve;
}

const WIRE_MAP = new Map(WIRES.map(x => [x.id, x]));

// animated flow dots along the selected wire
const dotGroup = new THREE.Group();
scene.add(dotGroup);
let activeDots = [];
const dotGeo = new THREE.SphereGeometry(0.085, 10, 8);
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

function pinName(partId, pin) {
  const p = PARTS.get(partId);
  if (p && p.id === 'BB' && /^[PN]\d+$/.test(pin)) {
    return (pin[0] === 'P' ? '+ rail col ' : '- rail col ') + pin.slice(1);
  }
  return pin;
}

function clearHighlight() {
  highlightHelpers.forEach((h) => { scene.remove(h); if (h.geometry) h.geometry.dispose(); });
  highlightHelpers = [];
  clearDots();
  for (const w of WIRES) {
    if (!w.mesh) continue;
    w.mesh.material.color.set(netColor(w.net));
    w.mesh.material.emissive.set(netColor(w.net));
    w.mesh.material.emissiveIntensity = 0.14;
    w.mesh.material.opacity = 1;
    w.endpoints.forEach(s => { s.visible = true; s.material.opacity = 1; });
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
  for (const w of WIRES) {
    if (!w.mesh) continue;
    const connected = w.from[0] === id || w.to[0] === id;
    if (connected) {
      w.mesh.material.emissive.set(netColor(w.net));
      w.mesh.material.emissiveIntensity = 0.6;
    } else {
      w.mesh.material.opacity = 0.14;
      w.endpoints.forEach(s => { s.visible = false; });
    }
  }
}

function highlightWire(wd) {
  if (!wd.mesh) return;
  wd.mesh.material.color.set(0xfff59d);
  wd.mesh.material.emissive.set(0xffe066);
  wd.mesh.material.emissiveIntensity = 0.9;
  wd.mesh.material.opacity = 1;
  wd.endpoints.forEach(s => { s.material.color.set(0xfff59d); s.material.opacity = 1; });
  spawnDots(wd.curve, 0xfff59d);
  for (const w of WIRES) {
    if (!w.mesh || w === wd) continue;
    w.mesh.material.opacity = 0.14;
    w.endpoints.forEach(s => { s.visible = false; });
  }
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
  return Array.from(map.values()).map(r => ({ pin: pinName(part.id, r.pin), net: r.net, peer: Array.from(r.peers).join(', ') }));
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
  const nm = (p, pin) => p ? ((p.short || p.name) + ' · ' + pinName(p.id, pin)) : pinName(wd.from[0], pin);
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
    JET_5V: '5 V 4 A adapter -> Jetson Nano DC barrel jack (the only power input)',
    V3V3: '3.3 V rail from Jetson 40-pin pin 1 -> breadboard + rail (top red line)',
    GND: 'ground: Jetson 40-pin pin 6 -> breadboard - rail (top blue line)',
    SDA: 'I2C bus 1 SDA: Jetson pin 3 -> MAX30100 SDA (4.7k pull-up R_SDA)',
    SCL: 'I2C bus 1 SCL: Jetson pin 5 -> MAX30100 SCL (4.7k pull-up R_SCL)',
    DHT_DATA: 'DHT11 single-wire data: Jetson pin 7 -> DHT11 DATA (10k pull-up R_DHT)',
    DQ: 'DS18B20 1-Wire data: Jetson pin 11 -> DS18B20 DQ (4.7k pull-up R_DQ)',
    HDMI: 'HDMI cable: Jetson HDMI 2.0 -> college PC monitor',
    MAINS: 'monitor mains cord - monitor own power, NOT part of the circuit'
  };
  m.push(['Meaning', nm[wd.net] || wd.net]);
  const meas = {
    JET_5V: '5 V 4 A adapter (Jetson own supply)',
    V3V3: '3.2995 V · 9.31 mA total (pin 1 budget 50 mA)',
    GND: '0 V · GND rail shift 0.47 mV',
    SDA: 'idle 2.558 V (>= 2.31 V VIH) · low sink 0.70 mA',
    SCL: 'idle 2.558 V (>= 2.31 V VIH)',
    DHT_DATA: 'idle 3.2995 V',
    DQ: 'idle 3.2995 V',
    HDMI: 'Jetson HDMI -> monitor (video only)',
    MAINS: '230 V mains (monitor only)'
  };
  if (meas[wd.net]) m.push(['Measured value', meas[wd.net]]);
  if (wd.kind === 'jumper') m.push(['Type', 'breadboard jumper wire']);
  if (wd.kind === 'cable') m.push(['Type', wd.kindName || 'cable']);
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
  if (moved > 5 || dt > 600) return;
  const p = pickAt(ev);
  if (!p) { deselect(); return; }
  if (p.kind === 'part') selectPart(p.id);
  else if (p.kind === 'wire') selectWire(p.id);
});

// view buttons
const VIEWS = {
  overview: { pos: [2.5, 29, 37], tgt: [6.5, 0, 0.8] },
  power: { pos: [-3.5, 17, 15], tgt: [-1.5, 0.4, 0.4] },
  dht: { pos: [-12.5, 8.5, 8.5], tgt: [-8.6, 0.8, 0.4] },
  i2c: { pos: [-3.2, 10, 9.5], tgt: [-3.6, 0.8, 0.4] },
  ds: { pos: [1.2, 9.5, 9.5], tgt: [0.3, 0.8, 0.4] },
  pullups: { pos: [-4.3, 12.5, 12.5], tgt: [-4.3, 0.6, -0.2] },
  jetson: { pos: [10.5, 16, 11], tgt: [11.2, 0, 0.8] },
  media: { pos: [15.0, 19, 31], tgt: [24.0, 2.4, 2.8] }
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
  const near = camera.position.distanceTo(controls.target) < 22;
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
