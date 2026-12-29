function run_all_poc
% Runs all SkinShield POC v1 Simulink models, verifies the checks and writes
% results/results.json, results/summary.md and PNG figures.
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
addpath(here); addpath(root);
resdir = fullfile(root, 'results');
if ~exist(resdir, 'dir'), mkdir(resdir); end

checks = struct('id', {}, 'description', {}, 'value', {}, 'limit', {}, 'pass', {}, 'unit', {});

% Always rebuild the models from their scripts (reproducible).
build_poc_i2c_model;
build_poc_circuit_model;
build_poc_datapath_model;

%% ===================== 1) POC circuit (Simscape DC) =====================
so = sim('SkinShield_POC_Circuit', 'ReturnWorkspaceOutputs', 'on');
v3v3   = lastv(so, 'v_poc_3v3_log');
vbbgnd = lastv(so, 'v_poc_bbgnd_log');
vdht   = lastv(so, 'v_poc_dht_log');
vmax   = lastv(so, 'v_poc_max_log');
vds    = lastv(so, 'v_poc_ds_log');
vsda   = lastv(so, 'v_poc_sda_log');
vscl   = lastv(so, 'v_poc_scl_log');
vdq    = lastv(so, 'v_poc_dq_log');
vdhta  = lastv(so, 'v_poc_dhta_log');

I33 = (3.3 - v3v3) / 0.05;              % A, Jetson pin 1 3V3 header (0.05 ohm model)
I_dht = vdht / 1320;                    % DHT11 load (2.5 mA at 3.3 V)
I_max = vmax / 660;                     % MAX30100 module average (5.0 mA at 3.3 V)
I_ds  = vds  / 2200;                    % DS18B20 load (1.5 mA at 3.3 V)
I_pull_sda = (v3v3 - vsda) / 4700;
I_pull_scl = (v3v3 - vscl) / 4700;
I_pull_dq  = (v3v3 - vdq)  / 4700;
I_pull_dht = (v3v3 - vdhta) / 10000;
I_pull = I_pull_sda + I_pull_scl + I_pull_dq + I_pull_dht;
I_pulse = 0.050;                        % 50 mA MAX30100 LED pulse (worst case)
R_loop = 0.05 + 0.05;                   % pin 1 source + pin 6 return model
droop_pulse = I_pulse * R_loop * 1000;  % mV extra drop during a 50 mA LED pulse
I_sink_i2c = v3v3 / 4700 * 1000;        % mA sink when an I2C line is driven low

checks(end+1) = mkcheck('HW-1', '3V3 rail V3V3 (Jetson pin 1) within 3.3 V +-2%', v3v3, '3.234..3.366 V', v3v3 >= 3.234 && v3v3 <= 3.366, 'V');
checks(end+1) = mkcheck('HW-2', '3V3 rail total current from Jetson pin 1 below 50 mA design budget', I33*1000, '<= 50 mA', I33*1000 <= 50, 'mA');
checks(end+1) = mkcheck('HW-3', 'DHT11 VDD pin within supply spec 3.0..5.5 V', vdht, '3.0..5.5 V', vdht >= 3.0 && vdht <= 5.5, 'V');
checks(end+1) = mkcheck('HW-4', 'MAX30100 module VIN within 3.3 V +-5% (module spec 3..5 V)', vmax, '3.135..3.465 V', vmax >= 3.135 && vmax <= 3.465, 'V');
checks(end+1) = mkcheck('HW-5', 'DS18B20 VDD pin within supply spec 3.0..5.5 V', vds, '3.0..5.5 V', vds >= 3.0 && vds <= 5.5, 'V');
checks(end+1) = mkcheck('HW-6', 'I2C SDA idle high >= 0.7 x 3.3 V (Jetson VIH; worst-case module 1.8 V pull-up)', vsda, '>= 2.31 V', vsda >= 2.31, 'V');
checks(end+1) = mkcheck('HW-7', 'I2C SCL idle high >= 2.31 V (Jetson VIH)', vscl, '>= 2.31 V', vscl >= 2.31, 'V');
checks(end+1) = mkcheck('HW-8', 'DHT11 DATA idle high >= 2.31 V (Jetson pin 7 VIH)', vdhta, '>= 2.31 V', vdhta >= 2.31, 'V');
checks(end+1) = mkcheck('HW-9', 'DS18B20 DQ idle high >= 2.31 V (Jetson pin 11 VIH)', vdq, '>= 2.31 V', vdq >= 2.31, 'V');
checks(end+1) = mkcheck('HW-10', 'Breadboard GND rail shift (pin 6 return 0.05 ohm) below 5 mV', vbbgnd*1000, '<= 5 mV', vbbgnd*1000 <= 5, 'mV');
checks(end+1) = mkcheck('HW-11', '3V3 droop during a 50 mA MAX30100 LED pulse (50 mA x 0.10 ohm) below 20 mV', droop_pulse, '<= 20 mV', droop_pulse <= 20, 'mV');
checks(end+1) = mkcheck('HW-12', 'MAX30100 module VIN average current within 10 mA budget', I_max*1000, '<= 10 mA', I_max*1000 <= 10, 'mA');
checks(end+1) = mkcheck('HW-13', 'DHT11 supply current below 2.5 mA max', I_dht*1000, '<= 2.5 mA', I_dht*1000 <= 2.5, 'mA');
checks(end+1) = mkcheck('HW-14', 'DS18B20 supply current below 1.5 mA max', I_ds*1000, '<= 1.5 mA', I_ds*1000 <= 1.5, 'mA');
checks(end+1) = mkcheck('HW-15', 'I2C pull-up low sink current (V3V3 / 4.7 k) below 3 mA Standard-mode IOL', I_sink_i2c, '<= 3 mA', I_sink_i2c <= 3, 'mA');

hw = struct('v_3v3', v3v3, 'v_bbgnd_mV', vbbgnd*1000, 'v_dht_vdd', vdht, 'v_max_vin', vmax, 'v_ds_vdd', vds, ...
    'v_sda_idle', vsda, 'v_scl_idle', vscl, 'v_dq_idle', vdq, 'v_dht_data_idle', vdhta, ...
    'I_3v3_mA', I33*1000, 'I_dht_mA', I_dht*1000, 'I_max_mA', I_max*1000, 'I_ds_mA', I_ds*1000, ...
    'I_pull_total_mA', I_pull*1000, 'I_pull_sda_mA', I_pull_sda*1000, 'I_pull_scl_mA', I_pull_scl*1000, ...
    'droop_50mA_pulse_mV', droop_pulse, 'I_i2c_sink_mA', I_sink_i2c);

%% ===================== 2) I2C bus rise time ============================
so3 = sim('SkinShield_POC_I2C', 'ReturnWorkspaceOutputs', 'on');
ts = so3.get('v_poc_i2c_log');
ti = ts.Time;
yi = ts.Data;
vhi = yi(end);
t30 = crossing_time(ti, yi, 0.30 * vhi);
t70 = crossing_time(ti, yi, 0.70 * vhi);
tr = t70 - t30;
tr_formula = 0.8473 * 4700 * 150e-12;

checks(end+1) = mkcheck('I2C-1', 'I2C 30-70% rise time within 100 kHz Standard-mode limit (1 us)', tr*1e6, '<= 1.0 us', tr <= 1e-6, 'us');
checks(end+1) = mkcheck('I2C-2', 'I2C line settles to 3.3 V +-2%', vhi, '3.234..3.366 V', vhi >= 3.234 && vhi <= 3.366, 'V');
checks(end+1) = mkcheck('I2C-3', 'Simulated rise time matches 0.8473*R*C formula (4.7 k, 150 pF) within 5%', abs(tr - tr_formula)/tr_formula*100, '<= 5 %', abs(tr - tr_formula)/tr_formula <= 0.05, '%');
checks(end+1) = mkcheck('I2C-4', 'Rise time margin: below 0.8 us (20 % margin to the 1.0 us limit)', tr*1e6, '<= 0.8 us', tr <= 0.8e-6, 'us');

i2c = struct('rise_time_us', tr*1e6, 'rise_time_formula_us', tr_formula*1e6, 'v_final', vhi, 'r_pull_ohm', 4700, 'c_bus_pF', 150);

%% ===================== 3) Data path (POC packet) =======================
base  = [26 55 33.2 32.8 32.7 36.8 5.4 5.1 76 98 48 52];
cellv = [26 60 36.6 33.4 32.8 38.2 6.9 5.3 108 96 62 50];
tgrid = (0:0.01:30)';
W = scen_weight(tgrid);
M = base + W * (cellv - base);
truth_ts = timeseries(M, tgrid);
assignin('base', 'truth_ts', truth_ts);

so4 = sim('SkinShield_POC_DataPath', 'ReturnWorkspaceOutputs', 'on');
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

truthP = zeros(numel(Tsel), 10);
for k = 1:numel(Tsel)
    truthP(k, :) = truth_to_pkt(base + scen_weight(Tsel(k)) * (cellv - base));
end
err = P - truthP;
win = (Tsel >= 4 & Tsel <= 9) | (Tsel >= 21 & Tsel <= 29);
maxerr = max(abs(err(win, :)), [], 1);

fnames = {'roomT_C','roomRH_pct','bodyT_C','lesionT_C','perilesionalT_C','contralateralT_C', ...
    'delta_perilesional_C','delta_contralateral_C','heart_rate_bpm','SpO2_pct'};
units = {'C','%','C','C','C','C','C','C','bpm','%'};
tol = [1.5 3.0 0.3 0.5 0.5 0.5 0.8 0.8 3 2];

checks(end+1) = mkcheck('DP-0', 'POC packets logged at every integer second 0..30 s (31 packets)', numel(Tsel), '31 packets', numel(Tsel) == 31 && min(Tsel) == 0 && max(Tsel) == 30, 'pkts');

for j = 1:numel(fnames)
    checks(end+1) = mkcheck(sprintf('DP-%02d', j), ['max |error|: ' fnames{j} ' (stable windows)'], ...
        maxerr(j), ['<= ' num2str(tol(j))], maxerr(j) <= tol(j), units{j});
end

idxLate = Tsel >= 2;
okLate = all(ST(idxLate, 1) == 1);
checks(end+1) = mkcheck('DP-S1', 'All packets valid (allOk=1) from t>=2 s (body temp captured, pulse finger on)', double(okLate), '1', okLate, '');
checks(end+1) = mkcheck('DP-S2', 'Validator reports invalid before manual body temperature is captured (t=0)', ST(1, 1), '0', ST(1, 1) == 0, '');

d1 = max(abs(P(:,7) - (P(:,4) - P(:,5))));
d2 = max(abs(P(:,8) - (P(:,4) - P(:,6))));
dmax = max([d1 d2]);
checks(end+1) = mkcheck('DP-D1', 'Delta fields equal parent field differences (exact propagation)', dmax, '<= 1e-9', dmax <= 1e-9, '');

i29 = find(Tsel == 29, 1);
i05 = find(Tsel == 5, 1);
dp = struct('Tsel', Tsel, 'packet_t29', P(i29, :), 'packet_t05', P(i05, :), ...
    'max_abs_err', maxerr, 'field_names', {fnames}, 'tolerances', tol, ...
    'status_allOk', ST(:, 1).');

%% ===================== protocol budget ===================================
prot = struct();
prot.i2c_clk_hz = 100000;
prot.max30100_sps = 100;
prot.max30100_fifo_depth = 16;
prot.max30100_poll_hz = 10;
prot.max30100_bytes_per_s = 100 * 4 + 10 * 2;              % 400 data + 20 register-pointer bytes
prot.i2c_util_pct = prot.max30100_bytes_per_s * 9 / prot.i2c_clk_hz * 100;
prot.ds18b20_conv_ms = 750;
prot.dht11_read_ms = 25;
prot.max30100_fifo_read_ms = 2;
prot.cycle_ms = prot.ds18b20_conv_ms + prot.dht11_read_ms + prot.max30100_fifo_read_ms;

checks(end+1) = mkcheck('PB-1', 'I2C bus utilisation for MAX30100 FIFO streaming (100 sps, poll 10 Hz) below 10 %', prot.i2c_util_pct, '<= 10 %', prot.i2c_util_pct <= 10, '%');
checks(end+1) = mkcheck('PB-2', '1 s cycle: DS18B20 750 ms + DHT11 read 25 ms + I2C FIFO read 2 ms fits in 1000 ms', prot.cycle_ms, '<= 1000 ms', prot.cycle_ms <= 1000, 'ms');

%% ===================== figures ===========================================
try
    fig1 = figure('Visible', 'off');
    subplot(1,2,1);
    bar([v3v3 vdht vmax vds]);
    set(gca, 'XTickLabel', {'V3V3 rail','DHT11 VDD','MAX30100 VIN','DS18B20 VDD'}, 'XTickLabelRotation', 15);
    ylim([3.2 3.35]); grid on; title('Supply pins (V)');
    subplot(1,2,2);
    bar([vsda vscl vdhta vdq]); hold on;
    plot([0.5 4.5], [2.31 2.31], 'r--');
    set(gca, 'XTickLabel', {'SDA','SCL','DHT DATA','DQ'}, 'XTickLabelRotation', 15);
    ylim([2.0 3.5]); grid on; title('Idle high levels (V), red = 2.31 V VIH');
    print(fig1, fullfile(resdir, 'fig_poc_hw.png'), '-dpng', '-r120'); close(fig1);

    fig2 = figure('Visible', 'off');
    plot(ti*1e6, yi, 'b-', 'LineWidth', 1.2); hold on;
    plot([t30 t70]*1e6, [0.30 0.70]*vhi, 'ro', 'MarkerSize', 7, 'MarkerFaceColor', 'r');
    grid on; xlabel('time (us)'); ylabel('voltage (V)');
    title(sprintf('POC I2C pull-up rise (4.7 k, 150 pF): t_{30-70} = %.3f us (limit 1.0 us)', tr*1e6));
    print(fig2, fullfile(resdir, 'fig_poc_i2c.png'), '-dpng', '-r120'); close(fig2);

    fig3 = figure('Visible', 'off');
    subplot(2,2,1); plot(tgrid, M(:,1), 'k-', 'LineWidth', 1.0); hold on; plot(Tsel, P(:,1), 'r.', 'MarkerSize', 8);
    grid on; title('Room temperature (C, DHT11)'); xlabel('t (s)');
    subplot(2,2,2); plot(tgrid, M(:,2), 'k-'); hold on; plot(Tsel, P(:,2), 'r.', 'MarkerSize', 8);
    grid on; title('Relative humidity (%, DHT11)'); xlabel('t (s)');
    subplot(2,2,3); plot(tgrid, M(:,3), 'r-', tgrid, M(:,4), 'b-', tgrid, M(:,5), 'g-'); hold on;
    plot(Tsel, P(:,4), 'ro', Tsel, P(:,5), 'bo', Tsel, P(:,6), 'go', 'MarkerSize', 5);
    grid on; title('Skin T (DS18B20): lesion(red) peri(blue) contra(green)'); xlabel('t (s)');
    subplot(2,2,4); plot(tgrid, M(:,6), 'k-'); hold on; plot(Tsel, P(:,3), 'r.', 'MarkerSize', 8);
    grid on; title('Body temperature (manual entries, C)'); xlabel('t (s)');
    print(fig3, fullfile(resdir, 'fig_poc_datapath_temps.png'), '-dpng', '-r120'); close(fig3);

    fig4 = figure('Visible', 'off');
    subplot(1,2,1); plot(tgrid, M(:,9), 'k-'); hold on; plot(Tsel, P(:,9), 'r.', 'MarkerSize', 8);
    grid on; title('Heart rate (bpm, MAX30100 + Jetson)'); xlabel('t (s)');
    subplot(1,2,2); plot(tgrid, M(:,10), 'k-'); hold on; plot(Tsel, P(:,10), 'r.', 'MarkerSize', 8);
    grid on; title('SpO2 (%, MAX30100 + Jetson)'); xlabel('t (s)');
    print(fig4, fullfile(resdir, 'fig_poc_datapath_vitals.png'), '-dpng', '-r120'); close(fig4);
catch ME
    fprintf('figure warning: %s\n', ME.message);
end

%% ===================== results.json + summary.md ========================
npass = sum([checks.pass]);
n = numel(checks);

res = struct();
res.generated = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm:ss'));
res.matlab_version = version;
res.computer = getenv('COMPUTERNAME');
res.models = {'SkinShield_POC_Circuit','SkinShield_POC_I2C','SkinShield_POC_DataPath'};
res.circuit = hw;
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

fid = fopen(fullfile(resdir, 'summary.md'), 'w');
fprintf(fid, '# SkinShield POC v1 Simulink run summary (bench POC on Jetson Nano)\n\n');
fprintf(fid, 'Generated: %s | MATLAB %s | host %s\n\n', res.generated, res.matlab_version, res.computer);
fprintf(fid, 'Checks passed: **%d / %d**\n\n', npass, n);
fprintf(fid, '## POC circuit (Simscape DC: 3V3 from Jetson pin 1, GND pin 6)\n\n');
fprintf(fid, '- 3V3 rail V3V3: %.4f V, total current %.3f mA (design budget 50 mA)\n', v3v3, I33*1000);
fprintf(fid, '- DHT11 VDD pin %.4f V, %.3f mA; MAX30100 VIN pin %.4f V, %.3f mA avg; DS18B20 VDD pin %.4f V, %.3f mA\n', vdht, I_dht*1000, vmax, I_max*1000, vds, I_ds*1000);
fprintf(fid, '- Idle highs: SDA %.4f V, SCL %.4f V, DHT_DATA %.4f V, DQ %.4f V (Jetson VIH = 2.31 V)\n', vsda, vscl, vdhta, vdq);
fprintf(fid, '- Pull-up currents: SDA %.3f mA + SCL %.3f mA + DQ %.4f mA + DHT %.4f mA = %.3f mA\n', I_pull_sda*1000, I_pull_scl*1000, I_pull_dq*1000, I_pull_dht*1000, I_pull*1000);
fprintf(fid, '- Breadboard GND rail shift %.4f mV; 50 mA LED pulse droop %.2f mV; I2C sink when low %.3f mA\n\n', vbbgnd*1000, droop_pulse, I_sink_i2c);
fprintf(fid, '## I2C bus rise time (4.7 k, 150 pF)\n\n- t30-70 = %.3f us (formula %.3f us, limit 1.0 us; 400 kHz Fast-mode 0.3 us not met -> run the bus at 100 kHz)\n\n', tr*1e6, tr_formula*1e6);
fprintf(fid, '## POC data path (baseline -> cellulitis at t=10..15 s)\n\n');
fprintf(fid, '- Packet at t=5 s: %s\n', mat2str(round(P(i05,:), 3)));
fprintf(fid, '- Packet at t=29 s: %s\n', mat2str(round(P(i29,:), 3)));
fprintf(fid, '- 1 s cycle budget %.0f ms; I2C utilisation %.2f %%\n\n', prot.cycle_ms, prot.i2c_util_pct);
fprintf(fid, '## Checks\n\n| id | pass | value | limit | description |\n|---|---|---|---|---|\n');
for i = 1:n
    c = checks(i);
    fprintf(fid, '| %s | %d | %.4g | %s | %s |\n', c.id, c.pass, c.value, c.limit, c.description);
end
fclose(fid);

if npass == n
    fprintf('RUN_ALL_POC_OK %d/%d checks passed\n', npass, n);
else
    bad = {checks(~[checks.pass]).id};
    error('RUN_ALL_POC_FAILED %d/%d checks passed; failed: %s', npass, n, strjoin(bad, ','));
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

function p = truth_to_pkt(tv)
p = [tv(1) tv(2) tv(6) tv(3) tv(4) tv(5) (tv(3)-tv(4)) (tv(3)-tv(5)) tv(9) tv(10)];
end
