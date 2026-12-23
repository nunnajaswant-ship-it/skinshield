function build_hardware_circuit_model
% Builds SkinShield_Hardware_Circuit.slx - the hardware body of the SkinShield IoT
% sensor wing as a schematic-grade Simscape Electrical circuit:
%   5 V 4 A USB-C adapter -> cable -> VBUS loads (Jetson Orin Nano, USB camera,
%   USB peripheral) -> Jetson Orin Nano 40-pin header block:
%       pin 1  3V3   -> breadboard 3V3 rail
%       pin 3  SDA1  -> I2C1 SDA line  (4.7 k pull-up to 3V3)
%       pin 5  SCL1  -> I2C1 SCL line  (4.7 k pull-up to 3V3)
%       pin 6  GND   -> GND rail
%   sensor breakout blocks wired pin-to-pin (real pin numbers and names from the
%   datasheets) to the 3V3 rail, GND rail and the I2C1 lines:
%       SHT85_Board     pin 1 SCL, pin 2 VDD, pin 3 VSS, pin 4 SDA   (0x44)
%       MLX90614_Board  pin 1 SCL, pin 2 SDA, pin 3 VDD, pin 4 VSS   (0x5A)
%       TMP117_Board    pin 1 SCL, pin 2 GND, pin 5 VDD, pin 6 SDA   (0x48)
%       MAX30205_Board  VDD, GND, SDA, SCL (breakout header names)    (0x48)
% Every board VDD pin, the rails and the idle I2C lines are probed; the pin
% names are shown on the block ports and net labels / notes are placed on the sheet.
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
mdl = 'SkinShield_Hardware_Circuit';
if bdIsLoaded(mdl), close_system(mdl, 0); end
f = fullfile(root, [mdl '.slx']);
if exist(f, 'file'), delete(f); end
new_system(mdl);
load_system('fl_lib'); load_system('nesl_utility');

% ---------------- parameters -------------------------------------------------
V5      = 5.0;            % USB-C adapter output
Rcable  = 0.05;           % USB-C cable + connector resistance budget
Rjetson = 5.0 / 1.5;      % dev kit board load, 1.5 A at 5 V (7.5 W budget)
Rcam    = 5.0 / 0.5;      % USB camera, 0.5 A
Rusb    = 5.0 / 0.03;     % USB peripheral / serial adapter, 30 mA
V33     = 3.3;            % Jetson 40-pin pin 1 rail
Rint    = 0.05;           % onboard 3.3 V regulator + trace (budget)
Rw3V3   = 0.05;           % pin 1 to breadboard rail jumper
RwGND   = 0.05;           % pin 6 to GND rail jumper
Rwire   = 0.10;           % 20 cm 28 AWG jumper + 2 contacts (budget)
Rpu     = 4700;           % I2C pull-up, SDA and SCL
Rleak   = 1e9;            % pin leakage (DC path for the simulator, negligible)
Iload   = struct('sht', 0.0015, 'mlx', 0.0020, 'tmp', 0.0000035, 'max', 0.0006);

% ---------------- 5 V input, cable, VBUS loads ------------------------------
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [mdl '/V5'], 'v0', num2str(V5));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rcable'], 'R', num2str(Rcable));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rjetson'], 'R', sprintf('%.10g', Rjetson));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rcam'], 'R', sprintf('%.10g', Rcam));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rusb'], 'R', sprintf('%.10g', Rusb));
add_block('fl_lib/Electrical/Electrical Elements/Electrical Reference', [mdl '/Ref']);
add_block('nesl_utility/Solver Configuration', [mdl '/Solver']);

add_line(mdl, PH([mdl '/V5'], 'RConn', 1), PH([mdl '/Rcable'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/V5'], 'LConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Solver'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rcable'], 'RConn', 1), PH([mdl '/Rjetson'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rcable'], 'RConn', 1), PH([mdl '/Rcam'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rcable'], 'RConn', 1), PH([mdl '/Rusb'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rjetson'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rcam'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rusb'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');

% ---------------- Jetson board block ----------------------------------------
add_jetson_block(mdl, V33, Rint, Rleak);
hJ = get_param([mdl '/Jetson_OrinNano_40pin'], 'PortHandles');
% LConn: Pin1_3V3, Pin3_SDA1, Pin5_SCL1 ; RConn: Pin6_GND

add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rw_3v3_hdr'], 'R', num2str(Rw3V3));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rw_gnd_hdr'], 'R', num2str(RwGND));
add_line(mdl, hJ.LConn(1), PH([mdl '/Rw_3v3_hdr'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, hJ.RConn(1), PH([mdl '/Rw_gnd_hdr'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rw_gnd_hdr'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');

h3v3 = PH([mdl '/Rw_3v3_hdr'], 'RConn', 1);   % breadboard 3V3 rail node

% I2C pull-ups on the breadboard: 3V3 rail -> SDA1 / SCL1
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rpu_SDA'], 'R', num2str(Rpu));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rpu_SCL'], 'R', num2str(Rpu));
add_line(mdl, PH([mdl '/Rpu_SDA'], 'LConn', 1), h3v3, 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rpu_SCL'], 'LConn', 1), h3v3, 'autorouting', 'on');
hSDA = PH([mdl '/Rpu_SDA'], 'RConn', 1);      % SDA1 bus node
hSCL = PH([mdl '/Rpu_SCL'], 'RConn', 1);      % SCL1 bus node

% Jetson header I2C1 pins: pin 3 = SDA1, pin 5 = SCL1
add_line(mdl, hJ.LConn(2), hSDA, 'autorouting', 'on');
add_line(mdl, hJ.LConn(3), hSCL, 'autorouting', 'on');

% ---------------- sensor breakout boards ------------------------------------
keys  = {'sht', 'mlx', 'tmp', 'max'};
bnames = {'SHT85_Board', 'MLX90614_Board', 'TMP117_Board', 'MAX30205_Board'};
for k = 1:numel(keys)
    ky = keys{k};
    add_sensor_board(mdl, bnames{k}, ky, V33 / Iload.(ky), Rleak);
    hB = get_param([mdl '/' bnames{k}], 'PortHandles');
    % hB.LConn: (1)=VDD, (2)=SDA, (3)=SCL ; hB.RConn(1)=VSS/GND
    rw = [mdl '/Rw_' ky];
    add_block('fl_lib/Electrical/Electrical Elements/Resistor', rw, 'R', num2str(Rwire));
    add_line(mdl, h3v3, PH(rw, 'LConn', 1), 'autorouting', 'on');
    add_line(mdl, PH(rw, 'RConn', 1), hB.LConn(1), 'autorouting', 'on');
    add_line(mdl, hB.RConn(1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
    add_line(mdl, hB.LConn(2), hSDA, 'autorouting', 'on');
    add_line(mdl, hB.LConn(3), hSCL, 'autorouting', 'on');
    add_vlog_h(mdl, ['Vs_' ky '_vdd'], ['v_' ky '_vdd_log'], hB.LConn(1));
end

% ---------------- probes on rails and idle bus lines ------------------------
add_vlog_h(mdl, 'Vs_5v', 'v_5v_src_log', PH([mdl '/V5'], 'RConn', 1));
add_vlog_h(mdl, 'Vs_vbus', 'v_vbus_log', PH([mdl '/Rcable'], 'RConn', 1));
add_vlog_h(mdl, 'Vs_3v3', 'v_3v3_log', h3v3);
add_vlog_h(mdl, 'Vs_sda', 'v_sda_log', hSDA);
add_vlog_h(mdl, 'Vs_scl', 'v_scl_log', hSCL);

% ---------------- schematic readability: labels, notes, layout --------------
add_net_labels(mdl, h3v3, hSDA, hSCL, hJ);
add_notes(mdl);
apply_layout(mdl);

set_param(mdl, 'StopTime', '0.05');
set_param(mdl, 'RelTol', '1e-4');

out = fullfile(root, [mdl '.slx']);
save_system(mdl, out);
fprintf('BUILT %s\n', out);
end

% ===========================================================================
function add_jetson_block(mdl, V33, RintVal, RleakVal)
sub = [mdl '/Jetson_OrinNano_40pin'];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
lp = {'Pin1_3V3', 'Pin3_SDA1', 'Pin5_SCL1'};
for i = 1:numel(lp)
    b = [sub '/' lp{i}];
    add_block('nesl_utility/Connection Port', b);
    set_param(b, 'Side', 'Left');
end
add_block('nesl_utility/Connection Port', [sub '/Pin6_GND']);
set_param([sub '/Pin6_GND'], 'Side', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');

add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V3V3_reg'], 'v0', num2str(V33));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint'], 'R', num2str(RintVal));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SDA'], 'R', sprintf('%.10g', RleakVal));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SCL'], 'R', sprintf('%.10g', RleakVal));

hSrc = get_param([sub '/V3V3_reg'], 'PortHandles');
hRi  = get_param([sub '/Rint'], 'PortHandles');
h3   = get_param([sub '/Pin1_3V3'], 'PortHandles');
hG   = get_param([sub '/Pin6_GND'], 'PortHandles');
add_line(sub, hSrc.RConn(1), hRi.LConn(1), 'autorouting', 'on');
add_line(sub, hRi.RConn(1), h3.RConn(1), 'autorouting', 'on');
add_line(sub, hSrc.LConn(1), hG.RConn(1), 'autorouting', 'on');
pins = {'Pin3_SDA1', 'Pin5_SCL1'};
leaks = {'Rleak_SDA', 'Rleak_SCL'};
for i = 1:2
    hp = get_param([sub '/' pins{i}], 'PortHandles');
    hr = get_param([sub '/' leaks{i}], 'PortHandles');
    add_line(sub, hp.RConn(1), hr.LConn(1), 'autorouting', 'on');
    add_line(sub, hr.RConn(1), hG.RConn(1), 'autorouting', 'on');
end
end

function add_sensor_board(mdl, name, ky, RloadVal, RleakVal)
sub = [mdl '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);

% pin names as printed on the sensor package / breakout header
switch ky
    case 'sht'
        pv = {'P2_VDD', 'P4_SDA', 'P1_SCL'}; gnd = 'P3_VSS';   % SHT85: 1 SCL, 2 VDD, 3 VSS, 4 SDA
    case 'mlx'
        pv = {'P3_VDD', 'P2_SDA', 'P1_SCL'}; gnd = 'P4_VSS';   % MLX90614: 1 SCL/Vz, 2 SDA/PWM, 3 VDD, 4 VSS
    case 'tmp'
        pv = {'P5_VDD', 'P6_SDA', 'P1_SCL'}; gnd = 'P2_GND';   % TMP117: 1 SCL, 2 GND, 5 V+, 6 SDA
    otherwise
        pv = {'VDD', 'SDA', 'SCL'}; gnd = 'GND';               % MAX30205 breakout header names
end
for i = 1:numel(pv)
    b = [sub '/' pv{i}];
    add_block('nesl_utility/Connection Port', b);
    set_param(b, 'Side', 'Left');
end
add_block('nesl_utility/Connection Port', [sub '/' gnd]);
set_param([sub '/' gnd], 'Side', 'Right');
set_param(sub, 'ShowPortLabels', 'FromPortBlockName');

add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload'], 'R', sprintf('%.10g', RloadVal));
hVdd = get_param([sub '/' pv{1}], 'PortHandles');
hVss = get_param([sub '/' gnd], 'PortHandles');
hRl  = get_param([sub '/Rload'], 'PortHandles');
add_line(sub, hVdd.RConn(1), hRl.LConn(1), 'autorouting', 'on');
add_line(sub, hRl.RConn(1), hVss.RConn(1), 'autorouting', 'on');
for i = 2:3
    rname = ['Rleak_' pv{i}];
    add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/' rname], 'R', sprintf('%.10g', RleakVal));
    hp = get_param([sub '/' pv{i}], 'PortHandles');
    hr = get_param([sub '/' rname], 'PortHandles');
    add_line(sub, hp.RConn(1), hr.LConn(1), 'autorouting', 'on');
    add_line(sub, hr.RConn(1), hVss.RConn(1), 'autorouting', 'on');
end
end

function add_vlog_h(mdl, vsName, varName, hNode)
vs = [mdl '/' vsName]; p2 = [mdl '/PS2S_' vsName]; tw = [mdl '/log_' vsName];
add_block('fl_lib/Electrical/Electrical Sensors/Voltage Sensor', vs);
add_block('nesl_utility/PS-Simulink Converter', p2);
add_block('simulink/Sinks/To Workspace', tw, 'VariableName', varName, 'SaveFormat', 'Timeseries');
hVs = get_param(vs, 'PortHandles');
hP = get_param(p2, 'PortHandles');
hT = get_param(tw, 'PortHandles');
hR = get_param([mdl '/Ref'], 'PortHandles');
add_line(mdl, hVs.LConn(1), hR.LConn(1), 'autorouting', 'on');
add_line(mdl, hVs.RConn(2), hNode, 'autorouting', 'on');
add_line(mdl, hVs.RConn(1), hP.LConn(1), 'autorouting', 'on');
add_line(mdl, hP.Outport(1), hT.Inport(1), 'autorouting', 'on');
end

function add_net_labels(mdl, h3v3, hSDA, hSCL, hJ)
% Simscape connection labels drawn on the wires (schematic net names)
spec = {'LBL_3V3', 'V3V3_RAIL', h3v3; ...
        'LBL_SDA1', 'I2C1_SDA1', hSDA; ...
        'LBL_SCL1', 'I2C1_SCL1', hSCL; ...
        'LBL_GND', 'GND', PH([mdl '/Ref'], 'LConn', 1); ...
        'LBL_VBUS', 'VBUS_5V', PH([mdl '/Rcable'], 'RConn', 1)};
for i = 1:size(spec, 1)
    b = [mdl '/' spec{i,1}];
    add_block('nesl_utility/Connection Label', b, 'Label', spec{i,2});
    hl = get_param(b, 'PortHandles');
    add_line(mdl, hl.LConn(1), spec{i,3}, 'autorouting', 'on');
end
end

function add_notes(mdl)
nl = char(10);
note(mdl, 'note_title', 30, 30, ['SkinShield IoT sensor wing - hardware circuit (Jetson Orin Nano 40-pin I2C1 + 3V3)' nl ...
    '5 V 4 A USB-C -> 0.05 ohm cable -> VBUS: Jetson 1.5 A, camera 0.5 A, USB 30 mA' nl ...
    'Jetson pin1 3V3 -> 3V3 rail; pin3 I2C1_SDA1; pin5 I2C1_SCL1; pin6 GND' nl ...
    'I2C1 pull-ups 4.7 k to 3V3 (SDA1, SCL1); bus C 200 pF (see SkinShield_I2C_Bus)']);
note(mdl, 'note_sht', 1060, 35, ['SHT85 breakout (addr 0x44)' nl 'pin1 SCL, pin2 VDD 2.15-5.5 V, pin3 VSS, pin4 SDA']);
note(mdl, 'note_mlx', 1060, 185, ['MLX90614 3V medical (addr 0x5A)' nl 'pin1 SCL/Vz, pin2 SDA/PWM, pin3 VDD 2.6-3.6 V, pin4 VSS']);
note(mdl, 'note_tmp', 1060, 335, ['TMP117 optional (addr 0x48)' nl 'pin1 SCL, pin2 GND, pin5 V+ 1.7-5.5 V, pin6 SDA']);
note(mdl, 'note_max', 1060, 485, ['MAX30205 optional (addr 0x48)' nl 'header VDD 2.7-3.3 V, GND, SDA, SCL; do not fit with TMP117 at 0x48']);
end

function note(mdl, nm, x, y, txt)
try
    a = Simulink.Annotation([mdl '/' nm]);
    a.Text = txt;
    try, a.Position = [x y]; catch, end
catch ME
    fprintf('note %s warn: %s\n', nm, ME.message);
end
end

function apply_layout(mdl)
put(mdl, 'V5', 40, 300, 60, 40);
put(mdl, 'Rcable', 150, 310, 70, 20);
put(mdl, 'Rjetson', 300, 120, 70, 20);
put(mdl, 'Rcam', 300, 200, 70, 20);
put(mdl, 'Rusb', 300, 280, 70, 20);
put(mdl, 'Ref', 620, 560, 40, 40);
put(mdl, 'Solver', 700, 560, 90, 40);
put(mdl, 'Jetson_OrinNano_40pin', 470, 90, 170, 250);
put(mdl, 'Rw_3v3_hdr', 690, 150, 70, 20);
put(mdl, 'Rw_gnd_hdr', 690, 400, 70, 20);
put(mdl, 'Rpu_SDA', 800, 100, 70, 20);
put(mdl, 'Rpu_SCL', 800, 170, 70, 20);
keys = {'sht', 'mlx', 'tmp', 'max'};
bnames = {'SHT85_Board', 'MLX90614_Board', 'TMP117_Board', 'MAX30205_Board'};
for k = 1:numel(keys)
    y0 = 60 + (k - 1) * 150;
    put(mdl, ['Rw_' keys{k}], 930, y0 + 40, 70, 20);
    put(mdl, bnames{k}, 1040, y0, 210, 110);
end
probes = {'Vs_5v', 'PS2S_Vs_5v', 'log_Vs_5v'; 'Vs_vbus', 'PS2S_Vs_vbus', 'log_Vs_vbus'; ...
          'Vs_3v3', 'PS2S_Vs_3v3', 'log_Vs_3v3'; 'Vs_sda', 'PS2S_Vs_sda', 'log_Vs_sda'; ...
          'Vs_scl', 'PS2S_Vs_scl', 'log_Vs_scl'; 'Vs_sht_vdd', 'PS2S_Vs_sht_vdd', 'log_Vs_sht_vdd'; ...
          'Vs_mlx_vdd', 'PS2S_Vs_mlx_vdd', 'log_Vs_mlx_vdd'; 'Vs_tmp_vdd', 'PS2S_Vs_tmp_vdd', 'log_Vs_tmp_vdd'; ...
          'Vs_max_vdd', 'PS2S_Vs_max_vdd', 'log_Vs_max_vdd'};
for i = 1:size(probes, 1)
    x = 1400; y = 60 + (i - 1) * 70;
    put(mdl, probes{i,1}, x, y, 70, 25);
    put(mdl, probes{i,2}, x + 90, y, 70, 25);
    put(mdl, probes{i,3}, x + 180, y, 110, 25);
end
end

function put(mdl, nm, x, y, w, h)
try
    set_param([mdl '/' nm], 'Position', [x y x + w y + h]);
catch ME
    fprintf('layout warn %s: %s\n', nm, ME.message);
end
end

function h = PH(blk, kind, idx)
if nargin < 3, idx = 1; end
p = get_param(blk, 'PortHandles');
arr = p.(kind);
h = arr(idx);
end

