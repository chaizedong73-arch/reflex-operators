(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);

  const state = {
    presets: [],
    activePresetId: null,
    activePresetMeta: {},
    empirical: {},
    fitted: {},
    seed: 42,
    runTimer: null,
  };

  const SLIDER_MAP = [
    ["slWindow", "valWindow", "window_ms", 0],
    ["slCue", "valCue", "cue_match", 2],
    ["slPredErr", "valPredErr", "prediction_error", 2],
    ["slSocial", "valSocial", "social_exposure", 2],
    ["slEmbodied", "valEmbodied", "embodied_skill", 2],
    ["slLeverage", "valLeverage", "external_leverage", 2],
    ["slInternalized", "valInternalized", "leverage_internalized", 2],
    ["slEnergy", "valEnergy", "energy", 2],
    ["slPain", "valPain", "pain", 2],
    ["slDread", "valDread", "dread", 2],
    ["slIrrit", "valIrrit", "irritability", 2],
    ["slSupp", "valSupp", "suppression_gain", 2],
    ["slTau", "valTau", "pulse_tau_ms", 0],
  ];

  const EMP_SLIDERS = [
    ["empAmp", "valEmpAmp", "amp", 1],
    ["empTau", "valEmpTau", "tau_ms", 0],
    ["empDrift", "valEmpDrift", "drift_c", 2],
    ["empDriftSd", "valEmpDriftSd", "drift_sd", 2],
    ["empBound", "valEmpBound", "boundary", 0],
    ["empJitter", "valEmpJitter", "x0_jitter", 0],
    ["empRatio", "valEmpRatio", "early_ctrl_ratio", 2],
    ["empRamp", "valEmpRamp", "mask_ramp_ms", 0],
    ["empTnd", "valEmpTnd", "t_nd_mean", 0],
  ];

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function apiGet(url) {
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    return resp.json();
  }

  async function apiPost(url, payload) {
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await resp.json();
    if (!resp.ok || !data.ok) {
      throw new Error(data.error || `HTTP ${resp.status}`);
    }
    return data;
  }

  function setupTabs() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("is-active", b === btn));
        document.querySelectorAll(".view-panel").forEach((p) => p.classList.toggle("is-active", p.id === `tab-${target}`));
        if (target === "empirical" && !$("empWeightedRmse").dataset.loaded) {
          loadFittedForSelected();
          runEmpiricalBatch();
        }
      });
    });
  }

  function renderPresets() {
    const grid = $("presetGrid");
    grid.innerHTML = state.presets
      .map(
        (p) => `
        <button class="preset-btn ${p.id === state.activePresetId ? "is-active" : ""}" data-id="${esc(p.id)}">
          <span class="preset-name">${esc(p.name)}</span>
          <span class="preset-tag">${esc(p.tag)}</span>
        </button>`
      )
      .join("");
    grid.querySelectorAll(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => selectPreset(btn.dataset.id));
    });
  }

  function selectPreset(pid) {
    const found = state.presets.find((p) => p.id === pid);
    if (!found) return;
    state.activePresetId = pid;
    state.activePresetMeta = { ...found.params };
    state.seed = found.params.seed ?? 42;
    $("inpStimLabel").value = found.params.stimulus_label || "";
    SLIDER_MAP.forEach(([slId, valId, key, dec]) => {
      const v = Number(found.params[key] ?? 0);
      $(slId).value = v;
      $(valId).textContent = dec > 0 ? v.toFixed(dec) : String(Math.round(v));
    });
    renderPresets();
    runSandbox();
  }

  function collectSandboxPayload() {
    const payload = { ...state.activePresetMeta };
    payload.stimulus_label = $("inpStimLabel").value.trim() || "实时微刺激";
    payload.seed = state.seed;
    SLIDER_MAP.forEach(([slId, , key]) => {
      payload[key] = Number($(slId).value);
    });
    return payload;
  }

  function renderTimelineSvg(trace) {
    const svg = $("timelineSvg");
    const W = 800;
    const padL = 40;
    const padR = 24;
    const axisY = 58;
    const span = W - padL - padR;
    const toX = (ms) => padL + (Math.max(0, Math.min(500, ms)) / 500) * span;

    const cutoffX = toX(trace.window_ms);
    const ssrtX = toX(255);
    const ticks = [0, 100, 200, 255, 300, 400, 500];

    let html = `
      <rect x="${padL}" y="${axisY - 4}" width="${span}" height="8" rx="4" fill="#eef0f4" />
      <rect x="${padL}" y="${axisY - 4}" width="${Math.max(0, cutoffX - padL)}" height="8" rx="4" fill="#d1d5db" />
      <line x1="${ssrtX}" y1="18" x2="${ssrtX}" y2="92" stroke="#0f766e" stroke-dasharray="4 3" stroke-width="1.5" />
      <text x="${ssrtX}" y="13" text-anchor="middle" font-size="11" fill="#0f766e" font-family="var(--font-mono)">SSRT 255ms</text>
    `;

    if (trace.window_ms < 500) {
      html += `
        <line x1="${cutoffX}" y1="22" x2="${cutoffX}" y2="94" stroke="#b91c1c" stroke-width="2" />
        <text x="${cutoffX}" y="106" text-anchor="middle" font-size="11" fill="#b91c1c" font-family="var(--font-mono)">截断 ${trace.window_ms}ms</text>
      `;
    }

    ticks.forEach((t) => {
      const x = toX(t);
      html += `
        <line x1="${x}" y1="${axisY + 6}" x2="${x}" y2="${axisY + 11}" stroke="#9ca3af" />
        <text x="${x}" y="${axisY + 24}" text-anchor="middle" font-size="11" fill="#6b7280" font-family="var(--font-mono)">${t}ms</text>
      `;
    });

    (trace.timeline_ms || []).forEach((p, idx) => {
      const x = toX(p.t_ms);
      const color = p.conscious ? "#b45309" : p.channel === "mask_collision" ? "#1f2937" : "#0f766e";
      const labelY = idx % 2 === 0 ? 36 : 46;
      html += `
        <line x1="${x}" y1="${labelY + 4}" x2="${x}" y2="${axisY}" stroke="${color}" stroke-width="1.5" />
        <circle cx="${x}" cy="${axisY}" r="6" fill="${color}" stroke="#ffffff" stroke-width="2" />
        <text x="${x}" y="${labelY}" text-anchor="middle" font-size="11" font-weight="600" fill="${color}">${esc(p.phase)}</text>
      `;
    });

    svg.innerHTML = html;
  }

  function renderSandboxOutput(data) {
    const tr = data.trace;
    $("kpiSurge").textContent = tr.peak_internal_surge.toFixed(2);
    $("kpiArcs").textContent = `触发弧：${tr.triggered_arcs.length ? tr.triggered_arcs.join(" / ") : "无（稳态脚本）"}`;
    $("kpiSurgeCard").className = `kpi-card ${tr.peak_internal_surge >= 0.7 ? "is-warn" : "is-ok"}`;

    $("kpiSurface").textContent = tr.surface_disturbance.toFixed(2);
    $("kpiHr").textContent = `采样单帧窗口：${tr.window_ms}ms`;
    $("kpiSurfCard").className = `kpi-card ${tr.surface_disturbance >= 0.5 ? "is-danger" : "is-ok"}`;

    $("kpiCollision").textContent = tr.collision_intensity.toFixed(2);
    $("kpiNarrow").textContent = `注意窄化：${tr.attention_narrowing.toFixed(2)}`;
    $("kpiCollCard").className = `kpi-card ${tr.collision_intensity >= 0.5 ? "is-warn" : ""}`;

    $("kpiRt").textContent = tr.trial_rt_ms != null ? `${tr.trial_rt_ms.toFixed(1)} ms` : "截断";
    $("kpiSlip").textContent = tr.trial_rt_ms == null
      ? "未进入压制决策"
      : tr.reflex_slip
      ? "越界滑脱（快错冲动）"
      : "受控边界稳住";
    $("kpiRtCard").className = `kpi-card ${tr.reflex_slip ? "is-danger" : ""}`;

    renderTimelineSvg(tr);

    $("pulseList").innerHTML = (tr.timeline_ms || [])
      .map(
        (p) => `
        <div class="pulse-item">
          <span class="pulse-ms">${p.t_ms} ms</span>
          <span class="pulse-tag ${p.conscious ? "is-conscious" : ""}">${p.conscious ? "显意识边缘" : "潜意识"}</span>
          <span><strong>${esc(p.phase)}</strong>：${esc(p.summary)}</span>
        </div>`
      )
      .join("");

    $("outSurfaceBehavior").textContent = tr.surface_behavior || "--";
    $("outLeakages").innerHTML = tr.micro_leakages && tr.micro_leakages.length
      ? tr.micro_leakages.map((l) => `<span class="badge is-leak">微泄露：${esc(l)}</span>`).join("")
      : `<span class="badge">无明显微泄露</span>`;

    $("outAwareness").textContent = `觉察度：${tr.conscious_awareness.toFixed(2)}`;
    $("outResidue").textContent = tr.post_500ms_residue || "--";
    $("outTriggered").innerHTML = tr.dmc_params && tr.dmc_params.tau_ms
      ? `<span class="badge is-neural">DMC tau=${tr.dmc_params.tau_ms}ms · amp=${tr.dmc_params.amp} · x0=${tr.dmc_params.x0_bias}</span>`
      : "";

    $("outDirectives").textContent = data.directives || "";
  }

  async function runSandbox() {
    try {
      $("serverStatus").textContent = "推演中...";
      const res = await apiPost("/api/run", collectSandboxPayload());
      renderSandboxOutput(res);
      $("serverStatus").textContent = `Python 算子实时就绪 · seed=${state.seed}`;
    } catch (err) {
      $("serverStatus").textContent = `运行失败：${err.message}`;
    }
  }

  function scheduleSandbox() {
    clearTimeout(state.runTimer);
    state.runTimer = setTimeout(runSandbox, 80);
  }

  function loadFittedForSelected() {
    const ds = $("selDataset").value;
    const fitObj = (state.fitted || {})[ds];
    if (!fitObj || !fitObj.fitted_params) return;
    const fp = fitObj.fitted_params;
    EMP_SLIDERS.forEach(([slId, valId, key, dec]) => {
      if (fp[key] !== undefined) {
        const v = Number(fp[key]);
        $(slId).value = v;
        $(valId).textContent = dec > 0 ? v.toFixed(dec) : String(Math.round(v));
      }
    });
  }

  function drawOverlayChart(svgId, labels, empVals, simVals, unitSuffix, yMinOverride = null, yMaxOverride = null) {
    const svg = $(svgId);
    const W = 360;
    const H = 220;
    const padL = 44;
    const padR = 16;
    const padT = 18;
    const padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const all = [...empVals, ...simVals];
    let minV = yMinOverride !== null ? yMinOverride : Math.min(...all);
    let maxV = yMaxOverride !== null ? yMaxOverride : Math.max(...all);
    if (maxV - minV < 1e-6) {
      maxV += 1;
      minV -= 1;
    } else if (yMinOverride === null) {
      const pad = (maxV - minV) * 0.15;
      minV -= pad;
      maxV += pad;
    }

    const toX = (i) => padL + (i / Math.max(1, labels.length - 1)) * plotW;
    const toY = (v) => padT + (1 - (v - minV) / (maxV - minV)) * plotH;

    let grid = "";
    for (let k = 0; k <= 3; k++) {
      const frac = k / 3;
      const val = minV + (maxV - minV) * (1 - frac);
      const y = padT + frac * plotH;
      grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#e5e7eb" />`;
      const txt = unitSuffix === "" ? val.toFixed(2) : Math.round(val) + unitSuffix;
      grid += `<text x="${padL - 6}" y="${y + 4}" text-anchor="end" font-size="10" fill="#6b7280" font-family="var(--font-mono)">${txt}</text>`;
    }

    const xTicks = labels
      .map((lb, i) => `<text x="${toX(i)}" y="${H - 10}" text-anchor="middle" font-size="10" fill="#6b7280" font-family="var(--font-mono)">${esc(lb)}</text>`)
      .join("");

    const pathFor = (vals) => vals.map((v, i) => `${i === 0 ? "M" : "L"}${toX(i).toFixed(1)},${toY(v).toFixed(1)}`).join(" ");
    const dotsFor = (vals, color) =>
      vals.map((v, i) => `<circle cx="${toX(i).toFixed(1)}" cy="${toY(v).toFixed(1)}" r="4" fill="${color}" stroke="#fff" stroke-width="1.5" />`).join("");

    svg.innerHTML = `
      ${grid}
      ${xTicks}
      <path d="${pathFor(empVals)}" fill="none" stroke="#2563eb" stroke-width="2.2" stroke-dasharray="5 3" />
      <path d="${pathFor(simVals)}" fill="none" stroke="#b45309" stroke-width="2.5" />
      ${dotsFor(empVals, "#2563eb")}
      ${dotsFor(simVals, "#b45309")}
    `;
  }

  async function runEmpiricalBatch() {
    const ds = $("selDataset").value;
    const dmc_params = {};
    EMP_SLIDERS.forEach(([slId, , key]) => {
      dmc_params[key] = Number($(slId).value);
    });
    $("empWeightedRmse").dataset.loaded = "1";
    $("serverStatus").textContent = "正在运行 1500x2 群组蒙特卡洛仿真...";
    try {
      const res = await apiPost("/api/batch", { dataset: ds, n_trials: 1500, seed: 2026, dmc_params });
      const ev = res.evaluation;
      $("empWeightedRmse").textContent = `${ev.dmc_weighted_rmse_ms} ms`;
      $("empRtRmse").textContent = `${ev.rt_quantile_rmse_ms} ms`;
      $("empMeanRt").textContent = `实测 [${ev.obs_mean_rt_ms.join(", ")}] vs 仿真 [${ev.sim_mean_rt_ms.join(", ")}]`;
      $("empCafRmse").textContent = ev.caf_rmse.toFixed(4);
      $("empErrRate").textContent = `错试率实测 [${ev.obs_error_rate.join(", ")}] vs 仿真 [${ev.sim_error_rate.join(", ")}]`;
      $("empDeltaRmse").textContent = `${ev.delta_plot_rmse_ms} ms`;

      drawOverlayChart("svgDelta", ["Q10", "Q30", "Q50", "Q70", "Q90"], ev.obs_delta_ms, ev.sim_delta_ms, "ms");
      drawOverlayChart("svgCaf", ["Bin1", "Bin2", "Bin3", "Bin4", "Bin5"], ev.obs_caf_incomp, ev.sim_caf_incomp, "", 0.65, 1.0);
      drawOverlayChart("svgQuant", ["Q10", "Q30", "Q50", "Q70", "Q90"], ev.obs_quantiles_incomp, ev.sim_quantiles_incomp, "ms");
      $("serverStatus").textContent = `实证仿真完成 · ${ds}`;
    } catch (err) {
      $("serverStatus").textContent = `仿真失败：${err.message}`;
    }
  }

  function bindEvents() {
    SLIDER_MAP.forEach(([slId, valId, , dec]) => {
      $(slId).addEventListener("input", () => {
        const v = Number($(slId).value);
        $(valId).textContent = dec > 0 ? v.toFixed(dec) : String(Math.round(v));
        scheduleSandbox();
      });
    });
    $("inpStimLabel").addEventListener("input", scheduleSandbox);

    $("btnResample").addEventListener("click", () => {
      state.seed = Math.floor(Math.random() * 100000) + 1;
      runSandbox();
    });

    $("btnCopyDir").addEventListener("click", async () => {
      const txt = $("outDirectives").textContent || "";
      try {
        await navigator.clipboard.writeText(txt);
        $("btnCopyDir").textContent = "已复制";
        setTimeout(() => ($("btnCopyDir").textContent = "复制指令"), 1200);
      } catch {
        $("btnCopyDir").textContent = "请手动复制";
      }
    });

    EMP_SLIDERS.forEach(([slId, valId, , dec]) => {
      $(slId).addEventListener("input", () => {
        const v = Number($(slId).value);
        $(valId).textContent = dec > 0 ? v.toFixed(dec) : String(Math.round(v));
      });
    });

    $("selDataset").addEventListener("change", () => {
      loadFittedForSelected();
      runEmpiricalBatch();
    });
    $("btnLoadFitted").addEventListener("click", () => {
      loadFittedForSelected();
      runEmpiricalBatch();
    });
    $("btnRunBatch").addEventListener("click", runEmpiricalBatch);
  }

  async function init() {
    setupTabs();
    bindEvents();
    try {
      const boot = await apiGet("/api/bootstrap");
      state.presets = boot.presets || [];
      state.empirical = boot.empirical || {};
      state.fitted = boot.fitted || {};
      if (state.presets.length) {
        const defaultPreset = state.presets.find((p) => p.id === "gynophobic_break") || state.presets[0];
        selectPreset(defaultPreset.id);
      }
      $("serverStatus").textContent = "Python 算子引擎已连接";
    } catch (err) {
      $("serverStatus").textContent = `初始化失败：${err.message}`;
    }
  }

  init();
})();
