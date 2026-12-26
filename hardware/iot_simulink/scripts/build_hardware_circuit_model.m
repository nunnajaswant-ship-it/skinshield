function build_hardware_circuit_model
% Builds SkinShield_Hardware_Circuit.slx - FINAL hardware circuit (v2: camera + display)
% for the SkinShield IoT sensor wing, drawn as a net-label schematic.
%
% Verified against NVIDIA Jetson Orin Nano Developer Kit (carrier board SP-11324-001):
%   - Board power: 19 V DC PSU -> J16 DC jack (9-20 V, max 4.2 A); not USB-C, not 5 V header
%   - 40-pin header: pin2 5 V output (VDD_5V_SYS, max 0.5 A) -> SIB J2 5V -> F1 PTC 0.2 A -> VBUS_5V
%     pin1 3.3 V output (VDD_3V3_SYS, max 0.1 A) -> U2 VCCA logic reference only
%     pin3 I2C1_SDA1, pin5 I2C1_SCL1, pin6 GND
%   - Camera: 2x 22-pin MIPI CSI-2 connector J20 CAM0 (3.3 V, max 0.26 A for camera connectors):
%     Raspberry Pi Camera Module v2 (IMX219) via 15-pin -> 22-pin adapter cable
%   - Display: 1x DisplayPort 1.2 (J8, DP++); 7-inch HDMI monitor through DP-to-HDMI adapter,
%     powered by its own 5 V 2 A supply (not from the Jetson)
%   - USB host devices (v3): USB-A stack A (0.5 A max) = port 1 MPA 2 + Corneometer CM 825
%     hydration probe (0.25 A budget) + port 2 USB-RS232 adapter for the SevenExcellence pH
%     meter (0.03 A); stack B (0.5 A max) = port 3 BLE dongle for the Nonin WristOx2 3150
%     (0.03 A), port 4 spare. Exergen 740 body thermometer = manual entry (no connection).
%   - Sensors: dedicated 3.3 V rail V3V3_SENS from U1 AMS1117-3.3 (fed from 40-pin 5 V 0.5 A rail);
%     U2 TXS0108E level translator couples Jetson I2C1 to the sensor bus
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
    'SKINSHIELD SENSOR INTERFACE BOARD (SIB) - FINAL CIRCUIT v2 (with camera + display)' nl ...
    '19 V DC PSU -> J16 DC jack -> Jetson Orin Nano Dev Kit; 40-pin pin2 5 V (0.5 A max) -> J2 -> F1 PTC 0.2 A -> VBUS_5V -> U1 LDO -> V3V3_SENS' nl ...
    'Jetson pin1 3.3 V (0.1 A max) = logic ref for U2 VCCA only; pin3 SDA1, pin5 SCL1, pin6 GND; U2 TXS0108E -> sensor bus SDA_SENS/SCL_SENS' nl ...
    'Camera IMX219 on CSI J20 CAM0 (3.3 V, 0.26 A max); Display 7in HDMI on DisplayPort J8 via DP-to-HDMI adapter (own 5 V 2 A supply)' nl ...
    'USB-A stack A: port1 MPA 2 + Corneometer CM 825 (0.25 A), port2 USB-RS232 adapter for SevenExcellence pH meter (0.03 A); stack B: port3 BLE dongle for Nonin WristOx2 3150 (0.03 A)' nl ...
    'Exergen 740 body thermometer = manual entry (no electrical connection); sensors from V3V3_SENS only: J3 SHT85 (0x44), J4 MLX90614 3V (0x5A), J5 TMP117 (0x48), J6 MAX30205 optional (0x48)'], 16);

% ===================== A. 19 V input and SIB 5 V input ====================
note(mdl, 'hd_A', 60, 180, 'A. 19 V DC PSU -> J16 DC JACK (board power)  |  40-PIN PIN 2 5 V (0.5 A max) -> F1 PTC 0.2 A -> VBUS_5V', 17);

add_psu_block(mdl, 'PS1_19V_DC_PSU', 19, 0.05);
blk = [mdl '/PS1_19V_DC_PSU'];
st(blk, 270, 240, 240, 100, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'JET_19V', 70, 250, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 550, 265, lc);
note(mdl, 'nt_PS1', 230, 350, 'POWER SUPPLY - 19 V DC PSU (included with Orin Nano dev kit) -> J16 DC jack (9-20 V, 4.2 A max)', 13);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'F1_PTC_fuse_0p2A', ...
    'R', '0.05', 930, 240, 'V5_HDR', 'VBUS_5V', ...
    'FUSE - F1 PTC resettable 0.2 A hold (0.05 ohm cold): protects the 0.5 A-limited 40-pin 5 V rail', lc);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D1_TVS_SMBJ5V0A', ...
    'R', '1e7', 1470, 240, 'VBUS_5V', 'GND', ...
    'TVS DIODE - D1 SMBJ5.0A clamp on the SIB 5 V rail (off-state leakage model)', lc);

% ===================== B. 3.3 V sensor regulator U1 ========================
note(mdl, 'hd_B', 60, 640, 'B. 3.3 V SENSOR REGULATOR U1 - SENSORS RUN FROM THEIR OWN 3.3 V RAIL, NEVER FROM A JETSON PIN', 17);

add_ldo_block(mdl);
blk = [mdl '/U1_AMS1117_3V3_LDO'];
st(blk, 880, 720, 260, 100, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'VBUS_5V', 640, 730, lc);
lc = LBL(mdl, h.LConn(2), 'V3V3_SENS', 640, 775, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 1180, 750, lc);
note(mdl, 'nt_U1', 820, 835, 'REGULATOR - U1 AMS1117-3.3 LDO: 5 V in -> 3.3 V out, 800 mA (input C1 10 uF + C2 100 nF, output C3 22 uF)', 13);
note(mdl, 'nt_U1b', 820, 858, 'SIB 5 V input current (U1 + quiescent) is ~9 mA against the 0.5 A 40-pin 5 V limit', 12);

% ===================== C. Jetson Orin Nano board ========================
note(mdl, 'hd_C', 60, 930, 'C. JETSON ORIN NANO DEV KIT - J16 DC JACK (19 V) + 40-PIN HEADER + CSI J20 CAM0 + DISPLAYPORT J8', 17);

add_jetson_block(mdl);
blk = [mdl '/J2_Jetson_OrinNano_40pin'];
st(blk, 330, 1000, 320, 250, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'JET_19V', 90, 1012, lc);
lc = LBL(mdl, h.LConn(2), 'V5_HDR', 90, 1057, lc);
lc = LBL(mdl, h.LConn(3), 'V3V3_JET', 90, 1102, lc);
lc = LBL(mdl, h.LConn(4), 'SDA_JET', 90, 1147, lc);
lc = LBL(mdl, h.LConn(5), 'SCL_JET', 90, 1192, lc);
lc = LBL(mdl, h.RConn(1), 'CAM_3V3', 660, 1012, lc);
lc = LBL(mdl, h.RConn(2), 'USB1_5V', 660, 1048, lc);
lc = LBL(mdl, h.RConn(3), 'USB2_5V', 660, 1084, lc);
lc = LBL(mdl, h.RConn(4), 'USB3_5V', 660, 1120, lc);
lc = LBL(mdl, h.RConn(5), 'GND', 660, 1160, lc);
note(mdl, 'nt_J2', 260, 1292, 'HEADER - J2 40-pin: pin2 5 V (0.5 A max) -> SIB; pin1 3.3 V (0.1 A max) -> logic ref only; pin3 SDA1; pin5 SCL1; pin6 GND', 13);
note(mdl, 'nt_J2b', 260, 1316, 'BOARD - Orin Nano: 19 V via J16 DC jack (0.8 A model = 15 W); CSI CAM0 J20 22-pin (3.3 V, 0.26 A max); DisplayPort J8 (DP 1.2, DP++); USB-A stack A (0.5 A max) = port1/port2; stack B (0.5 A max) = port3/port4', 12);
note(mdl, 'nt_J2c', 260, 1340, 'USB-C port = data/device/recovery only (not a power input); Exergen 740 = manual entry (no wire)', 12);

% ===================== D. I2C level translator U2 + sensor bus =============
note(mdl, 'hd_D', 1250, 640, 'D. I2C1 LEVEL TRANSLATOR U2 (TXS0108E) AND SENSOR BUS PROTECTION', 18);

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
note(mdl, 'nt_U2', 1350, 960, 'IC - U2 TXS0108E I2C level translator / bus buffer: A side = Jetson I2C1 (VCCA), B side = sensor bus (VCCB)', 14);
note(mdl, 'nt_U2b', 1350, 983, 'OE tied high; 100 nF decoupling C4 (VCCB) and C5 (VCCA) on PCB', 12);

lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SDA_A', 'R', '4700', ...
    330, 1380, 'V3V3_JET', 'SDA_JET', 'RESISTOR - Rpu_SDA_A 4.7 k I2C pull-up (Jetson side, SDA)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SCL_A', 'R', '4700', ...
    970, 1380, 'V3V3_JET', 'SCL_JET', 'RESISTOR - Rpu_SCL_A 4.7 k I2C pull-up (Jetson side, SCL)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SDA_B', 'R', '4700', ...
    1610, 1380, 'V3V3_SENS', 'SDA_B', 'RESISTOR - Rpu_SDA_B 4.7 k I2C pull-up (sensor side, SDA)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rpu_SCL_B', 'R', '4700', ...
    330, 1580, 'V3V3_SENS', 'SCL_B', 'RESISTOR - Rpu_SCL_B 4.7 k I2C pull-up (sensor side, SCL)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rs_SDA_33ohm', 'R', '33', ...
    970, 1580, 'SDA_B', 'SDA_SENS', 'RESISTOR - Rs_SDA 33 ohm series protection (SDA to sensor bus)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'Rs_SCL_33ohm', 'R', '33', ...
    1610, 1580, 'SCL_B', 'SCL_SENS', 'RESISTOR - Rs_SCL 33 ohm series protection (SCL to sensor bus)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D2_ESD_SDA', 'R', '1e7', ...
    330, 1780, 'SDA_SENS', 'GND', 'ESD DIODE - D2 PESD on SDA (reverse biased, leakage model)', lc);
lc = comp2(mdl, 'fl_lib/Electrical/Electrical Elements/Resistor', 'D3_ESD_SCL', 'R', '1e7', ...
    970, 1780, 'SCL_SENS', 'GND', 'ESD DIODE - D3 PESD on SCL (reverse biased, leakage model)', lc);

% ===================== E. Sensor connectors and sensor boards =============
note(mdl, 'hd_E', 2480, 180, 'E. SENSOR CONNECTORS J3-J6 AND SENSOR BOARDS (power from V3V3_SENS, data on SDA_SENS / SCL_SENS)', 17);

sensor_set = { ...
    'SHT85',    'SHT', 'J3_SHT85_connector',    'SHT85_sensor_board',              0.0015,   'SHT85 temperature + humidity sensor, I2C 0x44, VDD 2.15-5.5 V (pins: 2 VDD, 4 SDA, 1 SCL, 3 VSS)'; ...
    'MLX90614', 'MLX', 'J4_MLX90614_connector', 'MLX90614_3V_medical_sensor_board', 0.0020,   'MLX90614 3 V medical IR thermometer, I2C 0x5A, VDD 2.6-3.6 V (TO-39 pins: 3 VDD, 2 SDA, 1 SCL, 4 VSS)'; ...
    'TMP117',   'TMP', 'J5_TMP117_connector',   'TMP117_sensor_board',             0.0000035, 'TMP117 contact temperature, I2C 0x48, VDD 1.7-5.5 V (WSON pins: 5 V+, 6 SDA, 1 SCL, 2 GND) - optional'; ...
    'MAX30205', 'MAX', 'J6_MAX30205_connector_optional', 'MAX30205_sensor_board_optional', 0.0006, 'MAX30205 contact temperature, I2C 0x48, VDD 2.7-3.3 V - optional, do NOT fit with TMP117' ...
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

% ===================== G. Camera + display ================================
note(mdl, 'hd_G', 1950, 2000, 'G. CAMERA (CSI -> J20 CAM0) AND DISPLAY (DISPLAYPORT J8 -> HDMI ADAPTER) - WIRED TO THE JETSON', 17);

add_sensor_board_like(mdl, 'CAM_IMX219_CSI_camera', 3.3 / 0.15);
blk = [mdl '/CAM_IMX219_CSI_camera'];
st(blk, 2000, 2070, 260, 110, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'CAM_3V3', 1800, 2080, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 2290, 2090, lc);
note(mdl, 'nt_CAM', 1960, 2192, 'CAMERA - Raspberry Pi Camera Module v2 (IMX219 8 MP), 15-pin -> 22-pin CSI ribbon -> J20 CAM0; 3.3 V from camera connector (0.26 A max)', 13);

add_display_block(mdl);
blk = [mdl '/DISP_7in_HDMI_1024x600'];
st(blk, 2550, 2070, 260, 110, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'DISP_5V', 2350, 2080, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 2840, 2090, lc);
note(mdl, 'nt_DISP', 2500, 2192, 'DISPLAY - 7 in 1024x600 IPS monitor: DP J8 -> DP-to-HDMI adapter cable (DP 1.2, DP++); own 5 V 1.5 A supply', 13);

add_psu_block(mdl, 'PS2_5V_display_adapter', 5, 0.05);
blk = [mdl '/PS2_5V_display_adapter'];
st(blk, 3150, 2070, 220, 100, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'DISP_5V', 2970, 2080, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 3400, 2090, lc);
note(mdl, 'nt_PS2', 3130, 2182, 'POWER - 5 V 2 A USB power adapter for the display only (1.5 A load)', 13);

% ===================== ground reference and solver ==========================
add_block('fl_lib/Electrical/Electrical Elements/Electrical Reference', [mdl '/GND_REF']);
st([mdl '/GND_REF'], 330, 2260, 60, 60, 13);
lc = LBL(mdl, PH([mdl '/GND_REF'], 'LConn', 1), 'GND', 440, 2280, lc);
note(mdl, 'nt_GNDREF', 300, 2360, 'GROUND REFERENCE - circuit 0 V node (GND net)', 13);

add_block('nesl_utility/Solver Configuration', [mdl '/Solver_Config']);
st([mdl '/Solver_Config'], 900, 2260, 130, 60, 13);
lc = LBL(mdl, PH([mdl '/Solver_Config'], 'RConn', 1), 'GND', 1070, 2280, lc);
note(mdl, 'nt_SOLVER', 870, 2350, 'SOLVER - Simscape solver configuration block', 13);

% ===================== F. Voltage probes ===================================
note(mdl, 'hd_F', 60, 2430, 'F. VOLTAGE PROBES (Simscape Voltage Sensor -> PS-Simulink Converter -> To Workspace logs)', 18);

probes = { ...
    'vjet19', 'v_jet19_log',      'JET_19V'; ...
    'v5hdr',  'v_5v_hdr_log',     'V5_HDR'; ...
    'vbus',   'v_vbus_log',       'VBUS_5V'; ...
    'vsens',  'v_3v3_sens_log',   'V3V3_SENS'; ...
    'vjet',   'v_3v3_jetson_log', 'V3V3_JET'; ...
    'vcam',   'v_cam_3v3_log',    'CAM_3V3'; ...
    'vdisp',  'v_disp_5v_log',    'DISP_5V'; ...
    'sdaj',   'v_sda_jet_log',    'SDA_JET'; ...
    'sclj',   'v_scl_jet_log',    'SCL_JET'; ...
    'sdas',   'v_sda_sens_log',   'SDA_SENS'; ...
    'scls',   'v_scl_sens_log',   'SCL_SENS'; ...
    'sht',    'v_sht_vdd_log',    'SHT_VDD'; ...
    'mlx',    'v_mlx_vdd_log',    'MLX_VDD'; ...
    'tmp',    'v_tmp_vdd_log',    'TMP_VDD'; ...
    'max',    'v_max_vdd_log',    'MAX_VDD'; ...
    'usb1',   'v_usb1_5v_log',    'USB1_5V'; ...
    'usb2',   'v_usb2_5v_log',    'USB2_5V'; ...
    'usb3',   'v_usb3_5v_log',    'USB3_5V'};
for i = 1:size(probes, 1)
    col = mod(i - 1, 4); row = floor((i - 1) / 4);
    x = 180 + col * 900;
    y = 2560 + row * 330;
    lc = add_probe(mdl, probes{i,1}, probes{i,2}, probes{i,3}, x, y, lc);
end

% ===================== H. USB host devices ================================
note(mdl, 'hd_H', 60, 4080, 'H. USB HOST DEVICES - JETSON USB-A PORTS 1-3 (STACK A 0.5 A MAX, STACK B 0.5 A MAX)', 17);

add_usb_device_block(mdl, 'MPA2_Corneometer_CM825', 5/0.25);
blk = [mdl '/MPA2_Corneometer_CM825'];
st(blk, 260, 4200, 280, 110, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'USB1_5V', 60, 4210, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 580, 4215, lc);
note(mdl, 'nt_MPA2', 120, 4340, 'USB DEVICE - MPA 2 (USB-powered 2-probe adapter, 0.25 A budget) + Corneometer CM 825 hydration probe (cord 1.3 m) -> Jetson USB-A port 1 (stack A)', 13);
note(mdl, 'nt_MPA2b', 120, 4364, 'Hydration optional/secondary; MPA CTplus software is Windows-only -> manual entry / PC export on the Linux Jetson', 12);

add_usb_device_block(mdl, 'USB_RS232_pH_adapter', 5/0.03);
blk = [mdl '/USB_RS232_pH_adapter'];
st(blk, 1000, 4200, 280, 110, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'USB2_5V', 800, 4210, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 1320, 4215, lc);
note(mdl, 'nt_USB232', 860, 4340, 'USB DEVICE - USB-RS232 adapter (0.03 A from USB) -> Jetson USB-A port 2 (stack A); RS232 side = SevenExcellence pH meter Data port, 9600 baud (meter on its own 12 V adapter)', 13);
note(mdl, 'nt_USB232b', 860, 4364, 'pH meter + InLab Surface Pro-ISM electrode (mains powered): lesion and reference skin pH; data only on the USB link', 12);

add_usb_device_block(mdl, 'BLE_dongle_WristOx2_3150', 5/0.03);
blk = [mdl '/BLE_dongle_WristOx2_3150'];
st(blk, 1740, 4200, 280, 110, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'USB3_5V', 1540, 4210, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 2060, 4215, lc);
note(mdl, 'nt_BLE', 1600, 4340, 'USB DEVICE - Bluetooth LE dongle (0.03 A from USB) -> Jetson USB-A port 3 (stack B); Nonin WristOx2 3150 BLE wrist oximeter (2x AAA battery) sends HR + SpO2 over BLE', 13);
note(mdl, 'nt_BLEb', 1600, 4364, 'USB-A port 4 (stack B) = spare; stack B total 0.03 A of 0.5 A', 12);

note(mdl, 'nt_EXERGEN', 2420, 4210, ['EXERGEN 740 TemporalScanner (body temperature) - standalone handheld, 9 V battery,' nl 'NO electrical connection to the Jetson: the operator reads the display and enters the value in the SkinShield UI.' nl 'USB-C on the Jetson = data/device/recovery only (not a power input).'], 13);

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

function add_usb_device_block(mdl, name, RloadVal)
% USB-A host device: 5 V comes from the Jetson USB port through its power switch
% (Rint 0.05 ohm inside the Jetson block); the subsystem is a resistive load.
sub = [mdl '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
add_conn_port(sub, 'USB_5V', 'Left');
add_conn_port(sub, 'VSS', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload'], 'R', sprintf('%.10g', RloadVal));
hV = get_param([sub '/USB_5V'], 'PortHandles');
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
% left pins
add_conn_port(sub, 'DC_IN', 'Left');
add_conn_port(sub, 'P2_5V', 'Left');
add_conn_port(sub, 'P1_3V3', 'Left');
add_conn_port(sub, 'P3_SDA1', 'Left');
add_conn_port(sub, 'P5_SCL1', 'Left');
% right pins
add_conn_port(sub, 'CAM_3V3', 'Right');
add_conn_port(sub, 'USB1_5V', 'Right');
add_conn_port(sub, 'USB2_5V', 'Right');
add_conn_port(sub, 'USB3_5V', 'Right');
add_conn_port(sub, 'P6_GND', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');

% internal board load: 0.8 A at 19 V = 15.2 W -> 23.75 ohm
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload19_0p8A'], 'R', '23.75');
% 5 V rail: 5.0 V source (VDD_5V_SYS) through 0.05 ohm -> pin 2
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V5_sys'], 'v0', '5');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint5'], 'R', '0.05');
% 3.3 V rail: 3.3 V source (VDD_3V3_SYS) through 0.05 ohm -> pin 1 and camera connector
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V3V3_sys'], 'v0', '3.3');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint33_pin1'], 'R', '0.05');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint33_cam'], 'R', '0.05');
% USB-A host ports: 5.0 V USB VBUS through 0.05 ohm per port (power switch + connector)
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V5_usb'], 'v0', '5');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint_usb1'], 'R', '0.05');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint_usb2'], 'R', '0.05');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint_usb3'], 'R', '0.05');
% pin leaks (I2C pins)
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SDA1'], 'R', '1e9');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SCL1'], 'R', '1e9');

hDC = get_param([sub '/DC_IN'], 'PortHandles');
h5  = get_param([sub '/P2_5V'], 'PortHandles');
h3  = get_param([sub '/P1_3V3'], 'PortHandles');
hS  = get_param([sub '/P3_SDA1'], 'PortHandles');
hC  = get_param([sub '/P5_SCL1'], 'PortHandles');
hCam = get_param([sub '/CAM_3V3'], 'PortHandles');
hU1 = get_param([sub '/USB1_5V'], 'PortHandles');
hU2 = get_param([sub '/USB2_5V'], 'PortHandles');
hU3 = get_param([sub '/USB3_5V'], 'PortHandles');
hG  = get_param([sub '/P6_GND'], 'PortHandles');

hR19 = get_param([sub '/Rload19_0p8A'], 'PortHandles');
hV5  = get_param([sub '/V5_sys'], 'PortHandles');
hR5  = get_param([sub '/Rint5'], 'PortHandles');
hV33 = get_param([sub '/V3V3_sys'], 'PortHandles');
hR33a = get_param([sub '/Rint33_pin1'], 'PortHandles');
hR33b = get_param([sub '/Rint33_cam'], 'PortHandles');
hVu  = get_param([sub '/V5_usb'], 'PortHandles');
hRu1 = get_param([sub '/Rint_usb1'], 'PortHandles');
hRu2 = get_param([sub '/Rint_usb2'], 'PortHandles');
hRu3 = get_param([sub '/Rint_usb3'], 'PortHandles');
hLS = get_param([sub '/Rleak_SDA1'], 'PortHandles');
hLC = get_param([sub '/Rleak_SCL1'], 'PortHandles');

% 19 V load DC_IN -> P6_GND
add_line(sub, hDC.RConn(1), hR19.LConn(1), 'autorouting', 'on');
add_line(sub, hR19.RConn(1), hG.RConn(1), 'autorouting', 'on');
% 5 V rail: V5 -> Rint5 -> P2_5V ; return V5- -> P6_GND
add_line(sub, hV5.RConn(1), hR5.LConn(1), 'autorouting', 'on');
add_line(sub, hR5.RConn(1), h5.RConn(1), 'autorouting', 'on');
add_line(sub, hV5.LConn(1), hG.RConn(1), 'autorouting', 'on');
% 3.3 V rail: V3V3 -> branch to Rint33_pin1 -> P1_3V3 and Rint33_cam -> CAM_3V3
add_line(sub, hV33.RConn(1), hR33a.LConn(1), 'autorouting', 'on');
add_line(sub, hR33a.RConn(1), h3.RConn(1), 'autorouting', 'on');
add_line(sub, hV33.RConn(1), hR33b.LConn(1), 'autorouting', 'on');
add_line(sub, hR33b.RConn(1), hCam.RConn(1), 'autorouting', 'on');
add_line(sub, hV33.LConn(1), hG.RConn(1), 'autorouting', 'on');
% USB VBUS: V5_usb -> Rint_usb1/2/3 -> USB1_5V/USB2_5V/USB3_5V ; return -> P6_GND
add_line(sub, hVu.RConn(1), hRu1.LConn(1), 'autorouting', 'on');
add_line(sub, hRu1.RConn(1), hU1.RConn(1), 'autorouting', 'on');
add_line(sub, hVu.RConn(1), hRu2.LConn(1), 'autorouting', 'on');
add_line(sub, hRu2.RConn(1), hU2.RConn(1), 'autorouting', 'on');
add_line(sub, hVu.RConn(1), hRu3.LConn(1), 'autorouting', 'on');
add_line(sub, hRu3.RConn(1), hU3.RConn(1), 'autorouting', 'on');
add_line(sub, hVu.LConn(1), hG.RConn(1), 'autorouting', 'on');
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

