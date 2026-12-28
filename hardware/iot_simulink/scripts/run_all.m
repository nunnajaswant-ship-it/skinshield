function run_all
% Runs all SkinShield IoT Simulink models, verifies the acceptance checks and
% writes results/results.json, results/summary.md and PNG figures. (v5 handheld)
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
addpath(here); addpath(root);
resdir = fullfile(root, 'results');
if ~exist(resdir, 'dir'), mkdir(resdir); end

checks = struct('id', {}, 'description', {}, 'value', {}, 'limit', {}, 'pass', {}, 'unit', {});

% Always rebuild the models from their scripts (reproducible).
build_i2c_bus_model;
build_hardware_circuit_model;
build_datapath_model;

%% ===================== 1) Hardware circuit (v5 handheld, single 19 V input)
so = sim('SkinShield_Hardware_Circuit', 'ReturnWorkspaceOutputs', 'on');
v19jack = lastv(so, 'v_19v_jack_log');
v19bus  = lastv(so, 'v_19v_bus_log');
vjet19  = lastv(so, 'v_jet19_log');
v5sys   = lastv(so, 'v_5v_sys_log');
vdisp   = lastv(so, 'v_disp_5v_log');
vsens   = lastv(so, 'v_3v3_sens_log');
vjet    = lastv(so, 'v_3v3_jetson_log');
vcam    = lastv(so, 'v_cam_3v3_log');
vsdaj   = lastv(so, 'v_sda_jet_log');
vsclj   = lastv(so, 'v_scl_jet_log');
vsdas   = lastv(so, 'v_sda_sens_log');
vscls   = lastv(so, 'v_scl_sens_log');
vsht    = lastv(so, 'v_sht_vdd_log');
vmlx    = lastv(so, 'v_mlx_vdd_log');
vph     = lastv(so, 'v_ph_vdd_log');
vspo2   = lastv(so, 'v_spo2_vdd_log');

I19    = (19.0 - v19jack) / 0.05;      % PS1 adapter lead 0.05 ohm
I5src  = (5.0 - v5sys) / 0.03;         % U3 5 V source current = total V5_SYS load
Ijet19 = vjet19 / 23.75;               % Jetson board load 0.8 A model
Idisp  = vdisp / 3.333333;             % display 1.5 A model
Iled   = (v5sys - 2.0) / 330;          % LED branch
Ijet3  = (3.3 - vjet) / 0.05;          % Jetson 40-pin pin1 3.3 V reference
Icam   = (3.3 - vcam) / 0.05;          % Jetson J20 camera connector 3.3 V
Rloads = [3.3/0.0015, 3.3/0.0020, 3.3/0.0050, 3.3/0.0150];   % SHT85, MLX90614, EZO-pH, MAX30102
I3_sens = vsht/Rloads(1) + vmlx/Rloads(2) + vph/Rloads(3) + vspo2/Rloads(4);   % A, four sensor boards
I3_rail = (v5sys - vsens) / 70.4;      % A, U1 pass resistor 70.4 ohm = total V3V3_SENS rail load
I3_wc = I3_rail + 2*(vsens/4700);      % worst case: both I2C lines held low
I_ldo_q = v5sys / 1000;                % A, U1 quiescent branch (Rq 1000)
P_ldo_pass = (v5sys - vsens) * I3_rail;   % W in the pass element
P_ldo = P_ldo_pass + v5sys * I_ldo_q;     % W total dissipated in U1 (pass + quiescent)

checks(end+1) = mkcheck('HW-1', '19 V jack V19_JACK within 9-20 V DC input spec', v19jack, '9..20 V', v19jack >= 9 && v19jack <= 20, 'V');
checks(end+1) = mkcheck('HW-2', '19 V single-input current below 4.2 A jack rating', I19, '<= 4.2 A', I19 <= 4.2, 'A');
checks(end+1) = mkcheck('HW-3', '19 V bus V19_BUS above 18.5 V (F1/SW1 drop small)', v19bus, '>= 18.5 V', v19bus >= 18.5, 'V');
checks(end+1) = mkcheck('HW-4', '19 V input current below F1 PTC 3 A hold', I19, '<= 3.0 A', I19 <= 3.0, 'A');
checks(end+1) = mkcheck('HW-5', '5 V system rail V5_SYS within 5 V +-5%', v5sys, '4.75..5.25 V', v5sys >= 4.75 && v5sys <= 5.25, 'V');
checks(end+1) = mkcheck('HW-6', 'U3 5 V buck load current below 2.5 A module rating', I5src, '<= 2.5 A', I5src <= 2.5, 'A');
checks(end+1) = mkcheck('HW-7', 'Display rail DISP_5V within 5 V +-5%', vdisp, '4.75..5.25 V', vdisp >= 4.75 && vdisp <= 5.25, 'V');
checks(end+1) = mkcheck('HW-8', 'Display current within 1.5 A design allocation', Idisp, '<= 1.5 A', Idisp <= 1.5, 'A');
checks(end+1) = mkcheck('HW-9', '3.3 V sensor rail V3V3_SENS within 3.3 V +-2%', vsens, '3.234..3.366 V', vsens >= 3.234 && vsens <= 3.366, 'V');
checks(end+1) = mkcheck('HW-10', 'Jetson 3.3 V reference V3V3_JET within 3.3 V +-2%', vjet, '3.234..3.366 V', vjet >= 3.234 && vjet <= 3.366, 'V');
checks(end+1) = mkcheck('HW-11', 'Jetson J16 input JET_19V within 9-20 V spec', vjet19, '9..20 V', vjet19 >= 9 && vjet19 <= 20, 'V');
checks(end+1) = mkcheck('HW-12', 'Jetson J16 current below 4.2 A DC jack rating', Ijet19, '<= 4.2 A', Ijet19 <= 4.2, 'A');
checks(end+1) = mkcheck('HW-13a', 'SHT85 VDD pin within datasheet limit 2.15..5.5 V', vsht, '2.15..5.5 V', vsht >= 2.15 && vsht <= 5.5, 'V');
checks(end+1) = mkcheck('HW-13b', 'MLX90614 (3 V medical) VDD pin within 2.6..3.6 V', vmlx, '2.6..3.6 V', vmlx >= 2.6 && vmlx <= 3.6, 'V');
checks(end+1) = mkcheck('HW-13c', 'EZO-pH VDD pin within 3.0..5.5 V supply range', vph, '3.0..5.5 V', vph >= 3.0 && vph <= 5.5, 'V');
checks(end+1) = mkcheck('HW-13d', 'MAX30102 VDD pin within 3.1..3.6 V module range', vspo2, '3.1..3.6 V', vspo2 >= 3.1 && vspo2 <= 3.6, 'V');
checks(end+1) = mkcheck('HW-14', 'I2C idle high level (both sides) >= 0.7 x VDD', min([vsdaj vsclj vsdas vscls]), '>= 2.31 V', min([vsdaj vsclj vsdas vscls]) >= 2.31, 'V');
checks(end+1) = mkcheck('HW-15', '3.3 V sensor rail current (U1 output) below 100 mA design budget', I3_rail*1000, '<= 100 mA', I3_rail*1000 <= 100, 'mA');
checks(end+1) = mkcheck('HW-16', 'Worst-case sensor rail current (both pull-ups low) below 100 mA', I3_wc*1000, '<= 100 mA', I3_wc*1000 <= 100, 'mA');
checks(end+1) = mkcheck('HW-17', 'U1 LDO dissipation below 800 mW package limit', P_ldo*1000, '<= 800 mW', P_ldo*1000 <= 800, 'mW');
checks(end+1) = mkcheck('HW-18', 'Jetson 40-pin pin1 3.3 V reference current below 0.1 A limit', Ijet3*1000, '<= 100 mA', Ijet3*1000 <= 100, 'mA');
checks(end+1) = mkcheck('HW-19', '5 V power LED current below 20 mA', Iled*1000, '<= 20 mA', Iled*1000 <= 20, 'mA');
checks(end+1) = mkcheck('HW-20', 'Camera 3.3 V pin CAM_3V3 within 3.3 V +-5%', vcam, '3.135..3.465 V', vcam >= 3.135 && vcam <= 3.465, 'V');
checks(end+1) = mkcheck('HW-21', 'Camera connector current below 0.26 A limit', Icam*1000, '<= 260 mA', Icam*1000 <= 260, 'mA');

hw = struct('v_19v_jack', v19jack, 'v_19v_bus', v19bus, 'v_jet19', vjet19, 'v_5v_sys', v5sys, ...
    'v_disp_5v', vdisp, 'v33_sens', vsens, 'v33_jetson', vjet, 'v_cam_3v3', vcam, ...
    'v_sda_jet', vsdaj, 'v_scl_jet', vsclj, 'v_sda_sens', vsdas, 'v_scl_sens', vscls, ...
    'v_sht_vdd', vsht, 'v_mlx_vdd', vmlx, 'v_ph_vdd', vph, 'v_spo2_vdd', vspo2, ...
    'I_19V_A', I19, 'I_5V_src_A', I5src, 'I_disp_A', Idisp, 'I_led_mA', Iled*1000, ...
    'I_jet19_A', Ijet19, 'I_cam_mA', Icam*1000, 'I_3V3_pin_mA', Ijet3*1000, ...
    'I_3V3_sensor_sum_mA', I3_sens*1000, 'I_3V3_rail_mA', I3_rail*1000, ...
    'I_3V3_quiescent_mA', I_ldo_q*1000, 'I_3V3_worstcase_mA', I3_wc*1000, ...
    'P_ldo_pass_mW', P_ldo_pass*1000, 'P_ldo_mW', P_ldo*1000);

%% ===================== 2) I2C bus rise time =====================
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

%% ===================== 3) Data path =====================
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

idxLate = Tsel >= 2;
okLate = all(ST(idxLate, 1) == 1);
checks(end+1) = mkcheck('DP-S1', 'All packets valid (allOk=1) from t>=2 s (all channels captured)', double(okLate), '1', okLate, '');
checks(end+1) = mkcheck('DP-S2', 'Validator reports invalid before manual channels are captured (t=0)', ST(1, 1), '0', ST(1, 1) == 0, '');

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
prot.i2c_bytes_with_optional = bytes_cycle + 0;   % v5: EZO-pH 5 bytes + MAX30102 6 bytes; use same cycle budget
prot.i2c_cycle_opt_ms = (bytes_cycle + 11) * 9 / prot.i2c_clk_hz * 1000;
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
    bar(100 * [v19jack/19, v5sys/5, vsens/3.3, vjet/3.3, vcam/3.3, vdisp/5]);
    set(gca, 'XTickLabel', {'19V J1','5V SYS','3V3 SENS','3V3 JET','3V3 CAM','5V DISP'}, 'XTickLabelRotation', 15);
    ylim([97 100.5]); grid on; title('Rails as % of nominal');
    subplot(1,2,2);
    bar([vsht vmlx vph vspo2]);
    set(gca, 'XTickLabel', {'SHT85','MLX90614','EZO-pH','MAX30102'});
    ylim([3.2 3.35]); grid on;
    title('Sensor VDD pins (V)');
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
    grid on; title('Body temperature (manual entries)'); xlabel('t (s)');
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
res.models = {'SkinShield_Hardware_Circuit','SkinShield_I2C_Bus','SkinShield_DataPath'};
res.hardware_circuit = hw;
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
fprintf(fid, '# SkinShield IoT Simulink run summary (v5 handheld)\n\n');
fprintf(fid, 'Generated: %s | MATLAB %s | host %s\n\n', res.generated, res.matlab_version, res.computer);
fprintf(fid, 'Checks passed: **%d / %d**\n\n', npass, n);
fprintf(fid, '## Hardware circuit v5 (single 19 V input, small I2C sensors)\n\n');
fprintf(fid, '- 19 V single input J1: %.4f V, %.4f A (%.2f W total; jack 9-20 V, 4.2 A max)\n', v19jack, I19, v19jack*I19);
fprintf(fid, '- 19 V bus after SW1 + F1 3 A: %.4f V (I = %.4f A, below 3 A hold)\n', v19bus, I19);
fprintf(fid, '- Jetson J16 DC jack (J7 cable): %.4f V, %.4f A (board load model 0.8 A = 15.2 W)\n', vjet19, Ijet19);
fprintf(fid, '- 5 V rail V5_SYS (U3 buck): %.4f V, %.4f A (2.5 A rating); LED %.2f mA\n', v5sys, I5src, Iled*1000);
fprintf(fid, '- Display DISP_5V (J8 lead): %.4f V, %.4f A (1.5 A model)\n', vdisp, Idisp);
fprintf(fid, '- V3V3_SENS (U1 LDO): %.4f V; rail current %.3f mA (sensor boards %.3f mA + pull-up/U2 %.3f mA); worst case both I2C lines low %.3f mA\n', vsens, I3_rail*1000, I3_sens*1000, (I3_rail - I3_sens)*1000, I3_wc*1000);
fprintf(fid, '- U1 dissipation %.2f mW total (pass %.2f mW + quiescent %.2f mW at %.3f mA; 800 mW package limit)\n', P_ldo*1000, P_ldo_pass*1000, v5sys*I_ldo_q*1000, I_ldo_q*1000);
fprintf(fid, '- Sensor VDD pins: SHT85 %.4f V, MLX90614 %.4f V, EZO-pH %.4f V, MAX30102 %.4f V\n', vsht, vmlx, vph, vspo2);
fprintf(fid, '- Jetson pin1 3.3 V ref V3V3_JET: %.4f V, %.4f mA (0.1 A limit, logic ref only)\n', vjet, Ijet3*1000);
fprintf(fid, '- Camera (IMX219 on J20 CAM0): %.4f V, %.2f mA (0.26 A camera connector limit)\n', vcam, Icam*1000);
fprintf(fid, '- I2C idle high: JET side SDA/SCL %.4f / %.4f V; SENS side SDA/SCL %.4f / %.4f V\n\n', vsdaj, vsclj, vsdas, vscls);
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
