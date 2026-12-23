function build_hardware_circuit_model
% Builds SkinShield_Hardware_Circuit.slx - FINAL signal-chain hardware circuit for the
% SkinShield IoT sensor wing, drawn as a net-label schematic (readable, labelled blocks).
%
% Design (see docs/MODEL_SPEC.md):
%   5 V 4 A USB-C adapter -> J1 connector -> F1 PTC fuse -> VBUS_5V (D1 TVS clamp)
%     -> 5 V loads: Jetson Orin Nano board (via J2 40-pin header), USB camera, USB peripheral
%     -> U1 AMS1117-3.3 LDO -> V3V3_SENS (dedicated 3.3 V sensor rail)
%   Jetson 40-pin header: pin 2 5 V, pin 1 3.3 V (logic reference only), pin 3 I2C1_SDA1,
%   pin 5 I2C1_SCL1, pin 6 GND.
%   I2C1 -> U2 TXS0108E level translator / bus buffer (VCCA = V3V3_JET, VCCB = V3V3_SENS)
%     A-side pull-ups 4.7 k to V3V3_JET; B-side pull-ups 4.7 k to V3V3_SENS;
%     series 33 ohm resistors + ESD diodes -> sensor bus SDA_SENS / SCL_SENS.
%   Connectors J3..J6 (4-pin, 0.05 ohm contacts) feed the sensor boards:
%     SHT85 (0x44), MLX90614 3 V medical (0x5A), TMP117 (0x48), MAX30205 optional (0x48).
%   All board VDD pins come from V3V3_SENS (never directly from a Jetson pin).
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
mdl = 'SkinShield_Hardware_Circuit';
if bdIsLoaded(mdl), close_system(mdl, 0); end
f = fullfile(root, [mdl '.slx']);
if exist(f, 'file'), delete(f); end
new_system(mdl);
load_system('fl_lib'); load_system('nesl_utility');

lc = 0;

% ===================== Title ===============================================
nl = char(10);
note(mdl, 'nt_title', 60, 12, [ ...
    'SKINSHIELD SENSOR INTERFACE BOARD (SIB) - FINAL CIRCUIT FOR BUILD' nl ...
    '5 V 4 A adapter -> J1 -> F1 fuse -> VBUS_5V -> 5 V loads (Jetson board via J2, camera, USB) and U1 3.3 V LDO -> V3V3_SENS' nl ...
    'Jetson 40-pin J2: pin1 3.3 V logic ref, pin2 5 V, pin3 SDA1, pin5 SCL1, pin6 GND -> U2 TXS0108E level translator -> sensor I2C bus' nl ...
    'Sensors: J3 SHT85 (0x44), J4 MLX90614 3V (0x5A), J5 TMP117 (0x48), J6 MAX30205 optional (0x48) - all VDD from V3V3_SENS'], 18);

% ===================== A. 5 V input, protection and 5 V loads ==============
note(mdl, 'hd_A', 60, 155, 'A. 5 V INPUT: CONNECTOR, FUSE, TVS PROTECTION, 5 V LOADS', 18);

blk = [mdl '/V1_5V_4A_adapter'];
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', blk, 'v0', '5');
st(blk, 270, 210, 150, 55, 13);
lc = LBL(mdl, PH(blk, 'RConn', 1), 'V5_ADAPTER', 70, 225, lc);
lc = LBL(mdl, PH(blk, 'LConn', 1), 'GND', 460, 225, lc);
note(mdl, 'nt_V1', 230, 292, 'POWER SOURCE - 5 V 4 A USB-C adapter wall supply', 13);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'J1_USBC_input_connector', ...
    'R', '0.02', 870, 210, 'V5_ADAPTER', 'V5_RAW', ...
    'CONNECTOR - J1 USB-C 5 V input (contact 0.02 ohm)', lc);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'F1_PTC_fuse', ...
    'R', '0.05', 1470, 210, 'V5_RAW', 'VBUS_5V', ...
    'FUSE - F1 PTC resettable 1.5 A hold (0.05 ohm cold)', lc);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D1_TVS_SMBJ5V0A', ...
    'R', '1e7', 2070, 210, 'VBUS_5V', 'GND', ...
    'TVS DIODE - D1 SMBJ5.0A clamp (off-state leakage model)', lc);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'R_CAM_usb_camera', ...
    'R', '10', 870, 430, 'VBUS_5V', 'GND', ...
    'LOAD - USB camera 0.5 A at 5 V', lc);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'R_USB_peripheral', ...
    'R', '166.667', 1470, 430, 'VBUS_5V', 'GND', ...
    'LOAD - USB peripheral 30 mA at 5 V', lc);

% ===================== B. 3.3 V sensor regulator U1 ========================
note(mdl, 'hd_B', 60, 620, 'B. 3.3 V SENSOR REGULATOR U1 - SENSORS RUN FROM THEIR OWN 3.3 V RAIL, NOT FROM A JETSON PIN', 18);

add_ldo_block(mdl);
blk = [mdl '/U1_AMS1117_3V3_LDO'];
st(blk, 880, 700, 260, 100, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'VBUS_5V', 640, 710, lc);
lc = LBL(mdl, h.LConn(2), 'V3V3_SENS', 640, 755, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 1180, 730, lc);
note(mdl, 'nt_U1', 820, 835, 'REGULATOR - U1 AMS1117-3.3 LDO: 5 V in -> 3.3 V out, 800 mA', 14);
note(mdl, 'nt_U1b', 820, 858, 'C1 10 uF + C2 100 nF on IN, C3 22 uF on OUT (on PCB; not in DC model)', 12);

% ===================== C. Jetson Orin Nano 40-pin header J2 ================
note(mdl, 'hd_C', 60, 920, 'C. JETSON ORIN NANO DEV KIT - 40-PIN HEADER J2 (pin1 3.3 V, pin2 5 V, pin3 SDA1, pin5 SCL1, pin6 GND)', 18);

add_jetson_block(mdl);
blk = [mdl '/J2_Jetson_OrinNano_40pin'];
st(blk, 330, 990, 280, 210, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'VBUS_5V', 110, 1000, lc);
lc = LBL(mdl, h.LConn(2), 'V3V3_JET', 110, 1045, lc);
lc = LBL(mdl, h.LConn(3), 'SDA_JET', 110, 1090, lc);
lc = LBL(mdl, h.LConn(4), 'SCL_JET', 110, 1135, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 650, 1085, lc);
note(mdl, 'nt_J2', 260, 1232, 'HEADER - J2 40-pin connector to Jetson: pin1 3.3 V logic reference, pin2 5 V supply,', 13);
note(mdl, 'nt_J2b', 260, 1256, 'pin3 SDA1, pin5 SCL1, pin6 GND. Jetson pin1 3.3 V only feeds U2 VCCA (1 MOhm) - no sensor power', 12);

% ===================== D. I2C level translator U2 + sensor bus =============
note(mdl, 'hd_D', 1250, 620, 'D. I2C1 LEVEL TRANSLATOR U2 (TXS0108E) AND SENSOR BUS PROTECTION', 18);

add_translator_block(mdl);
blk = [mdl '/U2_TXS0108E_level_translator'];
st(blk, 1400, 700, 300, 200, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'V3V3_JET', 1200, 700, lc);
lc = LBL(mdl, h.LConn(2), 'SDA_JET', 1200, 745, lc);
lc = LBL(mdl, h.LConn(3), 'SCL_JET', 1200, 790, lc);
lc = LBL(mdl, h.RConn(1), 'SDA_B', 1750, 700, lc);
lc = LBL(mdl, h.RConn(2), 'SCL_B', 1750, 745, lc);
lc = LBL(mdl, h.RConn(3), 'V3V3_SENS', 1750, 790, lc);
lc = LBL(mdl, h.RConn(4), 'GND', 1750, 835, lc);
note(mdl, 'nt_U2', 1350, 940, 'IC - U2 TXS0108E I2C level translator / bus buffer: A side = Jetson I2C1 (VCCA), B side = sensor bus (VCCB)', 14);
note(mdl, 'nt_U2b', 1350, 963, 'OE tied high; 100 nF decoupling on VCCA and VCCB (on PCB; not in DC model)', 12);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SDA_A', 'R', '4700', ...
    330, 1360, 'V3V3_JET', 'SDA_JET', 'RESISTOR - Rpu_SDA_A 4.7 k I2C pull-up (Jetson side, SDA)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SCL_A', 'R', '4700', ...
    970, 1360, 'V3V3_JET', 'SCL_JET', 'RESISTOR - Rpu_SCL_A 4.7 k I2C pull-up (Jetson side, SCL)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SDA_B', 'R', '4700', ...
    1610, 1360, 'V3V3_SENS', 'SDA_B', 'RESISTOR - Rpu_SDA_B 4.7 k I2C pull-up (sensor side, SDA)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SCL_B', 'R', '4700', ...
    330, 1560, 'V3V3_SENS', 'SCL_B', 'RESISTOR - Rpu_SCL_B 4.7 k I2C pull-up (sensor side, SCL)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rs_SDA_33ohm', 'R', '33', ...
    970, 1560, 'SDA_B', 'SDA_SENS', 'RESISTOR - Rs_SDA 33 ohm series protection (SDA to sensor bus)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rs_SCL_33ohm', 'R', '33', ...
    1610, 1560, 'SCL_B', 'SCL_SENS', 'RESISTOR - Rs_SCL 33 ohm series protection (SCL to sensor bus)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D2_ESD_SDA', 'R', '1e7', ...
    330, 1760, 'SDA_SENS', 'GND', 'ESD DIODE - D2 PESD on SDA (reverse biased, leakage model)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D3_ESD_SCL', 'R', '1e7', ...
    970, 1760, 'SCL_SENS', 'GND', 'ESD DIODE - D3 PESD on SCL (reverse biased, leakage model)', lc);

% ===================== E. Sensor connectors and sensor boards =============
note(mdl, 'hd_E', 2480, 155, 'E. SENSOR CONNECTORS J3-J6 AND SENSOR BOARDS (power from V3V3_SENS, data on SDA_SENS / SCL_SENS)', 18);

sensor_set = { ...
    'SHT85',    'SHT', 'J3_SHT85_connector',    'SHT85_sensor_board',              0.0015,   'SHT85 temperature + humidity sensor, I2C 0x44, VDD 2.15-5.5 V (pins: 2 VDD, 4 SDA, 1 SCL, 3 VSS)'; ...
    'MLX90614', 'MLX', 'J4_MLX90614_connector', 'MLX90614_3V_medical_sensor_board', 0.0020,   'MLX90614 3 V medical IR thermometer, I2C 0x5A, VDD 2.6-3.6 V (TO-39 pins: 3 VDD, 2 SDA, 1 SCL, 4 VSS)'; ...
    'TMP117',   'TMP', 'J5_TMP117_connector',   'TMP117_sensor_board',             0.0000035, 'TMP117 contact temperature, I2C 0x48, VDD 1.7-5.5 V (WSON pins: 5 V+, 6 SDA, 1 SCL, 2 GND) - optional'; ...
    'MAX30205', 'MAX', 'J6_MAX30205_connector_optional', 'MAX30205_sensor_board_optional', 0.0006, 'MAX30205 contact temperature, I2C 0x48, VDD 2.7-3.3 V - optional, do NOT fit with TMP117' ...
};
for k = 1:size(sensor_set, 1)
    nm = sensor_set{k,1}; pre = sensor_set{k,2}; jname = sensor_set{k,3}; bname = sensor_set{k,4};
    iload = sensor_set{k,5}; noteText = sensor_set{k,6};
    y0 = 230 + (k - 1) * 480;

    add_connector_block(mdl, jname);
    blk = [mdl '/' jname];
    st(blk, 2820, y0, 230, 180, 13);
    h = get_param(blk, 'PortHandles');
    lc = LBL(mdl, h.LConn(1), 'V3V3_SENS', 2600, y0 + 10, lc);
    lc = LBL(mdl, h.LConn(2), 'SDA_SENS', 2600, y0 + 55, lc);
    lc = LBL(mdl, h.LConn(3), 'SCL_SENS', 2600, y0 + 100, lc);
    lc = LBL(mdl, h.LConn(4), 'GND', 2600, y0 + 145, lc);
    lc = LBL(mdl, h.RConn(1), [pre '_VDD'], 3080, y0 + 10, lc);
    lc = LBL(mdl, h.RConn(2), [pre '_SDA'], 3080, y0 + 55, lc);
    lc = LBL(mdl, h.RConn(3), [pre '_SCL'], 3080, y0 + 100, lc);
    lc = LBL(mdl, h.RConn(4), [pre '_GND'], 3080, y0 + 145, lc);
    note(mdl, ['nt_' jname], 2650, y0 + 215, ['CONNECTOR - ' jname ' 4-pin (VDD, SDA, SCL, GND), 0.05 ohm contacts'], 13);

    add_sensor_block(mdl, bname, 3.3 / iload, 1e9);
    blk = [mdl '/' bname];
    st(blk, 3560, y0 + 20, 240, 150, 13);
    h = get_param(blk, 'PortHandles');
    lc = LBL(mdl, h.LConn(1), [pre '_VDD'], 3300, y0 + 35, lc);
    lc = LBL(mdl, h.LConn(2), [pre '_SDA'], 3300, y0 + 80, lc);
    lc = LBL(mdl, h.LConn(3), [pre '_SCL'], 3300, y0 + 125, lc);
    lc = LBL(mdl, h.RConn(1), [pre '_GND'], 3810, y0 + 80, lc);
    note(mdl, ['nt_' bname], 3400, y0 + 215, ['SENSOR - ' noteText], 13);
end

% ===================== ground reference and solver ==========================
add_block('fl_lib/Electrical/Electrical Elements/Electrical Reference', [mdl '/GND_REF']);
st([mdl '/GND_REF'], 330, 1990, 60, 60, 13);
lc = LBL(mdl, PH([mdl '/GND_REF'], 'LConn', 1), 'GND', 440, 2010, lc);
note(mdl, 'nt_GNDREF', 300, 2090, 'GROUND REFERENCE - circuit 0 V node (GND net)', 13);

add_block('nesl_utility/Solver Configuration', [mdl '/Solver_Config']);
st([mdl '/Solver_Config'], 900, 1990, 130, 60, 13);
lc = LBL(mdl, PH([mdl '/Solver_Config'], 'RConn', 1), 'GND', 1070, 2010, lc);
note(mdl, 'nt_SOLVER', 870, 2090, 'SOLVER - Simscape solver configuration block', 13);

% ===================== F. Voltage probes ===================================
note(mdl, 'hd_F', 60, 2175, 'F. VOLTAGE PROBES (Simscape Voltage Sensor -> PS-Simulink Converter -> To Workspace logs)', 18);

probes = { ...
    'v5ad',  'v_5v_adapter_log', 'V5_ADAPTER'; ...
    'vbus',  'v_vbus_log',       'VBUS_5V'; ...
    'vjet',  'v_3v3_jetson_log', 'V3V3_JET'; ...
    'vsens', 'v_3v3_sens_log',   'V3V3_SENS'; ...
    'sdaj',  'v_sda_jet_log',    'SDA_JET'; ...
    'sclj',  'v_scl_jet_log',    'SCL_JET'; ...
    'sdas',  'v_sda_sens_log',   'SDA_SENS'; ...
    'scls',  'v_scl_sens_log',   'SCL_SENS'; ...
    'sht',   'v_sht_vdd_log',    'SHT_VDD'; ...
    'mlx',   'v_mlx_vdd_log',    'MLX_VDD'; ...
    'tmp',   'v_tmp_vdd_log',    'TMP_VDD'; ...
    'max',   'v_max_vdd_log',    'MAX_VDD'};
for i = 1:size(probes, 1)
    col = mod(i - 1, 4); row = floor((i - 1) / 4);
    x = 180 + col * 900;
    y = 2320 + row * 330;
    lc = add_probe(mdl, probes{i,1}, probes{i,2}, probes{i,3}, x, y, lc);
end

set_param(mdl, 'StopTime', '0.05');
set_param(mdl, 'RelTol', '1e-4');

out = fullfile(root, [mdl '.slx']);
save_system(mdl, out);
fprintf('BUILT %s\n', out);
end

% ===========================================================================
function lc = comp2(mdl, lib, name, pname, pval, x, y, netL, netR, noteText, lc)
blk = [mdl '/' name];
add_block(lib, blk, pname, pval);
st(blk, x, y, 150, 50, 13);
lc = LBL(mdl, PH(blk, 'LConn', 1), netL, x - 200, y + 14, lc);
lc = LBL(mdl, PH(blk, 'RConn', 1), netR, x + 175, y + 14, lc);
note(mdl, ['nt_' name], x - 30, y + 74, noteText, 13);
end

function lc = add_probe(mdl, tag, varName, netName, x, y, lc)
vs = [mdl '/PROBE_' tag]; p2 = [mdl '/PS2S_' tag]; tw = [mdl '/LOG_' tag];
add_block('fl_lib/Electrical/Electrical Sensors/Voltage Sensor', vs);
add_block('nesl_utility/PS-Simulink Converter', p2);
add_block('simulink/Sinks/To Workspace', tw, 'VariableName', varName, 'SaveFormat', 'Timeseries');
st(vs, x, y, 120, 50, 9);
st(p2, x + 150, y, 110, 50, 9);
st(tw, x + 290, y, 200, 50, 9);
hVs = get_param(vs, 'PortHandles');
hP = get_param(p2, 'PortHandles');
hT = get_param(tw, 'PortHandles');
lc = LBL(mdl, hVs.LConn(1), 'GND', x - 165, y + 5, lc);
lc = LBL(mdl, hVs.RConn(2), netName, x - 20, y - 46, lc);
add_line(mdl, hVs.RConn(1), hP.LConn(1), 'autorouting', 'on');
add_line(mdl, hP.Outport(1), hT.Inport(1), 'autorouting', 'on');
end

function add_ldo_block(mdl)
sub = [mdl '/U1_AMS1117_3V3_LDO'];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'IN', 'Left');
add_conn_port(sub, 'OUT', 'Left');
add_conn_port(sub, 'GND', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V3V3_reg'], 'v0', '3.3');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint_0p05'], 'R', '0.05');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rq_1000'], 'R', '1000');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rpass_390'], 'R', '390');
hSrc = get_param([sub '/V3V3_reg'], 'PortHandles');
hRi  = get_param([sub '/Rint_0p05'], 'PortHandles');
hIn  = get_param([sub '/IN'], 'PortHandles');
hOut = get_param([sub '/OUT'], 'PortHandles');
hGnd = get_param([sub '/GND'], 'PortHandles');
hQ   = get_param([sub '/Rq_1000'], 'PortHandles');
hP   = get_param([sub '/Rpass_390'], 'PortHandles');
add_line(sub, hSrc.RConn(1), hRi.LConn(1), 'autorouting', 'on');
add_line(sub, hRi.RConn(1), hOut.RConn(1), 'autorouting', 'on');
add_line(sub, hSrc.LConn(1), hGnd.RConn(1), 'autorouting', 'on');
add_line(sub, hIn.RConn(1), hQ.LConn(1), 'autorouting', 'on');
add_line(sub, hQ.RConn(1), hGnd.RConn(1), 'autorouting', 'on');
add_line(sub, hIn.RConn(1), hP.LConn(1), 'autorouting', 'on');
add_line(sub, hP.RConn(1), hOut.RConn(1), 'autorouting', 'on');
end

function add_jetson_block(mdl)
sub = [mdl '/J2_Jetson_OrinNano_40pin'];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'P2_5V', 'Left');
add_conn_port(sub, 'P1_3V3', 'Left');
add_conn_port(sub, 'P3_SDA1', 'Left');
add_conn_port(sub, 'P5_SCL1', 'Left');
add_conn_port(sub, 'P6_GND', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V3V3_pin1'], 'v0', '3.3');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint_0p05'], 'R', '0.05');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload_5V_1p5A'], 'R', '3.333333');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SDA1'], 'R', '1e9');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SCL1'], 'R', '1e9');
hSrc = get_param([sub '/V3V3_pin1'], 'PortHandles');
hRi  = get_param([sub '/Rint_0p05'], 'PortHandles');
h5   = get_param([sub '/P2_5V'], 'PortHandles');
h3   = get_param([sub '/P1_3V3'], 'PortHandles');
hS   = get_param([sub '/P3_SDA1'], 'PortHandles');
hC   = get_param([sub '/P5_SCL1'], 'PortHandles');
hG   = get_param([sub '/P6_GND'], 'PortHandles');
hRL  = get_param([sub '/Rload_5V_1p5A'], 'PortHandles');
hLkS = get_param([sub '/Rleak_SDA1'], 'PortHandles');
hLkC = get_param([sub '/Rleak_SCL1'], 'PortHandles');
add_line(sub, h5.RConn(1), hRL.LConn(1), 'autorouting', 'on');
add_line(sub, hRL.RConn(1), hG.RConn(1), 'autorouting', 'on');
add_line(sub, hSrc.RConn(1), hRi.LConn(1), 'autorouting', 'on');
add_line(sub, hRi.RConn(1), h3.RConn(1), 'autorouting', 'on');
add_line(sub, hSrc.LConn(1), hG.RConn(1), 'autorouting', 'on');
add_line(sub, hS.RConn(1), hLkS.LConn(1), 'autorouting', 'on');
add_line(sub, hLkS.RConn(1), hG.RConn(1), 'autorouting', 'on');
add_line(sub, hC.RConn(1), hLkC.LConn(1), 'autorouting', 'on');
add_line(sub, hLkC.RConn(1), hG.RConn(1), 'autorouting', 'on');
end

function add_translator_block(mdl)
sub = [mdl '/U2_TXS0108E_level_translator'];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'VCCA', 'Left');
add_conn_port(sub, 'SDA_A', 'Left');
add_conn_port(sub, 'SCL_A', 'Left');
add_conn_port(sub, 'SDA_B', 'Right');
add_conn_port(sub, 'SCL_B', 'Right');
add_conn_port(sub, 'VCCB', 'Right');
add_conn_port(sub, 'GND', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rpass_SDA_5'], 'R', '5');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rpass_SCL_5'], 'R', '5');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rvcca_1e6'], 'R', '1e6');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rvccb_1e6'], 'R', '1e6');
hSA = get_param([sub '/SDA_A'], 'PortHandles');
hCA = get_param([sub '/SCL_A'], 'PortHandles');
hSB = get_param([sub '/SDA_B'], 'PortHandles');
hCB = get_param([sub '/SCL_B'], 'PortHandles');
hVA = get_param([sub '/VCCA'], 'PortHandles');
hVB = get_param([sub '/VCCB'], 'PortHandles');
hG  = get_param([sub '/GND'], 'PortHandles');
hPs = get_param([sub '/Rpass_SDA_5'], 'PortHandles');
hPc = get_param([sub '/Rpass_SCL_5'], 'PortHandles');
hQa = get_param([sub '/Rvcca_1e6'], 'PortHandles');
hQb = get_param([sub '/Rvccb_1e6'], 'PortHandles');
add_line(sub, hSA.RConn(1), hPs.LConn(1), 'autorouting', 'on');
add_line(sub, hPs.RConn(1), hSB.RConn(1), 'autorouting', 'on');
add_line(sub, hCA.RConn(1), hPc.LConn(1), 'autorouting', 'on');
add_line(sub, hPc.RConn(1), hCB.RConn(1), 'autorouting', 'on');
add_line(sub, hVA.RConn(1), hQa.LConn(1), 'autorouting', 'on');
add_line(sub, hQa.RConn(1), hG.RConn(1), 'autorouting', 'on');
add_line(sub, hVB.RConn(1), hQb.LConn(1), 'autorouting', 'on');
add_line(sub, hQb.RConn(1), hG.RConn(1), 'autorouting', 'on');
end

function add_connector_block(mdl, name)
sub = [mdl '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'VDD_IN', 'Left');
add_conn_port(sub, 'SDA_IN', 'Left');
add_conn_port(sub, 'SCL_IN', 'Left');
add_conn_port(sub, 'GND_IN', 'Left');
add_conn_port(sub, 'VDD_OUT', 'Right');
add_conn_port(sub, 'SDA_OUT', 'Right');
add_conn_port(sub, 'SCL_OUT', 'Right');
add_conn_port(sub, 'GND_OUT', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
names = {'VDD_IN', 'SDA_IN', 'SCL_IN'};
outs  = {'VDD_OUT', 'SDA_OUT', 'SCL_OUT'};
rnames = {'R_vdd_0p05', 'R_sda_0p05', 'R_scl_0p05'};
for i = 1:3
    rb = [sub '/' rnames{i}];
    add_block('fl_lib/Electrical/Electrical Elements/Resistor', rb, 'R', '0.05');
    hp = get_param([sub '/' names{i}], 'PortHandles');
    hq = get_param([sub '/' outs{i}], 'PortHandles');
    hr = get_param(rb, 'PortHandles');
    add_line(sub, hp.RConn(1), hr.LConn(1), 'autorouting', 'on');
    add_line(sub, hr.RConn(1), hq.RConn(1), 'autorouting', 'on');
end
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/R_gnd_0p05'], 'R', '0.05');
hgi = get_param([sub '/GND_IN'], 'PortHandles');
hgo = get_param([sub '/GND_OUT'], 'PortHandles');
hrg = get_param([sub '/R_gnd_0p05'], 'PortHandles');
add_line(sub, hgi.RConn(1), hrg.LConn(1), 'autorouting', 'on');
add_line(sub, hrg.RConn(1), hgo.RConn(1), 'autorouting', 'on');
end

function add_sensor_block(mdl, name, RloadVal, RleakVal)
sub = [mdl '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'VDD', 'Left');
add_conn_port(sub, 'SDA', 'Left');
add_conn_port(sub, 'SCL', 'Left');
add_conn_port(sub, 'VSS', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload'], 'R', sprintf('%.10g', RloadVal));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SDA'], 'R', sprintf('%.10g', RleakVal));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SCL'], 'R', sprintf('%.10g', RleakVal));
hV = get_param([sub '/VDD'], 'PortHandles');
hG = get_param([sub '/VSS'], 'PortHandles');
hS = get_param([sub '/SDA'], 'PortHandles');
hC = get_param([sub '/SCL'], 'PortHandles');
hR = get_param([sub '/Rload'], 'PortHandles');
hLs = get_param([sub '/Rleak_SDA'], 'PortHandles');
hLc = get_param([sub '/Rleak_SCL'], 'PortHandles');
add_line(sub, hV.RConn(1), hR.LConn(1), 'autorouting', 'on');
add_line(sub, hR.RConn(1), hG.RConn(1), 'autorouting', 'on');
add_line(sub, hS.RConn(1), hLs.LConn(1), 'autorouting', 'on');
add_line(sub, hLs.RConn(1), hG.RConn(1), 'autorouting', 'on');
add_line(sub, hC.RConn(1), hLc.LConn(1), 'autorouting', 'on');
add_line(sub, hLc.RConn(1), hG.RConn(1), 'autorouting', 'on');
end

function add_conn_port(sub, nm, side)
b = [sub '/' nm];
add_block('nesl_utility/Connection Port', b);
set_param(b, 'Side', side);
end

function lc = LBL(mdl, hPort, netName, x, y, lc)
lc = lc + 1;
nm = sprintf('NL%03d_%s', lc, netName);
blk = [mdl '/' nm];
add_block('nesl_utility/Connection Label', blk, 'Label', netName);
try, set_param(blk, 'Position', [x y x + 165 y + 22]); catch, end
try, set_param(blk, 'FontSize', 12); catch, end
hL = get_param(blk, 'PortHandles');
add_line(mdl, hL.LConn(1), hPort, 'autorouting', 'on');
end

function st(blk, x, y, w, h, fs)
try, set_param(blk, 'Position', [x y x + w y + h]); catch, end
try, set_param(blk, 'FontSize', fs); catch, end
end

function note(mdl, nm, x, y, txt, fs)
try
    a = Simulink.Annotation([mdl '/' nm]);
    a.Text = txt;
    try, a.Position = [x y]; catch, end
    if nargin >= 6, try, a.FontSize = fs; catch, end; end
catch ME
    fprintf('note %s warn: %s\n', nm, ME.message);
end
end

function h = PH(blk, kind, idx)
if nargin < 3, idx = 1; end
p = get_param(blk, 'PortHandles');
arr = p.(kind);
h = arr(idx);
end


