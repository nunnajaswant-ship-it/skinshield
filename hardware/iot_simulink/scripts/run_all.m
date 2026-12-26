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
build_i2c_bus_model;
build_hardware_circuit_model;
build_datapath_model;

%% ===================== 1) Hardware circuit (SIB v2: camera + display) ====
so = sim('SkinShield_Hardware_Circuit', 'ReturnWorkspaceOutputs', 'on');
v19   = lastv(so, 'v_jet19_log');
v5h   = lastv(so, 'v_5v_hdr_log');
vbus  = lastv(so, 'v_vbus_log');
vsens = lastv(so, 'v_3v3_sens_log');
vjet  = lastv(so, 'v_3v3_jetson_log');
vcam  = lastv(so, 'v_cam_3v3_log');
vdisp = lastv(so, 'v_disp_5v_log');
vusb1 = lastv(so, 'v_usb1_5v_log');
vusb2 = lastv(so, 'v_usb2_5v_log');
vusb3 = lastv(so, 'v_usb3_5v_log');
vsdaj = lastv(so, 'v_sda_jet_log');
vsclj = lastv(so, 'v_scl_jet_log');
vsdas = lastv(so, 'v_sda_sens_log');
vscls = lastv(so, 'v_scl_sens_log');
vsht  = lastv(so, 'v_sht_vdd_log');
vmlx  = lastv(so, 'v_mlx_vdd_log');
vtmp  = lastv(so, 'v_tmp_vdd_log');
vmax  = lastv(so, 'v_max_vdd_log');

I19    = (19.0 - v19) / 0.05;      % PSU -> Jetson DC jack (cable+source 0.05 ohm)
I5hdr  = (v5h - vbus) / 0.05;      % Jetson 40-pin pin2 5 V -> SIB (F1 0.05 ohm)
Ijet3  = (3.3 - vjet) / 0.05;      % Jetson 40-pin pin1 3.3 V (Rint 0.05 ohm)
Icam   = (3.3 - vcam) / 0.05;      % Camera connector 3.3 V (Rint 0.05 ohm)
Idisp  = (5.0 - vdisp) / 0.05;     % Display 5 V supply (PS2 Rint 0.05 ohm)
Iusb1  = (5.0 - vusb1) / 0.05;     % USB-A port 1: MPA 2 + Corneometer CM 825 (stack A)
Iusb2  = (5.0 - vusb2) / 0.05;     % USB-A port 2: USB-RS232 adapter for pH meter (stack A)
Iusb3  = (5.0 - vusb3) / 0.05;     % USB-A port 3: BLE dongle for WristOx2 3150 (stack B)
IstackA = Iusb1 + Iusb2;           % stack A = ports 1+2 (0.5 A max per stacked connector)
IstackB = Iusb3;                   % stack B = port 3 + spare port 4 (0.5 A max)
Rloads = [3.3/0.0015, 3.3/0.0020, 3.3/0.0000035, 3.3/0.0006];
I3_load = vsht/Rloads(1) + vmlx/Rloads(2) + vtmp/Rloads(3) + vmax/Rloads(4);   % A
I3_wc = I3_load + 2*(vsens/4700);      % worst case: both pull-ups held low
P_ldo = (vbus - vsens) * I3_load;      % W dissipated in U1

checks(end+1) = mkcheck('HW-1', '19 V DC jack input JET_19V within 9-20 V spec', v19, '9..20 V', v19 >= 9 && v19 <= 20, 'V');
checks(end+1) = mkcheck('HW-2', '19 V PSU input current below 4.2 A DC jack rating', I19, '<= 4.2 A', I19 <= 4.2, 'A');
checks(end+1) = mkcheck('HW-3', 'SIB 5 V rail VBUS_5V within 5 V +-5%', vbus, '4.75..5.25 V', vbus >= 4.75 && vbus <= 5.25, 'V');
checks(end+1) = mkcheck('HW-4', 'Jetson 40-pin pin2 5 V current below 0.5 A header limit', I5hdr*1000, '<= 500 mA', I5hdr*1000 <= 500, 'mA');
checks(end+1) = mkcheck('HW-5', 'Jetson 40-pin pin1 3.3 V current below 0.1 A header limit', Ijet3*1000, '<= 100 mA', Ijet3*1000 <= 100, 'mA');
checks(end+1) = mkcheck('HW-6', 'Camera connector 3.3 V current below 0.26 A limit', Icam*1000, '<= 260 mA', Icam*1000 <= 260, 'mA');
checks(end+1) = mkcheck('HW-7', '3.3 V sensor rail V3V3_SENS within 3.3 V +-2%', vsens, '3.234..3.366 V', vsens >= 3.234 && vsens <= 3.366, 'V');
checks(end+1) = mkcheck('HW-8', 'Camera 3.3 V pin CAM_3V3 within 3.3 V +-5%', vcam, '3.135..3.465 V', vcam >= 3.135 && vcam <= 3.465, 'V');
checks(end+1) = mkcheck('HW-9', 'Display 5 V supply DISP_5V within 5 V +-5%', vdisp, '4.75..5.25 V', vdisp >= 4.75 && vdisp <= 5.25, 'V');
checks(end+1) = mkcheck('HW-10', 'Display 5 V current below 2 A adapter rating', Idisp, '<= 2 A', Idisp <= 2, 'A');
checks(end+1) = mkcheck('HW-11a', 'SHT85 VDD pin within datasheet limit 2.15..5.5 V', vsht, '2.15..5.5 V', vsht >= 2.15 && vsht <= 5.5, 'V');
checks(end+1) = mkcheck('HW-11b', 'MLX90614 (3 V medical) VDD pin within 2.6..3.6 V', vmlx, '2.6..3.6 V', vmlx >= 2.6 && vmlx <= 3.6, 'V');
checks(end+1) = mkcheck('HW-11c', 'TMP117 VDD pin within 1.7..5.5 V', vtmp, '1.7..5.5 V', vtmp >= 1.7 && vtmp <= 5.5, 'V');
checks(end+1) = mkcheck('HW-11d', 'MAX30205 VDD pin within 2.7..3.3 V', vmax, '2.7..3.3 V', vmax >= 2.7 && vmax <= 3.3, 'V');
checks(end+1) = mkcheck('HW-12', 'I2C idle high level (both sides) >= 0.7 x VDD', min([vsdaj vsclj vsdas vscls]), '>= 2.31 V', min([vsdaj vsclj vsdas vscls]) >= 2.31, 'V');
checks(end+1) = mkcheck('HW-13', '3V3 sensor rail load current below 100 mA design budget', I3_load*1000, '<= 100 mA', I3_load*1000 <= 100, 'mA');
checks(end+1) = mkcheck('HW-14', 'U1 LDO dissipation below 800 mW package limit', P_ldo*1000, '<= 800 mW', P_ldo*1000 <= 800, 'mW');
checks(end+1) = mkcheck('HW-15', 'Worst-case sensor rail current (both pull-ups low) below 100 mA', I3_wc*1000, '<= 100 mA', I3_wc*1000 <= 100, 'mA');
checks(end+1) = mkcheck('HW-16', 'Jetson 3.3 V reference pin V3V3_JET within 3.3 V +-2%', vjet, '3.234..3.366 V', vjet >= 3.234 && vjet <= 3.366, 'V');
checks(end+1) = mkcheck('HW-17', 'USB-A stack A (ports 1+2: MPA 2 + USB-RS232 adapter) below 0.5 A stack limit', IstackA*1000, '<= 500 mA', IstackA*1000 <= 500, 'mA');
checks(end+1) = mkcheck('HW-18', 'USB-A stack B (port 3 BLE dongle + spare port 4) below 0.5 A stack limit', IstackB*1000, '<= 500 mA', IstackB*1000 <= 500, 'mA');
checks(end+1) = mkcheck('HW-19', 'Corneometer MPA 2 USB 5 V rail USB1_5V within 5 V +-5%', vusb1, '4.75..5.25 V', vusb1 >= 4.75 && vusb1 <= 5.25, 'V');
checks(end+1) = mkcheck('HW-20', 'USB-RS232 adapter rail USB2_5V within 5 V +-5%', vusb2, '4.75..5.25 V', vusb2 >= 4.75 && vusb2 <= 5.25, 'V');
checks(end+1) = mkcheck('HW-21', 'BLE dongle rail USB3_5V within 5 V +-5%', vusb3, '4.75..5.25 V', vusb3 >= 4.75 && vusb3 <= 5.25, 'V');

hw = struct('v_jet19', v19, 'v_5v_hdr', v5h, 'vbus', vbus, 'v33_sens', vsens, 'v33_jetson', vjet, ...
    'v_cam_3v3', vcam, 'v_disp_5v', vdisp, 'v_usb1_5v', vusb1, 'v_usb2_5v', vusb2, 'v_usb3_5v', vusb3, ...
    'v_sda_jet', vsdaj, 'v_scl_jet', vsclj, ...
    'v_sda_sens', vsdas, 'v_scl_sens', vscls, 'v_sht_vdd', vsht, 'v_mlx_vdd', vmlx, ...
    'v_tmp_vdd', vtmp, 'v_max_vdd', vmax, 'I_19V_A', I19, 'I_5V_hdr_mA', I5hdr*1000, ...
    'I_3V3_pin_mA', Ijet3*1000, 'I_cam_mA', Icam*1000, 'I_disp_A', Idisp, ...
    'I_mpa_mA', Iusb1*1000, 'I_usb232_mA', Iusb2*1000, 'I_ble_mA', Iusb3*1000, ...
    'I_usb_stackA_mA', IstackA*1000, 'I_usb_stackB_mA', IstackB*1000, ...
    'I_3V3_load_mA', I3_load*1000, 'I_3V3_worstcase_mA', I3_wc*1000, 'P_ldo_mW', P_ldo*1000);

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
    bar(100 * [v19/19, vbus/5, vsens/3.3, vjet/3.3, vcam/3.3, vdisp/5]);
    set(gca, 'XTickLabel', {'19V JET','5V VBUS','3V3 SENS','3V3 JET','3V3 CAM','5V DISP'}, 'XTickLabelRotation', 15);
    ylim([95 101]); grid on; title('Rails as % of nominal');
    subplot(1,2,2);
    bar([vsht vmlx vtmp vmax]);
    set(gca, 'XTickLabel', {'SHT85','MLX90614','TMP117','MAX30205'});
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
fprintf(fid, '# SkinShield IoT Simulink run summary\n\n');
fprintf(fid, 'Generated: %s | MATLAB %s | host %s\n\n', res.generated, res.matlab_version, res.computer);
fprintf(fid, 'Checks passed: **%d / %d**\n\n', npass, n);
fprintf(fid, '## Hardware circuit v2 (camera + display)\n\n');
fprintf(fid, '- 19 V PSU -> Jetson J16 DC jack: %.4f V, %.4f A (jack 9-20 V, 4.2 A max)\n', v19, I19);
fprintf(fid, '- Jetson 40-pin pin2 5 V -> SIB: %.4f V, %.3f mA (0.5 A header limit); after F1 VBUS_5V %.4f V\n', v5h, I5hdr*1000, vbus);
fprintf(fid, '- Jetson pin1 3.3 V (V3V3_JET) %.4f V, %.4f mA (0.1 A limit; logic ref only)\n', vjet, Ijet3*1000);
fprintf(fid, '- V3V3_SENS (U1 LDO) %.4f V; sensor load %.3f mA; worst case %.3f mA; U1 dissipation %.2f mW\n', vsens, I3_load*1000, I3_wc*1000, P_ldo*1000);
fprintf(fid, '- Sensor VDD pins: SHT85 %.4f V, MLX90614 %.4f V, TMP117 %.4f V, MAX30205 %.4f V\n', vsht, vmlx, vtmp, vmax);
fprintf(fid, '- Camera (IMX219 on CSI CAM0): %.4f V, %.2f mA (0.26 A camera connector limit)\n', vcam, Icam*1000);
fprintf(fid, '- Display (7in HDMI via DP J8): %.4f V, %.3f A from its own 5 V supply (2 A adapter)\n', vdisp, Idisp);
fprintf(fid, '- USB-A stack A: MPA 2 + Corneometer CM 825 %.4f V @ %.1f mA; USB-RS232 adapter (pH meter) %.4f V @ %.1f mA; stack total %.1f mA (0.5 A limit)\n', vusb1, Iusb1*1000, vusb2, Iusb2*1000, IstackA*1000);
fprintf(fid, '- USB-A stack B: BLE dongle (Nonin WristOx2 3150) %.4f V @ %.1f mA; port 4 spare; stack total %.1f mA (0.5 A limit)\n', vusb3, Iusb3*1000, IstackB*1000);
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
