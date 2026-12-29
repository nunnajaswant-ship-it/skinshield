function build_poc_i2c_model
% Builds SkinShield_POC_I2C.slx: RC model of the POC I2C line
% (3.3 V -> 4.7 kOhm external pull-up -> line node -> 150 pF -> GND).
% 150 pF = breadboard jumpers + MAX30100 module + pin capacitance budget.
% Used to measure the 30-70 % rise time against the 100 kHz Standard-mode limit (1 us).
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
mdl = 'SkinShield_POC_I2C';
if bdIsLoaded(mdl), close_system(mdl, 0); end
f = fullfile(root, [mdl '.slx']);
if exist(f, 'file'), delete(f); end
new_system(mdl);
load_system('fl_lib'); load_system('nesl_utility');

V33 = 3.3; Rpu = 4700; Cbus = 150e-12;

add_block('fl_lib/Electrical/Electrical Sources/DC Voltage Source', [mdl '/V33'], 'v0', num2str(V33));
add_block('fl_lib/Electrical/Electrical Elements/Resistor', [mdl '/Rpu'], 'R', num2str(Rpu));
add_block('fl_lib/Electrical/Electrical Elements/Capacitor', [mdl '/Cbus'], 'c', num2str(Cbus));
add_block('fl_lib/Electrical/Electrical Elements/Electrical Reference', [mdl '/Ref']);
add_block('nesl_utility/Solver Configuration', [mdl '/Solver']);

add_line(mdl, PH([mdl '/V33'], 'RConn', 1), PH([mdl '/Rpu'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Rpu'], 'RConn', 1), PH([mdl '/Cbus'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Cbus'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/V33'], 'LConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');
add_line(mdl, PH([mdl '/Solver'], 'RConn', 1), PH([mdl '/Ref'], 'LConn', 1), 'autorouting', 'on');

% voltage probe across Cbus (bus line node -> GND)
add_block('fl_lib/Electrical/Electrical Sensors/Voltage Sensor', [mdl '/Vs']);
add_block('nesl_utility/PS-Simulink Converter', [mdl '/PS2S']);
add_block('simulink/Sinks/To Workspace', [mdl '/log_i2c'], 'VariableName', 'v_poc_i2c_log', 'SaveFormat', 'Timeseries');
hVs = get_param([mdl '/Vs'], 'PortHandles');
hP = get_param([mdl '/PS2S'], 'PortHandles');
hT = get_param([mdl '/log_i2c'], 'PortHandles');
hR = get_param([mdl '/Ref'], 'PortHandles');
hN = get_param([mdl '/Cbus'], 'PortHandles');
add_line(mdl, hVs.LConn(1), hR.LConn(1), 'autorouting', 'on');
add_line(mdl, hVs.RConn(2), hN.LConn(1), 'autorouting', 'on');
add_line(mdl, hVs.RConn(1), hP.LConn(1), 'autorouting', 'on');
add_line(mdl, hP.Outport(1), hT.Inport(1), 'autorouting', 'on');

set_param(mdl, 'StopTime', '5e-6');
set_param(mdl, 'MaxStep', '1e-8');
set_param(mdl, 'RelTol', '1e-5');

out = fullfile(root, [mdl '.slx']);
save_system(mdl, out);
fprintf('BUILT %s\n', out);
end

function h = PH(blk, kind, idx)
if nargin < 3, idx = 1; end
p = get_param(blk, 'PortHandles');
arr = p.(kind);
h = arr(idx);
end
