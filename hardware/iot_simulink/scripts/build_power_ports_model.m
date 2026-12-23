function build_power_ports_model
% Builds SkinShield_PowerPorts.slx: Simscape Electrical DC port-to-port model of the
% 3.3 V sensor rail (Jetson 40-pin header pin 1 -> per-sensor jumper wires -> sensor loads),
% with a 10 mOhm current-sense shunt and worst-case I2C pull-up load.
% Parameter sources: sensor datasheets (see docs/MODEL_SPEC.md and data/sensor_specs.csv).
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
mdl = 'SkinShield_PowerPorts';
if bdIsLoaded(mdl), close_system(mdl, 0); end
f = fullfile(root, [mdl '.slx']);
if exist(f, 'file'), delete(f); end
new_system(mdl);
load_system('fl_lib'); load_system('nesl_utility');

% ---- parameters -----------------------------------------------------------
V33    = 3.3;        % V, Jetson 40-pin header 3.3 V rail
Rshunt = 0.01;       % Ohm, current-sense shunt
Rwire  = 0.10;       % Ohm, 20 cm jumper wire + 2 connector contacts (budget)
Rpu    = 4700;       % Ohm, I2C pull-up resistor (SDA and SCL)
Iload  = struct( ...
    'sht', 0.0015, ...   % A, SHT85 max measurement current (datasheet: 1500 uA max)
    'mlx', 0.0020, ...   % A, MLX90614 3V version max supply current (datasheet: 2 mA max)
    'tmp', 0.0000035, ...% A, TMP117 average at 1 Hz conversion (datasheet: 3.5 uA)
    'max', 0.0006);      % A, MAX30205 optional budget allocation
Rload = struct();
names = fieldnames(Iload);
for i = 1:numel(names)
    Rload.(names{i}) = V33 / Iload.(names{i});
end

% ---- source, shunt, reference, solver -------------------------------------
add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [mdl '/V33'], 'v0', num2str(V33));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rshunt'], 'R', num2str(Rshunt));
add_block('fl_lib/Electrical/Electrical Elements/Electrical Reference', [mdl '/Ref']);
add_block('nesl_utility/Solver Configuration', [mdl '/Solver']);
add_line(mdl, PH([mdl '/V33'], 'RConn', 1), PH([mdl '/Rshunt'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/V33'], 'LConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Solver'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');

% ---- I2C pull-ups, worst-case static load (both lines held low) ------------
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rpu_SDA'], 'R', num2str(Rpu));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rpu_SCL'], 'R', num2str(Rpu));
add_line(mdl, PH([mdl '/Rpu_SDA'], 'LConn', 1), PH([mdl '/Rshunt'], 'RConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rpu_SDA'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rpu_SCL'], 'LConn', 1), PH([mdl '/Rshunt'], 'RConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rpu_SCL'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');

% ---- one branch per sensor port -------------------------------------------
for k = 1:numel(names)
    nm = names{k};
    rw = [mdl '/Rw_' nm];
    rl = [mdl '/Rload_' nm];
    add_block('fl_lib/Electrical/Electrical Elements/Resistor', rw, 'R', num2str(Rwire));
    add_block('fl_lib/Electrical/Electrical Elements/Resistor', rl, 'R', num2str(Rload.(nm), 10));
    % node VPIN1 = Rshunt right node
    add_line(mdl, PH(rw, 'LConn', 1), PH([mdl '/Rshunt'], 'RConn', 1), 'autorouting', 'on');
    % port node = Rw right node = Rload left node
    add_line(mdl, PH(rw, 'RConn', 1), PH(rl, 'LConn', 1), 'autorouting', 'on');
    add_line(mdl, PH(rl, 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
    % voltage sensor + PS-Simulink converter + To Workspace
    add_vlog(mdl, ['Vs_' nm], ['v_' nm '_log'], rl, 'LConn', 1);
end

% ---- log source node and pin-1 node --------------------------------------
add_vlog(mdl, 'Vs_src', 'v_src_log', [mdl '/V33'], 'RConn', 1);
add_vlog(mdl, 'Vs_pin', 'v_pin1_log', [mdl '/Rshunt'], 'RConn', 1);

set_param(mdl, 'StopTime', '0.05');
set_param(mdl, 'RelTol', '1e-4');

out = fullfile(root, [mdl '.slx']);
save_system(mdl, out);
fprintf('BUILT %s\n', out);
end

% ===========================================================================
function add_vlog(mdl, vsName, varName, nodeBlk, nodeKind, nodeIdx)
if nargin < 6, nodeKind = 'LConn'; nodeIdx = 1; end
vs = [mdl '/' vsName];
p2 = [mdl '/PS2S_' vsName];
tw = [mdl '/log_' vsName];
add_block('fl_lib/Electrical/Electrical Sensors/Voltage Sensor', vs);
add_block('nesl_utility/PS-Simulink Converter', p2);
add_block('simulink/Sinks/To Workspace', tw, 'VariableName', varName, 'SaveFormat', 'Timeseries');
% negative terminal (LConn1) to reference; positive terminal (RConn2) to node
add_line(mdl, PH(vs, 'LConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH(vs, 'RConn', 2), PH(nodeBlk, nodeKind, nodeIdx), 'autorouting', 'on');
add_line(mdl, PH(vs, 'RConn', 1), PH(p2, 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH(p2, 'Outport', 1), PH(tw, 'Inport', 1), 'autorouting', 'on');
end

function h = PH(blk, kind, idx)
p = get_param(blk, 'PortHandles');
if nargin < 3, idx = 1; end
arr = p.(kind);
h = arr(idx);
end
