function run_all
% Runs all SkinShield IoT Simulink models, verifies the acceptance checks and
% writes results/results.json, results/summary.md and PNG figures.
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
addpath(here); addpath(root);
resdir = fullfile(root, 'results');
if ~exist(resdir, 'dir'), mkdir(resdir); end

checks = struct('id', {}, 'description', {}, 'value', {}, 'limit', {}, 'pass', {}, 'unit', {});

% Always rebuild the models from their scripts (reproducible).
build_power_ports_model;
build_i2c_bus_model;
build_hardware_circuit_model;
build_datapath_model;

%% ===================== 1) Hardware circuit =====================
so = sim('SkinShield_Hardware_Circuit', 'ReturnWorkspaceOutputs', 'on');
v5   = lastv(so, 'v_5v_src_log');
vbus = lastv(so, 'v_vbus_log');
v3   = lastv(so, 'v_3v3_log');
vsda = lastv(so, 'v_sda_log');
vscl = lastv(so, 'v_scl_log');
vsht = lastv(so, 'v_sht_vdd_log');
vmlx = lastv(so, 'v_mlx_vdd_log');
vtmp = lastv(so, 'v_tmp_vdd_log');
vmax = lastv(so, 'v_max_vdd_log');
I5 = (v5 - vbus) / 0.05;

Rloads = [3.3/0.0015, 3.3/0.0020, 3.3/0.0000035, 3.3/0.0006];
I3_load = vsht/Rloads(1) + vmlx/Rloads(2) + vtmp/Rloads(3) + vmax/Rloads(4);

checks(end+1) = mkcheck('HW-1', '5 V bus at Jetson input within USB 5 V +-5%', vbus, '4.75..5.25 V', vbus >= 4.75 && vbus <= 5.25, 'V');
checks(end+1) = mkcheck('HW-2', '3V3 breadboard rail within 3.3 V +-2%', v3, '3.234..3.366 V', v3 >= 3.234 && v3 <= 3.366, 'V');
checks(end+1) = mkcheck('HW-3a', 'SHT85 VDD pin within datasheet limit 2.15..5.5 V', vsht, '2.15..5.5 V', vsht >= 2.15 && vsht <= 5.5, 'V');
checks(end+1) = mkcheck('HW-3b', 'MLX90614 (3 V medical) VDD pin within 2.6..3.6 V', vmlx, '2.6..3.6 V', vmlx >= 2.6 && vmlx <= 3.6, 'V');
checks(end+1) = mkcheck('HW-3c', 'TMP117 VDD pin within 1.7..5.5 V', vtmp, '1.7..5.5 V', vtmp >= 1.7 && vtmp <= 5.5, 'V');
checks(end+1) = mkcheck('HW-3d', 'MAX30205 VDD pin within 2.7..3.3 V', vmax, '2.7..3.3 V', vmax >= 2.7 && vmax <= 3.3, 'V');
checks(end+1) = mkcheck('HW-4', 'I2C1 idle high level (SDA, SCL) >= 0.7 x VDD', min(vsda, vscl), '>= 2.31 V', min(vsda, vscl) >= 2.31, 'V');
checks(end+1) = mkcheck('HW-5', '5 V input current below 4 A adapter rating', I5, '<= 4 A', I5 <= 4, 'A');
checks(end+1) = mkcheck('HW-6', '3V3 header load current below 100 mA design budget', I3_load*1000, '<= 100 mA', I3_load*1000 <= 100, 'mA');

hw = struct('v5', v5, 'vbus', vbus, 'v33_rail', v3, 'v_sda_idle', vsda, 'v_scl_idle', vscl, ...
    'v_sht_vdd', vsht, 'v_mlx_vdd', vmlx, 'v_tmp_vdd', vtmp, 'v_max_vdd', vmax, ...
    'I_5V_A', I5, 'I_3V3_load_mA', I3_load*1000);

%% ===================== 2) Power ports (worst case) =====================
so2 = sim('SkinShield_PowerPorts', 'ReturnWorkspaceOutputs', 'on');
pp_src  = lastv(so2, 'v_src_log');
pp_pin1 = lastv(so2, 'v_pin1_log');
pp_sht  = lastv(so2, 'v_sht_log');
pp_mlx  = lastv(so2, 'v_mlx_log');
pp_tmp  = lastv(so2, 'v_tmp_log');
pp_max  = lastv(so2, 'v_max_log');
Ipp = (pp_src - pp_pin1) / 0.01;
vmin_pp = min([pp_sht, pp_mlx, pp_tmp, pp_max]);
drop_pp = 3.3 - vmin_pp;

checks(end+1) = mkcheck('PP-1', 'Worst-case 3V3 rail current (incl. both pull-ups low) < 100 mA', Ipp*1000, '<= 100 mA', Ipp*1000 <= 100, 'mA');
checks(end+1) = mkcheck('PP-2', 'All sensor port voltages within 3.3 V +-2% in worst case', vmin_pp, '>= 3.234 V', vmin_pp >= 3.234, 'V');
checks(end+1) = mkcheck('PP-3', 'Worst-case port voltage drop below 33 mV', drop_pp*1000, '<= 33 mV', drop_pp*1000 <= 33, 'mV');

pp = struct('v_src', pp_src, 'v_pin1', pp_pin1, 'v_sht', pp_sht, 'v_mlx', pp_mlx, 'v_tmp', pp_tmp, ...
    'v_max', pp_max, 'I_total_mA', Ipp*1000, 'worst_drop_mV', drop_pp*1000);

%% ===================== 3) I2C bus rise time =====================
so3 = sim('SkinShield_I2C_Bus', 'ReturnWorkspaceOutputs', 'on');
ts = so3.get('v_i2c_log');
ti = ts.Time;
yi = ts.Data;
vhi = yi(end);
t30 = crossing_time(ti, yi, 0.30 * vhi);
t70 = crossing_time(ti, yi, 0.70 * vhi);
tr = t70 - t30;
tr_formula = 0.8473 * 4700 * 200e-12;

checks(end+1) = mkcheck('I2C-1', 'I2C 30-70% rise time within 100 kHz Standard-mode limit (1 us)', tr*1e6, '<= 1.0 us', tr <= 1e-6, 'us');
checks(end+1) = mkcheck('I2C-2', 'I2C line settles to 3.3 V +-2%', vhi, '3.234..3.366 V', vhi >= 3.234 && vhi <= 3.366, 'V');
checks(end+1) = mkcheck('I2C-3', 'Simulated rise time matches 0.8473*R*C formula within 5%', abs(tr - tr_formula)/tr_formula*100, '<= 5 %', abs(tr - tr_formula)/tr_formula <= 0.05, '%');

i2c = struct('rise_time_us', tr*1e6, 'rise_time_formula_us', tr_formula*1e6, 'v_final', vhi);

%% ===================== 4) Data path =====================
base  = [26 55 33.2 32.8 32.7 36.8 5.4 5.1 76 98 48 52];
cellv = [26 60 36.6 33.4 32.8 38.2 6.9 5.3 108 96 62 50];
tgrid = (0:0.01:30)';
W = scen_weight(tgrid);
M = base + W * (cellv - base);
truth_ts = timeseries(M, tgrid);
assignin('base', 'truth_ts', truth_ts);

so4 = sim('SkinShield_DataPath', 'ReturnWorkspaceOutputs', 'on');
pk = so4.get('packet_log');
sl = so4.get('status_log');
Tpk = pk.Time;
P = as_time_matrix(pk);
ST = as_time_matrix(sl);
sel = find(abs(Tpk - round(Tpk)) < 1e-6);
Tsel = round(Tpk(sel));
Tsel = Tsel(:);
P = P(sel, :);
ST = ST(sel, :);
[Tsel, iu] = unique(Tsel);
P = P(iu, :);
ST = ST(iu, :);

truthP = zeros(numel(Tsel), 16);
for k = 1:numel(Tsel)
    truthP(k, :) = truth_to_packet(base + scen_weight(Tsel(k)) * (cellv - base));
end
err = P - truthP;
win = (Tsel >= 4 & Tsel <= 9) | (Tsel >= 21 & Tsel <= 29);
maxerr = max(abs(err(win, :)), [], 1);

fnames = {'roomT_C','roomRH_pct','bodyT_C','lesionT_C','perilesionalT_C','contralateralT_C', ...
    'delta_perilesional_C','delta_contralateral_C','pH_lesion','pH_reference','delta_pH', ...
    'heart_rate_bpm','SpO2_pct','hydration_lesion_au','hydration_reference_au','hydration_delta_au'};
units = {'C','%','C','C','C','C','C','C','','','','bpm','%','a.u.','a.u.','a.u.'};
tol = [0.5 2.5 0.3 0.5 0.5 0.5 1.0 1.0 0.05 0.05 0.10 4 2 4 4 8];

checks(end+1) = mkcheck('DP-0', 'Packets logged at every integer second 0..30 s (31 packets)', numel(Tsel), '31 packets', numel(Tsel) == 31 && min(Tsel) == 0 && max(Tsel) == 30, 'pkts');

for j = 1:numel(fnames)
    checks(end+1) = mkcheck(sprintf('DP-%02d', j), ['max |error|: ' fnames{j} ' (stable windows)'], ...
        maxerr(j), ['<= ' num2str(tol(j))], maxerr(j) <= tol(j), units{j});
end

% status flags
idxLate = Tsel >= 2;
okLate = all(ST(idxLate, 1) == 1);
checks(end+1) = mkcheck('DP-S1', 'All packets valid (allOk=1) from t>=2 s (all channels captured)', double(okLate), '1', okLate, '');
checks(end+1) = mkcheck('DP-S2', 'Validator reports invalid before manual channels are captured (t=0)', ST(1, 1), '0', ST(1, 1) == 0, '');

% delta fields exactly propagated
d1 = max(abs(P(:,7) - (P(:,4) - P(:,5))));
d2 = max(abs(P(:,8) - (P(:,4) - P(:,6))));
d3 = max(abs(P(:,11) - (P(:,9) - P(:,10))));
d4 = max(abs(P(:,16) - (P(:,14) - P(:,15))));
dmax = max([d1 d2 d3 d4]);
checks(end+1) = mkcheck('DP-D1', 'Delta fields equal parent field differences (exact propagation)', dmax, '<= 1e-9', dmax <= 1e-9, '');

i29 = find(Tsel == 29, 1);
i05 = find(Tsel == 5, 1);
dp = struct('Tsel', Tsel, 'packet_t29', P(i29, :), 'packet_t05', P(i05, :), ...
    'max_abs_err', maxerr, 'field_names', {fnames}, 'tolerances', tol, ...
    'status_allOk', ST(:, 1).');

%% ===================== protocol budget =====================
prot = struct();
prot.i2c_clk_hz = 100000;
bytes_cycle = 10 + 3*6;
prot.i2c_bytes_per_cycle = bytes_cycle;
prot.i2c_cycle_ms = bytes_cycle * 9 / prot.i2c_clk_hz * 1000;
prot.i2c_bytes_with_optional = bytes_cycle + 2*5;
prot.i2c_cycle_opt_ms = prot.i2c_bytes_with_optional * 9 / prot.i2c_clk_hz * 1000;
prot.i2c_util_pct = prot.i2c_cycle_ms / 1000 * 100;
prot.sht85_conversion_ms = 15;
prot.uart_baud = 9600;
prot.uart_line_bytes = 15;
prot.uart_frame_ms = prot.uart_line_bytes * 10 / prot.uart_baud * 1000;
prot.uart_rate_hz = 2;
prot.uart_max_wait_ms = 500;
prot.ble_conn_interval_ms = 30;
prot.worst_packet_latency_ms = prot.sht85_conversion_ms + prot.i2c_cycle_ms + max(prot.uart_max_wait_ms + prot.uart_frame_ms, prot.ble_conn_interval_ms);

checks(end+1) = mkcheck('PB-1', 'I2C bus utilisation below 5 % of the 1 s cycle', prot.i2c_util_pct, '<= 5 %', prot.i2c_util_pct <= 5, '%');
checks(end+1) = mkcheck('PB-2', 'Worst-case packet latency below 1 s cycle', prot.worst_packet_latency_ms, '<= 1000 ms', prot.worst_packet_latency_ms <= 1000, 'ms');

%% ===================== figures =====================
try
    fig1 = figure('Visible', 'off');
    subplot(1,2,1);
    bar([v5 vbus]); set(gca, 'XTickLabel', {'5V source','Jetson VBUS'}); ylim([4.5 5.2]); grid on;
    title('5 V input');
    subplot(1,2,2);
    bar([v3 vsht vmlx vtmp vmax]); set(gca, 'XTickLabel', {'3V3 rail','SHT85','MLX90614','TMP117','MAX30205'}); ylim([3.2 3.35]); grid on;
    title('3.3 V rail and sensor VDD pins');
    print(fig1, fullfile(resdir, 'fig_hw_voltages.png'), '-dpng', '-r120'); close(fig1);

    fig2 = figure('Visible', 'off');
    plot(ti*1e6, yi, 'b-', 'LineWidth', 1.2); hold on;
    plot([t30 t70]*1e6, [0.30 0.70]*vhi, 'ro', 'MarkerSize', 7, 'MarkerFaceColor', 'r');
    grid on; xlabel('time (us)'); ylabel('voltage (V)');
    title(sprintf('I2C pull-up rise: t_{30-70} = %.3f us (limit 1.0 us)', tr*1e6));
    print(fig2, fullfile(resdir, 'fig_i2c_rise.png'), '-dpng', '-r120'); close(fig2);

    fig3 = figure('Visible', 'off');
    subplot(2,2,1); plot(tgrid, M(:,1), 'k-', 'LineWidth', 1.0); hold on; plot(Tsel, P(:,1), 'r.', 'MarkerSize', 8);
    grid on; title('Room temperature (C)'); xlabel('t (s)');
    subplot(2,2,2); plot(tgrid, M(:,2), 'k-'); hold on; plot(Tsel, P(:,2), 'r.', 'MarkerSize', 8);
    grid on; title('Relative humidity (%)'); xlabel('t (s)');
    subplot(2,2,3); plot(tgrid, M(:,4), 'r-', tgrid, M(:,5), 'b-', tgrid, M(:,6), 'g-'); hold on;
    plot(Tsel, P(:,4), 'ro', Tsel, P(:,5), 'bo', Tsel, P(:,6), 'go', 'MarkerSize', 5);
    grid on; title('Skin T: lesion(red) peri(blue) contra(green)'); xlabel('t (s)');
    subplot(2,2,4); plot(tgrid, M(:,6), 'k-'); hold on; plot(Tsel, P(:,3), 'r.', 'MarkerSize', 8);
    grid on; title('Body temperature (Exergen manual entries)'); xlabel('t (s)');
    print(fig3, fullfile(resdir, 'fig_datapath_temps.png'), '-dpng', '-r120'); close(fig3);

    fig4 = figure('Visible', 'off');
    subplot(2,2,1); plot(tgrid, M(:,7), 'r-', tgrid, M(:,8), 'b-'); hold on; plot(Tsel, P(:,9), 'ro', Tsel, P(:,10), 'bo', 'MarkerSize', 5);
    grid on; title('pH lesion(red) / reference(blue)'); xlabel('t (s)');
    subplot(2,2,2); plot(tgrid, M(:,9), 'k-'); hold on; plot(Tsel, P(:,12), 'r.', 'MarkerSize', 8);
    grid on; title('Heart rate (bpm)'); xlabel('t (s)');
    subplot(2,2,3); plot(tgrid, M(:,10), 'k-'); hold on; plot(Tsel, P(:,13), 'r.', 'MarkerSize', 8);
    grid on; title('SpO2 (%)'); xlabel('t (s)');
    subplot(2,2,4); plot(tgrid, M(:,11), 'r-', tgrid, M(:,12), 'b-'); hold on; plot(Tsel, P(:,14), 'ro', Tsel, P(:,15), 'bo', 'MarkerSize', 5);
    grid on; title('Hydration optional a.u. lesion(red) / ref(blue)'); xlabel('t (s)');
    print(fig4, fullfile(resdir, 'fig_datapath_vitals.png'), '-dpng', '-r120'); close(fig4);
catch ME
    fprintf('figure warning: %s\n', ME.message);
end

%% ===================== results.json + summary.md =====================
npass = sum([checks.pass]);
n = numel(checks);

res = struct();
res.generated = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm:ss'));
res.matlab_version = version;
res.computer = getenv('COMPUTERNAME');
res.models = {'SkinShield_Hardware_Circuit','SkinShield_PowerPorts','SkinShield_I2C_Bus','SkinShield_DataPath'};
res.hardware_circuit = hw;
res.power_ports = pp;
res.i2c_bus = i2c;
res.datapath = dp;
res.protocol_budget = prot;
res.summary = struct('n_checks', n, 'n_pass', npass, 'all_pass', npass == n);
res.checks = checks;

fid = fopen(fullfile(resdir, 'results.json'), 'w');
try
    fwrite(fid, jsonencode(res, 'PrettyPrint', true), 'char');
finally
    fclose(fid);
end

% summary.md
fid = fopen(fullfile(resdir, 'summary.md'), 'w');
fprintf(fid, '# SkinShield IoT Simulink run summary\n\n');
fprintf(fid, 'Generated: %s | MATLAB %s | host %s\n\n', res.generated, res.matlab_version, res.computer);
fprintf(fid, 'Checks passed: **%d / %d**\n\n', npass, n);
fprintf(fid, '## Hardware circuit (DC operating point)\n\n');
fprintf(fid, '- 5 V source %.3f V -> Jetson VBUS %.3f V (%.3f A cable current)\n', v5, vbus, I5);
fprintf(fid, '- 3.3 V breadboard rail %.4f V; 3V3 load %.3f mA\n', v3, I3_load*1000);
fprintf(fid, '- Sensor VDD pins: SHT85 %.4f V, MLX90614 %.4f V, TMP117 %.4f V, MAX30205 %.4f V\n', vsht, vmlx, vtmp, vmax);
fprintf(fid, '- I2C1 idle high: SDA %.4f V, SCL %.4f V\n', vsda, vscl);
fprintf(fid, '- Worst-case rail current %.3f mA (with both pull-ups low)\n\n', Ipp*1000);
fprintf(fid, '## I2C bus rise time\n\n- t30-70 = %.3f us (formula %.3f us, limit 1.0 us)\n\n', tr*1e6, tr_formula*1e6);
fprintf(fid, '## Data path (baseline -> cellulitis at t=10..15 s)\n\n');
fprintf(fid, '- Packets at t=5 s: %s\n', mat2str(round(P(i05,:), 3)));
fprintf(fid, '- Packets at t=29 s: %s\n', mat2str(round(P(i29,:), 3)));
fprintf(fid, '- Worst-case packet latency budget %.1f ms\n\n', prot.worst_packet_latency_ms);
fprintf(fid, '## Checks\n\n| id | pass | value | limit | description |\n|---|---|---|---|---|\n');
for i = 1:n
    c = checks(i);
    fprintf(fid, '| %s | %d | %.4g | %s | %s |\n', c.id, c.pass, c.value, c.limit, c.description);
end
fclose(fid);

if npass == n
    fprintf('RUN_ALL_OK %d/%d checks passed\n', npass, n);
else
    bad = {checks(~[checks.pass]).id};
    error('RUN_ALL_FAILED %d/%d checks passed; failed: %s', npass, n, strjoin(bad, ','));
end
end

% ===========================================================================
function c = mkcheck(id, desc, value, limit, pass, unit)
c = struct('id', id, 'description', desc, 'value', value, 'limit', limit, 'pass', logical(pass), 'unit', unit);
end

function v = lastv(so, name)
ts = so.get(name);
d = ts.Data;
v = d(end);
end

function w = scen_weight(t)
w = zeros(size(t));
m = (t > 10) & (t < 15);
w(m) = 0.5 - 0.5 * cos(pi * (t(m) - 10) / 5);
w(t >= 15) = 1;
end

function X = as_time_matrix(ts)
X = ts.Data;
if ndims(X) == 3, X = squeeze(X); end
if size(X, 1) ~= numel(ts.Time) && size(X, 2) == numel(ts.Time), X = X.'; end
end

function tc = crossing_time(t, y, level)
i = find(y >= level, 1, 'first');
if isempty(i), tc = NaN; return; end
if i == 1, tc = t(1); return; end
y1 = y(i-1); y2 = y(i); t1 = t(i-1); t2 = t(i);
if y2 == y1, tc = t2; return; end
tc = t1 + (level - y1) * (t2 - t1) / (y2 - y1);
end


function p = truth_to_packet(tv)
p = [tv(1) tv(2) tv(6) tv(3) tv(4) tv(5) (tv(3)-tv(4)) (tv(3)-tv(5)) tv(7) tv(8) (tv(7)-tv(8)) tv(9) tv(10) tv(11) tv(12) (tv(11)-tv(12))];
end

