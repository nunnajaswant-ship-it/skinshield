function build_hardware_circuit_model
% Builds SkinShield_Hardware_Circuit.slx - FINAL HANDHELD hardware circuit (v5)
% for the SkinShield IoT sensor wing, drawn as a net-label schematic.
%
% One 19 V input feeds the whole device:
%   PS1 19 V 65 W adapter -> J1 19 V jack -> SW1 -> F1 PTC 3 A -> V19_BUS
%     |-- J7 19 V cable -> Jetson J16 DC jack (board load 0.8 A model)
%     +-- U3 19 V -> 5 V buck 2.5 A -> V5_SYS
%           |-- J8 5 V display lead (display 1.5 A model)
%           |-- U1 AMS1117-3.3 LDO -> V3V3_SENS -> four small I2C sensor boards J3-J6
%           +-- R_LED 330 ohm + LED1 (5 V power LED)
% Jetson 40-pin J2 harness: pin1 3.3 V -> V3V3_JET (U2 VCCA logic ref only);
%   pin3 SDA1, pin5 SCL1, pin6 GND. Pin 2 5 V is NOT used.
% I2C sensors: J3 SHT85 (0x44, room T/RH), J4 MLX90614 3V medical (0x5A, skin T),
%   J5 EZO-pH + flat-surface electrode (0x63, skin pH), J6 MAX30102 (0x57, HR + SpO2).
% Camera IMX219 on CSI J20 CAM0 (3.3 V, 0.26 A budget); 7-inch HDMI display on
%   DisplayPort J8 (DP++) via DP-to-HDMI adapter. Body temperature = manual entry.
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
    'SKINSHIELD SENSOR INTERFACE BOARD (SIB) - FINAL HANDHELD CIRCUIT v5 (single 19 V input, small I2C sensors)' nl ...
    'PS1 19 V 65 W -> J1 -> SW1 -> F1 PTC 3 A -> V19_BUS -> J7 -> Jetson J16 DC jack (0.8 A model); U3 19 V -> 5 V buck -> V5_SYS -> J8 display + U1 3.3 V LDO' nl ...
    'Jetson 40-pin: pin1 3.3 V = logic ref for U2 VCCA only (0.1 A max); pin3 SDA1; pin5 SCL1; pin6 GND; pin2 5 V NOT used' nl ...
    'V3V3_SENS sensors: J3 SHT85 0x44 (room T/RH), J4 MLX90614 3V 0x5A (skin T), J5 EZO-pH 0x63 + flat-surface pH electrode, J6 MAX30102 0x57 (HR + SpO2)' nl ...
    'Camera IMX219 on CSI J20 CAM0 (3.3 V, 0.26 A max); display 7 in HDMI on DisplayPort J8 via DP-to-HDMI adapter; body temperature = manual entry (no component)'], 16);

% ===================== A. Single 19 V input and 19 V bus ===================
note(mdl, 'hd_A', 60, 190, 'A. SINGLE 19 V INPUT: PS1 -> J1 -> SW1 -> F1 PTC 3 A -> V19_BUS -> J7 (Jetson J16) and U3 (5 V buck)', 17);

add_psu_block(mdl, 'PS1_19V_65W_ADAPTER', 19, 0.05);
blk = [mdl '/PS1_19V_65W_ADAPTER'];
st(blk, 270, 260, 260, 100, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'V19_JACK', 70, 270, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 570, 285, lc);
note(mdl, 'nt_PS1', 230, 370, 'POWER SOURCE - PS1 19 V 3.42 A (65 W) adapter, the ONE power input of the handheld device (J1, 0.05 ohm lead)', 13);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'J1_contact_0p05', ...
    'R', '0.05', 900, 260, 'V19_JACK', 'V19_J1', ...
    'CONNECTOR - J1 19 V DC barrel jack contact (5.5 x 2.1 mm), 0.05 ohm', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'SW1_switch_0p02', ...
    'R', '0.02', 1380, 260, 'V19_J1', 'V19_SW', ...
    'SWITCH - SW1 master rocker switch 19 V / 3 A, 0.02 ohm contact', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'F1_PTC_fuse_3A', ...
    'R', '0.05', 1860, 260, 'V19_SW', 'V19_BUS', ...
    'FUSE - F1 PTC resettable fuse 3 A hold (30 V class), 0.05 ohm cold: protects the 19 V bus', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D1_TVS_SMBJ18A', ...
    'R', '1e7', 2340, 260, 'V19_BUS', 'GND', ...
    'TVS DIODE - D1 SMBJ18A clamp on the 19 V bus (clamps 20-29 V; off-state leakage model)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'R_J7_19V_cable', ...
    'R', '0.05', 2820, 260, 'V19_BUS', 'JET_19V', ...
    'CABLE - J7 output connector + 19 V cable to the Jetson J16 DC jack, 0.05 ohm (measured 0.790 A)', lc);

% ===================== B. U3 5 V buck and U1 3.3 V LDO =====================
note(mdl, 'hd_B', 60, 640, 'B. 5 V RAIL (U3 19 V -> 5 V BUCK 2.5 A) AND 3.3 V SENSOR RAIL (U1 AMS1117-3.3 LDO) - SENSORS NEVER RUN FROM A JETSON PIN', 17);

add_buck5_block(mdl);
blk = [mdl '/U3_5V_BUCK_2p5A'];
st(blk, 760, 720, 260, 130, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'V19_BUS', 520, 735, lc);
lc = LBL(mdl, h.LConn(2), 'V5_SYS', 1060, 735, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 1060, 790, lc);
note(mdl, 'nt_U3', 720, 860, 'REGULATOR - U3 19 V -> 5 V buck 2.5 A (Pololu D24V22F5): 5 V source 0.03 ohm; input draw R_eq 42.45 ohm (8.37 W in at 90 % eff)', 13);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'R_J8_display_lead', ...
    'R', '0.04', 1560, 720, 'V5_SYS', 'DISP_5V', ...
    'CABLE - J8 output connector + 5 V display lead to the 7-inch monitor, 0.04 ohm', lc);

add_ldo_block(mdl);
blk = [mdl '/U1_AMS1117_3V3_LDO'];
st(blk, 760, 980, 260, 100, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'V5_SYS', 520, 990, lc);
lc = LBL(mdl, h.LConn(2), 'V3V3_SENS', 520, 1035, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 1060, 1010, lc);
note(mdl, 'nt_U1', 700, 1095, 'REGULATOR - U1 AMS1117-3.3 LDO: 5 V in -> 3.3 V out, 800 mA (Rpass 70.4 ohm tuned to (V5_SYS-3.3)/23.5 mA, Rq 1000 ohm; C7 10 uF + C8 100 nF in, C9 22 uF out)', 13);
note(mdl, 'nt_U1b', 700, 1118, 'Sensor boards 23.5 mA (SHT85 1.5 + MLX90614 2.0 + EZO-pH 5.0 + MAX30102 15.0 mA); worst case both I2C lines low 24.9 mA; U1 63 mW (pass + quiescent)', 12);

% LED branch: V5_SYS -> R_LED 330 -> LED_A -> 2.0 V LED drop -> GND
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'R_LED_330', ...
    'R', '330', 1560, 980, 'V5_SYS', 'LED_A', ...
    'RESISTOR - R_LED 330 ohm series resistor for the 5 V power indicator LED (~9 mA)', lc);
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [mdl '/LED1_2V_drop'], 'v0', '2.0');
blk = [mdl '/LED1_2V_drop']; st(blk, 2100, 980, 150, 60, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.RConn(1), 'LED_A', 1900, 990, lc);
lc = LBL(mdl, h.LConn(1), 'GND', 2280, 1010, lc);
note(mdl, 'nt_LED', 2020, 1060, 'LED - LED1 5 V power indicator (2.0 V forward drop model; anode via R_LED to V5_SYS)', 13);

% ===================== C. Jetson Orin Nano board ========================
note(mdl, 'hd_C', 60, 1250, 'C. JETSON ORIN NANO DEV KIT - J16 DC JACK (19 V) + 40-PIN HEADER (pin1 3.3 V ref, pin3 SDA1, pin5 SCL1, pin6 GND) + CSI J20 + DISPLAYPORT J8', 17);

add_jetson_block(mdl);
blk = [mdl '/J2_Jetson_OrinNano_40pin'];
st(blk, 330, 1320, 320, 250, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'JET_19V', 90, 1332, lc);
lc = LBL(mdl, h.LConn(2), 'V3V3_JET', 90, 1377, lc);
lc = LBL(mdl, h.LConn(3), 'SDA_JET', 90, 1422, lc);
lc = LBL(mdl, h.LConn(4), 'SCL_JET', 90, 1467, lc);
lc = LBL(mdl, h.RConn(1), 'CAM_3V3', 660, 1332, lc);
lc = LBL(mdl, h.RConn(2), 'GND', 660, 1420, lc);
note(mdl, 'nt_J2', 260, 1610, 'BOARD - Orin Nano: J16 DC jack 9-20 V (measured 18.75 V @ 0.790 A, 0.8 A model); pin1 3.3 V (0.1 A max) = logic ref only; pin3 SDA1; pin5 SCL1; pin6 GND; pin2 5 V NOT used', 13);
note(mdl, 'nt_J2b', 260, 1634, 'J20 CAM0 22-pin CSI (3.3 V, 0.26 A max) -> IMX219 camera; J8 DisplayPort 1.2 (DP++) -> DP-to-HDMI adapter -> 7 in display; USB-A x4 free; USB-C data only', 12);

% ===================== D. I2C level translator U2 + sensor bus =============
note(mdl, 'hd_D', 1250, 640, 'D. I2C1 LEVEL TRANSLATOR U2 (TXS0108E) AND SENSOR BUS PROTECTION - I2C ADDRESSES 0x44 / 0x5A / 0x63 / 0x57', 18);

add_translator_block(mdl);
blk = [mdl '/U2_TXS0108E_level_translator'];
st(blk, 1400, 720, 300, 200, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'V3V3_JET', 1200, 720, lc);
lc = LBL(mdl, h.LConn(2), 'SDA_JET', 1200, 765, lc);
lc = LBL(mdl, h.LConn(3), 'SCL_JET', 1200, 810, lc);
lc = LBL(mdl, h.RConn(1), 'SDA_B', 1750, 720, lc);
lc = LBL(mdl, h.RConn(2), 'SCL_B', 1750, 765, lc);
lc = LBL(mdl, h.RConn(3), 'V3V3_SENS', 1750, 810, lc);
lc = LBL(mdl, h.RConn(4), 'GND', 1750, 855, lc);
note(mdl, 'nt_U2', 1350, 960, 'IC - U2 TXS0108E I2C level translator / bus buffer: A side = Jetson I2C1 (VCCA = V3V3_JET), B side = sensor bus (VCCB = V3V3_SENS)', 14);
note(mdl, 'nt_U2b', 1350, 983, 'OE tied high; 100 nF decoupling C10 (VCCB) and C11 (VCCA) on PCB; pass model 5 ohm per line', 12);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SDA_A', 'R', '4700', ...
    330, 1750, 'V3V3_JET', 'SDA_JET', 'RESISTOR - Rpu_SDA_A 4.7 k I2C pull-up (Jetson side, SDA)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SCL_A', 'R', '4700', ...
    970, 1750, 'V3V3_JET', 'SCL_JET', 'RESISTOR - Rpu_SCL_A 4.7 k I2C pull-up (Jetson side, SCL)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SDA_B', 'R', '4700', ...
    1610, 1750, 'V3V3_SENS', 'SDA_B', 'RESISTOR - Rpu_SDA_B 4.7 k I2C pull-up (sensor side, SDA)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SCL_B', 'R', '4700', ...
    330, 1950, 'V3V3_SENS', 'SCL_B', 'RESISTOR - Rpu_SCL_B 4.7 k I2C pull-up (sensor side, SCL)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rs_SDA_33ohm', 'R', '33', ...
    970, 1950, 'SDA_B', 'SDA_SENS', 'RESISTOR - Rs_SDA 33 ohm series protection (SDA to sensor bus)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rs_SCL_33ohm', 'R', '33', ...
    1610, 1950, 'SCL_B', 'SCL_SENS', 'RESISTOR - Rs_SCL 33 ohm series protection (SCL to sensor bus)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D2_ESD_SDA', 'R', '1e7', ...
    330, 2150, 'SDA_SENS', 'GND', 'ESD DIODE - D2 PESD on SDA (reverse biased, leakage model)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D3_ESD_SCL', 'R', '1e7', ...
    970, 2150, 'SCL_SENS', 'GND', 'ESD DIODE - D3 PESD on SCL (reverse biased, leakage model)', lc);

% ===================== E. Sensor connectors and small sensor boards ========
note(mdl, 'hd_E', 2480, 180, 'E. SENSOR CONNECTORS J3-J6 AND SMALL I2C SENSOR BOARDS (power from V3V3_SENS, data on SDA_SENS / SCL_SENS)', 17);

sensor_set = { ...
    'SHT85',    'SHT',  'J3_SHT85_connector',   'SHT85_sensor_board',              0.0015, 'SHT85 room T + RH, I2C 0x44, VDD 2.15-5.5 V (pins: 2 VDD, 4 SDA, 1 SCL, 3 VSS)'; ...
    'MLX90614', 'MLX',  'J4_MLX90614_connector', 'MLX90614_3V_medical_sensor_board', 0.0020, 'MLX90614 3 V medical IR skin thermometer, I2C 0x5A, VDD 2.6-3.6 V (TO-39 pins: 3 VDD, 2 SDA, 1 SCL, 4 VSS)'; ...
    'EZO_pH',   'PH',   'J5_EZO_pH_connector',  'EZO_pH_pH_interface_board',       0.0050, 'EZO-pH pH interface 16x28 mm (I2C 0x63) + flat-surface BNC pH electrode, VDD 3.3-5.0 V, 0.001 pH res'; ...
    'MAX30102', 'SPO2', 'J6_MAX30102_connector', 'MAX30102_spo2_hr_board',         0.0150, 'MAX30102 SpO2 + heart-rate sensor 20x25 mm (I2C 0x57), 3.3 V module, 15 mA avg, LED pulses <=50 mA' ...
};
for k = 1:size(sensor_set, 1)
    nm = sensor_set{k,1}; pre = sensor_set{k,2}; jname = sensor_set{k,3}; bname = sensor_set{k,4};
    iload = sensor_set{k,5}; noteText = sensor_set{k,6};
    y0 = 250 + (k - 1) * 480;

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

% ===================== F. Camera + display ================================
note(mdl, 'hd_G', 1950, 2000, 'F. CAMERA (CSI -> J20 CAM0) AND DISPLAY (DISPLAYPORT J8 -> HDMI ADAPTER, 5 V FROM SIB J8)', 17);

add_sensor_board_like(mdl, 'CAM_IMX219_CSI_camera', 3.3 / 0.15);
blk = [mdl '/CAM_IMX219_CSI_camera'];
st(blk, 2000, 2070, 260, 110, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'CAM_3V3', 1800, 2080, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 2290, 2090, lc);
note(mdl, 'nt_CAM', 1960, 2192, 'CAMERA - Raspberry Pi Camera Module v2 (IMX219 8 MP), 15-pin -> 22-pin CSI ribbon -> J20 CAM0; 3.3 V from camera connector (0.26 A max; 22 ohm = 0.150 A)', 13);

add_display_block(mdl);
blk = [mdl '/DISP_7in_HDMI_1024x600'];
st(blk, 2550, 2070, 260, 110, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'DISP_5V', 2350, 2080, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 2840, 2090, lc);
note(mdl, 'nt_DISP', 2500, 2192, 'DISPLAY - 7 in 1024x600 IPS monitor (3.333 ohm = 1.5 A model): DP J8 -> DP-to-HDMI adapter cable; 5 V from SIB J8 (U3 buck, measured 1.469 A)', 13);

% ===================== ground reference and solver ==========================
add_block('fl_lib/Electrical/Electrical Elements/Electrical Reference', [mdl '/GND_REF']);
st([mdl '/GND_REF'], 330, 2300, 60, 60, 13);
lc = LBL(mdl, PH([mdl '/GND_REF'], 'LConn', 1), 'GND', 440, 2320, lc);
note(mdl, 'nt_GNDREF', 300, 2400, 'GROUND REFERENCE - circuit 0 V node (GND net)', 13);

add_block('nesl_utility/Solver Configuration', [mdl '/Solver_Config']);
st([mdl '/Solver_Config'], 900, 2300, 130, 60, 13);
lc = LBL(mdl, PH([mdl '/Solver_Config'], 'RConn', 1), 'GND', 1070, 2320, lc);
note(mdl, 'nt_SOLVER', 870, 2390, 'SOLVER - Simscape solver configuration block', 13);

% ===================== G. Voltage probes ===================================
note(mdl, 'hd_F', 60, 2470, 'G. VOLTAGE PROBES (Simscape Voltage Sensor -> PS-Simulink Converter -> To Workspace logs)', 18);

probes = { ...
    'v19jack', 'v_19v_jack_log',   'V19_JACK'; ...
    'v19bus',  'v_19v_bus_log',    'V19_BUS'; ...
    'vjet19',  'v_jet19_log',      'JET_19V'; ...
    'v5sys',   'v_5v_sys_log',     'V5_SYS'; ...
    'vdisp',   'v_disp_5v_log',    'DISP_5V'; ...
    'vsens',   'v_3v3_sens_log',   'V3V3_SENS'; ...
    'vjet',    'v_3v3_jetson_log', 'V3V3_JET'; ...
    'vcam',    'v_cam_3v3_log',    'CAM_3V3'; ...
    'sdaj',    'v_sda_jet_log',    'SDA_JET'; ...
    'sclj',    'v_scl_jet_log',    'SCL_JET'; ...
    'sdas',    'v_sda_sens_log',   'SDA_SENS'; ...
    'scls',    'v_scl_sens_log',   'SCL_SENS'; ...
    'sht',     'v_sht_vdd_log',    'SHT_VDD'; ...
    'mlx',     'v_mlx_vdd_log',    'MLX_VDD'; ...
    'ph',      'v_ph_vdd_log',     'PH_VDD'; ...
    'spo2',    'v_spo2_vdd_log',   'SPO2_VDD'};
for i = 1:size(probes, 1)
    col = mod(i - 1, 4); row = floor((i - 1) / 4);
    x = 180 + col * 900;
    y = 2600 + row * 330;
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

function add_psu_block(mdl, name, V, RintVal)
sub = [mdl '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'p', 'Left');
add_conn_port(sub, 'n', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/Vsrc'], 'v0', num2str(V));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint'], 'R', num2str(RintVal));
hSrc = get_param([sub '/Vsrc'], 'PortHandles');
hRi = get_param([sub '/Rint'], 'PortHandles');
hp = get_param([sub '/p'], 'PortHandles');
hn = get_param([sub '/n'], 'PortHandles');
add_line(sub, hSrc.RConn(1), hRi.LConn(1), 'autorouting', 'on');
add_line(sub, hRi.RConn(1), hp.RConn(1), 'autorouting', 'on');
add_line(sub, hSrc.LConn(1), hn.RConn(1), 'autorouting', 'on');
end

function add_buck5_block(mdl)
% U3 19 V -> 5 V buck: 5 V source + 0.03 ohm on OUT; input draw = R_eq 42.45 ohm on IN
sub = [mdl '/U3_5V_BUCK_2p5A'];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'IN', 'Left');
add_conn_port(sub, 'OUT', 'Left');
add_conn_port(sub, 'GND', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V5_reg'], 'v0', '5');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint_0p03'], 'R', '0.03');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rdraw_in_42p45'], 'R', '42.45');
hSrc = get_param([sub '/V5_reg'], 'PortHandles');
hRi  = get_param([sub '/Rint_0p03'], 'PortHandles');
hIn  = get_param([sub '/IN'], 'PortHandles');
hOut = get_param([sub '/OUT'], 'PortHandles');
hGnd = get_param([sub '/GND'], 'PortHandles');
hDr  = get_param([sub '/Rdraw_in_42p45'], 'PortHandles');
add_line(sub, hSrc.RConn(1), hRi.LConn(1), 'autorouting', 'on');
add_line(sub, hRi.RConn(1), hOut.RConn(1), 'autorouting', 'on');
add_line(sub, hSrc.LConn(1), hGnd.RConn(1), 'autorouting', 'on');
add_line(sub, hIn.RConn(1), hDr.LConn(1), 'autorouting', 'on');
add_line(sub, hDr.RConn(1), hGnd.RConn(1), 'autorouting', 'on');
end

function add_sensor_board_like(mdl, name, RloadVal)
sub = [mdl '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'VDD', 'Left');
add_conn_port(sub, 'VSS', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload'], 'R', sprintf('%.10g', RloadVal));
hV = get_param([sub '/VDD'], 'PortHandles');
hG = get_param([sub '/VSS'], 'PortHandles');
hR = get_param([sub '/Rload'], 'PortHandles');
add_line(sub, hV.RConn(1), hR.LConn(1), 'autorouting', 'on');
add_line(sub, hR.RConn(1), hG.RConn(1), 'autorouting', 'on');
end

function add_display_block(mdl)
sub = [mdl '/DISP_7in_HDMI_1024x600'];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'V5', 'Left');
add_conn_port(sub, 'GND', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload_5V_1p5A'], 'R', '3.333333');
hV = get_param([sub '/V5'], 'PortHandles');
hG = get_param([sub '/GND'], 'PortHandles');
hR = get_param([sub '/Rload_5V_1p5A'], 'PortHandles');
add_line(sub, hV.RConn(1), hR.LConn(1), 'autorouting', 'on');
add_line(sub, hR.RConn(1), hG.RConn(1), 'autorouting', 'on');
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
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rpass_70p4'], 'R', '70.4');
hSrc = get_param([sub '/V3V3_reg'], 'PortHandles');
hRi  = get_param([sub '/Rint_0p05'], 'PortHandles');
hIn  = get_param([sub '/IN'], 'PortHandles');
hOut = get_param([sub '/OUT'], 'PortHandles');
hGnd = get_param([sub '/GND'], 'PortHandles');
hQ   = get_param([sub '/Rq_1000'], 'PortHandles');
hP   = get_param([sub '/Rpass_70p4'], 'PortHandles');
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
% left pins
add_conn_port(sub, 'DC_IN', 'Left');
add_conn_port(sub, 'P1_3V3', 'Left');
add_conn_port(sub, 'P3_SDA1', 'Left');
add_conn_port(sub, 'P5_SCL1', 'Left');
% right pins
add_conn_port(sub, 'CAM_3V3', 'Right');
add_conn_port(sub, 'P6_GND', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');

% internal board load: 0.8 A at 19 V = 15.2 W -> 23.75 ohm
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload19_0p8A'], 'R', '23.75');
% 3.3 V rail: 3.3 V source (VDD_3V3_SYS) through 0.05 ohm -> pin 1 and camera connector
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V3V3_sys'], 'v0', '3.3');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint33_pin1'], 'R', '0.05');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint33_cam'], 'R', '0.05');
% pin leaks (I2C pins)
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SDA1'], 'R', '1e9');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SCL1'], 'R', '1e9');

hDC = get_param([sub '/DC_IN'], 'PortHandles');
h3  = get_param([sub '/P1_3V3'], 'PortHandles');
hS  = get_param([sub '/P3_SDA1'], 'PortHandles');
hC  = get_param([sub '/P5_SCL1'], 'PortHandles');
hCam = get_param([sub '/CAM_3V3'], 'PortHandles');
hG  = get_param([sub '/P6_GND'], 'PortHandles');

hR19 = get_param([sub '/Rload19_0p8A'], 'PortHandles');
hV33 = get_param([sub '/V3V3_sys'], 'PortHandles');
hR33a = get_param([sub '/Rint33_pin1'], 'PortHandles');
hR33b = get_param([sub '/Rint33_cam'], 'PortHandles');
hLS = get_param([sub '/Rleak_SDA1'], 'PortHandles');
hLC = get_param([sub '/Rleak_SCL1'], 'PortHandles');

% 19 V load DC_IN -> P6_GND
add_line(sub, hDC.RConn(1), hR19.LConn(1), 'autorouting', 'on');
add_line(sub, hR19.RConn(1), hG.RConn(1), 'autorouting', 'on');
% 3.3 V rail: V3V3 -> branch to Rint33_pin1 -> P1_3V3 and Rint33_cam -> CAM_3V3
add_line(sub, hV33.RConn(1), hR33a.LConn(1), 'autorouting', 'on');
add_line(sub, hR33a.RConn(1), h3.RConn(1), 'autorouting', 'on');
add_line(sub, hV33.RConn(1), hR33b.LConn(1), 'autorouting', 'on');
add_line(sub, hR33b.RConn(1), hCam.RConn(1), 'autorouting', 'on');
add_line(sub, hV33.LConn(1), hG.RConn(1), 'autorouting', 'on');
% leaks
add_line(sub, hS.RConn(1), hLS.LConn(1), 'autorouting', 'on');
add_line(sub, hLS.RConn(1), hG.RConn(1), 'autorouting', 'on');
add_line(sub, hC.RConn(1), hLC.LConn(1), 'autorouting', 'on');
add_line(sub, hLC.RConn(1), hG.RConn(1), 'autorouting', 'on');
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
