function snap_model
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
addpath(root);
load_system(fullfile(root, 'SkinShield_Hardware_Circuit.slx'));
f = fullfile(root, 'results', 'model_hardware_circuit.png');
try
    print('-sSkinShield_Hardware_Circuit', '-dpng', '-r110', f);
    fprintf('SNAP_OK %s\n', f);
catch ME
    fprintf('snap err: %s\n', ME.message);
end
fprintf('DONE\n');
end

