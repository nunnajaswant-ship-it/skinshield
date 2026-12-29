function snap_poc_model
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
addpath(root);
load_system(fullfile(root, 'SkinShield_POC_Circuit.slx'));
f = fullfile(root, 'results', 'model_poc_circuit.png');
try
    print('-sSkinShield_POC_Circuit', '-dpng', '-r110', f);
    fprintf('SNAP_OK %s\n', f);
catch ME
    fprintf('snap err: %s\n', ME.message);
end
fprintf('DONE\n');
end
