function build_poc_circuit_model
% Builds SkinShield_POC_Circuit.slx - SkinShield POC v1 bench circuit (Simscape DC).
%   Jetson Nano 40-pin header pin 1 (3V3, 3.3 V + 0.05 ohm) -> breadboard + rail V3V3
%   pin 6 (GND, 0.05 ohm return) -> breadboard - rail BB_GND
%   DHT11 module (VDD 1320 ohm = 2.5 mA max), MAX30100 module (VIN 660 ohm = 5.0 mA avg:
%   1.0 mA quiescent + 4.0 mA LED average), DS18B20 (VDD 2200 ohm = 1.5 mA max).
%   Pull-ups to V3V3: R_DHT 10k (DHT_DATA), R_SDA 4.7k (SDA_LINE), R_SCL 4.7k (SCL_LINE),
%   R_DQ 4.7k (DQ_LINE). Worst case GY-MAX30100 board: internal 4.7k pull-ups from SDA/SCL
%   to the module 1.8 V rail (MOD_1V8, 1.8 V + 50 ohm) -> idle level (3.3+1.8)/2 = 2.55 V.
%   Pin leaks 1e9 ohm on DHT_DATA, DQ_LINE, SDA_LINE, SCL_LINE.
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
mdl = 'SkinShield_POC_Circuit';
if bdIsLoaded(mdl), close_system(mdl, 0); end
f = fullfile(root, [mdl '.slx']);
if exist(f, 'file'), delete(f); end
new_system(mdl);
load_system('fl_lib'); load_system('nesl_utility');

lc = 0;
nl = char(10);
note(mdl, 'nt_title', 60, 12, [ ...
    'SKINSHIELD POC v1 - BENCH CIRCUIT ON THE JETSON NANO 40-PIN HEADER (Simscape DC)' nl ...
    'Jetson pin 1 (3V3, 3.3 V + 0.05 ohm) -> V3V3 rail -> DHT11, MAX30100, DS18B20 + pull-ups; pin 6 (GND) -> BB_GND (0.05 ohm return)' nl ...
    'DHT11 VDD 1320 ohm (2.5 mA); MAX30100 VIN 660 ohm (5.0 mA avg = 1.0 mA quiescent + 4.0 mA LED average); DS18B20 VDD 2200 ohm (1.5 mA)' nl ...
    'Pull-ups: R_DHT 10k DHT_DATA, R_SDA 4.7k SDA_LINE, R_SCL 4.7k SCL_LINE, R_DQ 4.7k DQ_LINE; module internal 4.7k to MOD_1V8 (1.8 V worst case)' nl ...
    'Pull-up + GPIO pin leaks 1e9 ohm. Caps C1 100 uF, C2-C4 100 nF are decoupling (not in the DC model).'], 15);

% ===================== A. Jetson 3V3 header + GND return ==================
note(mdl, 'hd_A', 60, 190, 'A. JETSON NANO 40-PIN HEADER: pin 1 = 3V3 (3.3 V source + 0.05 ohm), pin 6 = GND (0.05 ohm return to the 0 V reference)', 16);

add_psu_block(mdl, 'JET_3V3_HEADER', 3.3, 0.05);
blk = [mdl '/JET_3V3_HEADER'];
st(blk, 270, 260, 250, 100, 14);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'V3V3', 70, 272, lc);
lc = LBL(mdl, h.RConn(1), 'GND', 560, 288, lc);
note(mdl, 'nt_JET', 220, 370, 'JETSON 3V3 - 40-pin header pin 1 (3.3 V out, 0.05 ohm pin + trace model; design budget 50 mA for the sensor wing)', 13);

lc = comp2(mdl, 'R', 'R_GND_PIN_0p05', '0.05', 1400, 260, 'BB_GND', 'GND', ...
    'GND RETURN - Jetson 40-pin pin 6 + breadboard - rail contact, 0.05 ohm', lc);

% ===================== B. Sensor loads on V3V3 ============================
note(mdl, 'hd_B', 60, 560, 'B. SENSOR LOADS: 0.05 ohm jumper feeds from V3V3, then the load resistors (DHT11 2.5 mA, MAX30100 5.0 mA avg, DS18B20 1.5 mA)', 16);

lc = comp2(mdl, 'R', 'R_JMP_DHT_0p05', '0.05', 300, 660, 'V3V3', 'DHT_VDD', ...
    'JUMPER - + rail -> DHT11 VCC (column 6), 0.05 ohm', lc);
lc = comp2(mdl, 'R', 'R_DHT11_LOAD_1320', '1320', 1100, 660, 'DHT_VDD', 'BB_GND', ...
    'DHT11 - 3.3 V / 2.5 mA = 1320 ohm (datasheet max while measuring; 0.5 mA avg, 150 uA standby)', lc);

lc = comp2(mdl, 'R', 'R_JMP_MAX_0p05', '0.05', 300, 900, 'V3V3', 'MAX_VIN', ...
    'JUMPER - + rail -> MAX30100 VIN (column 25), 0.05 ohm', lc);
lc = comp2(mdl, 'R', 'R_MAX30100_LOAD_660', '660', 1100, 900, 'MAX_VIN', 'BB_GND', ...
    'MAX30100 module - 5.0 mA avg at 3.3 V: 1.0 mA quiescent (IDD 0.6 mA typ / 1.2 mA max + 2 LDOs) + 4.0 mA LED average (25 mA, 1.6 ms, 50 sps, red+IR)', lc);

lc = comp2(mdl, 'R', 'R_JMP_DS_0p05', '0.05', 300, 1140, 'V3V3', 'DS_VDD', ...
    'JUMPER - + rail -> DS18B20 VDD (column 41), 0.05 ohm', lc);
lc = comp2(mdl, 'R', 'R_DS18B20_LOAD_2200', '2200', 1100, 1140, 'DS_VDD', 'BB_GND', ...
    'DS18B20 - 3.3 V / 1.5 mA = 2200 ohm (datasheet max active current; 750 nA standby)', lc);

% ===================== C. Pull-ups and pin leaks ===========================
note(mdl, 'hd_C', 1900, 190, 'C. PULL-UPS TO V3V3: R_DHT 10k (DHT_DATA), R_SDA 4.7k (SDA_LINE), R_SCL 4.7k (SCL_LINE), R_DQ 4.7k (DQ_LINE) + pin leaks 1e9 ohm', 16);

lc = comp2(mdl, 'R', 'R_DHT_10k', '10000', 2200, 280, 'V3V3', 'DHT_DATA', ...
    'R_DHT 10 k - DHT11 DATA pull-up to V3V3 (column 7 row D -> + rail column 9)', lc);
lc = comp2(mdl, 'R', 'R_LEAK_DHT_1e9', '1e9', 3000, 280, 'DHT_DATA', 'BB_GND', ...
    'LEAK - Jetson pin 7 GPIO input leakage model, 1e9 ohm', lc);
lc = comp2(mdl, 'R', 'R_SDA_4k7', '4700', 2200, 520, 'V3V3', 'SDA_LINE', ...
    'R_SDA 4.7 k - external I2C SDA pull-up to V3V3 (column 28 row D -> + rail column 30)', lc);
lc = comp2(mdl, 'R', 'R_LEAK_SDA_1e9', '1e9', 3000, 520, 'SDA_LINE', 'BB_GND', ...
    'LEAK - Jetson pin 3 I2C SDA input leakage model, 1e9 ohm', lc);
lc = comp2(mdl, 'R', 'R_SCL_4k7', '4700', 2200, 760, 'V3V3', 'SCL_LINE', ...
    'R_SCL 4.7 k - external I2C SCL pull-up to V3V3 (column 27 row D -> + rail column 32)', lc);
lc = comp2(mdl, 'R', 'R_LEAK_SCL_1e9', '1e9', 3000, 760, 'SCL_LINE', 'BB_GND', ...
    'LEAK - Jetson pin 5 I2C SCL input leakage model, 1e9 ohm', lc);
lc = comp2(mdl, 'R', 'R_DQ_4k7', '4700', 2200, 1000, 'V3V3', 'DQ_LINE', ...
    'R_DQ 4.7 k - DS18B20 DQ 1-Wire pull-up to V3V3 (column 40 row D -> + rail column 43)', lc);
lc = comp2(mdl, 'R', 'R_LEAK_DQ_1e9', '1e9', 3000, 1000, 'DQ_LINE', 'BB_GND', ...
    'LEAK - Jetson pin 11 GPIO input leakage model, 1e9 ohm', lc);

% ===================== D. MAX30100 module internal pull-ups ===============
note(mdl, 'hd_D', 1900, 1240, 'D. MAX30100 MODULE (GY-MAX30100 worst case): internal 4.7 k pull-ups from SDA/SCL to the module 1.8 V rail', 16);

add_psu_block(mdl, 'U_MOD_1V8', 1.8, 50);
blk = [mdl '/U_MOD_1V8'];
st(blk, 2200, 1380, 240, 100, 13);
h = get_param(blk, 'PortHandles');
lc = LBL(mdl, h.LConn(1), 'MOD_1V8', 2000, 1392, lc);
lc = LBL(mdl, h.RConn(1), 'BB_GND', 2480, 1408, lc);
note(mdl, 'nt_MOD18', 2130, 1490, 'MODULE 1.8 V rail - GY-MAX30100 on-board 1.8 V LDO (processed as 1.8 V + 50 ohm to BB_GND)', 12);

lc = comp2(mdl, 'R', 'R_MOD_SDA_4k7', '4700', 2200, 1600, 'SDA_LINE', 'MOD_1V8', ...
    'MODULE PULL-UP - GY-MAX30100 4.7 k SDA to 1.8 V (worst case; divider with R_SDA gives idle 2.55 V)', lc);
lc = comp2(mdl, 'R', 'R_MOD_SCL_4k7', '4700', 2200, 1840, 'SCL_LINE', 'MOD_1V8', ...
    'MODULE PULL-UP - GY-MAX30100 4.7 k SCL to 1.8 V (worst case)', lc);

% ===================== E. GND reference, solver, probes ===================
add_block('fl_lib/Electrical/Electrical Elements/Electrical Reference', [mdl '/GND_REF']);
st([mdl '/GND_REF'], 330, 2400, 60, 60, 13);
lc = LBL(mdl, PH([mdl '/GND_REF'], 'LConn', 1), 'GND', 440, 2420, lc);
note(mdl, 'nt_GNDREF', 300, 2500, 'GROUND REFERENCE - circuit 0 V node (GND net)', 13);

add_block('nesl_utility/Solver Configuration', [mdl '/Solver_Config']);
st([mdl '/Solver_Config'], 900, 2400, 130, 60, 13);
lc = LBL(mdl, PH([mdl '/Solver_Config'], 'RConn', 1), 'GND', 1070, 2420, lc);
note(mdl, 'nt_SOLVER', 870, 2490, 'SOLVER - Simscape solver configuration block', 13);

note(mdl, 'hd_E', 60, 2570, 'E. VOLTAGE PROBES (Voltage Sensor -> PS-Simulink Converter -> To Workspace logs)', 18);

probes = { ...
    'v3v3',   'v_poc_3v3_log',   'V3V3'; ...
    'vbbgnd', 'v_poc_bbgnd_log', 'BB_GND'; ...
    'vdht',   'v_poc_dht_log',   'DHT_VDD'; ...
    'vmax',   'v_poc_max_log',   'MAX_VIN'; ...
    'vds',    'v_poc_ds_log',    'DS_VDD'; ...
    'vsda',   'v_poc_sda_log',   'SDA_LINE'; ...
    'vscl',   'v_poc_scl_log',   'SCL_LINE'; ...
    'vdq',    'v_poc_dq_log',    'DQ_LINE'; ...
    'vdhta',  'v_poc_dhta_log',  'DHT_DATA'};
for i = 1:size(probes, 1)
    col = mod(i - 1, 3); row = floor((i - 1) / 3);
    x = 180 + col * 900;
    y = 2700 + row * 330;
    lc = add_probe(mdl, probes{i,1}, probes{i,2}, probes{i,3}, x, y, lc);
end

set_param(mdl, 'StopTime', '0.05');
set_param(mdl, 'RelTol', '1e-4');

out = fullfile(root, [mdl '.slx']);
save_system(mdl, out);
fprintf('BUILT %s\n', out);
end

% ===========================================================================
function lc = comp2(mdl, kind, name, pval, x, y, netL, netR, noteText, lc)
switch kind
    case 'R'
        lib = 'fl_lib/Electrical/Electrical Elements/Resistor';
        pname = 'R';
    otherwise
        error('unknown kind %s', kind);
end
blk = [mdl '/' name];
add_block(lib, blk, pname, pval);
st(blk, x, y, 150, 50, 13);
lc = LBL(mdl, PH(blk, 'LConn', 1), netL, x - 200, y + 14, lc);
lc = LBL(mdl, PH(blk, 'RConn', 1), netR, x + 175, y + 14, lc);
note(mdl, ['nt_' name], x - 30, y + 74, noteText, 12);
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
