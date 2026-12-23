function build_hardware_circuit_model
% Builds SkinShield_Hardware_Circuit.slx: the end-to-end hardware "body" of the
% SkinShield IoT sensor wing as a Simscape Electrical circuit:
%   5 V USB-C adapter -> cable -> VBUS loads (Jetson board, USB camera, USB serial)
%   Jetson Orin Nano 40-pin header (onboard 3.3 V regulator, pin 1 = 3V3, pin 6 = GND)
%   breadboard rail + I2C1 bus (pin 3 = SDA1, pin 5 = SCL1) with 4.7 kOhm pull-ups
%   sensor breakout boards: SHT85, MLX90614, TMP117, MAX30205 (VDD/VSS/SDA/SCL pins)
%   voltage probes on every board supply pin, the rails and the idle I2C lines.
% Datasheet limits (see docs/MODEL_SPEC.md, data/sensor_specs.csv):
%   SHT85 2.15-5.5 V | MLX90614 3V (medical) 2.6-3.6 V | TMP117 1.7-5.5 V | MAX30205 2.7-3.3 V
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
Rcable  = 0.05;           % USB-C cable + connector resistance
Rjetson = 5.0 / 1.5;      % dev kit board load, 1.5 A at 5 V (7.5 W budget)
Rcam    = 5.0 / 0.5;      % USB camera, 0.5 A
Rusb    = 5.0 / 0.03;     % USB peripheral / serial adapter, 30 mA
V33     = 3.3;            % Jetson 40-pin pin 1 rail
Rint    = 0.05;           % onboard 3.3 V regulator + trace (budget)
Rw3V3   = 0.05;           % pin 1 to breadboard rail jumper
RwGND   = 0.05;           % pin 6 to GND rail jumper
Rwire   = 0.10;           % 20 cm 28 AWG jumper + 2 contacts (budget)
Rpu     = 4700;           % I2C pull-up, SDA and SCL
Rleak   = 1e9;            % pin leakage (DC path for simulator, negligible)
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
% hJ.LConn(1)=P1_3V3, LConn(2)=P3_SDA1, LConn(3)=P5_SCL1, RConn(1)=P6_GND

% pin 1 -> wire -> breadboard 3V3 rail ; pin 6 -> wire -> GND
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rw_3v3_hdr'], 'R', num2str(Rw3V3));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rw_gnd_hdr'], 'R', num2str(RwGND));
add_line(mdl, hJ.LConn(1), PH([mdl '/Rw_3v3_hdr'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, hJ.RConn(1), PH([mdl '/Rw_gnd_hdr'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rw_gnd_hdr'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');

h3v3 = PH([mdl '/Rw_3v3_hdr'], 'RConn', 1);   % breadboard 3V3 rail node

% I2C pull-ups on the breadboard: 3V3 rail -> SDA / SCL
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
names = {'SHT85', 'MLX90614', 'TMP117', 'MAX30205'};
keys  = {'sht', 'mlx', 'tmp', 'max'};
for k = 1:numel(names)
    nm = names{k}; ky = keys{k};
    bname = [nm '_Board'];
    add_sensor_board(mdl, bname, V33 / Iload.(ky), Rleak);
    hB = get_param([mdl '/' bname], 'PortHandles');
    % hB.LConn(1)=VDD, (2)=SDA, (3)=SCL ; hB.RConn(1)=VSS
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
lp = {'P1_3V3', 'P3_SDA1', 'P5_SCL1'};
for i = 1:numel(lp)
    b = [sub '/' lp{i}];
    add_block('nesl_utility/Connection Port', b);
    set_param(b, 'Side', 'Left');
end
add_block('nesl_utility/Connection Port', [sub '/P6_GND']);
set_param([sub '/P6_GND'], 'Side', 'Right');

add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [sub '/V3V3_reg'], 'v0', num2str(V33));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rint'], 'R', num2str(RintVal));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SDA'], 'R', sprintf('%.10g', RleakVal));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rleak_SCL'], 'R', sprintf('%.10g', RleakVal));

hSrc = get_param([sub '/V3V3_reg'], 'PortHandles');
hRi  = get_param([sub '/Rint'], 'PortHandles');
h3   = get_param([sub '/P1_3V3'], 'PortHandles');
hG   = get_param([sub '/P6_GND'], 'PortHandles');
add_line(sub, hSrc.RConn(1), hRi.LConn(1), 'autorouting', 'on');
add_line(sub, hRi.RConn(1), h3.RConn(1), 'autorouting', 'on');
add_line(sub, hSrc.LConn(1), hG.RConn(1), 'autorouting', 'on');
pins = {'P3_SDA1', 'P5_SCL1'};
leaks = {'Rleak_SDA', 'Rleak_SCL'};
for i = 1:2
    hp = get_param([sub '/' pins{i}], 'PortHandles');
    hr = get_param([sub '/' leaks{i}], 'PortHandles');
    add_line(sub, hp.RConn(1), hr.LConn(1), 'autorouting', 'on');
    add_line(sub, hr.RConn(1), hG.RConn(1), 'autorouting', 'on');
end
end

function add_sensor_board(mdl, name, RloadVal, RleakVal)
sub = [mdl '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', sub);
delete_block([sub '/In1']); delete_block([sub '/Out1']);
lp = {'VDD', 'SDA', 'SCL'};
for i = 1:numel(lp)
    b = [sub '/' lp{i}];
    add_block('nesl_utility/Connection Port', b);
    set_param(b, 'Side', 'Left');
end
add_block('nesl_utility/Connection Port', [sub '/VSS']);
set_param([sub '/VSS'], 'Side', 'Right');
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/Rload'], 'R', sprintf('%.10g', RloadVal));
hVdd = get_param([sub '/VDD'], 'PortHandles');
hVss = get_param([sub '/VSS'], 'PortHandles');
hRl  = get_param([sub '/Rload'], 'PortHandles');
add_line(sub, hVdd.RConn(1), hRl.LConn(1), 'autorouting', 'on');
add_line(sub, hRl.RConn(1), hVss.RConn(1), 'autorouting', 'on');
pins = {'SDA', 'SCL'};
for i = 1:2
    rname = ['Rleak_' pins{i}];
    add_block('fl_lib/Electrical/Electrical Elements/Resistor', [sub '/' rname], 'R', sprintf('%.10g', RleakVal));
    hp = get_param([sub '/' pins{i}], 'PortHandles');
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

function h = PH(blk, kind, idx)
if nargin < 3, idx = 1; end
p = get_param(blk, 'PortHandles');
arr = p.(kind);
h = arr(idx);
end
